from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.core.security import TokenUser

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me")
async def me(user: TokenUser = Depends(get_current_user)):
    return {
        "sub": user.sub,
        "email": user.email,
        "name": user.name,
        "is_admin": user.is_admin,
    }
