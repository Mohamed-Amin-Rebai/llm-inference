# Architecture

## Request path

```mermaid
flowchart TD
  U[Browser] --> FE[Next.js UI :3000<br/>WSL, dev server]
  FE -->|Clerk JWT| BE[FastAPI backend :8000<br/>ns app, port-forward]
  BE --> DB[(Atlas MongoDB<br/>smartchat)]
  BE -->|OpenAI API, stream| R
  subgraph K[k3s, namespace llm-kserve]
    R[llmd-epp ClusterIP :8081<br/>Envoy + EPP]
    R --> P1[vLLM pod 1<br/>KServe isvc lfm]
    R --> P2[vLLM pod 2<br/>KServe isvc lfm]
  end
  P1 --> G[RTX 4060 Ti 16 GB<br/>time-sliced, 2 slices]
  P2 --> G
  N[NodePort 30081, optional, deleted by default] -.->|bypasses router| P1
  N -.-> P2
  FE -.->|sign-in| C[Clerk dev instance]
```

- Solid lines: the chat path. Dotted: other access.
- The backend runs in the cluster (ns app). The UI runs in WSL. Dev access: kubectl port-forward.
- The router is one pod with two containers (epp, envoy-proxy).
- KServe Standard mode: plain Deployment, no Knative, no Istio.

## Deployment sequence

Versions and digests: deploy/VERSIONS.md. Install commands: not
repeated here, see the install guides listed there.

1. k3s with Traefik disabled. Gateway API CRDs come from the k3s
   addon (do not install your own).
2. NVIDIA device plugin 0.20.2 with 2 time-slices and the node label
   nvidia.com/gpu.present=true.
3. cert-manager v1.21.3.
4. KServe: kserve-crd, then kserve-resources v0.21.0 with
   deploy/kserve/00-helm-values.yaml.
5. deploy/kserve/00-namespace.yaml.
6. deploy/kserve/10-servingruntime-vllm.yaml (ServingRuntime).
7. deploy/kserve/20-inferenceservice.yaml (2 replicas).
8. deploy/kserve/30-nodeport.yaml (optional, direct access, port 30081; not applied by default).
9. GAIE CRDs v1.5.0, then the llm-d router chart v0.9.0 with
   deploy/llm-d/values.yaml (release llmd).
10. Backend: image build, import, create-secret.sh, apply deploy/backend/. Then the frontend in WSL.

Check after each step: kubectl get pods, then the precheck in
docs/kubernetes.md (After a restart).
