from functools import lru_cache

import jwt
from fastapi import Header, HTTPException

from app.core.config import get_settings


@lru_cache
def _jwks_client() -> jwt.PyJWKClient:
    settings = get_settings()
    if not settings.clerk_jwks_url:
        raise RuntimeError("CLERK_JWKS_URL is not configured")
    return jwt.PyJWKClient(settings.clerk_jwks_url)


def current_user_id(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="A Clerk bearer token is required")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="A Clerk bearer token is required")
    settings = get_settings()
    issuer = settings.clerk_issuer.rstrip("/") or None
    audience = settings.clerk_audience.strip() or None
    try:
        signing_key = _jwks_client().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"verify_aud": bool(audience)},
        )
    except (jwt.PyJWTError, RuntimeError) as error:
        raise HTTPException(status_code=401, detail="Invalid or expired Clerk token") from error
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject:
        raise HTTPException(status_code=401, detail="Token has no user identity")
    return subject
