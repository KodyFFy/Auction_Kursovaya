from sqlalchemy import String, Integer, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Lot(Base):
    __tablename__ = "lots"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)

    category: Mapped[str] = mapped_column(String(64), nullable=False, default="Other")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="РУБ")

    current_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    bids_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Для простоты: храним ISO-строкой, чтобы 1:1 совпадало с фронтом.
    ends_at_iso: Mapped[str] = mapped_column(String(64), nullable=False)

    images: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
