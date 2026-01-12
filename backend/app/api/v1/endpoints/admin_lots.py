from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_admin
from app.core.security import TokenUser
from app.db.session import get_db
from app.models.bid import Bid
from app.models.lot import Lot
from app.schemas.admin import AdminLotCreate, AdminLotUpdate
from app.schemas.auction import LotOut


router = APIRouter(prefix="/admin/lots", tags=["admin"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _is_ended(lot: Lot) -> bool:
    try:
        end = datetime.fromisoformat(lot.ends_at_iso.replace("Z", "+00:00"))
        return end <= datetime.now(timezone.utc)
    except Exception:
        return True


def _static_root() -> Path:
    # .../app/api/v1/endpoints/admin_lots.py -> parents[3] == .../app
    return Path(__file__).resolve().parents[3] / "static"


@router.get("", response_model=List[LotOut])
async def admin_list_lots(
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    sort: str = Query(default="ENDING", pattern="^(ENDING|PRICE_DESC|BIDS_DESC|UPDATED)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    stmt = select(Lot)

    if q:
        qq = f"%{q.strip()}%"
        stmt = stmt.where(Lot.title.like(qq) | Lot.id.like(qq))
    if status:
        stmt = stmt.where(Lot.status == status)
    if category:
        stmt = stmt.where(Lot.category == category)

    if sort == "PRICE_DESC":
        stmt = stmt.order_by(Lot.current_price.desc())
    elif sort == "BIDS_DESC":
        stmt = stmt.order_by(Lot.bids_count.desc())
    elif sort == "UPDATED":
        stmt = stmt.order_by(Lot.id.desc())
    else:
        stmt = stmt.order_by(Lot.ends_at_iso.asc())

    stmt = stmt.limit(limit).offset(offset)
    res = await db.execute(stmt)
    rows = res.scalars().all()

    out: List[LotOut] = []
    for l in rows:
        # Нормализуем ENDED по времени (для стабильности фронта)
        if l.status != "ENDED" and _is_ended(l):
            l.status = "ENDED"
        out.append(LotOut.model_validate(l))
    return out


@router.post("", response_model=LotOut)
async def admin_create_lot(
    body: AdminLotCreate,
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
):
    lot_id = (body.id or "").strip()
    if not lot_id:
        lot_id = f"A-{uuid.uuid4().hex[:6].upper()}"

    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    existing = res.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Lot id already exists")

    images = list(body.images or [])

    lot = Lot(
        id=lot_id,
        title=body.title.strip(),
        category=(body.category or "Other").strip() or "Other",
        status=(body.status or "ACTIVE").strip() or "ACTIVE",
        currency=(body.currency or "РУБ").strip() or "РУБ",
        current_price=float(body.current_price or 0),
        bids_count=int(body.bids_count or 0),
        ends_at_iso=body.ends_at_iso,
        images=images,
    )

    db.add(lot)
    await db.commit()
    await db.refresh(lot)

    return LotOut.model_validate(lot)


@router.patch("/{lot_id}", response_model=LotOut)
async def admin_update_lot(
    lot_id: str,
    body: AdminLotUpdate,
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
):
    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    if body.title is not None:
        lot.title = body.title.strip()
    if body.category is not None:
        lot.category = body.category.strip() or "Other"
    if body.status is not None:
        lot.status = body.status.strip() or "ACTIVE"
    if body.currency is not None:
        lot.currency = body.currency.strip() or "РУБ"
    if body.current_price is not None:
        lot.current_price = float(body.current_price)
    if body.bids_count is not None:
        lot.bids_count = int(body.bids_count)
    if body.ends_at_iso is not None:
        lot.ends_at_iso = body.ends_at_iso
    if body.images is not None:
        lot.images = list(body.images)

    await db.commit()
    await db.refresh(lot)

    return LotOut.model_validate(lot)


@router.post("/{lot_id}/force-end", response_model=LotOut)
async def admin_force_end_in(
    lot_id: str,
    seconds: int = Query(default=10, ge=1, le=3600),
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
):
    """
    Принудительно “подвинуть” время окончания аукциона на now + seconds.
    По умолчанию: 10 секунд.
    """
    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    if lot.status == "ENDED" or _is_ended(lot):
        # Не даём “реанимировать” завершённые лоты этой кнопкой
        raise HTTPException(status_code=400, detail="Auction already ended")

    new_end = datetime.now(timezone.utc) + timedelta(seconds=int(seconds))
    lot.ends_at_iso = new_end.isoformat().replace("+00:00", "Z")

    await db.commit()
    await db.refresh(lot)

    return LotOut.model_validate(lot)


@router.delete("/{lot_id}")
async def admin_delete_lot(
    lot_id: str,
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
):
    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    await db.execute(delete(Bid).where(Bid.lot_id == lot_id))
    await db.delete(lot)
    await db.commit()

    uploads_dir = _static_root() / "uploads" / "lots" / lot_id
    if uploads_dir.exists() and uploads_dir.is_dir():
        try:
            for p in uploads_dir.glob("*"):
                if p.is_file():
                    p.unlink(missing_ok=True)
            uploads_dir.rmdir()
        except Exception:
            pass

    return {"ok": True}


@router.post("/{lot_id}/images", response_model=LotOut)
async def admin_upload_lot_image(
    lot_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
):
    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    ctype = (file.content_type or "").lower()
    if ctype and not (ctype.startswith("image/") or ctype in {"application/octet-stream"}):
        raise HTTPException(status_code=400, detail="File must be an image")

    static_root = _static_root()
    uploads_dir = static_root / "uploads" / "lots" / lot_id
    uploads_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        suffix = ".bin"

    fname = f"{uuid.uuid4().hex}{suffix}"
    dst = uploads_dir / fname

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file")

    dst.write_bytes(raw)

    url = f"/static/uploads/lots/{lot_id}/{fname}"

    current = list(lot.images or [])
    if url not in current:
        current.append(url)
    lot.images = current

    await db.commit()
    await db.refresh(lot)

    return LotOut.model_validate(lot)


@router.delete("/{lot_id}/images", response_model=LotOut)
async def admin_remove_lot_image(
    lot_id: str,
    url: str = Query(...),
    db: AsyncSession = Depends(get_db),
    _: TokenUser = Depends(require_admin),
):
    res = await db.execute(select(Lot).where(Lot.id == lot_id))
    lot = res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    cur = list(lot.images or [])
    if url in cur:
        cur = [x for x in cur if x != url]
        lot.images = cur

        if url.startswith("/static/uploads/lots/"):
            parts = url.split("/")
            if len(parts) >= 6:
                fname = parts[-1]
                path = _static_root() / "uploads" / "lots" / lot_id / fname
                try:
                    if path.exists() and path.is_file():
                        path.unlink(missing_ok=True)
                except Exception:
                    pass

        await db.commit()
        await db.refresh(lot)

    return LotOut.model_validate(lot)
