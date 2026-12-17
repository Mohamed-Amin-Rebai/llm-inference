from collections.abc import AsyncIterator
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from svix.webhooks import Webhook, WebhookVerificationError

from app.core.config import get_settings
from app.core.auth import current_user_id
from app.models.chat import ChatRequest
from app.services.conversations import ConversationStore
from app.services.errors import LLMUnavailableError

router = APIRouter()
_settings = get_settings()


@lru_cache
def get_store() -> ConversationStore:
    return ConversationStore()


# The adapter is chosen at import time based on config:
# - "openai" provider => OpenAI-compatible adapter (this is what vLLM/KServe speaks)
# - otherwise => Ollama adapter (local Ollama setup)
# This is why switching from Ollama to vLLM requires only changing config, not code.
if _settings.llm_provider == "openai":
    from app.services.openai_compat import OpenAICompatAdapter

    adapter = OpenAICompatAdapter(_settings)
else:
    from app.services.ollama import OllamaAdapter

    adapter = OllamaAdapter(_settings)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
@router.get("/readiness")
async def readiness() -> dict[str, str]:
    if not await adapter.is_ready():
        raise HTTPException(status_code=503, detail="LLM endpoint or the configured model is not ready")
    return {"status": "ready"}


@router.post("/api/chat")
async def chat(request: ChatRequest, user_id: str = Depends(current_user_id)) -> StreamingResponse:
    if not request.conversation_id:
        raise HTTPException(status_code=400, detail="conversation_id is required")
    try:
        get_store()._owned(user_id, request.conversation_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Conversation not found") from error
    if request.messages and request.messages[-1].role == "user":
        get_store().add_message(user_id, request.conversation_id, "user", request.messages[-1].content)
    try:
        await adapter.check_model()
    except LLMUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    # Session-token wiring is OPTIONAL and adapter-dependent.
    # Only adapters that declare supports_session_token=True get these kwargs
    kwargs: dict = {}
    if getattr(adapter, "supports_session_token", False):
        kwargs["session_token"] = get_store().get_session_token(user_id, request.conversation_id)
        kwargs["on_token"] = lambda t: get_store().set_session_token(user_id, request.conversation_id, t)

    async def stream() -> AsyncIterator[str]:
        response_text = ""
        failed = False
        try:
            async for chunk in adapter.stream(request, **kwargs):
                response_text += chunk
                yield chunk
        except LLMUnavailableError as error:
            failed = True
            yield f"\n[Backend error: {error}]\n"
        finally:
            if response_text and not failed:
                get_store().add_message(user_id, request.conversation_id, "assistant", response_text)

    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8")


@router.get("/api/conversations")
async def conversations(user_id: str = Depends(current_user_id)) -> list[dict]:
    store = get_store()
    if hasattr(store, "ensure_user"):
        store.ensure_user(user_id)
    return store.list(user_id)


@router.post("/api/conversations")
async def create_conversation(payload: dict[str, str], user_id: str = Depends(current_user_id)) -> dict:
    store = get_store()
    if hasattr(store, "ensure_user"):
        store.ensure_user(user_id)
    return store.create(user_id, payload.get("title", "New conversation"))


@router.patch("/api/conversations/{conversation_id}")
async def rename_conversation(conversation_id: str, payload: dict[str, str], user_id: str = Depends(current_user_id)) -> dict:
    result = get_store().update(user_id, conversation_id, payload.get("title", "New conversation"))
    if not result:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return result


@router.delete("/api/conversations/{conversation_id}")
async def remove_conversation(conversation_id: str, user_id: str = Depends(current_user_id)) -> dict[str, bool]:
    if not get_store().delete(user_id, conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}


@router.get("/api/conversations/{conversation_id}/messages")
async def conversation_messages(conversation_id: str, user_id: str = Depends(current_user_id)) -> list[dict]:
    try:
        return get_store().messages_for(user_id, conversation_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Conversation not found") from error


@router.post("/api/webhooks/clerk")
async def clerk_webhook(request: Request) -> dict[str, str | bool]:
    secret = get_settings().clerk_webhook_secret.strip()
    if not secret:
        raise HTTPException(status_code=503, detail="CLERK_WEBHOOK_SECRET is not configured")

    svix_id = request.headers.get("svix-id")
    svix_timestamp = request.headers.get("svix-timestamp")
    svix_signature = request.headers.get("svix-signature")
    if not svix_id or not svix_timestamp or not svix_signature:
        raise HTTPException(status_code=400, detail="Missing Svix webhook headers")

    payload = await request.body()
    headers = {
        "svix-id": svix_id,
        "svix-timestamp": svix_timestamp,
        "svix-signature": svix_signature,
    }
    try:
        event = Webhook(secret).verify(payload, headers)
    except WebhookVerificationError as error:
        raise HTTPException(status_code=400, detail="Invalid Clerk webhook signature") from error

    event_type = event.get("type")
    data = event.get("data") or {}
    if event_type in ("user.created", "user.updated"):
        try:
            get_store().upsert_user(data)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
    elif event_type == "user.deleted":
        user_id = data.get("id")
        if not isinstance(user_id, str) or not user_id:
            raise HTTPException(status_code=400, detail="Clerk user.deleted payload missing id")
        get_store().delete_user(user_id)

    return {"received": True, "type": str(event_type or "")}
