from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.security import TokenUser
from app.db.session import get_db
from app.models.wallet import WalletTx
from app.schemas.wallet import (
    WalletBalanceOut,
    WalletOut,
    WalletPayIn,
    WalletTopUpIn,
    WalletTxOut,
)

router = APIRouter(prefix="/wallet", tags=["wallet"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _iso(dt_or_iso) -> str:
    """Returns ISO8601 in UTC with trailing Z.

    Accepts:
      - None -> ""
      - str  -> as-is
      - datetime -> converted to UTC and formatted
    """
    if dt_or_iso is None:
        return ""
    if isinstance(dt_or_iso, str):
        return dt_or_iso
    dt = dt_or_iso
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


async def _list_txs(db: AsyncSession, user_key: str, limit: int, offset: int = 0) -> list[WalletTx]:
    if limit <= 0:
        return []
    q = (
        select(WalletTx)
        .where(WalletTx.user_id == user_key)
        .order_by(WalletTx.created_at_iso.desc())
        .offset(offset)
        .limit(limit)
    )
    res = await db.execute(q)
    return list(res.scalars().all())


async def _last_updated_iso(db: AsyncSession, user_key: str) -> str:
    rows = await _list_txs(db, user_key, limit=1, offset=0)
    if rows:
        return _iso(rows[0].created_at_iso)
    return _now_iso()


async def _calc_balance(db: AsyncSession, user_key: str) -> float:
    q = select(WalletTx).where(WalletTx.user_id == user_key)
    res = await db.execute(q)
    rows = list(res.scalars().all())

    balance = 0.0
    for tx in rows:
        if tx.type == "TOPUP":
            balance += float(tx.amount)
        elif tx.type == "PAYMENT":
            balance -= float(tx.amount)

    return float(balance)


async def _build_wallet_out(db: AsyncSession, user_key: str, limit: int = 10, offset: int = 0) -> WalletOut:
    balance = await _calc_balance(db, user_key)
    updated = await _last_updated_iso(db, user_key)

    rows = await _list_txs(db, user_key, limit, offset)
    txs = [
        WalletTxOut(
            id=str(tx.id),
            type=str(tx.type),
            amount=float(tx.amount),
            currency=str(tx.currency),
            createdAtIso=_iso(tx.created_at_iso),
            meta=tx.meta or {},
        )
        for tx in rows
    ]

    return WalletOut(
        balance=balance,
        currency="РУБ",
        updatedAtIso=updated,
        txs=txs,
    )


async def _payment_exists_for_lot(db: AsyncSession, user_key: str, lot_id: str) -> bool:
    if not lot_id:
        return False

    q = (
        select(WalletTx)
        .where(WalletTx.user_id == user_key, WalletTx.type == "PAYMENT")
        .order_by(WalletTx.created_at_iso.desc())
        .limit(500)
    )
    res = await db.execute(q)
    rows = list(res.scalars().all())

    for tx in rows:
        meta = tx.meta or {}
        if str(meta.get("lotId") or "") == lot_id:
            return True
    return False


@router.get("/balance", response_model=WalletBalanceOut)
async def get_wallet_balance(
    user: TokenUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_key = user.sub
    balance = await _calc_balance(db, user_key)
    updated = await _last_updated_iso(db, user_key)

    return WalletBalanceOut(
        balance=balance,
        currency="РУБ",
        updatedAtIso=updated,
    )


@router.get("", response_model=WalletOut)
async def get_wallet(
    # Новый контракт
    limit: int | None = Query(None, ge=0, le=200),
    offset: int | None = Query(None, ge=0, le=10_000),
    # Обратная совместимость со старым контрактом
    tx_limit: int = Query(10, ge=0, le=200),
    tx_offset: int = Query(0, ge=0, le=10_000),
    user: TokenUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_key = user.sub
    eff_limit = int(limit if limit is not None else tx_limit)
    eff_offset = int(offset if offset is not None else tx_offset)
    return await _build_wallet_out(db, user_key, eff_limit, eff_offset)


@router.get("/txs", response_model=list[WalletTxOut])
async def get_wallet_txs(
    limit: int = Query(20, ge=0, le=200),
    offset: int = Query(0, ge=0, le=10_000),
    user: TokenUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_key = user.sub
    rows = await _list_txs(db, user_key, limit, offset)

    return [
        WalletTxOut(
            id=str(tx.id),
            type=str(tx.type),
            amount=float(tx.amount),
            currency=str(tx.currency),
            createdAtIso=_iso(tx.created_at_iso),
            meta=tx.meta or {},
        )
        for tx in rows
    ]


@router.post("/topup", response_model=WalletOut)
async def topup_demo(
    body: WalletTopUpIn,
    user: TokenUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_key = user.sub

    amount = float(body.amount)
    if amount <= 0:
        raise HTTPException(status_code=400, detail="amount_must_be_positive")

    tx = WalletTx(
        id=uuid4().hex,
        user_id=user_key,
        type="TOPUP",
        amount=amount,
        currency="РУБ",
        created_at_iso=_now_iso(),
        meta={"note": body.note or "Top-up from wallet page (demo)"},
    )
    db.add(tx)
    await db.commit()

    return await _build_wallet_out(db, user_key, limit=10, offset=0)


@router.post("/pay", response_model=WalletOut)
async def pay_from_wallet(
    body: WalletPayIn,
    user: TokenUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_key = user.sub

    amount = float(body.amount)
    if amount <= 0:
        raise HTTPException(status_code=400, detail="amount_must_be_positive")

    # Идемпотентность для оплаты лота: если уже есть PAYMENT с meta.lotId = lotId, повтор не создаём.
    lot_id = str(body.lotId or "")
    if lot_id and await _payment_exists_for_lot(db, user_key, lot_id):
        return await _build_wallet_out(db, user_key, limit=10, offset=0)

    balance = await _calc_balance(db, user_key)
    if balance < amount:
        raise HTTPException(status_code=400, detail="insufficient_funds")

    tx = WalletTx(
        id=uuid4().hex,
        user_id=user_key,
        type="PAYMENT",
        amount=amount,
        currency="РУБ",
        created_at_iso=_now_iso(),
        meta={
            "lotId": lot_id or None,
            "title": str(body.title or "") or None,
            "note": None,
        },
    )
    db.add(tx)
    await db.commit()

    return await _build_wallet_out(db, user_key, limit=10, offset=0)
