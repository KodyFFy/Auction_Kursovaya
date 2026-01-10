from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.core.security import verify_bearer_token, TokenUser
from app.models.user import User

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> TokenUser:
    if creds is None or not creds.credentials:
        raise HTTPException(status_code=401, detail="Missing bearer token")

    tu = await verify_bearer_token(creds.credentials)

    # upsert пользователя в локальную БД (demo)
    stmt = select(User).where(User.id == tu.sub)
    res = await db.execute(stmt)
    row = res.scalar_one_or_none()

    if row is None:
        row = User(id=tu.sub, email=tu.email, name=tu.name, is_admin=tu.is_admin)
        db.add(row)
    else:
        row.email = tu.email
        row.name = tu.name
        row.is_admin = tu.is_admin

    await db.commit()
    return tu
