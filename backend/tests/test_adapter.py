import asyncio
import json

import httpx
import pytest

from app.core.config import Settings
from app.models.chat import ChatMessage, ChatRequest
from app.services import openai_compat
from app.services.errors import LLMUnavailableError

REAL = httpx.AsyncClient
MODEL = "LiquidAI/LFM2.5-2.6B"
REQ = ChatRequest(
    conversation_id="c1",
    messages=[ChatMessage(role="user", content="hi")],
)


def chunk(delta, finish=None):
    d = {"choices": [{"delta": delta, "finish_reason": finish}]}
    return "data: " + json.dumps(d) + "\n\n"


def patch(monkeypatch, handler):
    def make(*a, **k):
        t = httpx.MockTransport(handler)
        return REAL(transport=t, timeout=k.get("timeout"))

    monkeypatch.setattr(openai_compat.httpx, "AsyncClient", make)


def sse(parts, status=200):
    def handler(request):
        return httpx.Response(status, text="".join(parts))

    return handler


def adapter(show=False):
    s = Settings(openai_base_url="http://x", openai_show_reasoning=show)
    return openai_compat.OpenAICompatAdapter(s)


def collect(a):
    async def go():
        return [c async for c in a.stream(REQ)]

    return asyncio.run(go())


DONE = "data: [DONE]\n\n"


def test_reasoning_hidden(monkeypatch):
    parts = [chunk({"reasoning": "think"}), chunk({"content": "Hi"}), DONE]
    patch(monkeypatch, sse(parts))
    assert collect(adapter(False)) == ["Hi"]


def test_reasoning_shown(monkeypatch):
    parts = [chunk({"reasoning": "think"}), chunk({"content": "Hi"}), DONE]
    patch(monkeypatch, sse(parts))
    assert collect(adapter(True)) == ["think", "Hi"]


def test_truncation_notice(monkeypatch):
    parts = [chunk({"content": "Hi"}, "length"), DONE]
    patch(monkeypatch, sse(parts))
    out = collect(adapter())
    assert out[0] == "Hi"
    assert "Answer cut off" in out[-1]


def test_http_500_raises(monkeypatch):
    patch(monkeypatch, sse(["boom"], status=500))
    with pytest.raises(LLMUnavailableError):
        collect(adapter())


def test_missing_model_raises(monkeypatch):
    body = {"data": [{"id": "other"}]}
    patch(monkeypatch, lambda r: httpx.Response(200, json=body))
    with pytest.raises(LLMUnavailableError):
        asyncio.run(adapter().check_model())


def test_model_present_ok(monkeypatch):
    body = {"data": [{"id": MODEL}]}
    patch(monkeypatch, lambda r: httpx.Response(200, json=body))
    asyncio.run(adapter().check_model())


def test_not_ready_when_unreachable(monkeypatch):
    def boom(request):
        raise httpx.ConnectError("x", request=request)

    patch(monkeypatch, boom)
    assert asyncio.run(adapter().is_ready()) is False


def collect_kw(a, **kw):
    async def go():
        return [c async for c in a.stream(REQ, **kw)]

    return asyncio.run(go())


def hdr_handler(seen, resp_headers=None):
    def handler(request):
        seen.append(request.headers.get("x-session-token"))
        text = chunk({"content": "Hi"}) + DONE
        return httpx.Response(200, text=text, headers=resp_headers or {})

    return handler


def test_token_header_sent(monkeypatch):
    seen = []
    patch(monkeypatch, hdr_handler(seen))
    assert collect_kw(adapter(), session_token="t1") == ["Hi"]
    assert seen == ["t1"]


def test_no_token_no_header(monkeypatch):
    seen = []
    patch(monkeypatch, hdr_handler(seen))
    assert collect_kw(adapter()) == ["Hi"]
    assert seen == [None]


def test_on_token_called(monkeypatch):
    got = []
    patch(monkeypatch, hdr_handler([], {"x-session-token": "new1"}))
    collect_kw(adapter(), on_token=got.append)
    assert got == ["new1"]


def test_on_token_absent(monkeypatch):
    got = []
    patch(monkeypatch, hdr_handler([]))
    collect_kw(adapter(), on_token=got.append)
    assert got == []


def seq_handler(statuses, seen):
    def handler(request):
        seen.append(1)
        st = statuses[min(len(seen) - 1, len(statuses) - 1)]
        if st == "conn":
            raise httpx.ConnectError("x", request=request)
        if st != 200:
            return httpx.Response(st, text="no")
        return httpx.Response(200, text=chunk({"content": "Hi"}) + DONE)

    return handler


def run_seq(monkeypatch, statuses):
    seen = []
    monkeypatch.setattr(openai_compat.OpenAICompatAdapter, "_PAUSE", 0)
    patch(monkeypatch, seq_handler(statuses, seen))
    return seen


def test_retry_503_then_ok(monkeypatch):
    seen = run_seq(monkeypatch, [503, 200])
    assert collect(adapter()) == ["Hi"] and len(seen) == 2


def test_retry_connect_error_then_ok(monkeypatch):
    seen = run_seq(monkeypatch, ["conn", 200])
    assert collect(adapter()) == ["Hi"] and len(seen) == 2


def test_retry_gives_up_after_three(monkeypatch):
    seen = run_seq(monkeypatch, [503])
    with pytest.raises(LLMUnavailableError):
        collect(adapter())
    assert len(seen) == 3


def test_500_not_retried(monkeypatch):
    seen = run_seq(monkeypatch, [500])
    with pytest.raises(LLMUnavailableError):
        collect(adapter())
    assert len(seen) == 1
