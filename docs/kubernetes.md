# Kubernetes

Cluster: k3s v1.37.2+k3s1 on WSL2 Ubuntu 24.04, one node, Traefik
disabled. helm v3.22.1. Node: 8 CPU, 18 GB RAM, one RTX 4060 Ti 16 GB.

## Namespaces

- llm-kserve: InferenceService lfm, ServingRuntime, llm-d router.
- kserve: KServe controller. nvidia-device-plugin: GPU plugin.
- llm: first plain vLLM Deployment, scaled to 0 (deploy/base).

## Workloads and Services

- Deployment lfm-predictor (made by KServe): 2 pods, containers
  kserve-container (vLLM) and agent. Pod names change at every rollout.
- Deployment llmd-epp: 1 pod, containers epp and envoy-proxy.
- Services: lfm-predictor ClusterIP, llmd-epp ClusterIP 8081.
  lfm-external NodePort 30081 deleted (recreate on demand). ClusterIPs change after a reinstall.
- Model weights: hostPath volume on the HF cache (read only offline,
  HF_HUB_OFFLINE=1), so pods do not redownload. shm: emptyDir 2Gi in
  memory.
- Ingress and Gateway: none. Gateway API CRDs v1.6.3 come from the k3s
  addon. GAIE CRDs v1.5.0 are used by the llm-d InferencePool.

## Config

- Settings live in the YAML under deploy/ (flags, probes, resources).
- Secrets: none in the cluster yet. The backend runs in WSL with
  backend/.env (git-ignored).

## GPU scheduling

- nvidia-device-plugin 0.20.2, time-slicing 2 slices, so allocatable
  nvidia.com/gpu is 2 on one card. failRequestsGreaterThanOne is true.
  Pods use runtimeClassName nvidia. Node label
  nvidia.com/gpu.present=true is set by hand.
- Time-slicing shares one GPU and gives no isolation. Two replicas are
  slower than one (same session):

| Replicas | c10 tok/s | c10 ITL ms | c50 tok/s | c50 TTFT ms |
|---|---|---|---|---|
| 1 | 351.1 | 23.9 | 729.3 | 3525 |
| 2 | 145.6 | 61.0 | 496.9 | 2743 |

  Cause not verified (no concurrent kernels under time-slicing).
  Scaling gains cannot be shown on this machine (D2).
- A third pod cannot be scheduled: 'Insufficient nvidia.com/gpu'. This
  stalls the default rollout (see kserve.md).

## Resources and autoscaling

- Pod requests cpu 2, memory 4Gi. Limits cpu 4, memory 8Gi, gpu 1.
- Idle use (kubectl top): 130 to 162m CPU, 2.7 to 2.8 GiB per vLLM pod.
  Under load: not measured.
- EPP and proxy requests 500m / 512Mi (chart defaults do not fit).
- metrics-server runs. HPA: CPU, min 2, max 2.

## After a restart

- vLLM pods can end Failed with UnexpectedAdmissionError 'no healthy
  devices present'. Wait for the plugin Ready and allocatable 2, delete
  Failed pods, the ReplicaSet recreates them (Ready in 41 to 60 s).
- Old pods also stay in Error. kubectl delete pod
  --field-selector=status.phase=Failed cleans them.

## Not covered

- Ingress or Gateway exposure, TLS, egress policy, policy in ns app.
- Pod CPU and memory over time under load.
- Frontend as cluster workload. Backend runs in ns app.
