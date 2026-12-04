#!/usr/bin/env bash
set -u
NAME=${1:?out name}
URL=${2:?host:port}
OUT=$HOME/projects/llm-inference/benchmark/artifacts/$NAME
mkdir -p "$OUT"
source $HOME/projects/aiperf_venv/bin/activate
LEASE=epp-llm-kserve-llmd.llm-d.ai
HOLDER=$(kubectl -n llm-kserve get lease $LEASE -o jsonpath='{.spec.holderIdentity}')
POD=${HOLDER%%_*}
kubectl -n llm-kserve get pod "$POD" > /dev/null || { echo "leader pod not found"; exit 1; }
echo "$POD" > "$OUT/killed_pod.txt"
( while true; do echo "$(date +%T) $(curl -s -o /dev/null -m 2 -w '%{http_code}' http://$URL/v1/models)" >> "$OUT/probe.log"; sleep 1; done ) &
P=$!
aiperf profile --model LiquidAI/LFM2.5-2.6B --url "$URL" \
  --endpoint-type chat --streaming --concurrency 50 \
  --request-count 1500 --isl 512 --osl 128 \
  --extra-inputs ignore_eos:true \
  --tokenizer LiquidAI/LFM2.5-2.6B \
  --artifact-dir "$OUT" > "$OUT/console.log" 2>&1 &
AP=$!
echo "aiperf pid $AP"
sleep 60
date +%T > "$OUT/kill_time.txt"
kubectl -n llm-kserve delete pod "$POD" --grace-period=0 --force
while kill -0 $AP 2>/dev/null; do
  date +%T >> "$OUT/pods.log"
  kubectl -n llm-kserve get pods --no-headers | grep -E "lfm|llmd" | awk '{print $1,$2,$3}' >> "$OUT/pods.log"
  kubectl -n llm-kserve get lease $LEASE -o jsonpath='{.spec.holderIdentity}{"\n"}' >> "$OUT/pods.log"
  sleep 10
done
kill $P
echo KILLEPPHA_DONE
