from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.core.auth import current_user_id
from app.models.chat import ChatRequest
from functools import lru_cache

from app.services.conversations import ConversationStore


@lru_cache
def get_store() -> ConversationStore:
    return ConversationStore()
from app.services.errors import LLMUnavailableError

router = APIRouter()
_settings = get_settings()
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
    return get_store().list(user_id)


@router.post("/api/conversations")
async def create_conversation(payload: dict[str, str], user_id: str = Depends(current_user_id)) -> dict:
    return get_store().create(user_id, payload.get("title", "New conversation"))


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
