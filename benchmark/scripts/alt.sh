#!/usr/bin/env bash
# One session, alternating plain k3s Deployment (A) and KServe InferenceService (B): A B A B.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
KS="$HERE/../../deploy/kserve"
SESSION="${SESSION:-s$(date +%m%d%H%M)}"
NODE_IP=$(kubectl get node -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
export VLLM_VERSION=0.34.0 VLLM_IMAGE=vllm/vllm-openai:v0.34.0 REPLICAS_LOADED=1
export VLLM_FLAGS="--max-model-len 4096 --max-num-seqs 32 --kv-cache-memory=1073741824 --enable-prefix-caching --enable-prompt-tokens-details --reasoning-parser qwen3 --enforce-eager"
gpu_idle() { local u; for i in $(seq 1 60); do u=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -d ' '); [ "$u" -lt 3000 ] && return 0; sleep 2; done; echo "GPU not idle (${u} MiB)"; return 1; }
healthy() { for i in $(seq 1 90); do [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' "http://$1/health")" = 200 ] && return 0; sleep 2; done; echo "not healthy: $1"; return 1; }
state() { echo "[$(date +%T)] GPU: $(nvidia-smi --query-gpu=pstate,clocks.sm,clocks.mem,power.draw,temperature.gpu,memory.used --format=csv,noheader | tr '\n' ' ')"; }
start_a() { kubectl -n llm scale deploy/vllm --replicas=1 >/dev/null; kubectl -n llm rollout status deploy/vllm --timeout=300s >/dev/null; }
stop_a()  { kubectl -n llm scale deploy/vllm --replicas=0 >/dev/null; }
start_b() { kubectl apply -f "$KS/10-servingruntime-vllm.yaml" -f "$KS/20-inferenceservice.yaml" >/dev/null; kubectl -n llm-kserve wait --for=condition=Ready isvc/lfm --timeout=300s >/dev/null; }
stop_b()  { kubectl delete -f "$KS/20-inferenceservice.yaml" --wait=true --ignore-not-found >/dev/null; }
leg() { # a|b rep_offset
  if [ "$1" = a ]; then NAME=plain; STK=k3s-pod; URL=$NODE_IP:30080; else NAME=kserve; STK=kserve; URL=$NODE_IP:30081; fi
  echo "== leg $1 (rep offset $2)"; gpu_idle; state
  start_$1; healthy "$URL"; sleep 15; state
  STACK=$STK URL=$URL TAG=$SESSION-$NAME REPS=1 REP_OFFSET=$2 "$HERE/bench.sh" > /tmp/alt-$SESSION-$1$2.log 2>&1
  state; stop_$1
}
stop_a; stop_b
leg a 0; leg b 0; leg a 1; leg b 1
python3 "$HERE/summarize.py" | grep "^$SESSION" || true
python3 "$HERE/gpustate.py" "$SESSION"
echo "session $SESSION done"
