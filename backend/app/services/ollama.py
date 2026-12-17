from collections.abc import AsyncIterator

from langchain_core.messages import AIMessageChunk
from langchain_ollama import ChatOllama
from ollama import AsyncClient, ResponseError

from app.core.config import Settings
from app.models.chat import ChatRequest


from app.services.errors import LLMUnavailableError as OllamaUnavailableError  # noqa: E402


class OllamaAdapter:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        # TWO clients on purpose, talking to the same Ollama server:
        # 1) the low-level `ollama` AsyncClient — used for management calls
        #    (list models, readiness). No LangChain in the way.
        # 2) the LangChain ChatOllama client — used for actual chat streaming,
        #    giving us uniform chunk objects across adapters.
        self._ollama_client = AsyncClient(host=settings.ollama_base_url)
        self._client = ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            temperature=settings.ollama_temperature,
        )

    async def is_ready(self) -> bool:
        try:
            response = await self._ollama_client.list()
            return any(model.model == self._settings.ollama_model for model in response.models)
        except (ResponseError, OSError):
            return False

    async def check_model(self) -> None:
        try:
            response = await self._ollama_client.list()
        except (ResponseError, OSError) as error:
            raise OllamaUnavailableError(
                f"Could not connect to Ollama at {self._settings.ollama_base_url}"
            ) from error

        if not any(model.model == self._settings.ollama_model for model in response.models):
            available_models = ", ".join(model.model for model in response.models) or "none"
            raise OllamaUnavailableError(
                f"Model '{self._settings.ollama_model}' was not found. "
                f"Available models: {available_models}"
            )

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        messages: list[tuple[str, str]] = [
            (message.role, message.content) for message in request.messages
        ]
        try:
            async for chunk in self._client.astream(messages):
                if isinstance(chunk, AIMessageChunk) and isinstance(chunk.content, str):
                    yield chunk.content
        except Exception as error:
            raise OllamaUnavailableError(
                f"Ollama could not generate a response with '{self._settings.ollama_model}'"
            ) from error
