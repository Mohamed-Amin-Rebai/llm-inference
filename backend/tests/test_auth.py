import pytest
from fastapi import HTTPException

from app.core import auth


class Key:
    key = "k"


class Client:
    def get_signing_key_from_jwt(self, token):
        return Key()


def test_no_header():
    with pytest.raises(HTTPException) as e:
        auth.current_user_id(None)
    assert e.value.status_code == 401


def test_wrong_scheme():
    with pytest.raises(HTTPException) as e:
        auth.current_user_id("Basic abc")
    assert e.value.status_code == 401


def test_bad_token(monkeypatch):
    def boom():
        raise RuntimeError("no jwks")

    monkeypatch.setattr(auth, "_jwks_client", boom)
    with pytest.raises(HTTPException) as e:
        auth.current_user_id("Bearer abc")
    assert e.value.status_code == 401


def test_valid_token(monkeypatch):
    monkeypatch.setattr(auth, "_jwks_client", lambda: Client())
    monkeypatch.setattr(auth.jwt, "decode", lambda *a, **k: {"sub": "u1"})
    assert auth.current_user_id("Bearer abc") == "u1"


def test_no_subject(monkeypatch):
    monkeypatch.setattr(auth, "_jwks_client", lambda: Client())
    monkeypatch.setattr(auth.jwt, "decode", lambda *a, **k: {})
    with pytest.raises(HTTPException) as e:
        auth.current_user_id("Bearer abc")
    assert e.value.status_code == 401


def test_empty_bearer():
    with pytest.raises(HTTPException) as e:
        auth.current_user_id("Bearer   ")
    assert e.value.status_code == 401


def test_issuer_normalized_and_audience_passed(monkeypatch):
    seen = {}

    class DummySettings:
        clerk_issuer = "https://clerk.example.com/"
        clerk_audience = "smartchat-api"

    def fake_decode(token, key, algorithms, issuer=None, audience=None, options=None):
        seen.update({"issuer": issuer, "audience": audience, "options": options})
        return {"sub": "u1"}

    monkeypatch.setattr(auth, "get_settings", lambda: DummySettings())
    monkeypatch.setattr(auth, "_jwks_client", lambda: Client())
    monkeypatch.setattr(auth.jwt, "decode", fake_decode)
    assert auth.current_user_id("Bearer abc") == "u1"
    assert seen["issuer"] == "https://clerk.example.com"
    assert seen["audience"] == "smartchat-api"
    assert seen["options"] == {"verify_aud": True}
