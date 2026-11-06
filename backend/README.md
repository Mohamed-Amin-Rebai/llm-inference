# FastAPI backend

## Run locally

From `backend`, create a virtual environment and install dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

The API expects Ollama to be running at `OLLAMA_BASE_URL` with the configured
model available. It exposes:

- `GET /health` for process health
- `GET /ready` (also `/readiness`) for Ollama readiness
- `POST /api/chat` for plain-text streaming responses

`POST /api/chat` accepts `{ "messages": [{ "role": "user", "content": "..." }] }`.
Set `OLLAMA_MODEL` to the exact name shown by `ollama list`. For example:

```text
OLLAMA_MODEL=LiquidAI/lfm2.5-2.6b:latest
```
