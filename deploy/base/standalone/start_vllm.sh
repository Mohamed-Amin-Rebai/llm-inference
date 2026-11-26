#!/usr/bin/env bash
set -euo pipefail
PORT="${1:-8000}"
EXTRA=()
[ "${EAGER:-1}" = "1" ] && EXTRA+=(--enforce-eager)
exec vllm serve LiquidAI/LFM2.5-2.6B \
  --max-model-len 4096 --max-num-seqs "${MAX_SEQS:-32}" \
  --kv-cache-memory="${KV_BYTES:-1073741824}" \
  --enable-prefix-caching --enable-prompt-tokens-details \
  --reasoning-parser qwen3 --port "$PORT" "${EXTRA[@]}"
