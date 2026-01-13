from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, conint, confloat


class AdminLotCreate(BaseModel):
    """Создание лота (админ)."""

    model_config = ConfigDict(populate_by_name=True)

    # Можно задать вручную (например "sku-123"). Если не задано — сгенерируем.
    id: Optional[str] = None

    title: str
    category: str = "Other"
    status: str = "ACTIVE"
    currency: str = "РУБ"

    current_price: confloat(ge=0) = Field(alias="currentPrice", default=0)  # type: ignore[valid-type]
    bids_count: conint(ge=0) = Field(alias="bidsCount", default=0)  # type: ignore[valid-type]
    ends_at_iso: str = Field(alias="endsAtIso")

    images: List[str] = Field(default_factory=list)


class AdminLotUpdate(BaseModel):
    """Частичное обновление лота (админ)."""

    model_config = ConfigDict(populate_by_name=True)

    title: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    currency: Optional[str] = None

    current_price: Optional[confloat(ge=0)] = Field(alias="currentPrice", default=None)  # type: ignore[valid-type]
    bids_count: Optional[conint(ge=0)] = Field(alias="bidsCount", default=None)  # type: ignore[valid-type]
    ends_at_iso: Optional[str] = Field(alias="endsAtIso", default=None)

    # Если нужно массово перезаписать список картинок.
    images: Optional[List[str]] = None
