# SmartChat — Local & Kubernetes-Native LLM Inference Platform

A full-stack LLM chat and serving platform built around `LiquidAI/LFM2.5-2.6B`, supporting both **local development** (Ollama + `langchain-ollama`) and **Kubernetes-native distributed serving** (vLLM, KServe, and llm-d KV-cache-aware routing) behind a single, shared Next.js + FastAPI application.

```text
Next.js Chat UI (smart-chat)
        │  Clerk Auth + Bearer JWT
        ▼
FastAPI Backend (/api/chat, /api/conversations, /api/webhooks/clerk)
        │
        ├──▶ Ollama + langchain-ollama                 (Local Development)
        │
        └──▶ KServe InferenceService ─▶ llm-d ─▶ vLLM  (Kubernetes Serving)
```

---

## Key Features

- **Shared Next.js 14 Chat UI (`smart-chat`)**: Responsive workspace with conversation history sidebar (create, switch, rename, delete), streaming responses, and toast notifications.
- **Authentication & User Lifecycle**:
  - **Clerk** authentication on the frontend (`/`, `/sign-in`, `/sign-up`, `/home`, `/profile`).
  - **Stateless RS256 JWT Verification** on the FastAPI backend via Clerk JWKS (`CLERK_JWKS_URL`, `CLERK_ISSUER`, optional `CLERK_AUDIENCE`) protecting `/api/chat` and all `/api/conversations` routes.
  - **Svix Webhook Sync** (`POST /api/webhooks/clerk`) verifying `svix-id`, `svix-timestamp`, and `svix-signature` headers to handle `user.created`, `user.updated`, and `user.deleted` (with cascading cleanup of user conversations and messages).
- **MongoDB Persistence**: Stores `User`, `Conversation`, and `ChatMessage` documents with per-user ownership checks and automatic index creation.
- **Pluggable Inference Adapters**: Switch between local `ollama` and OpenAI-compatible `openai` (vLLM / KServe / llm-d) purely through environment configuration (`LLM_PROVIDER`).
- **Kubernetes-Native Serving & Benchmarking**: Manifests for standalone vLLM, KServe `InferenceService`, and `llm-d` Endpoint Picker (EPP) routing, plus automated `aiperf` benchmarking scripts and reports.

---

## Repository Structure

```text
.
├── frontend/                 # Shared Next.js 14 App Router UI (package: smart-chat)
│   ├── app/                  # Public landing, auth pages, protected /home & /profile
│   ├── components/           # Chat message and layout components
│   └── middleware.ts         # Clerk route protection
├── backend/                  # FastAPI service
│   ├── app/
│   │   ├── api/              # Chat, conversation CRUD, health, and Clerk webhook routes
│   │   ├── core/             # Pydantic settings & Clerk RS256 JWT verification
│   │   ├── models/           # Request/response schemas
│   │   └── services/         # MongoDB store, Ollama & OpenAI-compatible adapters
│   └── tests/                # Pytest unit and route tests
├── deploy/                   # Kubernetes, KServe, llm-d, and backend manifests
│   ├── backend/              # App namespace, ConfigMap, Secret helper, Deployment
│   ├── base/                 # Standalone vLLM deployment and GPU time-slicing config
│   ├── kserve/               # KServe ServingRuntime, InferenceService, NetworkPolicies
│   └── llm-d/                # llm-d EPP routing Helm values
├── benchmark/                # aiperf runners, GPU probes, and benchmark results
└── docs/                     # Architecture notes, serving guides, and benchmark reports
```

---

## Quick Start (Local Development)

### Prerequisites

- **Node.js** 20+ and `npm`
- **Python** 3.12+
- **MongoDB** (local instance or MongoDB Atlas)
- **Ollama** with `LiquidAI/lfm2.5-2.6b:latest` pulled
- **Clerk** account (publishable/secret keys, JWKS URL, issuer, and webhook signing secret)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# Linux/macOS:          source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `backend/.env`:

```env
CLERK_JWKS_URL=https://<your-clerk-domain>/.well-known/jwks.json
CLERK_ISSUER=https://<your-clerk-domain>
CLERK_WEBHOOK_SECRET=whsec_...

DATABASE_URL=mongodb+srv://<user>:<password>@<cluster>/smartchat

LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=LiquidAI/lfm2.5-2.6b:latest
CORS_ORIGINS=["http://localhost:3000"]
```

Start the API server:

```bash
uvicorn app.main:app --reload
```

See [backend/README.md](backend/README.md) for full endpoint and configuration details.

### 2. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
```

Configure `frontend/.env.local`:

```env
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_...
CLERK_SECRET_KEY=sk_test_...
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

Open <http://localhost:3000>.

### 3. Clerk Webhook Setup

In your Clerk Dashboard, create a webhook endpoint pointing to `https://<your-backend-host>/api/webhooks/clerk` (use a tunnel such as `ngrok` or `cloudflared` for local testing) and subscribe to:

- `user.created`
- `user.updated`
- `user.deleted`

Copy the signing secret (`whsec_...`) into `CLERK_WEBHOOK_SECRET` in `backend/.env`.

---

## Kubernetes-Native Serving (vLLM + KServe + llm-d)

To run the backend against an in-cluster `llm-d` / KServe / vLLM deployment, build the backend image, create the Kubernetes secret from `backend/.env`, and apply the manifests:

```bash
docker build -t smartchat-backend:0.3 backend/
kubectl apply -f deploy/backend/00-namespace.yaml
./deploy/backend/create-secret.sh
kubectl apply -f deploy/backend/
kubectl -n app port-forward svc/backend 8000:8000
```

See [deploy/README.md](deploy/README.md) and [docs/architecture.md](docs/architecture.md) for cluster setup, KServe `InferenceService` configuration, and `llm-d` KV-cache-aware routing details.

---

## Testing & Validation

Run the backend test suite (no external network or MongoDB required):

```bash
cd backend
pip install -r requirements-dev.txt
pytest -v
```

Run frontend linting and production build checks:

```bash
cd frontend
npm run lint
npm run build
```

For inference benchmarking with `nvidia aiperf`, see [benchmark/README.md](benchmark/README.md) and [docs/report.md](docs/report.md).

---

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Ollama Local Baseline](docs/ollama-baseline.md)
- [Backend Guide](backend/README.md)
- [Deployment Manifests](deploy/README.md)
- [Benchmarking Guide](benchmark/README.md)
- [Serving & Infrastructure Notes](docs/report-findings.md)

---

## Authors

- **Mohamed Amin Rebai**
- **Youssef Rekik**
