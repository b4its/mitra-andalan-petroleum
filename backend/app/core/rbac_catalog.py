"""Katalog terpusat Role, Modul, Fitur, dan Aksi untuk RBAC.

Menjadi single source of truth bagi backend enforcement dan halaman
administrasi RBAC di frontend (/admin/rbac).
"""

from __future__ import annotations

from typing import TypedDict


class RbacNavItem(TypedDict):
    label: str
    to: str
    icon: str


class RbacFeatureDef(TypedDict):
    key: str
    module: str
    label: str
    description: str
    routes: list[str]
    actions: list[str]
    default_roles: dict[str, list[str]]
    admin_only: bool
    nav_items: list[RbacNavItem]


RBAC_ROLES = [
    {
        "key": "finance",
        "label": "Finance",
        "description": "Mengelola invoice customer, verifikasi rilis dana DO, dan laporan keuangan.",
        "color": "success",
        "locked": False,
    },
    {
        "key": "accounting",
        "label": "Accounting",
        "description": "Mengelola bagan akun, jurnal umum, buku besar, kas harian, dan laporan akuntansi.",
        "color": "primary",
        "locked": False,
    },
    {
        "key": "marketing",
        "label": "Marketing",
        "description": "Mengelola surat penawaran harga, PO customer, PO supplier, dan harga BBM/transport.",
        "color": "info",
        "locked": False,
    },
    {
        "key": "operations",
        "label": "Operations",
        "description": "Mengelola Delivery Order (DO), upload DO kembali, dan PO Transportir.",
        "color": "warning",
        "locked": False,
    },
    {
        "key": "admin",
        "label": "Admin",
        "description": "Administrator sistem dengan akses penuh ke seluruh fitur & pengaturan RBAC.",
        "color": "error",
        "locked": True,
    },
]

VALID_ROLE_KEYS: tuple[str, ...] = tuple(r["key"] for r in RBAC_ROLES)

RBAC_ACTIONS = [
    {"key": "view", "label": "Lihat", "description": "Melihat halaman, daftar, dan detail data"},
    {"key": "create", "label": "Buat", "description": "Membuat data baru atau mengunggah dokumen"},
    {"key": "update", "label": "Ubah", "description": "Mengubah data atau memperbarui status"},
    {"key": "delete", "label": "Hapus", "description": "Menghapus data dari sistem"},
    {"key": "approve", "label": "Setujui / Rilis", "description": "Verifikasi rilis dana, pelunasan, atau otorisasi"},
    {"key": "export", "label": "Cetak / Export", "description": "Mencetak PDF atau mengekspor data Excel/SQL"},
]

VALID_ACTION_KEYS: set[str] = {a["key"] for a in RBAC_ACTIONS}

RBAC_MODULES = [
    {"key": "marketing", "label": "Marketing", "icon": "i-lucide-flag-triangle-right", "description": "Penawaran harga, PO Customer/Supplier, dan manajemen harga"},
    {"key": "operations", "label": "Operations", "icon": "i-lucide-truck", "description": "Delivery Order, pengembalian dokumen, dan PO Transportir"},
    {"key": "finance", "label": "Finance", "icon": "i-lucide-receipt-text", "description": "Invoice customer, verifikasi DO finance, dan laporan keuangan"},
    {"key": "accounting", "label": "Accounting", "icon": "i-lucide-book-open", "description": "Bagan akun, jurnal umum, buku besar, analisis, dan laporan akuntansi"},
    {"key": "master", "label": "Master Data", "icon": "i-lucide-database", "description": "Master data Customer, Supplier, dan Perusahaan"},
    {"key": "admin", "label": "Administrasi & Sistem", "icon": "i-lucide-shield-check", "description": "Monitoring lintas modul, rilis dana admin, pengguna, aktivitas, database, dan RBAC"},
]


def _all_actions(actions: list[str]) -> list[str]:
    return list(actions)


