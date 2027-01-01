"""Layanan pembuatan jurnal akuntansi otomatis untuk siklus transaksi bisnis.

Alur pencatatan 2 tahap:
1. Pembuatan PO Supplier (Marketing) -> Debit Persediaan BBM, Kredit Hutang Usaha
   Rilis Dana PO Supplier (Admin)    -> Debit Hutang Usaha, Kredit Kas Besar
2. Pembuatan PO Transportir (Ops)    -> Debit Beban Transportasi, Kredit Hutang Usaha
   Lunas Ongkir DO (Finance/Admin)   -> Debit Hutang Usaha, Kredit Kas Besar
3. Pembuatan Invoice (Finance)       -> Debit Piutang Usaha, Kredit Pendapatan Penjualan BBM
   Pelunasan Tagihan (Finance)       -> Debit Kas Besar, Kredit Piutang Usaha
"""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.accounting import Account, JournalEntry, JournalLine

if TYPE_CHECKING:
    from app.models.delivery_order import DeliveryOrder
    from app.models.invoice import Invoice
    from app.models.po_transportir import PoTransportir
    from app.models.purchase_order import PurchaseOrder

WITA = ZoneInfo("Asia/Makassar")

# Kode akun standar (selaras dengan app.db.seed.ACCOUNT_GROUPS)
ACC_KAS_BESAR = "1-1000"
ACC_PIUTANG_USAHA = "1-1200"
ACC_PERSEDIAAN_BBM = "1-1300"
ACC_HUTANG_USAHA = "2-1000"
ACC_PENDAPATAN_BBM = "4-1000"
ACC_BEBAN_TRANSPORT = "5-1010"

STANDARD_ACCOUNTS: dict[str, tuple[str, str, str]] = {
    ACC_KAS_BESAR: ("Kas Besar", "asset", "Kas tunai di kantor"),
    ACC_PIUTANG_USAHA: ("Piutang Usaha", "asset", "Piutang dari pelanggan"),
    ACC_PERSEDIAAN_BBM: ("Persediaan BBM", "asset", "Persediaan bahan bakar minyak"),
    ACC_HUTANG_USAHA: ("Hutang Usaha", "liability", "Hutang kepada supplier"),
    ACC_PENDAPATAN_BBM: ("Pendapatan Penjualan BBM", "revenue", "Pendapatan dari penjualan BBM"),
    ACC_BEBAN_TRANSPORT: ("Beban Transportasi", "expense", "Beban transportasi & ongkir"),
}

SRC_PO_SUPPLIER_CREATE = "po_supplier_create"
SRC_PO_SUPPLIER_RELEASE = "po_supplier_release"
SRC_PO_TRANSPORTIR_CREATE = "po_transportir_create"
SRC_DO_LUNAS_ONGKIR = "do_lunas_ongkir"
SRC_INVOICE_CREATE = "invoice_create"
SRC_INVOICE_PAID = "invoice_paid"


def parse_doc_date(date_str: str | None) -> date:
    """Parse tanggal dokumen (YYYY-MM-DD), fallback ke tanggal hari ini (WITA)."""
    if date_str:
        try:
            return date.fromisoformat(str(date_str).strip()[:10])
        except ValueError:
            pass
    return datetime.now(WITA).date()


async def get_or_create_account(db: AsyncSession, code: str) -> Account:
    """Ambil akun berdasarkan kode COA; buat otomatis jika belum tersedia."""
    result = await db.execute(select(Account).where(Account.code == code))
    account = result.scalar_one_or_none()
    if account:
        return account
    if code not in STANDARD_ACCOUNTS:
        raise ValueError(f"Kode akun standar tidak dikenal: {code}")
    name, acc_type, description = STANDARD_ACCOUNTS[code]
    account = Account(
        code=code,
        name=name,
        type=acc_type,
        description=description,
        is_active=True,
    )
    db.add(account)
    await db.flush()
    return account


async def next_entry_number(db: AsyncSession, entry_date: date) -> str:
    """Generate nomor jurnal berurutan per bulan (JRM-YYYYMM-NNNN)."""
    month = f"{entry_date.year:04d}{entry_date.month:02d}"
    prefix = f"JRM-{month}"
    result = await db.execute(
        select(func.max(JournalEntry.entry_number)).where(
            JournalEntry.entry_number.like(f"{prefix}-%")
        )
    )
    last = result.scalar()
    seq = 1
    if last:
        try:
            seq = int(last.rsplit("-", 1)[-1]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}-{seq:04d}"


