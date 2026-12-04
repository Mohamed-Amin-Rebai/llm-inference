# llm-d router

Chart: oci://ghcr.io/llm-d/charts/llm-d-router-standalone v0.9.0
(release llmd, namespace llm-kserve). v0.10.0 exists, not installed.
EPP image llm-d-router-endpoint-picker:v0.9.0, Envoy distroless-v1.33.2.
llm-d v0.9.0 was tested with vLLM v0.26.0, we run 0.34.0.
Values: deploy/llm-d/values.yaml.

## Design

- Standalone router: one pod llmd-epp with two containers, epp (the
  endpoint picker, ext-proc) and envoy-proxy (client entry).
- Ports: 8081 client entry, 9002 ext-proc, 9090 metrics (needs a
  bearer token, plain curl gets 401).
- Pool: InferencePool llmd, pods matched by app=isvc.lfm-predictor,
  target port 8080. GAIE CRDs v1.5.0.
- Chart defaults do not fit the 8 CPU node: requests are overridden to
  500m / 512Mi. The pool port key is router.modelServers.targetPorts.
- Default scoring profile: queue-scorer w2, kv-cache-utilization-scorer
  w2, prefix-cache-scorer w3. Prefix scoring is approximate (no
  kv-events). The scorer contribution was not isolated.

## Results (1 run per leg, 0 errors unless noted)

Random prompts, c10 and c50 (1 GPU, 2 replicas):

| Leg | c10 tok/s | c10 TTFT ms | c50 tok/s | c50 TTFT ms |
|---|---|---|---|---|
| plain | 145.5 | 1018 | 497.1 | 2725 |
| router | 160.1 | 781 | 435.5 | 3354 |

Router: c10 +9%, c50 -6 to -12% tok/s (plain legs differ 6.7%).

Prefix workload, 80 prefixes of about 900 tokens, 400 requests:

| Load | Hit rate plain / router | TTFT avg plain / router | tok/s plain / router |
|---|---|---|---|
| c10 | 34 to 37% / 66.7% | 740 / 420 ms | 140 to 145 / 152 |
| c50 | 28.5% / 56.6% | 2486 / 1705 ms | 433 / 502 |

Hit rate about 2x. p99 TTFT is not better. At c50 router tok/s is +15.7%
over the plain mean (plain legs differ 8.1%). Multi-turn: see D11 and D12 in DECISIONS.md.

Rollout under load (c50, 1500 requests): NodePort 140 failed (9.33%),
router 3 and 0. The router removes HTTP 500, resets and disconnects.
Router ITL is 61 to 62 ms versus 41 ms on NodePort, cause not isolated.
Retry of failed requests: not established.

## Failure behavior

- Pod crash (force delete of one vLLM pod, c50): 18 of 1500 failed, all
  mid-stream cuts. New requests were not hit (inference).
- epp container stopped: 503 for about 3 s, then 200. 1266 of 1500
  requests failed because 503 returns in ms. failOpen (chart default
  true) did not pass requests on to a vLLM pod.
- llmd-epp pod deleted: connect errors until the pod is Ready.
- The router is a single point of failure (1 replica). Fix candidates,
  not tested: 2 EPP replicas, client retry.

## Log noise

- 'parsing response ... invalid character #' (response.go:77): the EPP
  parses /metrics responses as JSON. Harmless, clients 0 errors.
- 'invalid for TPOT calculation' (metrics.go:652): seen on 1 non-stream
  request.

## Not covered

- Disaggregated serving (prefill/decode split): needs several GPUs,
  not available here, not tested.
- Session affinity, kv-events (precise prefix routing): not tested.
- EPP metrics on 9090: needs a token, not read.
