#!/usr/bin/env bash
# usage: affinity_c50.sh TAG MODE SEED [CONC] [COUNT] [NPREFIX]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TAG=$1; MODE=$2; SEED=$3; C=${4:-50}; N=${5:-200}; K=${6:-80}
[ "$MODE" = control ] || [ "$MODE" = echo ] || { echo "MODE must be control or echo"; exit 1; }
R=$(kubectl -n llm-kserve get pods --no-headers | grep '^lfm-predictor' | grep -c ' 2/2 *Running') || true
[ "$R" = 2 ] || { echo "need 2 lfm pods 2/2 Running, got $R"; exit 1; }
IP=$(kubectl -n llm-kserve get svc llmd-epp -o jsonpath='{.spec.clusterIP}')
OUT="$HERE/../artifacts/$TAG"
rm -rf "$OUT"; mkdir -p "$OUT"
python3 "$HERE/gen_multiturn.py" "$N" "$OUT/input.jsonl" "$SEED" "$K"
python3 "$HERE/pfx_snap.py" > "$OUT/snap0.txt"
date +%T
python3 "$HERE/affinity_c50.py" "http://$IP:8081/v1/chat/completions" "$MODE" "$OUT/input.jsonl" "$OUT" "$C" 2> "$OUT/err.txt" | tee "$OUT/driver.out"
date +%T
python3 "$HERE/pfx_snap.py" > "$OUT/snap1.txt"
python3 "$HERE/pfx_report.py" "$OUT"
