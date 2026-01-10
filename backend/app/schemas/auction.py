from typing import Literal, List, Optional
from pydantic import BaseModel, Field, ConfigDict


Currency = Literal["РУБ", "RUB", "USD", "EUR"]

LotStatus = Literal["ACTIVE", "HOT", "ENDED", "WON", "LOST", "PAYMENT_PENDING", "PAID"]

LotCategory = Literal[
    "Electronics",
    "Collectibles",
    "Watches",
    "Art",
    "Vehicles",
    "RealEstate",
    "Other",
]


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

    images: List[str]


class BidOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    lot_id: str = Field(alias="lotId")
    user_label: str = Field(alias="userLabel")

    amount: float
    currency: Currency

    created_at_iso: str = Field(alias="createdAtIso")
    is_you: Optional[bool] = Field(default=None, alias="isYou")


class BidCreate(BaseModel):
    amount: float
