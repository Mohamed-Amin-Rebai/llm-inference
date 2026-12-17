import asyncio
import json
from collections.abc import AsyncIterator, Callable

import httpx

from app.core.config import Settings
from app.models.chat import ChatRequest
from app.services.errors import LLMUnavailableError


class OpenAICompatAdapter:
    """OpenAI-compatible endpoint: vLLM, KServe, llm-d router."""

    supports_session_token = True
    _RETRIES = 2
    _PAUSE = 1.5

    def __init__(self, settings: Settings) -> None:
        self._s = settings
        self._base = settings.openai_base_url.rstrip("/")

    def _timeout(self) -> httpx.Timeout:
        return httpx.Timeout(self._s.openai_timeout, connect=5.0)

    async def _model_ids(self) -> list[str]:
        async with httpx.AsyncClient(timeout=self._timeout()) as client:
            response = await client.get(self._base + "/v1/models")
            response.raise_for_status()
            return [m["id"] for m in response.json().get("data", [])]

    async def is_ready(self) -> bool:
        try:
            return self._s.openai_model in await self._model_ids()
        except (httpx.HTTPError, ValueError, KeyError):
            return False

    async def check_model(self) -> None:
        try:
            ids = await self._model_ids()
        except (httpx.HTTPError, ValueError, KeyError) as error:
            raise LLMUnavailableError(
                f"Could not reach the LLM endpoint at {self._base}"
            ) from error
        if self._s.openai_model not in ids:
            raise LLMUnavailableError(
                f"Model '{self._s.openai_model}' not served. Available: {', '.join(ids) or 'none'}"
            )

    async def _open(self, client, url, body, headers):
        for attempt in range(self._RETRIES + 1):
            last = attempt == self._RETRIES
            try:
                request = client.build_request("POST", url, json=body, headers=headers)
                response = await client.send(request, stream=True)
            except (httpx.ConnectError, httpx.ConnectTimeout):
                if last:
                    raise
            else:
                if response.status_code != 503 or last:
                    return response
                await response.aclose()
            await asyncio.sleep(self._PAUSE)

    async def stream(
        self,
        request: ChatRequest,
        session_token: str | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> AsyncIterator[str]:
        body = {
            "model": self._s.openai_model,
            "stream": True,
            "temperature": self._s.openai_temperature,
            "max_tokens": self._s.openai_max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
        }
        url = self._base + "/v1/chat/completions"
        # Session-token round trip (llm-d session affinity):
        # We SEND the stored token so the router can pin this request to the same pod.
        # The router may RETURN a new/updated token in the response header,
        # which we hand back via on_token() to be stored for the next turn.
        headers = {"x-session-token": session_token} if session_token else {}
        try:
            async with httpx.AsyncClient(timeout=self._timeout()) as client:
                response = await self._open(client, url, body, headers)
                try:
                    if response.status_code != 200:
                        await response.aread()
                        raise LLMUnavailableError(
                            f"LLM endpoint returned HTTP {response.status_code}"
                        )
                    new = response.headers.get("x-session-token")
                    if new and on_token:
                        on_token(new)
                    truncated = False
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        choices = json.loads(data).get("choices") or []
                        if not choices:
                            continue
                        if choices[0].get("finish_reason") == "length":
                            truncated = True
                        delta = choices[0].get("delta") or {}
                        text = delta.get("content")
                        if not text and self._s.openai_show_reasoning:
                            text = delta.get("reasoning")
                        if text:
                            yield text
                    if truncated:
                        yield "\n\n[Answer cut off: the model reached the length limit. Try a shorter or simpler question.]"
                finally:
                    await response.aclose()
        except LLMUnavailableError:
            raise
        except (httpx.HTTPError, ValueError) as error:
            raise LLMUnavailableError(
                f"LLM endpoint failed during generation ({type(error).__name__})"
            ) from error
