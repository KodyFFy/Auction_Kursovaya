from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.lots import router as lots_router
from app.api.v1.endpoints.portfolio import router as portfolio_router
from app.api.v1.endpoints.wallet import router as wallet_router
from app.api.v1.endpoints.admin_lots import router as admin_lots_router

api_router = APIRouter()

# ВАЖНО: prefix здесь НЕ добавляем, потому что он уже задан внутри каждого router (APIRouter(prefix="..."))
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, tags=["auth"])
api_router.include_router(lots_router, tags=["lots"])
api_router.include_router(portfolio_router, tags=["portfolio"])
api_router.include_router(wallet_router, tags=["wallet"])
api_router.include_router(admin_lots_router, tags=["admin"])
