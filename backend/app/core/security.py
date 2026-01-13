from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Union

from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


# Единый bearer-scheme для зависимостей FastAPI.
# auto_error=False -> мы сами формируем 401 с понятным сообщением.
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class TokenUser:
    # Исторически в проекте использовался sub; где-то в коде мог быть id.
    # Делаем оба поля, чтобы не ловить AttributeError при рефакторингах.
    sub: str
    id: str
    email: str
    is_admin: bool = False


def _as_email(subject: str) -> str:
    s = (subject or "").strip()
    # Если похоже на email — оставляем как есть, иначе делаем демо-домен.
    if "@" in s and "." in s:
        return s
    return f"{s}@demo.local" if s else "demo@demo.local"


def verify_bearer_token(
    creds_or_token: Union[HTTPAuthorizationCredentials, str, None]
) -> TokenUser:
    """
    Dev-bypass верификация токена.

    Поддерживаем оба варианта вызова:
      - verify_bearer_token(creds) где creds = HTTPAuthorizationCredentials
      - verify_bearer_token("user:demo-user") где передана строка

    Формат демо-токена:
      - "user:<subject>"
      - "admin:<subject>"
    <subject> может быть email или просто username.
    """

    if creds_or_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )

    if isinstance(creds_or_token, str):
        raw = creds_or_token.strip()
    else:
        raw = (creds_or_token.credentials or "").strip()

    if not raw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )

    kind = "user"
    subject = raw

    if ":" in raw:
        k, rest = raw.split(":", 1)
        if k.strip():
            kind = k.strip()
        subject = rest.strip()

    subject = subject.strip() or "demo"
    email = _as_email(subject)

    is_admin = (kind.lower() == "admin") or ("admin" in subject.lower())

    # sub/id используем одинаково, чтобы wallet/portfolio могли стабильно ключеваться.
    return TokenUser(
        sub=subject,
        id=subject,
        email=email,
        is_admin=is_admin,
    )
