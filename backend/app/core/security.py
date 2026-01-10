from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple
import time

import httpx
from jose import jwt
from jose.exceptions import JWTError

from app.core.config import settings


@dataclass
class TokenUser:
    sub: str
    email: str
    name: str
    is_admin: bool


# простое кэширование JWKS, чтобы не дергать Keycloak постоянно
_JWKS_CACHE: Optional[Tuple[float, Dict[str, Any]]] = None
_JWKS_TTL_SEC = 60.0


async def _fetch_jwks() -> Dict[str, Any]:
    global _JWKS_CACHE
    now = time.time()
    if _JWKS_CACHE and (now - _JWKS_CACHE[0]) < _JWKS_TTL_SEC:
        return _JWKS_CACHE[1]

    async with httpx.AsyncClient(timeout=5.0) as client:
        r = await client.get(settings.keycloak_jwks_url)
        r.raise_for_status()
        data = r.json()

    _JWKS_CACHE = (now, data)
    return data


def _pick_key(jwks: Dict[str, Any], kid: str) -> Optional[Dict[str, Any]]:
    keys = jwks.get("keys", [])
    for k in keys:
        if k.get("kid") == kid:
            return k
    return None


def _aud_ok(claims: Dict[str, Any]) -> bool:
    expected = settings.keycloak_audience
    aud = claims.get("aud")
    azp = claims.get("azp")

    # Keycloak иногда кладет client_id в azp, а aud может быть "account"
    if isinstance(aud, str) and aud == expected:
        return True
    if isinstance(aud, list) and expected in aud:
        return True
    if isinstance(azp, str) and azp == expected:
        return True
    return False


async def verify_bearer_token(token: str) -> TokenUser:
    if not settings.auth_enabled and settings.auth_dev_bypass:
        # DEV режим (пока Keycloak не поднят)
        email = "admin@demo.local" if "admin" in token else "user@demo.local"
        return TokenUser(
            sub="demo-user",
            email=email,
            name="Demo User",
            is_admin=("admin" in email),
        )

    jwks = await _fetch_jwks()
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    if not kid:
        raise JWTError("Missing kid")

    key = _pick_key(jwks, kid)
    if not key:
        raise JWTError("Unknown kid")

    # Валидация подписи + базовых полей. aud проверяем вручную (см. _aud_ok)
    claims = jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        issuer=settings.keycloak_issuer,
        options={"verify_aud": False},
    )

    if not _aud_ok(claims):
        raise JWTError("Audience/azp mismatch")

    sub = str(claims.get("sub") or "")
    email = str(claims.get("email") or claims.get("preferred_username") or "")
    name = str(claims.get("name") or claims.get("given_name") or email or "User")

    # admin: минимально-демо. Позже сделаем RBAC через realm roles / client roles.
    roles = claims.get("realm_access", {}).get("roles", [])
    is_admin = "admin" in roles or ("admin" in email.lower())

    if not sub or not email:
        raise JWTError("Missing sub/email")

    return TokenUser(sub=sub, email=email, name=name, is_admin=is_admin)