async def upsert_auto_journal(
    db: AsyncSession,
    *,
    source_type: str,
    source_id: str,
    entry_date: date,
    description: str,
    reference: str | None,
    debit_code: str,
    credit_code: str,
    amount: float,
) -> JournalEntry | None:
    """Buat atau perbarui jurnal otomatis 2 baris berdasarkan (source_type, source_id)."""
    clean_amount = round(float(amount or 0), 2)
    existing_res = await db.execute(
        select(JournalEntry).where(
            JournalEntry.source_type == source_type,
            JournalEntry.source_id == source_id,
        )
    )
    existing = existing_res.scalar_one_or_none()

    if clean_amount <= 0:
        if existing:
            await db.delete(existing)
            await db.flush()
        return None

    debit_acc = await get_or_create_account(db, debit_code)
    credit_acc = await get_or_create_account(db, credit_code)
    desc = description[:255]
    ref = reference[:100] if reference else None

    if existing:
        existing.entry_date = entry_date
        existing.description = desc
        existing.reference = ref
        old_lines = (
            await db.execute(
                select(JournalLine).where(JournalLine.journal_entry_id == existing.id)
            )
        ).scalars().all()
        for old_line in old_lines:
            await db.delete(old_line)
        await db.flush()
        entry = existing
    else:
        entry = JournalEntry(
            entry_number=await next_entry_number(db, entry_date),
            entry_date=entry_date,
            description=desc,
            reference=ref,
            status="posted",
            source_type=source_type,
            source_id=source_id,
        )
        db.add(entry)
        await db.flush()

    db.add(JournalLine(
        journal_entry_id=entry.id,
        account_id=debit_acc.id,
        description=desc,
        debit=clean_amount,
        credit=0,
    ))
    db.add(JournalLine(
        journal_entry_id=entry.id,
        account_id=credit_acc.id,
        description=desc,
        debit=0,
        credit=clean_amount,
    ))
    await db.flush()
    return entry


async def delete_auto_journals(
    db: AsyncSession,
    *,
    source_id: str,
    source_types: list[str] | None = None,
) -> None:
    """Hapus jurnal otomatis milik dokumen tertentu."""
    stmt = select(JournalEntry).where(JournalEntry.source_id == source_id)
    if source_types:
        stmt = stmt.where(JournalEntry.source_type.in_(source_types))
    entries = (await db.execute(stmt)).scalars().all()
    for entry in entries:
        await db.delete(entry)
    if entries:
        await db.flush()


async def record_po_supplier_created(
    db: AsyncSession, po: PurchaseOrder, supplier_name: str = ""
) -> JournalEntry | None:
    """Catat hutang usaha saat PO supplier dibuat (Debit Persediaan BBM, Kredit Hutang Usaha)."""
    if po.type != "supplier":
        return None
    party = f" ({supplier_name})" if supplier_name else ""
    return await upsert_auto_journal(
        db,
        source_type=SRC_PO_SUPPLIER_CREATE,
        source_id=po.id,
        entry_date=parse_doc_date(po.date),
        description=f"Pembelian BBM - PO Supplier {po.po_number}{party}",
        reference=po.po_number,
        debit_code=ACC_PERSEDIAAN_BBM,
        credit_code=ACC_HUTANG_USAHA,
        amount=po.total,
    )


async def record_po_supplier_released(
    db: AsyncSession,
    po: PurchaseOrder,
    supplier_name: str = "",
    entry_date: date | None = None,
) -> JournalEntry | None:
    """Catat pembayaran PO supplier saat rilis dana (Debit Hutang Usaha, Kredit Kas Besar)."""
    if po.type != "supplier":
        return None
    party = f" ({supplier_name})" if supplier_name else ""
    return await upsert_auto_journal(
        db,
        source_type=SRC_PO_SUPPLIER_RELEASE,
        source_id=po.id,
        entry_date=entry_date or datetime.now(WITA).date(),
        description=f"Rilis Dana PO Supplier {po.po_number}{party}",
        reference=po.po_number,
        debit_code=ACC_HUTANG_USAHA,
        credit_code=ACC_KAS_BESAR,
        amount=po.total,
    )


async def record_po_transportir_created(
    db: AsyncSession, pt: PoTransportir
) -> JournalEntry | None:
    """Catat biaya & hutang usaha saat PO Transportir dibuat."""
    party = f" ({pt.receiver})" if pt.receiver else ""
    return await upsert_auto_journal(
        db,
        source_type=SRC_PO_TRANSPORTIR_CREATE,
        source_id=pt.id,
        entry_date=parse_doc_date(pt.date),
        description=f"Biaya Transportir - PO {pt.po_number}{party}",
        reference=pt.po_number,
        debit_code=ACC_BEBAN_TRANSPORT,
        credit_code=ACC_HUTANG_USAHA,
        amount=pt.total,
    )


