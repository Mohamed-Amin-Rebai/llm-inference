# Multi-turn prefix test, c10, 3 to 4 Dec 2026 (23:50 to 00:19)

Script: benchmark/scripts/mt.sh (gen_multiturn.py, aiperf multi_turn).
100 sessions x 3 turns = 300 requests per leg, 80 prefixes of about
900 tokens, osl 128, ignore_eos. Turn k text = prefix + questions 1..k.
Fixed text, real answers NOT fed back. A B A, 300 s settle, 1 run per
leg, seeds 31/32/33, GPU state not recorded. 0 errors in all legs.

| Leg | Path | Hit rate | TTFT avg ms | TTFT p99 ms | tok/s | Lat avg ms |
|---|---|---|---|---|---|---|
| router1 | router 8081 | 51.3% | 1056 | 4520 | 129.2 | 9494 |
| plain1 | NodePort 30081 | 49.4% | 1368 | 2313 | 132.2 | 9299 |
| router2 | router 8081 | 50.3% | 970 | 2196 | 125.8 | 9769 |

Reading: no router effect on hit rate (gap 1 to 2 points, noise).
TTFT avg 23 to 29% lower on both router legs, cause not isolated.
p99 not conclusive (router1 outlier). tok/s router 2 to 5% lower.
About 50% hit is free reuse of turn 1 prefix in turns 2 and 3 on both
paths. Plain path may keep a session on one pod by connection reuse
(not verified). c50 and session affinity not tested.
