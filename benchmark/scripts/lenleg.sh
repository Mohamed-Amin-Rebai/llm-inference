#!/usr/bin/env bash
# usage: bash lenleg.sh TAG ISL OSL [CONC] [COUNT]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TAG="$1"; ISL="$2"; OSL="$3"; C="${4:-10}"; N="${5:-40}"
kubectl -n llm-kserve get pods | grep -c "lfm-predictor.*2/2.*Running" | grep -qx 2
IP=$(kubectl -n llm-kserve get svc llmd-epp -o jsonpath='{.spec.clusterIP}')
OUT="$HERE/../artifacts/$TAG"; mkdir -p "$OUT"
python3 "$HERE/pfx_snap.py" > "$OUT/snap0.txt"
aiperf profile --model LiquidAI/LFM2.5-2.6B --url "$IP:8081" --endpoint-type chat --streaming \
  --concurrency "$C" --request-count "$N" --isl "$ISL" --osl "$OSL" \
  --extra-inputs ignore_eos:true --tokenizer LiquidAI/LFM2.5-2.6B --artifact-dir "$OUT"
python3 "$HERE/pfx_snap.py" > "$OUT/snap1.txt"
echo LEG_OK "$TAG"
