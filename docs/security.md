# Security review

Scope: this dev machine (WSL2, one node). Not a production review.
Each item says verified or not verified.

## Secrets

- Verified: backend/.env, frontend/.env, frontend/.env.local are
  git-ignored. Tracked files hold only .env.example with empty secret
  fields. No Mongo URL, Clerk key or webhook secret in tracked files or
  in git history (git grep and git log -S).
- The Atlas password was pasted in a chat once and rotated.
- CLERK_WEBHOOK_SECRET is set but no code reads it. Remove it or use it.
- Clerk runs as a dev instance. Owner account and dashboard access are
  not verified.
- Secret backend-secret (ns app) holds DATABASE_URL, CLERK_JWKS_URL,
  CLERK_ISSUER. Created by deploy/backend/create-secret.sh from
  backend/.env, values never in git. Backend pod: uid 10001,
  runAsNonRoot, read-only root fs, drop ALL caps. No policy in ns app.

## Exposure

- Backend: uvicorn on 127.0.0.1:8000 since 2 Dec (was 0.0.0.0). Verified
  with ss. The Windows browser still reaches it (/health 200).
- NodePort lfm-external 30081 goes straight to the vLLM pods, past the
  router. Verified it exists. vLLM starts without an API key flag
  (inference, not tested from another host), so anyone who reaches the
  node can call the model.
- NodePort vllm-external 30080 was dangling (Deployment at 0 replicas).
  Deleted from the cluster on 2 Dec. The YAML stays in deploy/base.
- Router (llmd-epp 8081) is ClusterIP only. Verified.
- EPP metrics port 9090 needs a bearer token (HTTP 401 verified).
- All traffic is plain HTTP. No TLS, no Ingress or Gateway.

## Authentication and data

- /api/chat and the /api/conversations routes need a Clerk bearer
  token. Verified: 401 without a token. JWT is RS256, the issuer is
  compared exactly (a trailing slash gave 401). Audience is not
  checked (verify_aud false).
- /health and /ready need no token. Verified for /ready (200).
- Conversation ownership is checked in the store (_owned). Tested only
  with a fake store. The real MongoDB logic is not tested.
- CORS allows http://localhost:3000 only.
- Atlas: the network allowlist is not verified. Check that it does not
  allow 0.0.0.0/0.

## Resource limits

- vLLM pods: cpu 4, memory 8Gi, gpu 1 limits. EPP and proxy: 2Gi
  memory limit.
- Output cap per request: 2048 tokens. No per-user rate limit seen in
  the routes code.
- One GPU is shared by time-slicing, so a heavy client slows everyone.
- Verified 3 Dec: NetworkPolicy in llm-kserve limits ingress to the
  router and vLLM pods (egress open). vLLM and EPP pod securityContext
  is empty. The Hugging Face cache is a
  hostPath of the whole cache directory. Container-level security
  context and the volumeMount readOnly flag are not checked.

## Fix list, in order

1. NodePort 30081 closed: Service lfm-external deleted on 2 Dec 2026
   (YAML kept in deploy/kserve/30-nodeport.yaml). vllm-external: done.
2. Bind uvicorn to 127.0.0.1: done.
3. NetworkPolicy in llm-kserve: done (epp-ingress, vllm-ingress, tested
   3 Dec 2026). Egress not restricted, ns app has none.
3b. Check the Atlas allowlist (needs dashboard access, not verified).
   Rotate Clerk dev keys before any public use.
4. Add rate limits and TLS (Gateway or Ingress) before any public
   exposure.
5. Router with 2 replicas: tested 4 Dec 2026, rolled back, no gain
   (D16). Single point of failure stays, outage about 3 s. Backend
   retry added (D17), reduces failures, does not remove them.
6. securityContext: none at container or pod level on lfm-predictor
   (kserve-container) and llmd-epp (envoy-proxy, epp), read 5 Dec 2026.
   Chart llm-d-router-standalone v0.9.0 has a securityContext hook only
   for the Envoy proxy, none for the epp container. Not changed. Not
   tested: image users, readOnlyRootFilesystem. The second container in
   the vLLM pods (2/2, the deploy lists 1) was not inspected.
