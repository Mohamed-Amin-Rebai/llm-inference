from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes
from app.core import auth
from app.services.errors import LLMUnavailableError


class FakeStore:
    def __init__(self):
        self.owned = {("u1", "c1")}
        self.saved = []
        self.tokens = {}
        self.ensured = []

    def ensure_user(self, user_id):
        self.ensured.append(user_id)

    def list(self, user_id):
        return []

    def create(self, user_id, title):
        return {"id": "c2", "title": title}

    def _owned(self, user_id, cid):
        if (user_id, cid) not in self.owned:
            raise KeyError(cid)

    def add_message(self, user_id, cid, role, content):
        self.saved.append((role, content))

    def get_session_token(self, user_id, cid):
        return self.tokens.get((user_id, cid))

    def set_session_token(self, user_id, cid, token):
        self.tokens[(user_id, cid)] = token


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


class TokenAdapter(FakeAdapter):
    supports_session_token = True

    def __init__(self, new="tok1"):
        super().__init__(chunks=["ok"])
        self.new, self.seen = new, []

    async def stream(self, request, session_token=None, on_token=None):
        self.seen.append(session_token)
        if on_token:
            on_token(self.new)
        yield "ok"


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


def test_token_saved_then_sent(monkeypatch):
    a = TokenAdapter()
    c, s = make(monkeypatch, a)
    assert c.post("/api/chat", json=BODY).status_code == 200
    assert s.tokens == {("u1", "c1"): "tok1"}
    a.new = "tok2"
    assert c.post("/api/chat", json=BODY).status_code == 200
    assert a.seen == [None, "tok1"]
    assert s.tokens == {("u1", "c1"): "tok2"}


def test_no_token_for_other_user(monkeypatch):
    a = TokenAdapter()
    c, s = make(monkeypatch, a, user="u2")
    assert c.post("/api/chat", json=BODY).status_code == 404
    assert a.seen == [] and s.tokens == {}


def test_conversations_require_token(monkeypatch):
    c, _ = make(monkeypatch, FakeAdapter(), user=None)
    assert c.get("/api/conversations").status_code == 401
    assert c.post("/api/conversations", json={"title": "Test"}).status_code == 401
    assert c.patch("/api/conversations/c1", json={"title": "Renamed"}).status_code == 401
    assert c.delete("/api/conversations/c1").status_code == 401
    assert c.get("/api/conversations/c1/messages").status_code == 401


def test_conversations_ensure_user(monkeypatch):
    c, s = make(monkeypatch, FakeAdapter(), user="u1")
    assert c.get("/api/conversations").status_code == 200
    assert s.ensured == ["u1"]
