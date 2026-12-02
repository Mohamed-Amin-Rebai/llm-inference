# LLM Inference Projects

This repository contains two related projects built around
`LiquidAI/LFM2.5-2.6B`:

1. **Local chatbot**: Next.js, FastAPI, and `langchain-ollama`, using the
   locally downloaded Ollama GGUF model.
2. **Kubernetes-native chatbot**: the same chat experience backed by the
   original Hugging Face safetensors model served by vLLM, KServe, and
   optionally llm-d.

The frontend is intentionally shared between both projects. Only the backend
adapter changes:

```text
Next.js Chat UI
        |
        v
FastAPI chat backend
        |
        +--> Ollama + langchain-ollama                 (Project 1)
        |
        +--> KServe -> llm-d -> vLLM replicas           (Project 2)
```

## Repository structure

```text
.
├── frontend/                 # Shared Next.js chat UI
│   ├── app/                  # App Router pages and global styles
│   ├── components/           # Chat UI components
│   └── public/               # Static assets
├── backend/                  # FastAPI service
│   ├── app/
│   │   ├── api/              # HTTP routes
│   │   ├── core/             # Settings and shared infrastructure
│   │   ├── models/           # Request/response schemas
│   │   └── services/         # Ollama and OpenAI-compatible adapters
│   └── tests/
├── deploy/                   # Kubernetes, KServe, and llm-d manifests
│   ├── base/
│   ├── kserve/
│   └── llm-d/
├── benchmark/                # Scripts, raw artifacts (git-ignored), results
├── docs/                     # Architecture and experiment notes
└── todo.txt                  # Original project notes
```

## Frontend

The frontend uses Clerk for authentication and MongoDB-backed conversations.
The public `/` route is a welcome page; authenticated users use `/home` for
chat and `/profile` for the Clerk profile component. It includes:

- Responsive chat interface
- Conversation history sidebar with create, switch, rename, and delete
- Clerk sign-in, sign-up, profile, and JWT session handling
- Streaming responses from the FastAPI service
- Model/runtime status panel
- Inference metrics panel
- Backend connection status
- Keyboard-friendly message composer

Run it:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>.

Copy `frontend/.env.example` to `.env.local` and set the Clerk publishable and
secret keys plus `NEXT_PUBLIC_BACKEND_URL`.

The FastAPI service validates the Clerk JWT and owns `Conversation` and
`ChatMessage` collections in the `smartchat` MongoDB database. Set
`DATABASE_URL`, `CLERK_JWKS_URL`, and `CLERK_ISSUER` in `backend/.env`.

## Project 1: local development

### Target flow

```text
Next.js -> FastAPI -> langchain-ollama -> Ollama -> LFM2.5-2.6B GGUF
```

### Project 1 remaining work

- Add production rate limiting, request size limits, and structured API logs.
- Add automated frontend/backend tests for auth, conversation ownership, CRUD,
  streaming errors, and reconnect behavior.
- Add pagination and indexes for conversations/messages before large-scale use.
- Replace browser prompt/confirm controls with accessible application dialogs.
- Add deployment secrets, HTTPS, Clerk production configuration, and a managed
  MongoDB connection policy.

The first implementation should validate the chat contract, streaming UX,
prompt formatting, and baseline latency on one machine. Keep this deployment
simple; Kubernetes is not needed for Project 1.

## Project 2: Kubernetes-native serving

### Target flow

```text
Next.js -> FastAPI -> KServe InferenceService -> llm-d
                                             -> vLLM replica 1
                                             -> vLLM replica 2
```

Implement and validate it in stages:

1. Run the Hugging Face safetensors model directly with vLLM.
2. Verify the OpenAI-compatible chat and streaming APIs.
3. Package the single vLLM deployment for Kubernetes.
4. Add a KServe `InferenceService`, health checks, resources, and scaling.
5. Add a second vLLM replica and measure ordinary load balancing.
6. Add llm-d and compare routing behavior, including KV-cache-aware routing.

Do not assume that Ollama GGUF support guarantees vLLM support for the
original safetensors model. Verify the exact model architecture and chat
template with the selected vLLM version before adding KServe or llm-d.

### Backend in cluster

Run from repo root. Needs docker, sudo, and backend/.env.

