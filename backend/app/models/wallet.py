from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WalletAccount(Base):
    __tablename__ = "wallet_accounts"

    user_id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    balance: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="РУБ", nullable=False)
    updated_at_iso: Mapped[str] = mapped_column(String, nullable=False)


class WalletTx(Base):
    __tablename__ = "wallet_txs"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(String, index=True, nullable=False)

    # TOPUP / PAYMENT
    type: Mapped[str] = mapped_column(String(16), nullable=False)

    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="РУБ", nullable=False)

    created_at_iso: Mapped[str] = mapped_column(String, nullable=False)

    # произвольные метаданные (lotId, title, note, ...)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
