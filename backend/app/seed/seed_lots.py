from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytz

def _iso_in_minutes(m: int) -> str:

    return (
        (datetime.now(timezone.utc) + timedelta(minutes=m) + timedelta(hours=11))
        .isoformat()
        .replace("+00:00", "Z")
    )


SEED_LOTS = [
    {
        "id": "sku-001",
        "title": "MacBook Pro 16 (2023) — конфигурация Max",
        "category": "Electronics",
        "status": "ACTIVE",
        "currency": "РУБ",
        "current_price": 1420,
        "bids_count": 18,
        "ends_at_iso": _iso_in_minutes(13),
        "images": [],
    },
    {
        "id": "sku-002",
        "title": "Omega Speedmaster — коллекционное состояние",
        "category": "Watches",
        "status": "HOT",
        "currency": "РУБ",
        "current_price": 980,
        "bids_count": 42,
        "ends_at_iso": _iso_in_minutes(5),
        "images": [],
    },
    {
        "id": "sku-003",
        "title": "Постер: современное искусство (лимитированный тираж)",
        "category": "Art",
        "status": "ACTIVE",
        "currency": "РУБ",
        "current_price": 210,
        "bids_count": 7,
        "ends_at_iso": _iso_in_minutes(55),
        "images": [],
    },
    {
        "id": "sku-004",
        "title": "Sony WH-1000XM5 — наушники премиум-класса",
        "category": "Electronics",
        "status": "ACTIVE",
        "currency": "РУБ",
        "current_price": 260,
        "bids_count": 11,
        "ends_at_iso": _iso_in_minutes(27),
        "images": [],
    },
    {
        "id": "sku-005",
        "title": "Коллекционная монета: серебро 1oz (серия)",
        "category": "Collectibles",
        "status": "HOT",
        "currency": "РУБ",
        "current_price": 165,
        "bids_count": 64,
        "ends_at_iso": _iso_in_minutes(8),
        "images": [],
    },
    {
        "id": "sku-015",
        "title": "Лот (завершён): коллекционный постер",
        "category": "Art",
        "status": "ENDED",
        "currency": "РУБ",
        "current_price": 140,
        "bids_count": 10,
        "ends_at_iso": _iso_in_minutes(-15),
        "images": [],
    },
    {
        "id": "sku-234",
        "title": "Лот (завершён): коллекционный постер TEST",
        "category": "Art",
        "status": "ACTIVE",
        "currency": "РУБ",
        "current_price": 28000,
        "bids_count": 10,
        "ends_at_iso": _iso_in_minutes(-15),
        "images": [],
    },
]