```bash
docker build -t smartchat-backend:0.1 backend/
docker save smartchat-backend:0.1 | sudo k3s ctr images import -
kubectl apply -f deploy/backend/00-namespace.yaml
deploy/backend/create-secret.sh
kubectl apply -f deploy/backend/
kubectl -n app port-forward svc/backend 8000:8000
```

Stop WSL uvicorn first (same port). Fallback: start uvicorn in WSL.
Frontend stays in WSL and talks to localhost:8000.

## Benchmark plan

Use the same model revision, prompt corpus, generation limits, sampling
parameters, warm-up procedure, and hardware for each comparison:

- Standalone vLLM
- vLLM behind Kubernetes networking
- KServe with one replica
- KServe with multiple replicas
- KServe and llm-d with multiple replicas

Run at least 10 and 50 concurrent requests, and include short and long
input/output workloads. Record:

- Time to first token (TTFT)
- Inter-token latency and tokens per second
- End-to-end latency
- Request throughput and error rate
- GPU utilization and memory
- CPU and memory usage
- Replica count and queueing behavior

`nvidia aiperf` is the planned benchmark tool. Store raw results and the
environment metadata under `benchmark/results/` when benchmarking begins.

### Measuring Project 1 performance

Yes, benchmark Project 1 before optimizing it. First define a fixed prompt
set (short, medium, and long inputs), fixed output limits and temperature, then
warm Ollama up before recording results. Run the same prompts through the
frontend/backend path and record at least 20 requests per workload.

For streaming chat, measure:

- **TTFT (time to first token):** request start until the first streamed chunk.
- **ITL (inter-token latency):** time between successive streamed chunks/tokens.
- **Generation throughput:** generated tokens divided by generation time.
- **End-to-end latency:** request start until the final chunk.
- **Error rate and concurrency:** failed requests and behavior at 1, 10, and
  50 concurrent users.

Use backend timestamps around the Ollama stream for reliable TTFT/ITL, and
include network/request overhead separately. `curl` or a small Python async
client can capture timestamps; `nvidia aiperf` is more appropriate once the
OpenAI-compatible Project 2 endpoint exists. Report median and p95/p99 rather
than only averages, together with model revision, hardware, context length,
output limit, concurrency, and warm-up details.

## Collaboration and machine requirements

Project 1 can be developed and run locally on the application machine.
Project 2 should be reproducible on the GPU machine using pinned image,
model, CUDA, driver, Kubernetes, KServe, and vLLM versions. Machine-specific
values belong in environment files or deployment overlays, not in source code.

The initial Kubernetes target is one GPU and one vLLM replica. Add replicas,
tensor parallelism, or disaggregated serving only after the single-replica
baseline is working and measured.

## Validation commands

Backend tests (no network, no Atlas):

```bash
cd backend && .venv/bin/python -m pytest -q
```

Cluster state after a restart:

```bash
kubectl get node -o jsonpath='{.items[0].status.allocatable.nvidia\.com/gpu}{"\n"}'
kubectl -n llm-kserve get pods
kubectl -n llm-kserve wait --for=condition=Ready pod -l app=isvc.lfm-predictor --timeout=300s
```

Endpoints (node IP and ClusterIP can change, check them first):

```bash
# NodePort deleted by default. To test: kubectl apply -f deploy/kserve/30-nodeport.yaml
# curl -s -o /dev/null -w "%{http_code}\n" http://172.31.169.191:30081/health
curl -s -o /dev/null -w "%{http_code}\n" http://10.43.88.38:8081/v1/models
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/ready
```

Each active curl should print 200 (router and backend; NodePort is commented out).

Benchmark (needs the aiperf venv, one leg takes about 2 to 5 min):

```bash
source ~/projects/aiperf_venv/bin/activate
# needs NodePort: kubectl apply -f deploy/kserve/30-nodeport.yaml first
TAG=my-run STACK=kserve URL=172.31.169.191:30081 benchmark/scripts/bench.sh
# STACK: standalone-venv | standalone-docker | k3s-pod | kserve | kserve-llmd
# optional: ISL OSL COUNT REPS (defaults 512 128 200 3), runs c10 then c50
python3 benchmark/scripts/summarize.py
python3 benchmark/scripts/mkreport.py > docs/report.md
```

More: docs/ (vllm, kserve, llm-d, kubernetes, security, architecture,
report, report-findings) and DECISIONS.md.
