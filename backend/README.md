# SmartChat FastAPI Backend

FastAPI backend for **SmartChat**, providing Clerk JWT authentication, Svix-verified Clerk user webhooks, MongoDB conversation persistence, and pluggable LLM streaming adapters for **Ollama** (local) and **OpenAI-compatible** endpoints (**vLLM / KServe / llm-d**).

## Setup & Run Locally

From `backend/`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

On Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Environment Variables

| Variable | Required | Description |
| :--- | :---: | :--- |
| `CLERK_JWKS_URL` | Yes | Clerk JWKS endpoint used to verify RS256 session JWTs |
| `CLERK_ISSUER` | Yes | Exact Clerk token issuer URL |
| `CLERK_AUDIENCE` | No | Optional expected JWT `aud` claim |
| `CLERK_WEBHOOK_SECRET` | Yes* | Svix signing secret (`whsec_...`) for `/api/webhooks/clerk` |
| `DATABASE_URL` | Yes | MongoDB connection URI (includes default database name) |
| `LLM_PROVIDER` | No | `ollama` (default) or `openai` (for vLLM / KServe / llm-d) |
| `OLLAMA_BASE_URL` | No | Ollama server URL (default `http://localhost:11434`) |
| `OLLAMA_MODEL` | No | Exact model tag from `ollama list` (e.g. `LiquidAI/lfm2.5-2.6b:latest`) |
| `OPENAI_BASE_URL` | No | OpenAI-compatible endpoint URL (default `http://localhost:8081`) |
| `OPENAI_MODEL` | No | Served model name (default `LiquidAI/LFM2.5-2.6B`) |
| `OPENAI_MAX_TOKENS` | No | Max output tokens per generation (default `2048`) |
| `CORS_ORIGINS` | No | JSON list of allowed origins (default `["http://localhost:3000"]`) |

\*Required when receiving Clerk webhook events at `/api/webhooks/clerk`.

## API Endpoints

### Health & Readiness (Public)
- `GET /health` — Process liveness check (`{"status": "ok"}`).
- `GET /ready`, `GET /readiness` — Verifies the configured LLM adapter and model are reachable.

### Chat & Conversations (Clerk Bearer JWT Required)
All routes below require `Authorization: Bearer <clerk-session-jwt>`. Conversations and messages are scoped to the authenticated Clerk `sub` user ID in MongoDB (`Conversation` and `ChatMessage` collections).

- `POST /api/chat` — Streams plain-text assistant responses for `{ "conversation_id": "...", "messages": [{ "role": "user", "content": "..." }] }`.
- `GET /api/conversations` — Lists conversations for the authenticated user.
- `POST /api/conversations` — Creates a new conversation (`{ "title": "..." }`).
- `PATCH /api/conversations/{conversation_id}` — Renames a conversation.
- `DELETE /api/conversations/{conversation_id}` — Deletes a conversation and its messages.
- `GET /api/conversations/{conversation_id}/messages` — Retrieves message history for a conversation.

### Webhooks (Svix Signature Required)
- `POST /api/webhooks/clerk` — Verifies `svix-id`, `svix-timestamp`, and `svix-signature` headers using `CLERK_WEBHOOK_SECRET` and syncs `user.created`, `user.updated`, and `user.deleted` events with the `User` collection (cascading deletes to `Conversation` and `ChatMessage` on `user.deleted`).

## Running Tests

```bash
pip install -r requirements-dev.txt
pytest -v
```
