# KServe

Version: kserve-crd and kserve-resources v0.21.0, Standard mode
(plain Deployment, no Knative, no Istio).
Helm values: deploy/kserve/00-helm-values.yaml.

## Objects

- ServingRuntime vllm-lfm: image, vLLM flags, probes
  (deploy/kserve/10-servingruntime-vllm.yaml).
- InferenceService lfm: minReplicas 2, maxReplicas 2, runtimeClassName
  nvidia (deploy/kserve/20-inferenceservice.yaml).
- Resources per pod: requests cpu 2, memory 4Gi. Limits cpu 4, memory
  8Gi, nvidia.com/gpu 1.
- Services: lfm-predictor (ClusterIP, port 80). lfm-external NodePort
  30081 (direct to pod 8080, bypasses router) is deleted; recreate with
  kubectl apply -f deploy/kserve/30-nodeport.yaml.

## Health checks (verified)

- startup: 10 s period, 60 failures allowed. readiness: 5 s x 3.
  liveness: 20 s x 3. timeout 1 s.
- SIGSTOP on vllm serve: readiness out in about 15 s, liveness restart
  about 66 s after the first failure, Ready 59 s later. One replica
  means about 2 min outage. Only kserve-container restarts.

## Overhead

KServe versus a plain pod (A B A, 1 rep per leg): no detectable
overhead at about +-5% (c10 301 to 306 tok/s, c50 632 to 636).
Standard mode adds no routing proxy.

## Rollouts

- Default strategy (maxSurge 25% rounds to 1, maxUnavailable 0): the
  surge pod stays Pending with Insufficient nvidia.com/gpu. Watched
  86 s, expected permanent, not watched longer.
- Kept in the YAML (D7): deploymentStrategy rollingUpdate maxSurge 0,
  maxUnavailable 1. Rollout takes about 200 s, one pod serves for about
  190 to 205 s.
- A change to the ServingRuntime also rolls the pods (seen on 1 Dec).
- To force a test rollout, set an annotation in
  spec.predictor.annotations. An annotation in the isvc metadata does
  not reach the pod template.
- preStop sleep removed: 40 s gave no benefit.

Rollout under load, c50, 1500 requests, 1 run per leg:

| Path | Failed |
|---|---|
| NodePort (abB) | 140 (9.33%): 79 HTTP 500, 45 conn reset, 16 disconnect |
| llm-d router (abB) | 3 and 0 (0.2%, 0.0%) |

Plain NodePort is not safe for streams during a rollout (earlier runs
8 to 15%). The 38.8% of abA was a spacing artifact and is withdrawn.

## Scaling

- HPA on CPU: min 2, max 2, cpu 6%/80% at idle. CPU is a weak LLM
  signal because the GPU does the work.
- Better signals: num_requests_waiting, kv_cache_usage_perc.
- KEDA and Prometheus are not installed. One GPU, so a scaler could
  not add a replica (D2). Documented only.

## Networking

- Router entry: llmd-epp ClusterIP port 8081. NodePort 30081 only
  when recreated for direct-path benchmarks.
- Istio is not installed. The VirtualServiceCRDNotFound warning was
  addressed with kserve.controller.gateway.disableIstioVirtualHost=true
  (helm revision 2). Gone: not proven.

## Not covered

- Revisions and canary traffic split: not tested (not verified whether
  Standard mode supports them).
- Ingress or Gateway API exposure: not set up.
- Scale from zero: not used.
