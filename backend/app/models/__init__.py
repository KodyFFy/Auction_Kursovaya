"""SQLAlchemy models registry.

Держим ОДИН источник истины для каждой таблицы.

Ранее в проекте одновременно существовали модели WalletTx в двух файлах:
- app/models/wallet.py
- app/models/wallet_tx.py

Обе объявляли таблицу `wallet_txs`, что приводило к ошибке SQLAlchemy:
"Table 'wallet_txs' is already defined for this MetaData instance".

С этого момента используем только модель из app/models/wallet.py.
Файл wallet_tx.py можно удалить, но даже если он останется в репозитории,
он не должен повторно объявлять таблицу.
"""

from .lot import Lot
from .user import User
from .wallet import WalletTx

__all__ = [
    "Lot",
    "User",
    "WalletTx",
]
