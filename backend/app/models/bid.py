from sqlalchemy import String, Float, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Bid(Base):
    __tablename__ = "bids"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    lot_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    user_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    user_label: Mapped[str] = mapped_column(String(200), nullable=False)

    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="РУБ")
    created_at_iso: Mapped[str] = mapped_column(String(64), nullable=False)

    __table_args__ = (
        Index("ix_bids_lot_created", "lot_id", "created_at_iso"),
    )