RBAC_FEATURES: list[RbacFeatureDef] = [
    # ── Marketing ─────────────────────────────────────────────
    {
        "key": "marketing.dashboard",
        "module": "marketing",
        "label": "Dashboard Marketing",
        "description": "Ringkasan statistik, grafik penjualan, dan aktivitas marketing.",
        "routes": ["/marketing"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"], "marketing": ["view"]},
        "admin_only": False,
        "nav_items": [{"label": "Beranda Marketing", "to": "/marketing", "icon": "i-lucide-house"}],
    },
    {
        "key": "marketing.offering_letters",
        "module": "marketing",
        "label": "Surat Penawaran Customer",
        "description": "Membuat, merevisi, menghapus, dan mencetak PDF surat penawaran harga.",
        "routes": [
            "/marketing/customer",
            "/marketing/customer/penawaran",
            "/marketing/detail/surat-penawaran-",
            "/marketing/detail/revisi-surat-penawaran-",
        ],
        "actions": ["view", "create", "update", "delete", "export"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete", "export"],
            "marketing": ["view", "create", "update", "delete", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Rekap Customer Marketing", "to": "/marketing/customer", "icon": "i-lucide-users"},
            {"label": "Surat Penawaran Customer", "to": "/marketing/customer/penawaran", "icon": "i-lucide-file-text"},
        ],
    },
    {
        "key": "marketing.purchase_orders_customer",
        "module": "marketing",
        "label": "Purchase Order Customer",
        "description": "Unggah dokumen PO dari customer dan kelola statusnya.",
        "routes": ["/marketing/customer/po"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete"],
            "marketing": ["view", "create", "update", "delete"],
        },
        "admin_only": False,
        "nav_items": [{"label": "PO Customer", "to": "/marketing/customer/po", "icon": "i-lucide-file-check"}],
    },
    {
        "key": "marketing.purchase_orders_supplier",
        "module": "marketing",
        "label": "Purchase Order Supplier",
        "description": "Membuat, mengubah, menghapus, dan mencetak PDF PO ke supplier BBM.",
        "routes": [
            "/marketing/supplier",
            "/marketing/supplier/po",
            "/marketing/detail-supplier/po-supplier-",
        ],
        "actions": ["view", "create", "update", "delete", "export"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete", "export"],
            "marketing": ["view", "create", "update", "delete", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Rekap Supplier Marketing", "to": "/marketing/supplier", "icon": "i-lucide-truck"},
            {"label": "PO Supplier", "to": "/marketing/supplier/po", "icon": "i-lucide-clipboard-list"},
        ],
    },
    {
        "key": "marketing.prices",
        "module": "marketing",
        "label": "Manajemen Harga Solar & Pengiriman",
        "description": "Kelola histori dan input harga solar serta biaya pengiriman.",
        "routes": ["/marketing/harga", "/marketing/harga/solar", "/marketing/harga/pengiriman"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete"],
            "marketing": ["view", "create", "update", "delete"],
        },
        "admin_only": False,
        "nav_items": [{"label": "Manajemen Harga", "to": "/marketing/harga", "icon": "i-lucide-tag"}],
    },

    # ── Operations ────────────────────────────────────────────
    {
        "key": "operations.dashboard",
        "module": "operations",
        "label": "Dashboard Operations",
        "description": "Ringkasan statistik pengiriman dan operasional armada.",
        "routes": ["/operations"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"], "operations": ["view"]},
        "admin_only": False,
        "nav_items": [{"label": "Beranda Operations", "to": "/operations", "icon": "i-lucide-house"}],
    },
    {
        "key": "operations.delivery_orders",
        "module": "operations",
        "label": "Delivery Order (DO)",
        "description": "Pembuatan, rekap, pembaruan status pengiriman, dan cetak PDF Delivery Order.",
        "routes": [
            "/operations/delivery-order",
            "/operations/rekap",
            "/operations/detail/delivery-order-",
        ],
        "actions": ["view", "create", "update", "delete", "export"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete", "export"],
            "operations": ["view", "create", "update", "delete", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Pembuatan DO", "to": "/operations/delivery-order", "icon": "i-lucide-truck"},
            {"label": "Data Delivery Order", "to": "/operations/rekap", "icon": "i-lucide-clipboard-check"},
        ],
    },
    {
        "key": "operations.delivery_order_returned",
        "module": "operations",
        "label": "Upload DO Kembali",
        "description": "Unggah bukti/dokumen Delivery Order yang telah kembali dari lapangan.",
        "routes": ["/operations/delivery-order-returned"],
        "actions": ["view", "create"],
        "default_roles": {
            "admin": ["view", "create"],
            "operations": ["view", "create"],
        },
        "admin_only": False,
        "nav_items": [{"label": "Upload DO Kembali", "to": "/operations/delivery-order-returned", "icon": "i-lucide-upload"}],
    },
    {
        "key": "operations.po_transportir",
        "module": "operations",
        "label": "PO Transportir",
        "description": "Pembuatan, rekap, pengelolaan, dan cetak PDF PO Transportir.",
        "routes": [
            "/operations/po-transportir",
            "/operations/rekap-po-transportir",
            "/operations/detail-transport/po-transportir-",
        ],
        "actions": ["view", "create", "update", "delete", "export"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete", "export"],
            "operations": ["view", "create", "update", "delete", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Pembuatan PO Transportir", "to": "/operations/po-transportir", "icon": "i-lucide-warehouse"},
            {"label": "Data PO Transportir", "to": "/operations/rekap-po-transportir", "icon": "i-lucide-file-spreadsheet"},
        ],
    },

    # ── Finance ───────────────────────────────────────────────
    {
        "key": "finance.dashboard",
        "module": "finance",
        "label": "Dashboard Finance",
        "description": "Ringkasan statistik penagihan, invoice, dan metrik keuangan finance.",
        "routes": ["/finance"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"], "finance": ["view"]},
        "admin_only": False,
        "nav_items": [{"label": "Beranda Finance", "to": "/finance", "icon": "i-lucide-house"}],
    },
    {
        "key": "finance.delivery_orders",
        "module": "finance",
        "label": "Data Delivery Order (Finance)",
        "description": "Melihat daftar/detail DO dan menyetujui rilis dana atau pelunasan ongkir.",
        "routes": ["/finance/do", "/finance/detail-operations/delivery-order-"],
        "actions": ["view", "approve"],
        "default_roles": {
            "admin": ["view", "approve"],
            "finance": ["view", "approve"],
        },
        "admin_only": False,
        "nav_items": [{"label": "DO Finance", "to": "/finance/do", "icon": "i-lucide-truck"}],
    },
    {
        "key": "finance.invoices",
        "module": "finance",
        "label": "Manajemen Invoice Customer",
        "description": "Membuat, mengubah status bayar, menghapus, dan mencetak PDF invoice customer.",
        "routes": [
            "/finance/invoice",
            "/finance/invoice/pembuatan-invoice",
            "/finance/invoice/data-invoice-customer",
            "/finance/detail/invoice-",
        ],
        "actions": ["view", "create", "update", "delete", "export"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete", "export"],
            "finance": ["view", "create", "update", "delete", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Pembuatan Invoice", "to": "/finance/invoice/pembuatan-invoice", "icon": "i-lucide-receipt"},
            {"label": "Data Invoice Customer", "to": "/finance/invoice/data-invoice-customer", "icon": "i-lucide-file-text"},
        ],
    },
    {
        "key": "finance.financial_reports",
        "module": "finance",
        "label": "Laporan Keuangan (Finance)",
        "description": "Melihat ringkasan laporan keuangan dan ekspor CSV/PDF dari modul finance.",
        "routes": ["/finance/laporan-keuangan"],
        "actions": ["view", "export"],
        "default_roles": {
            "admin": ["view", "export"],
            "finance": ["view", "export"],
        },
        "admin_only": False,
        "nav_items": [{"label": "Laporan Keuangan (Finance)", "to": "/finance/laporan-keuangan", "icon": "i-lucide-file-bar-chart"}],
    },

    # ── Accounting ────────────────────────────────────────────
    {
        "key": "accounting.dashboard",
        "module": "accounting",
        "label": "Dashboard Accounting",
        "description": "Ringkasan posisi keuangan, saldo kas, laba rugi, dan neraca.",
        "routes": ["/accounting"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"], "accounting": ["view"]},
        "admin_only": False,
        "nav_items": [{"label": "Dashboard Accounting", "to": "/accounting", "icon": "i-lucide-house"}],
    },
    {
        "key": "accounting.accounts",
        "module": "accounting",
        "label": "Bagan Akun (Chart of Accounts)",
        "description": "Mengelola daftar akun akuntansi (aset, liabilitas, ekuitas, pendapatan, beban).",
        "routes": ["/accounting/akun"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete"],
            "accounting": ["view", "create", "update", "delete"],
        },
        "admin_only": False,
        "nav_items": [{"label": "Bagan Akun (COA)", "to": "/accounting/akun", "icon": "i-lucide-list-tree"}],
    },
    {
        "key": "accounting.journals",
        "module": "accounting",
        "label": "Jurnal Umum",
        "description": "Mencatat, mengubah, dan menghapus entri jurnal umum akuntansi.",
        "routes": ["/accounting/jurnal-umum"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete"],
            "accounting": ["view", "create", "update", "delete"],
        },
        "admin_only": False,
        "nav_items": [{"label": "Jurnal Umum", "to": "/accounting/jurnal-umum", "icon": "i-lucide-book-open"}],
    },
    {
        "key": "accounting.ledger",
        "module": "accounting",
        "label": "Buku Besar & Kas Harian",
        "description": "Melihat mutasi buku besar seluruh akun, kas harian, dan ekspor laporan.",
        "routes": ["/accounting/buku-besar", "/accounting/kas-harian"],
        "actions": ["view", "export"],
        "default_roles": {
            "admin": ["view", "export"],
            "accounting": ["view", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Buku Besar", "to": "/accounting/buku-besar", "icon": "i-lucide-book-copy"},
            {"label": "Kas Harian", "to": "/accounting/kas-harian", "icon": "i-lucide-wallet"},
        ],
    },
    {
        "key": "accounting.cashflow_analysis",
        "module": "accounting",
        "label": "Pemasukan, Pengeluaran & Bunga Bank",
        "description": "Analisis transaksi pemasukan, pengeluaran, dan rekap bunga bank.",
        "routes": ["/accounting/pemasukan", "/accounting/pengeluaran", "/accounting/rekap-bunga-bank"],
        "actions": ["view", "create", "update", "delete", "export"],
        "default_roles": {
            "admin": ["view", "create", "update", "delete", "export"],
            "accounting": ["view", "create", "update", "delete", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Pemasukan", "to": "/accounting/pemasukan", "icon": "i-lucide-trending-up"},
            {"label": "Pengeluaran", "to": "/accounting/pengeluaran", "icon": "i-lucide-trending-down"},
            {"label": "Rekap Bunga Bank", "to": "/accounting/rekap-bunga-bank", "icon": "i-lucide-percent"},
        ],
    },
    {
        "key": "accounting.reports",
        "module": "accounting",
        "label": "Laporan Keuangan & Monitoring",
        "description": "Laporan lengkap, laba rugi, neraca, neraca saldo, cashflow, biaya, dan monitoring.",
        "routes": [
            "/accounting/laporan-lengkap",
            "/accounting/laba-rugi",
            "/accounting/neraca",
            "/accounting/neraca-saldo",
            "/accounting/rekap-cashflow",
            "/accounting/rekap-biaya",
            "/accounting/rekap-monitoring",
        ],
        "actions": ["view", "export"],
        "default_roles": {
            "admin": ["view", "export"],
            "accounting": ["view", "export"],
        },
        "admin_only": False,
        "nav_items": [
            {"label": "Laporan Lengkap", "to": "/accounting/laporan-lengkap", "icon": "i-lucide-files"},
            {"label": "Laba Rugi", "to": "/accounting/laba-rugi", "icon": "i-lucide-trending-up"},
            {"label": "Neraca", "to": "/accounting/neraca", "icon": "i-lucide-scale"},
            {"label": "Neraca Saldo", "to": "/accounting/neraca-saldo", "icon": "i-lucide-list-checks"},
            {"label": "Rekap Cashflow", "to": "/accounting/rekap-cashflow", "icon": "i-lucide-arrow-left-right"},
            {"label": "Rekap Biaya", "to": "/accounting/rekap-biaya", "icon": "i-lucide-receipt"},
            {"label": "Rekap Monitoring", "to": "/accounting/rekap-monitoring", "icon": "i-lucide-monitor"},
        ],
    },
    {
        "key": "accounting.notifications",
        "module": "accounting",
        "label": "Notifikasi Accounting",
        "description": "Melihat dan menandai dibaca notifikasi transaksi akuntansi.",
        "routes": ["/accounting/notifikasi"],
        "actions": ["view", "update"],
        "default_roles": {
            "admin": ["view", "update"],
            "accounting": ["view", "update"],
        },
        "admin_only": False,
        "nav_items": [{"label": "Notifikasi Accounting", "to": "/accounting/notifikasi", "icon": "i-lucide-bell"}],
    },

    # ── Master Data ───────────────────────────────────────────
    {
        "key": "master.customers",
        "module": "master",
        "label": "Master Data Customer",
        "description": "Kelola daftar customer, NPWP, alamat, dan kontak penanggung jawab.",
        "routes": ["/admin/customers"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {"admin": ["view", "create", "update", "delete"]},
        "admin_only": False,
        "nav_items": [{"label": "Master Customer", "to": "/admin/customers", "icon": "i-lucide-users"}],
    },
    {
        "key": "master.suppliers",
        "module": "master",
        "label": "Master Data Supplier",
        "description": "Kelola daftar supplier, NPWP, nama bank, dan nomor rekening pembayaran.",
        "routes": ["/admin/suppliers"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {"admin": ["view", "create", "update", "delete"]},
        "admin_only": False,
        "nav_items": [{"label": "Master Supplier", "to": "/admin/suppliers", "icon": "i-lucide-factory"}],
    },
    {
        "key": "master.companies",
        "module": "master",
        "label": "Master Data Perusahaan",
        "description": "Kelola profil perusahaan internal (kop surat, alamat, rekening).",
        "routes": ["/admin/companies"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {"admin": ["view", "create", "update", "delete"]},
        "admin_only": False,
        "nav_items": [{"label": "Master Perusahaan", "to": "/admin/companies", "icon": "i-lucide-building-2"}],
    },

    # ── Administrasi & Sistem ─────────────────────────────────
    {
        "key": "admin.dashboard",
        "module": "admin",
        "label": "Dashboard Admin (Overview Sistem)",
        "description": "Ringkasan analitik seluruh modul, grafik tren, dan monitoring eksekutif.",
        "routes": ["/admin"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"]},
        "admin_only": False,
        "nav_items": [{"label": "Overview Sistem (Admin)", "to": "/admin", "icon": "i-lucide-house"}],
    },
    {
        "key": "admin.rekap_modules",
        "module": "admin",
        "label": "Rekap Lintas Modul (Admin)",
        "description": "Halaman rekap keseluruhan Marketing, Operations, Finance, dan Accounting.",
        "routes": ["/admin/marketing", "/admin/operations", "/admin/finance", "/admin/accounting"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"]},
        "admin_only": False,
        "nav_items": [
            {"label": "Rekap Marketing (Admin)", "to": "/admin/marketing", "icon": "i-lucide-bar-chart-2"},
            {"label": "Rekap Operations (Admin)", "to": "/admin/operations", "icon": "i-lucide-truck"},
            {"label": "Rekap Finance (Admin)", "to": "/admin/finance", "icon": "i-lucide-receipt-text"},
            {"label": "Rekap Accounting (Admin)", "to": "/admin/accounting", "icon": "i-lucide-book-open"},
        ],
    },
    {
        "key": "admin.po_supplier_release",
        "module": "admin",
        "label": "Rilis Dana PO Supplier",
        "description": "Memantau PO Supplier dan melakukan otorisasi rilis dana.",
        "routes": ["/admin/data-po-supplier"],
        "actions": ["view", "approve"],
        "default_roles": {"admin": ["view", "approve"]},
        "admin_only": False,
        "nav_items": [{"label": "Data PO Supplier (Rilis Dana)", "to": "/admin/data-po-supplier", "icon": "i-lucide-check-circle"}],
    },
    {
        "key": "admin.data_do",
        "module": "admin",
        "label": "Manajemen Data Delivery Order (Admin)",
        "description": "Melihat, mengubah, menghapus, dan menyetujui status Delivery Order di panel admin.",
        "routes": ["/admin/data-do"],
        "actions": ["view", "update", "delete", "approve"],
        "default_roles": {"admin": ["view", "update", "delete", "approve"]},
        "admin_only": False,
        "nav_items": [{"label": "Data Delivery Order (Admin)", "to": "/admin/data-do", "icon": "i-lucide-package-check"}],
    },
    {
        "key": "admin.users",
        "module": "admin",
        "label": "Manajemen Pengguna",
        "description": "Membuat, mengubah, menghapus akun pengguna, serta menetapkan peran dan tanda tangan.",
        "routes": ["/admin/users"],
        "actions": ["view", "create", "update", "delete"],
        "default_roles": {"admin": ["view", "create", "update", "delete"]},
        "admin_only": False,
        "nav_items": [{"label": "Manajemen Pengguna", "to": "/admin/users", "icon": "i-lucide-users"}],
    },
    {
        "key": "admin.activities",
        "module": "admin",
        "label": "Log Aktivitas Sistem",
        "description": "Audit trail seluruh aksi pengguna di semua modul.",
        "routes": ["/admin/activities"],
        "actions": ["view"],
        "default_roles": {"admin": ["view"]},
        "admin_only": False,
        "nav_items": [{"label": "Log Aktivitas", "to": "/admin/activities", "icon": "i-lucide-activity"}],
    },
    {
        "key": "admin.database",
        "module": "admin",
        "label": "Konfigurasi Database",
        "description": "Export SQL, import SQL, dan bersihkan data database.",
        "routes": ["/admin/database"],
        "actions": ["view", "create", "delete", "export"],
        "default_roles": {"admin": ["view", "create", "delete", "export"]},
        "admin_only": False,
        "nav_items": [{"label": "Konfigurasi Database", "to": "/admin/database", "icon": "i-lucide-database"}],
    },
    {
        "key": "admin.rbac",
        "module": "admin",
        "label": "Manajemen Hak Akses (RBAC)",
        "description": "Mengatur hak akses per role dan per fitur. Khusus Administrator.",
        "routes": ["/admin/rbac"],
        "actions": ["view", "update"],
        "default_roles": {"admin": ["view", "update"]},
        "admin_only": True,
        "nav_items": [{"label": "Hak Akses (RBAC)", "to": "/admin/rbac", "icon": "i-lucide-shield-check"}],
    },
]

FEATURE_BY_KEY: dict[str, RbacFeatureDef] = {f["key"]: f for f in RBAC_FEATURES}

ROLE_MODULES: dict[str, list[str]] = {
    "finance": ["finance"],
    "accounting": ["accounting"],
    "marketing": ["marketing"],
    "operations": ["operations"],
    "admin": ["admin", "master"],
}


def validate_role(role: str) -> bool:
    return role in VALID_ROLE_KEYS


def get_modules_for_role(role: str) -> list[str]:
    return list(ROLE_MODULES.get(role, []))


def get_features_for_role(
    role: str,
    include_admin_only: bool | None = None,
) -> list[RbacFeatureDef]:
    modules = set(get_modules_for_role(role))
    allow_admin_only = (role == "admin") if include_admin_only is None else include_admin_only
    return [
        feat
        for feat in RBAC_FEATURES
        if feat["module"] in modules and (allow_admin_only or not feat["admin_only"])
    ]


def is_admin_only_feature(feature_key: str) -> bool:
    feat = FEATURE_BY_KEY.get(feature_key)
    return bool(feat and feat.get("admin_only"))


def validate_feature_action(feature_key: str, action: str) -> bool:
    feat = FEATURE_BY_KEY.get(feature_key)
    if not feat:
        return False
    return action in feat["actions"]


def get_default_permissions_for_role(role: str) -> dict[str, dict[str, bool]]:
    """Kembalikan peta {feature_key: {action: bool}} sesuai default katalog."""
    result: dict[str, dict[str, bool]] = {}
    for feat in RBAC_FEATURES:
        if role == "admin":
            result[feat["key"]] = {act: True for act in feat["actions"]}
        elif feat["admin_only"]:
            result[feat["key"]] = {act: False for act in feat["actions"]}
        else:
            allowed_actions = set(feat["default_roles"].get(role, []))
            result[feat["key"]] = {act: (act in allowed_actions) for act in feat["actions"]}
    return result
