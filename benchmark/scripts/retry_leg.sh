#!/usr/bin/env bash
set -u
TAG=${1:?tag}; R=${2:?retries}
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/../artifacts/$TAG"
mkdir -p "$OUT"
N=$(kubectl -n llm-kserve get pods --no-headers | grep -c 'lfm-predictor.* 2/2 *Running')
[ "$N" = 2 ] || { echo "need 2 lfm pods, got $N"; exit 1; }
CID=$(sudo -n k3s crictl ps | grep " epp " | awk '{print $1}')
[ -n "$CID" ] || { echo "no epp container, run sudo -v first"; exit 1; }
kubectl -n app exec -i deploy/backend -- python - "$R" 90 < "$HERE/retry_probe.py" > "$OUT/probe.out" 2>&1 &
P=$!
sleep 30
date +%T > "$OUT/kill_time.txt"
sudo -n k3s crictl stop "$CID"
wait $P
cat "$OUT/probe.out"
cat "$OUT/kill_time.txt"
kubectl -n llm-kserve get pods
