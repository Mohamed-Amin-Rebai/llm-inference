from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes
from app.core import auth
from app.services.errors import LLMUnavailableError


class FakeStore:
    def __init__(self):
        self.owned = {("u1", "c1")}
        self.saved = []

    def _owned(self, user_id, cid):
        if (user_id, cid) not in self.owned:
            raise KeyError(cid)

    def add_message(self, user_id, cid, role, content):
        self.saved.append((role, content))


class FakeAdapter:
    def __init__(self, chunks=(), fail=False, down=False):
        self.chunks, self.fail, self.down = chunks, fail, down

    async def check_model(self):
        if self.down:
            raise LLMUnavailableError("down")

    async def stream(self, request):
        for c in self.chunks:
            yield c
        if self.fail:
            raise LLMUnavailableError("cut")


BODY = {"conversation_id": "c1", "messages": [{"role": "user", "content": "hi"}]}


def make(monkeypatch, adapter, user="u1"):
    store = FakeStore()
    monkeypatch.setattr(routes, "get_store", lambda: store)
    monkeypatch.setattr(routes, "adapter", adapter)
    app = FastAPI()
    app.include_router(routes.router)
    if user:
        app.dependency_overrides[auth.current_user_id] = lambda: user
    return TestClient(app), store


def test_chat_needs_token(monkeypatch):
    c, _ = make(monkeypatch, FakeAdapter(), user=None)
    assert c.post("/api/chat", json=BODY).status_code == 401


def test_chat_needs_conversation_id(monkeypatch):
    c, _ = make(monkeypatch, FakeAdapter())
    body = {"messages": BODY["messages"]}
    assert c.post("/api/chat", json=body).status_code == 400


def test_chat_foreign_conversation(monkeypatch):
    c, s = make(monkeypatch, FakeAdapter(), user="u2")
    assert c.post("/api/chat", json=BODY).status_code == 404
    assert s.saved == []


def test_chat_llm_down(monkeypatch):
    c, _ = make(monkeypatch, FakeAdapter(down=True))
    assert c.post("/api/chat", json=BODY).status_code == 503


def test_chat_saves_both_messages(monkeypatch):
    c, s = make(monkeypatch, FakeAdapter(chunks=["Hel", "lo"]))
    r = c.post("/api/chat", json=BODY)
    assert r.status_code == 200 and r.text == "Hello"
    assert s.saved == [("user", "hi"), ("assistant", "Hello")]


def test_failed_stream_not_saved(monkeypatch):
    c, s = make(monkeypatch, FakeAdapter(chunks=["a"], fail=True))
    r = c.post("/api/chat", json=BODY)
    assert "Backend error" in r.text
    assert s.saved == [("user", "hi")]
