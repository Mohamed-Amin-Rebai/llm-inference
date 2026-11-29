# Pinned and planned versions
| Component | Installed | Planned | Source checked | Verified on cluster |
|---|---|---|---|---|
| vLLM / image | 0.34.0 / vllm/vllm-openai:v0.34.0 | same | image manifest | yes |
| k3s / containerd / helm | v1.37.2+k3s1 / 2.3.7-k3s1 / v3.22.1 | same | installed | yes |
| NVIDIA device plugin | chart and app 0.20.2 | same | helm repo | yes |
| cert-manager | - | 1.18+ (KServe needs 1.15+) | KServe install guide | no |
| KServe (Standard mode) | - | v0.21.0 | KServe install guide | no |
| Gateway API Inference Extension | - | v1.5.0 (llm-d v0.9.0) | llm-d release page | no |
| Gateway API CRDs | check cluster | v1.5.1 (llm-d v0.9.0) | llm-d release page | no |
| llm-d endpoint picker | - | v0.10.0 (llm-d v0.9.0) | llm-d release page | no |
Open: llm-d v0.9.0 was tested with vLLM v0.26.0, we run 0.34.0. A v1.0.0 mention (GIE v1.6.2) was not on the live release page. KServe LLMInferenceService docs pin GIE 0.3.0 (path B only).

## Installed 28 to 29 Nov 2026 (verified on cluster)
| Component | Version | Notes |
|---|---|---|
| cert-manager | chart and app v1.21.3 | namespace cert-manager, --set crds.enabled=true |
| KServe CRDs | kserve-crd v0.21.0 | digest sha256:c8cebeaa0ecda5afa63c2a7e11de8f1e0f9ff7665eec1930b086e94850937bf1 |
| KServe | kserve-resources v0.21.0 | digest sha256:2d189c8c9d51e1ad658f9a973eaf9ea73b251305e7f93507adb1b559303f1e9a; controller kserve/kserve-controller:v0.21.0; kube-rbac-proxy v0.18.0; Standard mode, gateway.disableIngressCreation=true |
| Gateway API CRDs | v1.6.3 standard | owned by the k3s addon gateway-api-crd (kube-system), not installed by us |
| KServe runtime | ServingRuntime vllm-lfm | image vllm/vllm-openai:v0.34.0, no default ClusterServingRuntimes in the Helm install |
Benchmark rule: compare only within one session, interleaved (benchmark/scripts/alt.sh), record GPU state (benchmark/scripts/gpustate.py).
| cert-manager | v1.21.3 | installed 28 Nov, crds.enabled=true |
| llm-d router chart | llm-d-router-standalone v0.9.0 / v0.10.0 | oci://ghcr.io/llm-d/charts, pulled (helm show), not installed. v0.9.0 digest sha256:8150c840...25cd, v0.10.0 digest sha256:72e2478f...936e |
