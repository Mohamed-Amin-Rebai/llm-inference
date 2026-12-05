# Handover (4 Dec 2026)

## State
- Chain: UI (Next.js, WSL) -> port-forward -> backend (ns app, image smartchat-backend:0.3) -> llm-d router (ns llm-kserve) -> 2 vLLM pods -> LFM2.5-2.6B. 1 GPU (RTX 4060 Ti 16 GB).
- Helm llmd rev 4 (= rev 2 affinity config, weight 3, 1 EPP replica). Rev 3 was a 2-replica test (D16). No-affinity back-out: helm -n llm-kserve rollback llmd 1.
- Backend echoes x-session-token per conversation (D15). Token stored in Atlas field sessionToken.
- vLLM pods names change after a scale to 0 and back. Do not hardcode pod names.
- Results: D11 to D14 and benchmark/results/. Affinity at c50: no measurable gain (D14).

## Start after a restart
- Wait for 2 lfm pods 2/2: kubectl -n llm-kserve get pods. Wait 300 s before any benchmark leg.
- kubectl -n app port-forward svc/backend 8000:8000 (store PID in /tmp/pf.pid), then cd frontend && npm run dev.
- Tests: cd backend && .venv/bin/python -m pytest -q (24 pass at last run).
- Benchmarks: source ~/projects/aiperf_venv/bin/activate. Affinity c50: benchmark/scripts/affinity_c50.sh TAG MODE SEED.

## Back-out
- Backend image: kubectl -n app rollout undo deploy/backend. Images 0.1 and 0.2 stay in k3s containerd.
- Router: helm -n llm-kserve rollback llmd 1 (drops affinity config). Rev 2 and rev 4 hold the affinity config.
- Stop GPU use: kubectl -n llm-kserve scale deploy lfm-predictor --replicas=0. Back: --replicas=2. HPA min and max are 2.

## Open (not verified or not done)
- Header sent on turn 2 from the UI, pinning from the UI: not verified. Unit tests only.
- Token for a dead pod after a restart: not tested.
- ConversationStore token methods vs Atlas: no test.
- UI latency: hidden reasoning tokens dominate on open questions (1 run, D15). D3 non-thinking checkpoint search still open.
- Router is a single point of failure (killepp1, killepc1). 2 EPP replicas: tested, no gain, about 3 s outage (D16). Backend retry (0.3, D17): failures 22% to 0 to 4% at an EPP container kill, not removed.
- kv-events, EPP metrics on 9090: not tested.
- Security leftovers: see docs/security.md and section 9 of the last handoff.

## Next (planned, not started)
- UI header on turn 2 and stale-token test (no benchmark).
- Pinning at c50: log the pod per response in affinity_c50.py, one control and one echo leg.
- Scorer contribution (EPP metrics on 9090, needs a token). Long-input and long-output workloads.
- Report: docs/LLM_Serving_Report.pdf (5 Dec). D18: keep 2.6B with thinking mode.

## Next (planned, not started)
- UI header on turn 2 and stale-token test (no benchmark).
- Pinning at c50: log the pod per response in affinity_c50.py, one control and one echo leg.
- Scorer contribution (EPP metrics on 9090, needs a token). Long-input and long-output workloads.
- Report: docs/LLM_Serving_Report.pdf (5 Dec). D18: keep 2.6B with thinking mode.
