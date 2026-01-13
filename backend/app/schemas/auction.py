from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field, condecimal

# Держим значения совместимыми с фронтом (src/shared/types/auction.ts)
# Валюта в БД хранится строкой, поэтому можно расширять список без миграций.
Currency = Literal["РУБ", "RUB", "USD", "EUR"]
LotStatus = Literal["ACTIVE", "HOT", "ENDED"]
LotCategory = Literal[
    "Electronics",
    "Collectibles",
    "Watches",
    "Art",
    "Vehicles",
    "RealEstate",
    "Other",
]

PortfolioStatus = Literal["ACTIVE", "WON", "LOST"]


class LotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    title: str
    category: LotCategory
    status: LotStatus
    currency: Currency

    current_price: float = Field(alias="currentPrice")
    bids_count: int = Field(alias="bidsCount")
    ends_at_iso: str = Field(alias="endsAtIso")

    images: List[str] = Field(default_factory=list)


class LotsListOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: List[LotOut]
    total: int


class BidIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    # в фронте число; тут делаем адекватную валидацию
    amount: condecimal(gt=0)  # type: ignore[valid-type]


# ВАЖНО: lots.py импортирует BidCreate
class BidCreate(BidIn):
    pass


class BidOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    lot_id: str = Field(alias="lotId")
    user_label: str = Field(alias="userLabel")
    amount: float
    currency: Currency
    created_at_iso: str = Field(alias="createdAtIso")
    is_you: bool = Field(alias="isYou")


class PortfolioEntryOut(BaseModel):
    """
    Совпадает с тем, что формирует endpoints/portfolio.py:
    lot_id, title, category, status, lot_status, currency,
    my_bid, current_price, bids_count, ends_at_iso, paid, est_resale, updated_at_iso
    """
    model_config = ConfigDict(populate_by_name=True)

    lot_id: str = Field(alias="lotId")
    title: str
    category: LotCategory

    status: PortfolioStatus  # ACTIVE/WON/LOST (портфельный статус)
    lot_status: LotStatus = Field(alias="lotStatus")  # статус лота ACTIVE/HOT/ENDED

    currency: Currency

    my_bid: float = Field(alias="myBid")
    current_price: float = Field(alias="currentPrice")
    bids_count: int = Field(alias="bidsCount")
    ends_at_iso: str = Field(alias="endsAtIso")

    paid: bool
    est_resale: float = Field(alias="estResale")
    updated_at_iso: str = Field(alias="updatedAtIso")
