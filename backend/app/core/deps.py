from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import TokenUser, bearer_scheme, verify_bearer_token
from app.db.session import get_db  # важно: экспортируем get_db из deps.py


async def get_current_user(
    creds=Depends(bearer_scheme),
) -> TokenUser:
    # verify_bearer_token ожидает объект credentials (или None), а не строку
    return verify_bearer_token(creds)


async def require_admin(me: TokenUser = Depends(get_current_user)) -> TokenUser:
    """Требует, чтобы пользователь был администратором (dev-bypass правило)."""

    if not bool(getattr(me, "is_admin", False)):
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin only",
        )
    return me


async def get_db_session(db: AsyncSession = Depends(get_db)) -> AsyncSession:
    """
    Опциональная “нормальная” зависимость для читаемости.
    Можно использовать либо get_db (как yield), либо get_db_session.
    """
    return db
