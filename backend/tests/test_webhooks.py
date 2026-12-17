import base64
import json
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient
from svix.webhooks import Webhook

from app.api import routes

TEST_SECRET = "whsec_" + base64.b64encode(b"supersecretkey123456").decode()


class FakeUserStore:
    def __init__(self):
        self.upserted = []
        self.deleted = []

    def upsert_user(self, data):
        if not data.get("id"):
            raise ValueError("Clerk user payload missing id")
        self.upserted.append(data)
        return {"id": data["id"]}

    def delete_user(self, user_id):
        self.deleted.append(user_id)
        return True


class DummySettings:
    def __init__(self, secret: str):
        self.clerk_webhook_secret = secret


def make_client(monkeypatch, secret: str = TEST_SECRET):
    store = FakeUserStore()
    monkeypatch.setattr(routes, "get_store", lambda: store)
    monkeypatch.setattr(routes, "get_settings", lambda: DummySettings(secret))
    app = FastAPI()
    app.include_router(routes.router)
    return TestClient(app), store


def sign_payload(payload: dict, secret: str = TEST_SECRET) -> tuple[bytes, dict[str, str]]:
    body = json.dumps(payload).encode()
    msg_id = "msg_test123"
    timestamp = datetime.now(timezone.utc)
    signature = Webhook(secret).sign(msg_id, timestamp, body.decode())
    headers = {
        "svix-id": msg_id,
        "svix-timestamp": str(int(timestamp.timestamp())),
        "svix-signature": signature,
        "content-type": "application/json",
    }
    return body, headers


def test_webhook_requires_secret(monkeypatch):
    client, _ = make_client(monkeypatch, secret="")
    response = client.post("/api/webhooks/clerk", json={"type": "user.created", "data": {"id": "u1"}})
    assert response.status_code == 503


def test_webhook_requires_svix_headers(monkeypatch):
    client, _ = make_client(monkeypatch)
    response = client.post("/api/webhooks/clerk", json={"type": "user.created", "data": {"id": "u1"}})
    assert response.status_code == 400


def test_webhook_rejects_invalid_signature(monkeypatch):
    client, store = make_client(monkeypatch)
    body, headers = sign_payload({"type": "user.created", "data": {"id": "u1"}})
    headers["svix-signature"] = "v1,invalid"
    response = client.post("/api/webhooks/clerk", content=body, headers=headers)
    assert response.status_code == 400
    assert store.upserted == []


def test_webhook_user_created_and_updated(monkeypatch):
    client, store = make_client(monkeypatch)
    for event_type in ("user.created", "user.updated"):
        payload = {
            "type": event_type,
            "data": {
                "id": "user_123",
                "first_name": "Amin",
                "last_name": "Rebai",
                "primary_email_address_id": "em_1",
                "email_addresses": [{"id": "em_1", "email_address": "amin@example.com"}],
            },
        }
        body, headers = sign_payload(payload)
        response = client.post("/api/webhooks/clerk", content=body, headers=headers)
        assert response.status_code == 200
        assert response.json() == {"received": True, "type": event_type}
    assert len(store.upserted) == 2


def test_webhook_user_deleted(monkeypatch):
    client, store = make_client(monkeypatch)
    body, headers = sign_payload({"type": "user.deleted", "data": {"id": "user_123", "deleted": True}})
    response = client.post("/api/webhooks/clerk", content=body, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"received": True, "type": "user.deleted"}
    assert store.deleted == ["user_123"]


def test_webhook_ignores_unhandled_event(monkeypatch):
    client, store = make_client(monkeypatch)
    body, headers = sign_payload({"type": "session.created", "data": {"id": "sess_1"}})
    response = client.post("/api/webhooks/clerk", content=body, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"received": True, "type": "session.created"}
    assert store.upserted == [] and store.deleted == []
