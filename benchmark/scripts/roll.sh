#!/usr/bin/env bash
set -u
NAME=${1:?out name}
URL=${2:?host:port}
ANN=${3:?annotation value}
OUT=$HOME/projects/llm-inference/benchmark/artifacts/$NAME
mkdir -p "$OUT"
source $HOME/projects/aiperf_venv/bin/activate
Q=pstate,clocks.sm,clocks.mem,power.draw,temperature.gpu,memory.used,utilization.gpu
nvidia-smi --query-gpu=$Q --format=csv > "$OUT/gpu_idle.csv"
G1=timestamp,utilization.gpu,memory.used,power.draw,clocks.sm,clocks.mem
G2=temperature.gpu,pstate,clocks_event_reasons.active
nvidia-smi --query-gpu=$G1,$G2 --format=csv -l 1 > "$OUT/gpu.csv" &
G=$!
vmstat -n 1 > "$OUT/vmstat.txt" &
V=$!
aiperf profile --model LiquidAI/LFM2.5-2.6B --url "$URL" \
  --endpoint-type chat --streaming --concurrency 50 \
  --request-count 1500 --isl 512 --osl 128 \
  --extra-inputs ignore_eos:true \
  --tokenizer LiquidAI/LFM2.5-2.6B \
  --artifact-dir "$OUT" > "$OUT/console.log" 2>&1 &
AP=$!
echo "aiperf pid $AP"
sleep 15
date +%T > "$OUT/patch_time.txt"
P1='{"spec":{"predictor":{"annotations":'
P2='{"rollout-test":"'
P3='"}}}}'
kubectl -n llm-kserve patch isvc lfm --type merge -p "$P1$P2$ANN$P3"
while kill -0 $AP 2>/dev/null; do
  date +%T >> "$OUT/pods.log"
  kubectl -n llm-kserve get pods --no-headers | grep lfm | awk '{print $1,$2,$3}' >> "$OUT/pods.log"
  sleep 10
done
kill $G $V
echo ROLL_DONE
