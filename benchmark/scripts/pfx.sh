#!/usr/bin/env bash
# usage: pfx.sh TAG URL SEED [CONC] [COUNT] [NPREFIX]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TAG=$1; URL=$2; SEED=$3; C=${4:-10}; N=${5:-400}; K=${6:-80}
OUT="$HERE/../artifacts/$TAG"
rm -rf "$OUT"; mkdir -p "$OUT"
python3 "$HERE/gen_prefix.py" "$N" "$OUT/input.jsonl" "$SEED" "$K"
python3 "$HERE/pfx_snap.py" > "$OUT/snap0.txt"
date +%T
aiperf profile --model LiquidAI/LFM2.5-2.6B --url "$URL" \
  --endpoint-type chat --streaming --concurrency "$C" \
  --request-count "$N" --input-file "$OUT/input.jsonl" \
  --custom-dataset-type single-turn --osl 128 \
  --extra-inputs ignore_eos:true \
  --tokenizer LiquidAI/LFM2.5-2.6B \
  --artifact-dir "$OUT" > "$OUT/aiperf.out" 2>&1
date +%T
python3 "$HERE/pfx_snap.py" > "$OUT/snap1.txt"
python3 "$HERE/pfx_report.py" "$OUT"
