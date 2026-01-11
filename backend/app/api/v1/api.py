from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.lots import router as lots_router
from app.api.v1.endpoints.portfolio import router as portfolio_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(lots_router)
api_router.include_router(portfolio_router)
