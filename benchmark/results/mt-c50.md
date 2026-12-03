# Multi-turn prefix test, c50, 4 Dec 2026 (00:24 to 00:44)

Same setup as mt-c10.md (mt.sh, 100 sessions x 3 turns, 80 prefixes,
osl 128, fixed text). A B A, 300 s settle, 1 run per leg, seeds
41/42/43, 0 errors. GPU before leg 1: 14673 MiB used.

| Leg | Path | Hit rate | TTFT avg ms | TTFT p99 ms | tok/s | Lat avg ms |
|---|---|---|---|---|---|---|
| router1 | router 8081 | 19.4% | 5626 | 18166 | 261.5 | 23052 |
| plain1 | NodePort 30081 | 19.8% | 6025 | 33697 | 244.3 | 22026 |
| router2 | router 8081 | 17.9% | 5403 | 21078 | 250.9 | 23573 |

Reading: no router effect on hit rate. Router TTFT avg 7 to 10% lower,
p99 37 to 46% lower (plain p99 is one leg), tok/s 3 to 7% higher.
Per-pod hit split: router even, plain lopsided (8.5 / 32.6), cause not
verified. Hit rate fell from about 50% (c10) to about 19% on all paths,
cause not verified (candidate: 1 GiB KV cache smaller than 80 prefixes).
Session affinity not tested.
