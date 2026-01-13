"""Backward-compatible alias.

Исторически модель транзакций кошелька была в `app/models/wallet_tx.py`.
Позже проект перешёл на `app/models/wallet.py`.

Если какой-то код всё ещё делает `from app.models.wallet_tx import WalletTx`,
мы не хотим второй раз объявлять таблицу `wallet_txs` в MetaData.
"""

from app.models.wallet import WalletTx

__all__ = ["WalletTx"]
