# Findings

Tables: docs/report.md. All numbers are from one machine with one GPU,
aiperf 0.14.0, ISL 512, OSL 128. Most legs are one run. Comparisons
count only inside one session (cross-session drift about 10%).

## 1. Overhead of Kubernetes and KServe is small

At c10 and c50, a bare k3s pod, KServe with 1 replica and standalone
vLLM are within about 1 to 3% in tok/s (c50: 725.6, 729.3 and 720.5).
Standalone rows had a second replica loaded on the GPU (idle), so
their VRAM is not comparable. Earlier A B A legs found no overhead
beyond about +-5% (1 run per leg).

## 2. A second replica on one GPU is slower

KServe 2 replicas versus 1, same session: c10 145.6 vs 351.1 tok/s
(-58%), c50 496.9 vs 729.3 (-31%). ITL rises from 23.9 to 61.0 ms at
c10. c50 TTFT improves (2743 vs 3525 ms) because two queues drain
in parallel. Cause not verified (time-slicing, no concurrent kernels).
Scaling out cannot be shown on one GPU (decision D2).

## 3. Batch size matters more than replicas here

max-num-seqs 64 instead of 32: c50 944.3 vs 720.5 tok/s (+31%), TTFT
1362 vs 3664 ms (-63%). The queue, not KV memory, limited throughput.
The cluster still runs 32. Not changed, not re-measured in KServe.

## 4. llm-d router: depends on the workload

Random prompts, 2 replicas, 1 run per leg:
- c10: +9% tok/s, TTFT 781 vs 1018 ms.
- c50: tok/s 435.5 vs 497.1 (-12%), TTFT 3354 vs 2725 ms (+23%),
  p99 TTFT 14787 vs 5185 ms. Cause not established. Plain legs differ
  by 6.7%, so the gap is real but small in size.

Shared-prefix prompts (80 prefixes of about 900 tokens), A B A:
- c10: hit rate 66.7% vs 34 to 37%, TTFT 420 vs 740 ms, p99 unchanged.
- c50: hit rate 56.6% vs 28.5%, TTFT 1705 vs 2486 ms, tok/s 502 vs
  433 (+15.7%, plain legs differ 8.1%). p99 not better.

Reading: the router pays a small cost per request and wins when the
prefix cache can be reused. Prefix scoring is approximate (no
kv-events). Scorer contribution not isolated. Multi-turn: see D11 and D12 in DECISIONS.md.

## 4b. Router during rollouts and failures

- Rollout under load (c50): NodePort 9.33% failed (79 HTTP 500, 45
  resets, 16 disconnects). Router 0.2% and 0.0%.
- vLLM pod force-killed: 18 of 1500 failed (mid-stream cuts).
- Router epp container stopped: 503 for about 3 s. Router pod
  deleted: connect errors until Ready. The router is a single point
  of failure.

## 5. Workloads not run

Long-input and long-output workloads, multi-turn with live answers
fed back (fixed-text multi-turn done, see D11 and D12),
pod CPU and memory over time under load, disaggregated serving
(needs more GPUs). Envoy has no retry policy (live config read, 5 Dec). Backend retry: section 8.

## 6. Session affinity (D13, D14)

Scorer session-affinity-scorer weight 3 (helm llmd rev 2). Token x-session-token must be echoed by the client.
Sequential probe (20 sessions x 3 turns, A B A): control 2.5% and 10% same pod, echo 100%. Pods balanced 30/30.
c50 multi-turn (200 sessions x 3 turns, 600 of 600 ok per leg, A B A): hit rate 79.3% / 78.5% / 78.0%,
TTFT avg 1009 / 1038 / 1057 ms, tok/s 569 / 579 / 611. No measurable effect, echo inside the control spread.
Pinning at c50 measured later, see section 10 (D20). 1 run per leg, user text only.
The backend stores and echoes the token per conversation (D15, section 9).

## 7. Two router replicas (D16)

Chart v0.9.0 with replicas=2 adds leader election and keeps the
Recreate strategy. The standby stayed 1/2 (not Ready) for 15 min.
Leader pod force-killed at c50 (1500 requests, 1 run): 775 failed
(51.7%), outage about 3 s (1 s probe, bounds +-1 s). The replacement
pod took the lease, the standby never did. No gain, rolled back.

## 8. Backend retry (D17)

Retry on connect error and HTTP 503 before the first byte, 2 retries,
1.5 s pause. Probe inside the backend pod, 4 workers, 90 s, EPP
container stopped at about +30 s, 1 run per leg:
- A retries 2: 533 requests, 0 failed.
- B retries 0: 646 requests, 143 failed (22.1%).
- C retries 2: 449 requests, 18 failed (4.0%).
Retry reduces failures, does not remove them. Streams cut after the
first byte are not retried and not tested.

## 9. UI wiring and latency (D15, D18)

Conversation documents in Atlas hold the session token. Checked in
the UI: tokens stored, a 3-turn conversation kept its pod token, and
an old conversation answered in 1 s after the pods were replaced, and its stored token named a live pod.
Header on turn 2 from the UI (D19, 6 Dec): forced the stored token to each pod in turn, two rounds, the router answered with the forced pod both times. A fake pod name was replaced by a live pod, no error.
Latency: one direct router call (1 run, 1 prompt), 2048 completion
tokens of which 1807 reasoning, 45.5 s. The model always thinks, so
open questions wait. Decision D18: keep LFM2.5-2.6B, accept the waits.

## 10. Pinning at c50 (D20)

Pod per turn read from the returned x-session-token. 200 sessions x 3 turns, c50, 600 of 600 ok per leg, order control / echo / control, 1 run per leg.
Sessions with all 3 turns on one pod: 197 / 200, 200 / 200, 200 / 200. Same-pod pairs 397, 400, 400 of 400.
Hit rate 78.1 / 78.6 / 78.7 %, TTFT avg 1032 / 1037 / 926 ms, tok/s 581 / 622 / 633.
Control pins without echo. Echo effect not measurable, inside control spread (tok/s spread 9%).
Not verified: which scorer causes it. Workload has a long shared prefix per session. 1 run per leg, seeds differ.

## 11. EPP metrics (D21)

Port 9090, auth on. Reading needs the EPP service account to have TokenReview and SubjectAccessReview rights (without: HTTP 500). Tested with a temporary grant, removed after. No per-scorer score metric. Per-pod pick counter exists (scheduler_attempts_total, label pod_name). 1 read. Scorer contribution not measurable with this build.

## 12. Input and output length (D22)

c10, 40 requests per leg, 1 run per leg, random synthetic prompts, ignore_eos, max-model-len 4096.
ISL/OSL 3500/128: TTFT avg 4069 ms, p99 7498, 89.4 tok/s. 128/3500: TTFT 330 ms, 207 s per request, 168.4 tok/s. 512/128: TTFT 865 ms, 204.1 tok/s.
Prefix hit 0.0% everywhere. TTFT grows with input length. Not A B A. Thinking mode not exercised.
