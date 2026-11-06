from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.models.chat import ChatRequest
from app.services.ollama import OllamaAdapter, OllamaUnavailableError

router = APIRouter()
adapter = OllamaAdapter(get_settings())


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
@router.get("/readiness")
async def readiness() -> dict[str, str]:
    if not await adapter.is_ready():
        raise HTTPException(status_code=503, detail="Ollama or the configured model is not ready")
    return {"status": "ready"}


@router.post("/api/chat")
async def chat(request: ChatRequest) -> StreamingResponse:
    try:
        await adapter.check_model()
    except OllamaUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    async def stream() -> AsyncIterator[str]:
        try:
            async for chunk in adapter.stream(request):
                yield chunk
        except OllamaUnavailableError as error:
            yield f"\n[Backend error: {error}]\n"

    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8")
