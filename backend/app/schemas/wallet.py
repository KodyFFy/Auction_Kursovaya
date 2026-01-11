from __future__ import annotations

from typing import Optional, List, Literal, Dict
from pydantic import BaseModel, Field, ConfigDict


WalletTxType = Literal["TOPUP", "PAYMENT"]


class WalletTxMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")
    note: Optional[str] = None
    lotId: Optional[str] = None
    title: Optional[str] = None


class WalletTxOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    type: WalletTxType
    amount: float
    currency: str = "РУБ"
    created_at_iso: str = Field(alias="createdAtIso")
    meta: Optional[WalletTxMeta] = None


class WalletBalanceOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    balance: float
    currency: str = "РУБ"
    updated_at_iso: str = Field(alias="updatedAtIso")


class WalletOut(WalletBalanceOut):
    txs: List[WalletTxOut] = Field(default_factory=list)


class WalletTopUpIn(BaseModel):
    amount: float
    note: Optional[str] = None


class WalletPayIn(BaseModel):
    amount: float
    lotId: Optional[str] = None
    title: Optional[str] = None
