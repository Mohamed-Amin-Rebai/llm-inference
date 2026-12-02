#!/usr/bin/env bash
set -u
NAME=${1:?out name}
URL=${2:?host:port}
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
sleep 60
date +%T > "$OUT/kill_time.txt"
POD=$(kubectl -n llm-kserve get pods --no-headers | grep llmd-epp | head -1 | awk '{print $1}')
echo "$POD" > "$OUT/killed_pod.txt"
CID=$(sudo -n k3s crictl ps | grep " epp " | awk '{print $1}')
echo "$CID" > "$OUT/killed_cid.txt"
sudo -n k3s crictl stop "$CID"
for i in $(seq 1 40); do echo "$(date +%T) $(curl -s -o /dev/null -m 2 -w %{http_code} http://$URL/v1/models)" >> "$OUT/probe.log"; sleep 1; done &
while kill -0 $AP 2>/dev/null; do
  date +%T >> "$OUT/pods.log"
  kubectl -n llm-kserve get pods --no-headers | grep -E "lfm|llmd" | awk '{print $1,$2,$3}' >> "$OUT/pods.log"
  sleep 10
done
kill $G $V
echo KILLEPC_DONE
