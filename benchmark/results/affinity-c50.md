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
