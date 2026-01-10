from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import engine, AsyncSessionLocal
from app.db.base import Base

# важно: импорт моделей, чтобы они зарегистрировались в metadata
from app import models  # noqa: F401

from app.models.lot import Lot
from app.seed.seed_lots import SEED_LOTS


async def _seed_if_empty() -> None:
    async with AsyncSessionLocal() as db:  # type: AsyncSession
        res = await db.execute(select(func.count(Lot.id)))
        count = int(res.scalar() or 0)
        if count > 0:
            return

        for x in SEED_LOTS:
            db.add(
                Lot(
                    id=x["id"],
                    title=x["title"],
                    category=x["category"],
                    status=x["status"],
                    currency=x["currency"],
                    current_price=float(x["current_price"]),
                    bids_count=int(x["bids_count"]),
                    ends_at_iso=x["ends_at_iso"],
                    images=list(x["images"]),
                )
            )
        await db.commit()


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await _seed_if_empty()
