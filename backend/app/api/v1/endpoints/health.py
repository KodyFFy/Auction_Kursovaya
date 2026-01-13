from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.db.session import get_db
from app.services.redis_client import get_redis
from app.services.kafka_client import get_producer

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    db_ok = False
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    redis_ok = None
    r = await get_redis()
    if r is not None:
        try:
            redis_ok = bool(await r.ping())
        except Exception:
            redis_ok = False

    kafka_ok = None
    p = await get_producer()
    if p is not None:
        # если producer создался — считаем "ok" (глубже проверим позже)
        kafka_ok = True

    return {
        "ok": db_ok and (redis_ok in (None, True)) and (kafka_ok in (None, True)),
        "db": db_ok,
        "redis": redis_ok,
        "kafka": kafka_ok,
    }
