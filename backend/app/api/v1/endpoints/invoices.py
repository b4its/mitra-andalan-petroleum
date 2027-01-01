import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from app.utils.activity_logger import log_activity, actor_from_request, model_to_dict
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rbac import require_permission
from app.models.accounting import JournalEntry
from app.models.invoice import Invoice
from app.models.customer import Customer
from app.models.upload import Upload
from app.schemas.common import PaginatedResponse, MessageResponse
from app.schemas.invoice import (
    InvoiceResponse,
    InvoiceCreate,
    InvoiceUpdate,
)
from app.services.accounting_journal import (
    SRC_INVOICE_CREATE,
    SRC_INVOICE_PAID,
    delete_auto_journals,
    record_invoice_created,
    record_invoice_paid,
)

router = APIRouter()

WITA = ZoneInfo("Asia/Makassar")


def _details_to_str(details: dict[str, Any] | None) -> str | None:
    return json.dumps(details) if details else None


def _details_from_str(details: str | None) -> dict[str, Any] | None:
    return json.loads(details) if details else None


async def _get_customer_name(db, customer_id):
    if not customer_id:
        return ""
    c = await db.execute(select(Customer).where(Customer.id == customer_id))
    c_obj = c.scalar_one_or_none()
    return c_obj.name if c_obj else ""


def _to_response(inv, customer_name):
    return InvoiceResponse(
        id=inv.id, invoice_number=inv.invoice_number,
        customer_id=inv.customer_id, customer_name=customer_name,
        terms_day=inv.terms_day, grand_total=inv.grand_total,
        invoice_status=inv.invoice_status, deadline_status=inv.deadline_status,
        details=_details_from_str(inv.details),
        created_at=inv.created_at, updated_at=inv.updated_at,
    )


@router.get(
    "/invoices",
    response_model=PaginatedResponse[InvoiceResponse],
    summary="List invoices",
    description="Daftar invoice dengan pagination. Menyertakan nama customer.",
    dependencies=[Depends(require_permission(("finance.invoices", "view"), ("admin.rekap_modules", "view")))],
)
async def list_invoices(
    page: int = 1, page_size: int = 20,
    search: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db)
):
    base = select(Invoice)
    if search:
        base = base.where(or_(
            Invoice.invoice_number.ilike(f"%{search}%"),
            Invoice.invoice_status.ilike(f"%{search}%"),
            Invoice.deadline_status.ilike(f"%{search}%"),
        ))
    total_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = total_result.scalar() or 0

    stmt = base.order_by(Invoice.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    invoices = result.scalars().all()

    items = []
    for inv in invoices:
        cn = await _get_customer_name(db, inv.customer_id)
        items.append(_to_response(inv, cn))
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/invoices/{id}",
    response_model=InvoiceResponse,
    summary="Detail invoice",
    description="Detail invoice termasuk field `details` JSON.",
    dependencies=[Depends(require_permission(("finance.invoices", "view"), ("admin.rekap_modules", "view")))],
)
async def get_invoice(id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Invoice).where(Invoice.id == id))
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Tidak ditemukan")
    cn = await _get_customer_name(db, inv.customer_id)
    return _to_response(inv, cn)


@router.post(
    "/invoices",
    response_model=InvoiceResponse,
    status_code=201,
    summary="Buat invoice",
    description="Membuat invoice baru. Field `details` untuk data form frontend (products, paymentStatus, dll).",
    dependencies=[Depends(require_permission(("finance.invoices", "create")))],
)
async def create_invoice(request: Request, body: InvoiceCreate, db: AsyncSession = Depends(get_db)):
    data = body.model_dump()
    data["details"] = _details_to_str(data.pop("details", None))
    # Validasi customer_id agar FK tidak melanggar (IntegrityError 500 di MySQL)
    if data.get("customer_id"):
        c = await db.execute(select(Customer).where(Customer.id == data["customer_id"]))
        if not c.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Customer tidak ditemukan")
    inv = Invoice(**data)
    db.add(inv)
    await db.flush()
    await db.refresh(inv)
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="create",
        resource_type="invoice",
        resource_id=inv.id,
        resource_name=inv.invoice_number,
        old_data=None,
        new_data=model_to_dict(inv),
        details=f"Invoice {inv.invoice_number} berhasil dibuat"
    )
    cn = await _get_customer_name(db, inv.customer_id)
    await record_invoice_created(db, inv, cn)
    return _to_response(inv, cn)


@router.put(
    "/invoices/{id}",
    response_model=InvoiceResponse,
    summary="Update invoice",
    description="Update invoice (status, details, dll).",
    dependencies=[Depends(require_permission(("finance.invoices", "update")))],
)
async def update_invoice(request: Request, id: str, body: InvoiceUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Invoice).where(Invoice.id == id))
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Tidak ditemukan")
    old_data = model_to_dict(inv)
    old_status = inv.invoice_status
    old_total = inv.grand_total
    for key, val in body.model_dump(exclude_unset=True).items():
        if key == "details":
            val = _details_to_str(val)
        setattr(inv, key, val)
    await db.flush()
    await db.refresh(inv)
    cn = await _get_customer_name(db, inv.customer_id)
    if inv.invoice_status != "paid":
        if old_status == "paid":
            await delete_auto_journals(db, source_id=inv.id, source_types=[SRC_INVOICE_PAID])
        if old_total != inv.grand_total:
            existing_create = (
                await db.execute(
                    select(JournalEntry).where(
                        JournalEntry.source_type == SRC_INVOICE_CREATE,
                        JournalEntry.source_id == inv.id,
                    )
                )
            ).scalar_one_or_none()
            if existing_create:
                await record_invoice_created(db, inv, cn)
    elif old_status != "paid":
        await record_invoice_paid(db, inv, cn, entry_date=datetime.now(WITA).date())
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="invoice",
        resource_id=inv.id,
        resource_name=inv.invoice_number,
        old_data=old_data,
        new_data=model_to_dict(inv),
        details=f"Data invoice {inv.invoice_number} berhasil diperbarui"
    )
    return _to_response(inv, cn)


async def _delete_upload_files(uploads: list[Upload]):
    from pathlib import Path
    MEDIA_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "media"
    for u in uploads:
        fp = MEDIA_DIR / u.folder / u.stored_filename
        if fp.exists():
            fp.unlink()


@router.delete(
    "/invoices/{id}",
    response_model=MessageResponse,
    summary="Hapus invoice",
    description="Hapus invoice berdasarkan ID. Upload terkait juga ikut terhapus.",
    dependencies=[Depends(require_permission(("finance.invoices", "delete")))],
)
async def delete_invoice(request: Request, id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Invoice).where(Invoice.id == id))
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Tidak ditemukan")
    inv_name = inv.invoice_number
    old_data = model_to_dict(inv)
    upl_result = await db.execute(
        select(Upload).where(Upload.document_type == "invoice", Upload.document_id == id)
    )
    uploads = upl_result.scalars().all()
    await _delete_upload_files(uploads)
    for u in uploads:
        await db.delete(u)
    await delete_auto_journals(
        db,
        source_id=id,
        source_types=[SRC_INVOICE_CREATE, SRC_INVOICE_PAID],
    )
    await db.delete(inv)
    await db.flush()
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="delete",
        resource_type="invoice",
        resource_id=id,
        resource_name=inv_name,
        old_data=old_data,
        new_data=None,
        details=f"Invoice {inv_name} berhasil dihapus"
    )
    return MessageResponse(message="Dihapus", code=200)
