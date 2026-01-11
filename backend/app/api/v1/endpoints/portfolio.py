from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.security import TokenUser
from app.db.session import get_db
from app.models.bid import Bid
from app.models.lot import Lot
from app.models.wallet import WalletTx
from app.schemas.auction import PortfolioEntryOut

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(iso: str) -> Optional[datetime]:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except Exception:
        return None


def _is_ended(lot: Lot) -> bool:
    if lot.status == "ENDED":
        return True
    dt = _parse_iso(lot.ends_at_iso)
    if not dt:
        return False
    return dt <= _utc_now()


@router.get("", response_model=List[PortfolioEntryOut])
async def get_portfolio(
    db: AsyncSession = Depends(get_db),
    me: TokenUser = Depends(get_current_user),
) -> List[PortfolioEntryOut]:
    # 1) Собираем оплаты пользователя (PAYMENT) и делаем set по lotId
    paid_lot_ids: set[str] = set()
    r_pay = await db.execute(
        select(WalletTx).where(WalletTx.user_id == me.sub, WalletTx.type == "PAYMENT")
    )
    for tx in r_pay.scalars().all():
        meta = tx.meta or {}
        lot_id = meta.get("lotId")
        if lot_id:
            paid_lot_ids.add(str(lot_id))

    # 2) Лоты, по которым у пользователя есть ставки
    res = await db.execute(
        select(Lot)
        .join(Bid, Bid.lot_id == Lot.id)
        .where(Bid.user_id == me.sub)
        .distinct()
    )
    lots = res.scalars().all()

    out: List[PortfolioEntryOut] = []

    for lot in lots:
        # Моя максимальная ставка + время последнего обновления
        r_my = await db.execute(
            select(
                func.max(Bid.amount),
                func.max(Bid.created_at_iso),
            ).where(Bid.user_id == me.sub, Bid.lot_id == lot.id)
        )
        my_bid, my_updated = r_my.one()
        my_bid = float(my_bid or 0.0)
        updated_iso = str(my_updated or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))

        # Победитель (макс ставка по лоту)
        r_top = await db.execute(
            select(Bid.user_id)
            .where(Bid.lot_id == lot.id)
            .order_by(Bid.amount.desc(), Bid.created_at_iso.desc())
            .limit(1)
        )
        top_user = r_top.scalar_one_or_none()

        ended = _is_ended(lot)
        if not ended:
            p_status = "ACTIVE"
        else:
            p_status = "WON" if (top_user == me.sub) else "LOST"

        current_price = float(lot.current_price or 0.0)
        est_resale = float(round(current_price * 1.12, 2))  # demo-оценка

        out.append(
            PortfolioEntryOut(
                lot_id=lot.id,
                title=lot.title,
                category=lot.category,
                status=p_status,
                lot_status=lot.status,
                currency=lot.currency,
                my_bid=my_bid,
                current_price=current_price,
                bids_count=int(lot.bids_count or 0),
                ends_at_iso=lot.ends_at_iso,
                paid=(lot.id in paid_lot_ids),
                est_resale=est_resale,
                updated_at_iso=updated_iso,
            )
        )

    out.sort(key=lambda x: x.updated_at_iso, reverse=True)
    return out
