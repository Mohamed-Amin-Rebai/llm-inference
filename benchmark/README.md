# Benchmark Suite

Benchmarking runners, GPU telemetry probes, and summarized results for comparing LLM serving topologies with `nvidia aiperf`.

## Directory Layout

- `scripts/` — Shell runners (`bench.sh`, `mt.sh`, `pfx.sh`, `affinity_c50.sh`), GPU power/utilization probes, and Python report generators (`summarize.py`, `mkreport.py`).
- `results/` — Committed CSV/Markdown summaries and run metadata.
- `artifacts/` — Raw `aiperf` outputs (git-ignored).

## Running Benchmarks

Activate the `aiperf` virtual environment and run a benchmark leg against the target OpenAI-compatible endpoint:

```bash
source ~/projects/aiperf_venv/bin/activate
TAG=my-run STACK=kserve URL=172.31.169.191:30081 benchmark/scripts/bench.sh
python3 benchmark/scripts/summarize.py
python3 benchmark/scripts/mkreport.py > docs/report.md
```

Supported `STACK` values: `standalone-venv`, `standalone-docker`, `k3s-pod`, `kserve`, `kserve-llmd`.

## Methodology Notes

Each run records the model revision, serving stack, hardware, concurrency (`c10` / `c50`), input/output sequence lengths (`ISL` / `OSL`), and software versions. Only compare runs captured under identical hardware and generation settings.
