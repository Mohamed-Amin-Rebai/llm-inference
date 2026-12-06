# Session affinity at c50 (D14)

Router: helm llmd rev 2, session-affinity-scorer weight 3.
Workload: 200 sessions x 3 turns, c50, K=80 prefixes (about 700 words), streaming, max_tokens 128, ignore_eos.
Driver: affinity_c50.py (user text only). Order A B A, 300 s settle, 1 run per leg, 600 of 600 ok.

| Metric | ctl1 (101) | echo (102) | ctl2 (103) |
|---|---|---|---|
| Hit rate | 79.3% | 78.5% | 78.0% |
| TTFT avg ms | 1009 | 1038 | 1057 |
| TTFT p99 ms | 8306 | 8545 | 7299 |
| Latency avg ms | 10299 | 10164 | 10103 |
| Latency p99 ms | 16936 | 17190 | 15945 |
| tok/s | 569 | 579 | 611 |

Result: no measurable effect. Echo is inside the control spread.
Not verified: pinning at c50, cause. Token check at c1: 5/5 same pod.

## D20: pinning at c50 (6 Dec 2026)

Driver logs pod per turn (decoded from x-session-token). 200 sessions x 3 turns, c50, 600 of 600 ok per leg, 1 run per leg, order control / echo / control, seeds 201 / 202 / 203.

| | ctrl1 (201) | echo (202) | ctrl2 (203) |
|---|---|---|---|
| sessions, 3 turns on 1 pod | 197/200 | 200/200 | 200/200 |
| same-pod pairs | 397/400 | 400/400 | 400/400 |
| turns per pod | 345 / 255 | 309 / 291 | 303 / 297 |
| hit rate % | 78.1 | 78.6 | 78.7 |
| TTFT avg ms | 1032 | 1037 | 926 |
| TTFT p99 ms | 7845 | 7618 | 7557 |
| tok/s | 581 | 622 | 633 |

Result: control pins without echo (99.3 to 100%). Echo 100% is inside that range. No measurable echo effect on pinning, hit rate, TTFT or tok/s.
Not verified: which scorer causes the pinning (hypothesis: prefix scorer plus affinity weight). Workload has a long shared prefix per session, other workloads not tested. 1 run per leg, seeds differ.
