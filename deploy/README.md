# Deployment Manifests

Kubernetes manifests for deploying **SmartChat** and the **vLLM / KServe / llm-d** inference stack.

## Directory Layout

- `backend/` — Namespace (`app`), ConfigMap, Secret generator (`create-secret.sh`), Deployment, and Service for the FastAPI backend.
- `base/` — Common namespace, baseline standalone vLLM deployment, NodePort service, and GPU time-slicing configuration.
- `kserve/` — KServe `ServingRuntime`, `InferenceService`, Helm values, and `NetworkPolicy` manifests restricting ingress to the router and vLLM pods.
- `llm-d/` — Helm values for `llm-d` Endpoint Picker (EPP) routing and KV-cache-aware session affinity.
- `VERSIONS.md` — Pinned image, Kubernetes, KServe, vLLM, and driver versions used on the GPU node.

## Deploying the Backend

From the repository root (requires `kubectl`, Docker/container runtime, and a populated `backend/.env`):

```bash
docker build -t smartchat-backend:0.3 backend/
kubectl apply -f deploy/backend/00-namespace.yaml
./deploy/backend/create-secret.sh
kubectl apply -f deploy/backend/
kubectl -n app port-forward svc/backend 8000:8000
```

`create-secret.sh` reads `DATABASE_URL`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, and optional `CLERK_WEBHOOK_SECRET` / `CLERK_AUDIENCE` directly from `backend/.env` so secrets are never committed to Git.

## Recommended Rollout Order

1. Verify standalone vLLM serving and OpenAI-compatible streaming.
2. Deploy KServe `ServingRuntime` and single-replica `InferenceService`.
3. Scale to multiple vLLM replicas and enable `llm-d` EPP routing.
4. Deploy the FastAPI backend configured with `LLM_PROVIDER=openai` pointing to `llmd-epp`.
