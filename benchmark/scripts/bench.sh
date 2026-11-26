#!/usr/bin/env bash
# Required: TAG, STACK. Optional: URL, VLLM_FLAGS, VLLM_IMAGE, VLLM_VERSION, REPLICAS_LOADED, ISL, OSL, COUNT, REPS
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TAG="${TAG:?set TAG, e.g. standalone-1rep}"
STACK="${STACK:?set STACK: standalone-venv | standalone-docker | k3s-pod | kserve | kserve-llmd}"
URL="${URL:-localhost:8000}"; MODEL="${MODEL:-LiquidAI/LFM2.5-2.6B}"
ISL="${ISL:-512}"; OSL="${OSL:-128}"; COUNT="${COUNT:-200}"; REPS="${REPS:-3}"
OUT="${OUT:-$HERE/../artifacts}"
export MODEL URL STACK VLLM_VERSION="${VLLM_VERSION:-0.34.0}" VLLM_IMAGE="${VLLM_IMAGE:-}" VLLM_FLAGS="${VLLM_FLAGS:-}" REPLICAS_LOADED="${REPLICAS_LOADED:-1}"
run() { # concurrency count dir warmup
  mkdir -p "$3"
  CONCURRENCY="$1" REQUEST_COUNT="$2" ISL="$ISL" OSL="$OSL" WARMUP="$4" "$HERE/write_metadata.sh" "$3"
  nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw --format=csv -l 1 > "$3/gpu.csv" & G=$!
  vmstat -n 1 > "$3/vmstat.txt" & V=$!
  aiperf profile --model "$MODEL" --url "$URL" --endpoint-type chat --streaming \
    --concurrency "$1" --request-count "$2" --isl "$ISL" --osl "$OSL" \
    --extra-inputs ignore_eos:true --tokenizer "$MODEL" --artifact-dir "$3"
  python3 "$HERE/finalize_metadata.py" "$3"
  kill "$G" "$V" || true
}
run 10 20 /tmp/warmup "none"
for c in 10 50; do for r in $(seq 1 "$REPS"); do run "$c" "$COUNT" "$OUT/$TAG-c$c-r$r" "20 requests at c10 before first run"; done; done
