"""Measure local Ollama baseline for TTFT, tokens/sec, total latency, and memory usage."""

from __future__ import annotations

import asyncio
import json
import math
import platform
import subprocess
import time
from pathlib import Path

import httpx

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "LiquidAI/lfm2.5-2.6b:latest"
TEMPERATURE = 0.7
NUM_PREDICT = 128
WARMUP_REQUESTS = 2
REQUESTS_PER_WORKLOAD = 20

PROMPTS: dict[str, str] = {
    "short": "Explain what a KV cache is in two sentences.",
    "medium": (
        "Compare Ollama and vLLM for serving open-weight LLMs. Cover developer "
        "experience, batching, memory management, and when to choose each."
    ),
    "long": (
        "You are an ML infrastructure engineer reviewing a proposal to migrate a "
        "local chatbot from Ollama on a single workstation to Kubernetes with KServe "
        "and llm-d backed by multiple vLLM replicas. Outline the key architectural "
        "changes, latency and throughput trade-offs, KV-cache routing benefits, "
        "observability metrics to track (TTFT, ITL, throughput, GPU utilization), "
        "and a phased rollout checklist."
    ),
}


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = (len(ordered) - 1) * (pct / 100.0)
    low = math.floor(index)
    high = math.ceil(index)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


async def run_one(client: httpx.AsyncClient, prompt: str) -> dict[str, float]:
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "options": {"temperature": TEMPERATURE, "num_predict": NUM_PREDICT},
    }
    t_start = time.perf_counter()
    t_first: float | None = None
    eval_count = 0
    eval_duration_ns = 0

    async with client.stream("POST", OLLAMA_URL, json=payload) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            if not line:
                continue
            chunk = json.loads(line)
            content = (chunk.get("message") or {}).get("content") or ""
            if content and t_first is None:
                t_first = time.perf_counter()
            if chunk.get("done"):
                eval_count = int(chunk.get("eval_count") or 0)
                eval_duration_ns = int(chunk.get("eval_duration") or 0)

    t_end = time.perf_counter()
    if t_first is None:
        t_first = t_end

    ttft_ms = (t_first - t_start) * 1000.0
    total_ms = (t_end - t_start) * 1000.0
    gen_sec = (eval_duration_ns / 1e9) if eval_duration_ns > 0 else max(t_end - t_first, 1e-6)
    tps = eval_count / gen_sec if eval_count > 0 else 0.0
    return {
        "ttft_ms": ttft_ms,
        "total_ms": total_ms,
        "tps": tps,
        "tokens": float(eval_count),
    }


def capture_command(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=10)
        return out.strip()
    except Exception as exc:  # noqa: BLE001
        return f"unavailable ({exc})"


async def main() -> None:
    timeout = httpx.Timeout(120.0, connect=10.0)
    results: dict[str, dict[str, float]] = {}
    memory_snapshots: dict[str, str] = {}

    async with httpx.AsyncClient(timeout=timeout) as client:
        print(f"Warming up {MODEL} ({WARMUP_REQUESTS} requests)...")
        for _ in range(WARMUP_REQUESTS):
            await run_one(client, PROMPTS["short"])

        memory_snapshots["ollama_ps"] = capture_command(["ollama", "ps"])
        memory_snapshots["nvidia_smi"] = capture_command(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.used,memory.total,utilization.gpu",
                "--format=csv,noheader",
            ]
        )
        memory_snapshots["host_ram"] = capture_command(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-Process ollama* -ErrorAction SilentlyContinue | "
                "Select-Object ProcessName,@{Name='WorkingSetMB';Expression={[math]::Round($_.WorkingSet64/1MB,1)}} | "
                "Format-Table -AutoSize | Out-String",
            ]
        )

        for name, prompt in PROMPTS.items():
            print(f"Running workload '{name}' ({REQUESTS_PER_WORKLOAD} requests)...")
            samples: list[dict[str, float]] = []
            errors = 0
            for i in range(REQUESTS_PER_WORKLOAD):
                try:
                    samples.append(await run_one(client, prompt))
                except Exception as exc:  # noqa: BLE001
                    errors += 1
                    print(f"  [{name} #{i+1}] error: {exc}")

            ttfts = [s["ttft_ms"] for s in samples]
            totals = [s["total_ms"] for s in samples]
            tps_list = [s["tps"] for s in samples]
            tokens_list = [s["tokens"] for s in samples]
            results[name] = {
                "n": float(len(samples)),
                "errors": float(errors),
                "ttft_p50": percentile(ttfts, 50),
                "ttft_p95": percentile(ttfts, 95),
                "tps_p50": percentile(tps_list, 50),
                "tps_p95": percentile(tps_list, 95),
                "total_p50": percentile(totals, 50),
                "total_p95": percentile(totals, 95),
                "tokens_p50": percentile(tokens_list, 50),
            }

    repo_root = Path(__file__).resolve().parents[2]
    out_path = repo_root / "docs" / "ollama-baseline.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Ollama Local Baseline",
        "",
        f"- **Model**: `{MODEL}`",
        f"- **Endpoint**: `{OLLAMA_URL}`",
        f"- **Settings**: `temperature={TEMPERATURE}`, `num_predict={NUM_PREDICT}`, `warmup={WARMUP_REQUESTS}`, `requests_per_workload={REQUESTS_PER_WORKLOAD}`",
        f"- **Host**: `{platform.system()} {platform.release()} ({platform.machine()})`",
        "",
        "## Latency & Throughput",
        "",
        "| Workload | Requests (Errors) | TTFT p50 (ms) | TTFT p95 (ms) | Tokens/sec p50 | Tokens/sec p95 | Total Latency p50 (ms) | Total Latency p95 (ms) | Output Tokens p50 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, stats in results.items():
        lines.append(
            f"| {name} | {int(stats['n'])} ({int(stats['errors'])}) | "
            f"{stats['ttft_p50']:.1f} | {stats['ttft_p95']:.1f} | "
            f"{stats['tps_p50']:.1f} | {stats['tps_p95']:.1f} | "
            f"{stats['total_p50']:.1f} | {stats['total_p95']:.1f} | "
            f"{stats['tokens_p50']:.0f} |"
        )

    lines.extend(
        [
            "",
            "## Memory Usage",
            "",
            "### `ollama ps`",
            "```text",
            memory_snapshots["ollama_ps"],
            "```",
            "",
            "### GPU (`nvidia-smi`)",
            "```text",
            memory_snapshots["nvidia_smi"],
            "```",
            "",
            "### Host Process RAM (`ollama*`)",
            "```text",
            memory_snapshots["host_ram"],
            "```",
            "",
        ]
    )

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved baseline report to {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