async def compute_do_ongkir_amount(
    db: AsyncSession, do: DeliveryOrder, pt: PoTransportir
) -> float:
    """Hitung nominal pelunasan ongkir untuk satu DO berdasarkan PO Transportir terkait."""
    from app.models.delivery_order import DeliveryOrder as DeliveryOrderModel

    if (pt.total or 0) <= 0:
        return 0.0

    other_do_ids = (
        await db.execute(
            select(DeliveryOrderModel.id).where(
                DeliveryOrderModel.id_po_transportir == pt.id,
                DeliveryOrderModel.id != do.id,
            )
        )
    ).scalars().all()

    already_paid = 0.0
    if other_do_ids:
        paid_res = await db.execute(
            select(func.coalesce(func.sum(JournalLine.credit), 0.0))
            .join(JournalEntry, JournalLine.journal_entry_id == JournalEntry.id)
            .where(
                JournalEntry.source_type == SRC_DO_LUNAS_ONGKIR,
                JournalEntry.source_id.in_(other_do_ids),
            )
        )
        already_paid = float(paid_res.scalar() or 0.0)

    remaining = round(max(0.0, float(pt.total) - already_paid), 2)
    if remaining <= 0:
        return 0.0

    try:
        do_details = json.loads(do.details) if do.details else {}
    except (TypeError, json.JSONDecodeError):
        do_details = {}
    try:
        pt_details = json.loads(pt.details) if pt.details else {}
    except (TypeError, json.JSONDecodeError):
        pt_details = {}

    selected_products = do_details.get("selectedProducts") or []
    pt_products = pt_details.get("products") or []
    if isinstance(selected_products, list) and selected_products and isinstance(pt_products, list) and pt_products:
        pt_sub = sum(float(p.get("totalPrice") or 0) for p in pt_products if isinstance(p, dict))
        delivered_names = {
            (it.get("name") or "").strip().lower()
            for it in selected_products
            if isinstance(it, dict) and (it.get("name") or "").strip()
        }
        matched_sub = sum(
            float(p.get("totalPrice") or 0)
            for p in pt_products
            if isinstance(p, dict) and (p.get("name") or "").strip().lower() in delivered_names
        )
        if pt_sub > 0 and matched_sub > 0:
            portion = round(float(pt.total) * (matched_sub / pt_sub), 2)
            return min(portion, remaining)

    return remaining


async def record_do_lunas_ongkir(
    db: AsyncSession,
    do: DeliveryOrder,
    pt: PoTransportir,
    entry_date: date | None = None,
) -> JournalEntry | None:
    """Catat pelunasan ongkir DO terhadap PO Transportir (Debit Hutang Usaha, Kredit Kas Besar)."""
    amount = await compute_do_ongkir_amount(db, do, pt)
    if amount <= 0:
        return None
    return await upsert_auto_journal(
        db,
        source_type=SRC_DO_LUNAS_ONGKIR,
        source_id=do.id,
        entry_date=entry_date or datetime.now(WITA).date(),
        description=f"Pelunasan Ongkir DO {do.do_number} - PO {pt.po_number}",
        reference=pt.po_number,
        debit_code=ACC_HUTANG_USAHA,
        credit_code=ACC_KAS_BESAR,
        amount=amount,
    )


def _invoice_date(inv: Invoice) -> date:
    if inv.details:
        try:
            details = json.loads(inv.details)
            inv_date = (details.get("invoiceInformation") or {}).get("invoiceDate")
            if inv_date:
                return parse_doc_date(inv_date)
        except (TypeError, json.JSONDecodeError):
            pass
    return datetime.now(WITA).date()


async def record_invoice_created(
    db: AsyncSession, inv: Invoice, customer_name: str = ""
) -> JournalEntry | None:
    """Catat piutang usaha & pendapatan saat invoice dibuat."""
    party = f" ({customer_name})" if customer_name else ""
    inv_date = _invoice_date(inv)
    entry = await upsert_auto_journal(
        db,
        source_type=SRC_INVOICE_CREATE,
        source_id=inv.id,
        entry_date=inv_date,
        description=f"Penagihan Invoice {inv.invoice_number}{party}",
        reference=inv.invoice_number,
        debit_code=ACC_PIUTANG_USAHA,
        credit_code=ACC_PENDAPATAN_BBM,
        amount=inv.grand_total,
    )
    if inv.invoice_status == "paid":
        await record_invoice_paid(db, inv, customer_name, entry_date=inv_date)
    return entry


async def record_invoice_paid(
    db: AsyncSession,
    inv: Invoice,
    customer_name: str = "",
    entry_date: date | None = None,
) -> JournalEntry | None:
    """Catat pelunasan invoice (Debit Kas Besar, Kredit Piutang Usaha)."""
    party = f" ({customer_name})" if customer_name else ""
    return await upsert_auto_journal(
        db,
        source_type=SRC_INVOICE_PAID,
        source_id=inv.id,
        entry_date=entry_date or datetime.now(WITA).date(),
        description=f"Pelunasan Invoice {inv.invoice_number}{party}",
        reference=inv.invoice_number,
        debit_code=ACC_KAS_BESAR,
        credit_code=ACC_PIUTANG_USAHA,
        amount=inv.grand_total,
    )
