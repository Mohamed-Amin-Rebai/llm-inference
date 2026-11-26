#!/usr/bin/env bash
# Usage: write_metadata.sh <run_dir>   (run settings come from environment variables)
set -euo pipefail
mkdir -p "$1"
python3 - "$1" <<'PY'
import json, os, subprocess, sys, datetime
def sh(c):
    try: return subprocess.check_output(c, shell=True, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception: return None
d, e = sys.argv[1], os.environ
snap = os.path.expanduser("~/.cache/huggingface/hub/models--LiquidAI--LFM2.5-2.6B/snapshots")
rev = sorted(os.listdir(snap))[-1] if os.path.isdir(snap) else None
g = (sh("nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used --format=csv,noheader,nounits") or ",,,").split(", ")
back = e.get("BACKFILLED") == "1"
meta = {
  "run_id": os.path.basename(d.rstrip("/")),
  "date_utc": e.get("RUN_DATE") or datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
  "backfilled": back,
  "model": {"name": e.get("MODEL", "LiquidAI/LFM2.5-2.6B"), "revision": rev, "dtype": "bfloat16"},
  "serving_stack": {"stack": e.get("STACK"), "vllm_version": e.get("VLLM_VERSION"), "vllm_image": e.get("VLLM_IMAGE"),
                    "vllm_flags": e.get("VLLM_FLAGS"), "replicas_loaded_on_gpu": e.get("REPLICAS_LOADED"), "endpoint": e.get("URL")},
  "hardware": {"gpu": g[0], "driver": g[1], "vram_total_mib": g[2],
               "vram_used_before_run_mib": None if back else g[3],
               "cpus": sh("nproc"), "ram_total_mib": sh("free -m | awk '/Mem:/{print $2}'"), "kernel": sh("uname -r"), "platform": "WSL2"},
  "workload": {"tool": "aiperf", "aiperf_version": sh("aiperf --version"), "endpoint_type": "chat", "streaming": True,
               "concurrency": e.get("CONCURRENCY"), "request_count": e.get("REQUEST_COUNT"), "isl": e.get("ISL"), "osl": e.get("OSL"),
               "ignore_eos": True, "warmup": e.get("WARMUP")},
  "generation_limits": {"max_tokens": e.get("OSL"), "sampling": "aiperf defaults, see inputs.json in the run folder"},
  "software": {"docker": sh("docker --version"), "k3s": sh("k3s --version | head -1"), "helm": sh("helm version --short")},
}
json.dump(meta, open(os.path.join(d, "metadata.json"), "w"), indent=2)
PY
