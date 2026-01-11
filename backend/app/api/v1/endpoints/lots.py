from __future__ import annotations

from datetime import datetime, timezone
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.lot import Lot
from app.models.bid import Bid
from app.schemas.auction import LotOut, BidOut, BidCreate
from app.core.deps import get_current_user
from app.core.security import TokenUser

router = APIRouter(prefix="/lots", tags=["lots"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _is_ended(lot: Lot) -> bool:
    try:
        end = datetime.fromisoformat(lot.ends_at_iso.replace("Z", "+00:00"))
        return end <= datetime.now(timezone.utc)
    except Exception:
        return True


@router.get("", response_model=List[LotOut])
async def list_lots(
    db: AsyncSession = Depends(get_db),
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    sort: str = Query(default="ENDING", pattern="^(ENDING|PRICE_DESC|BIDS_DESC)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    stmt = select(Lot)

    if q:
        qq = f"%{q.strip()}%"
        stmt = stmt.where(Lot.title.like(qq) | Lot.id.like(qq))
    if status:
        stmt = stmt.where(Lot.status == status)
    if category:
        stmt = stmt.where(Lot.category == category)

    if sort == "PRICE_DESC":
        stmt = stmt.order_by(Lot.current_price.desc())
    elif sort == "BIDS_DESC":
        stmt = stmt.order_by(Lot.bids_count.desc())
    else:
        stmt = stmt.order_by(Lot.ends_at_iso.asc())

    stmt = stmt.limit(limit).offset(offset)
    res = await db.execute(stmt)
    rows = res.scalars().all()

    # Нормализуем ENDED по времени (чтобы фронту было стабильнее)
    out: List[LotOut] = []
    for l in rows:
        if l.status != "ENDED" and _is_ended(l):
            l.status = "ENDED"
        out.append(LotOut.model_validate(l))
    return out


@router.get("/{lot_id}", response_model=LotOut)
async def get_lot(lot_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    if lot.status != "ENDED" and _is_ended(lot):
        lot.status = "ENDED"

    return LotOut.model_validate(lot)


@router.get("/{lot_id}/bids", response_model=List[BidOut])
async def list_bids(
    lot_id: str,
    db: AsyncSession = Depends(get_db),
    me: TokenUser = Depends(get_current_user),
):
    # Требуем авторизацию (как в реале). Если хочешь публично — уберём Depends(get_current_user)
    res_l = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res_l.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    res = await db.execute(
        select(Bid)
        .where(Bid.lot_id == lot_id)
        .order_by(Bid.created_at_iso.desc())
        .limit(200)
    )
    bids = res.scalars().all()

    out: List[BidOut] = []
    for b in bids:
        out.append(
            BidOut(
                id=b.id,
                lotId=b.lot_id,
                userLabel=b.user_label,
                amount=b.amount,
                currency=b.currency,  # type: ignore
                createdAtIso=b.created_at_iso,
                isYou=(b.user_id == me.sub),
            )
        )
    return out


@router.post("/{lot_id}/bids", response_model=BidOut)
async def place_bid(
    lot_id: str,
    body: BidCreate,
    db: AsyncSession = Depends(get_db),
    me: TokenUser = Depends(get_current_user),
):
    res_l = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res_l.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    if lot.status == "ENDED" or _is_ended(lot):
        lot.status = "ENDED"
        await db.commit()
        raise HTTPException(status_code=400, detail="Auction ended")

    amount = float(body.amount)
    if amount <= lot.current_price:
        raise HTTPException(
            status_code=400, detail="Bid must be greater than current price"
        )

    # Создаём ставку
    bid_id = uuid.uuid4().hex
    bid = Bid(
        id=bid_id,
        lot_id=lot.id,
        user_id=me.sub,
        user_label=me.email,
        amount=amount,
        currency=lot.currency,
        created_at_iso=_now_iso(),
    )
    db.add(bid)

    # Обновляем лот
    lot.current_price = amount
    lot.bids_count = int(lot.bids_count or 0) + 1

    await db.commit()

    return BidOut(
        id=bid.id,
        lotId=bid.lot_id,
        userLabel=bid.user_label,
        amount=bid.amount,
        currency=bid.currency,  # type: ignore
        createdAtIso=bid.created_at_iso,
        isYou=True,
    )
