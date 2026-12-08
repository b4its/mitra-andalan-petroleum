import { spawn, type ChildProcess } from 'node:child_process'
import { createServer as createHttpServer, type Server as HttpServer } from 'node:http'
import { createServer as createNetServer } from 'node:net'
import { resolve } from 'node:path'
import { test, expect, type Page } from '@playwright/test'

interface ViewportSpec {
  name: 'desktop' | 'tablet' | 'mobile'
  width: number
  height: number
}

const VIEWPORTS: ViewportSpec[] = [
  { name: 'desktop', width: 1280, height: 800 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'mobile', width: 375, height: 812 }
]

const PROTECTED_ROUTES: string[] = [
  '/admin',
  '/admin/rbac',
  '/admin/accounting',
  '/admin/finance',
  '/admin/marketing',
  '/admin/operations',
  '/admin/database',
  '/finance',
  '/accounting',
  '/accounting/neraca',
  '/accounting/neraca-saldo',
  '/marketing',
  '/marketing/harga',
  '/operations',
  '/operations/delivery-order'
]

const ALL_ACTIONS = ['view', 'create', 'update', 'delete', 'approve', 'export'] as const

const MOCK_RBAC_CATALOG = {
  roles: [
    { key: 'admin', label: 'Administrator', description: 'Akses penuh sistem', color: 'primary', locked: true },
    { key: 'finance', label: 'Finance', description: 'Modul finance', color: 'info', locked: false },
    { key: 'accounting', label: 'Accounting', description: 'Modul accounting', color: 'success', locked: false },
    { key: 'marketing', label: 'Marketing', description: 'Modul marketing', color: 'warning', locked: false },
    { key: 'operations', label: 'Operations', description: 'Modul operations', color: 'neutral', locked: false }
  ],
  modules: [
    { key: 'admin', label: 'Admin', icon: 'i-lucide-shield', description: 'Administrasi sistem' },
    { key: 'finance', label: 'Finance', icon: 'i-lucide-receipt-text', description: 'Keuangan & invoice' },
    { key: 'accounting', label: 'Accounting', icon: 'i-lucide-book-open', description: 'Akuntansi & jurnal' },
    { key: 'marketing', label: 'Marketing', icon: 'i-lucide-flag-triangle-right', description: 'Penawaran & harga' },
    { key: 'operations', label: 'Operations', icon: 'i-lucide-truck', description: 'Pengiriman & DO' }
  ],
  actions: [
    { key: 'view', label: 'Lihat', description: 'Melihat data' },
    { key: 'create', label: 'Buat', description: 'Membuat data baru' },
    { key: 'update', label: 'Ubah', description: 'Mengubah data' },
    { key: 'delete', label: 'Hapus', description: 'Menghapus data' },
    { key: 'approve', label: 'Setujui', description: 'Menyetujui dokumen' },
    { key: 'export', label: 'Export', description: 'Mengunduh laporan' }
  ],
  features: [
    {
      key: 'admin.dashboard',
      module: 'admin',
      label: 'Dashboard Admin',
      description: 'Ringkasan sistem',
      routes: ['/admin'],
      actions: ['view'],
      admin_only: true,
      nav_items: [{ label: 'Overview Sistem', to: '/admin', icon: 'i-lucide-shield' }]
    },
    {
      key: 'admin.rekap_modules',
      module: 'admin',
      label: 'Rekap Modul',
      description: 'Rekap lintas modul',
      routes: ['/admin/marketing', '/admin/operations', '/admin/finance', '/admin/accounting'],
      actions: ['view'],
      admin_only: true,
      nav_items: []
    },
    {
      key: 'admin.database',
      module: 'admin',
      label: 'Database',
      description: 'Backup & reset database',
      routes: ['/admin/database'],
      actions: ['view', 'create', 'delete', 'export'],
      admin_only: true,
      nav_items: []
    },
    {
      key: 'finance.dashboard',
      module: 'finance',
      label: 'Dashboard Finance',
      description: 'Beranda finance',
      routes: ['/finance'],
      actions: ['view'],
      admin_only: false,
      nav_items: [{ label: 'Beranda Finance', to: '/finance', icon: 'i-lucide-house' }]
    },
    {
      key: 'accounting.dashboard',
      module: 'accounting',
      label: 'Dashboard Accounting',
      description: 'Beranda accounting',
      routes: ['/accounting'],
      actions: ['view'],
      admin_only: false,
      nav_items: [{ label: 'Dashboard Accounting', to: '/accounting', icon: 'i-lucide-house' }]
    },
    {
      key: 'accounting.reports',
      module: 'accounting',
      label: 'Laporan Keuangan',
      description: 'Neraca dan neraca saldo',
      routes: ['/accounting/neraca', '/accounting/neraca-saldo'],
      actions: ['view', 'export'],
      admin_only: false,
      nav_items: []
    },
    {
      key: 'marketing.dashboard',
      module: 'marketing',
      label: 'Dashboard Marketing',
      description: 'Beranda marketing',
      routes: ['/marketing'],
      actions: ['view'],
      admin_only: false,
      nav_items: [{ label: 'Beranda Marketing', to: '/marketing', icon: 'i-lucide-house' }]
    },
    {
      key: 'marketing.prices',
      module: 'marketing',
      label: 'Harga',
      description: 'Histori harga',
      routes: ['/marketing/harga'],
      actions: ['view', 'create'],
      admin_only: false,
      nav_items: []
    },
    {
      key: 'operations.dashboard',
      module: 'operations',
      label: 'Dashboard Operations',
      description: 'Beranda operations',
      routes: ['/operations'],
      actions: ['view'],
      admin_only: false,
      nav_items: [{ label: 'Beranda Operations', to: '/operations', icon: 'i-lucide-house' }]
    },
    {
      key: 'operations.delivery_orders',
      module: 'operations',
      label: 'Delivery Order',
      description: 'Pembuatan DO',
      routes: ['/operations/delivery-order'],
      actions: ['view', 'create', 'update'],
      admin_only: false,
      nav_items: []
    }
  ]
}

const ADMIN_PERMISSIONS: Record<string, string[]> = Object.fromEntries(
  [
    'admin.dashboard',
    'admin.rekap_modules',
    'admin.po_supplier_release',
    'admin.data_do',
    'admin.activities',
    'admin.database',
    'admin.users',
    'admin.rbac',
    'master.customers',
    'master.suppliers',
    'master.companies',
    'finance.dashboard',
    'finance.invoices',
    'accounting.dashboard',
    'accounting.reports',
    'accounting.journals',
    'accounting.ledger',
    'accounting.cashflow_analysis',
    'accounting.accounts',
    'marketing.dashboard',
    'marketing.offering_letters',
    'marketing.purchase_orders_customer',
    'marketing.purchase_orders_supplier',
    'marketing.prices',
    'operations.dashboard',
    'operations.delivery_orders',
    'operations.po_transportir',
    'operations.delivery_orders_returned'
  ].map(key => [key, [...ALL_ACTIONS]])
)

const MOCK_ADMIN_AUTH = {
  id: 'u-admin',
  email: 'admin@mapetroleum.co.id',
  name: 'Administrator Sistem',
  role: 'admin',
  token: 'mock-token-admin',
  loggedInAt: '2026-08-01T08:00:00Z',
  allowed_roles: ['admin', 'finance', 'accounting', 'marketing', 'operations'],
  permissions: ADMIN_PERMISSIONS
}

function buildApiMockPayload(pathname: string): unknown {
  if (pathname === '/api/v1/profiles/demo') {
    return [
      { id: 'u-admin', name: 'Administrator', email: 'admin@mapetroleum.co.id', role: 'admin', password: 'password123' },
      { id: 'u-fin', name: 'Finance', email: 'finance@mapetroleum.co.id', role: 'finance', password: 'password123' }
    ]
  }
  if (pathname === '/api/v1/auth/login') {
    return {
      ...MOCK_ADMIN_AUTH,
      logged_in_at: MOCK_ADMIN_AUTH.loggedInAt
    }
  }
  if (pathname === '/api/v1/rbac/me') {
    return {
      user_id: MOCK_ADMIN_AUTH.id,
      role: 'admin',
      allowed_roles: MOCK_ADMIN_AUTH.allowed_roles,
      permissions: ADMIN_PERMISSIONS,
      catalog: MOCK_RBAC_CATALOG
    }
  }
  if (pathname === '/api/v1/rbac/users') {
    return {
      catalog: MOCK_RBAC_CATALOG,
      items: [
        {
          id: 'u-admin',
          name: 'Administrator Sistem Dengan Nama Panjang Untuk Uji Flex Layout',
          email: 'admin@mapetroleum.co.id',
          role: 'admin',
          allowed_roles: ['admin'],
          locked: true,
          allowed_count: 10,
          total_count: 10
        },
        {
          id: 'u-fin',
          name: 'Staff Finance',
          email: 'finance@mapetroleum.co.id',
          role: 'finance',
          allowed_roles: ['finance'],
          locked: false,
          allowed_count: 4,
          total_count: 10
        }
      ],
      role_counts: { admin: 1, finance: 1, accounting: 0, marketing: 0, operations: 0 }
    }
  }
  if (pathname.startsWith('/api/v1/rbac/users/')) {
    return {
      user: { id: 'u-fin', name: 'Staff Finance', email: 'finance@mapetroleum.co.id', role: 'finance' },
      locked: false,
      allowed_roles: ['finance'],
      permissions: {}
    }
  }
  if (pathname === '/api/v1/notifications') {
    return [
      {
        id: 'notif-1',
        title: 'Invoice Terbit',
        message: 'Invoice 001/INV/2026 menunggu verifikasi',
        read: false,
        created_at: '2026-08-01T10:00:00Z'
      }
    ]
  }
  if (pathname === '/api/v1/stats/admin') {
    return {
      date_from: '2026-07-01',
      date_to: '2026-08-01',
      metrics: [
        { key: 'offering_letters', title: 'Surat Penawaran', value: 12, unit: 'count', description: 'Total penawaran', icon: 'i-lucide-file-text' },
        { key: 'customer_purchase_orders', title: 'PO Customer', value: 8, unit: 'count', description: 'Total PO customer', icon: 'i-lucide-shopping-bag' },
        { key: 'supplier_purchase_orders', title: 'PO Supplier', value: 5, unit: 'count', description: 'Total PO supplier', icon: 'i-lucide-factory' },
        { key: 'purchase_orders', title: 'Purchase Order', value: 8, unit: 'count', description: 'Total PO', icon: 'i-lucide-shopping-bag' },
        { key: 'delivery_orders', title: 'Delivery Order', value: 10, unit: 'count', description: 'Total DO', icon: 'i-lucide-truck' },
        { key: 'fuel_volume', title: 'Total Volume BBM', value: 25000, unit: 'volume', description: 'Total volume dikirim', icon: 'i-lucide-bar-chart-2' },
        { key: 'invoices', title: 'Invoice', value: 6, unit: 'count', description: 'Total invoice', icon: 'i-lucide-receipt-text' },
        { key: 'invoice_value', title: 'Total Tagihan Invoice', value: 150000000, unit: 'currency', description: 'Akumulasi tagihan', icon: 'i-lucide-file-text' },
        { key: 'paid_value', title: 'Invoice Lunas', value: 100000000, unit: 'currency', description: 'Sudah dibayar', icon: 'i-lucide-file-check' },
        { key: 'outstanding_value', title: 'Belum Lunas', value: 35000000, unit: 'currency', description: 'Menunggu pelunasan', icon: 'i-lucide-clock-3' },
        { key: 'overdue_value', title: 'Jatuh Tempo', value: 15000000, unit: 'currency', description: 'Melewati tenggat', icon: 'i-lucide-alert-circle' },
        { key: 'sales_amount', title: 'Total Penjualan', value: 125000000, unit: 'currency', description: 'Total penjualan', icon: 'i-lucide-circle-dollar-sign' }
      ],
      trends: [
        { key: '2026-08', label: 'Agu 2026', offering_letters: 4, purchase_orders: 3, delivery_orders: 5, invoices: 3, sales_amount: 75000000 }
      ],
      distributions: {
        offering_letters: [{ key: 'approved', label: 'Disetujui', value: 8 }],
        delivery_orders: [{ key: 'selesai_dikirim', label: 'Selesai', value: 6 }],
        invoices: [{ key: 'paid', label: 'Lunas', value: 4 }, { key: 'unpaid', label: 'Belum Lunas', value: 2 }],
        invoice_status: [{ key: 'paid', label: 'Lunas', value: 4 }, { key: 'unpaid', label: 'Belum Lunas', value: 2 }],
        do_status: [{ key: 'selesai_dikirim', label: 'Selesai', value: 6 }],
        ol_status: [{ key: 'approved', label: 'Disetujui', value: 8 }]
      },
      notifications: [],
      activities: [
        { domain: 'finance', title: 'Invoice 001/INV/2026', subtitle: 'PT Energi Nusantara', created_at: '2026-08-01T10:00:00Z', to: '/admin/finance' }
      ]
    }
  }
  if (pathname === '/api/v1/stats/finance' || pathname === '/api/v1/stats/marketing' || pathname === '/api/v1/stats/operations') {
    return {
      stats: [
        { title: 'Aktivitas', icon: 'i-lucide-activity', value: 18, variation: 8, to: '/' },
        { title: 'Menunggu', icon: 'i-lucide-clock-3', value: 4, variation: 2, to: '/' },
        { title: 'Selesai', icon: 'i-lucide-clipboard-check', value: 14, variation: 12, to: '/' },
        { title: 'Perlu Tindakan', icon: 'i-lucide-alert-circle', value: 2, variation: -1, to: '/' }
      ]
    }
  }
  if (pathname === '/api/v1/invoices') {
    return {
      items: [
        {
          id: 'inv-1',
          invoice_number: '001/INV/2026',
          customer_id: 'c1',
          customer_name: 'PT Energi Nusantara',
          terms_day: 30,
          grand_total: 50000000,
          invoice_status: 'paid',
          deadline_status: 'on_time',
          created_at: '2026-08-01T09:00:00Z',
          updated_at: null
        }
      ],
      total: 1,
      page: 1,
      page_size: 100
    }
  }
  if (pathname === '/api/v1/delivery-orders') {
    return {
      items: [
        {
          id: 'do-1',
          do_number: '001/DO/2026',
          customer_id: 'c1',
          customer_name: 'PT Energi Nusantara',
          po_number: '001/PO/2026',
          transport_name: 'PT Transportir Jaya',
          fuel_total: 10000,
          status: 'selesai_dikirim',
          rilis_dana_at: '2026-08-01T08:00:00Z',
          status_rilis_dana: true,
          ready_order_at: '2026-08-01T09:00:00Z',
          status_ready_order: true,
          selesai_dikirim_at: '2026-08-01T12:00:00Z',
          status_selesai_dikirim: true,
          lunas_ongkir_at: null,
          status_lunas_ongkir: false,
          created_at: '2026-08-01T08:00:00Z',
          updated_at: null
        }
      ],
      total: 1,
      page: 1,
      page_size: 100
    }
  }
  if (pathname === '/api/v1/offering-letters') {
    return {
      items: [
        {
          id: 'ol-1',
          letter_number: '001/SP/2026',
          customer_name: 'PT Energi Nusantara',
          status: 'approved',
          total_price: 75000000,
          created_at: '2026-08-01T08:00:00Z'
        }
      ],
      total: 1,
      page: 1,
      page_size: 100
    }
  }
  if (pathname === '/api/v1/po-transportir') {
    return {
      items: [
        {
          id: 'pt-1',
          po_number: '001/PT/2026',
          customer_name: 'PT Energi Nusantara',
          customer_id: 'c1',
          id_purchase_order: 'po-1',
          purchase_order_number: '001/PO/2026',
          receiver: 'PT Transportir Jaya',
          total: 5000,
          details: {}
        }
      ],
      total: 1,
      page: 1,
      page_size: 100
    }
  }
  if (pathname === '/api/v1/customers') {
    return [
      { id: 'c1', name: 'PT Energi Nusantara', address: 'Jl. Merdeka No. 1', email: 'cs@energi.co.id', phone: '08123456789' }
    ]
  }
  if (pathname === '/api/v1/prices') {
    // Sengaja kosong agar #empty slot pada /marketing/harga tampil dan terverifikasi
    return []
  }
  if (pathname === '/api/v1/accounting/accounts') {
    return [
      { id: 'acc-1', code: '1101', name: 'Kas Besar', type: 'asset', description: 'Kas', is_active: true, parent_id: null, created_at: null, updated_at: null },
      { id: 'acc-2', code: '4101', name: 'Pendapatan BBM', type: 'revenue', description: 'Pendapatan', is_active: true, parent_id: null, created_at: null, updated_at: null }
    ]
  }
  if (pathname === '/api/v1/accounting/summary') {
    return {
      total_income: 150000000,
      total_expense: 75000000,
      net_income: 75000000,
      cash_balance: 90000000,
      income_count: 5,
      expense_count: 3,
      journal_count: 8,
      account_count: 12,
      recent_journals: []
    }
  }
  if (pathname === '/api/v1/accounting/journal') {
    return { items: [] }
  }
  if (pathname === '/api/v1/accounting/trial-balance') {
    return {
      rows: [
        { account_id: 'acc-1', account_code: '1101', account_name: 'Kas Besar Operasional', account_type: 'asset', debit: 100000000, credit: 0 },
        { account_id: 'acc-2', account_code: '4101', account_name: 'Pendapatan Penjualan', account_type: 'revenue', debit: 0, credit: 100000000 }
      ],
      total_debit: 100000000,
      total_credit: 100000000
    }
  }
  if (pathname === '/api/v1/accounting/balance-sheet') {
    return {
      assets: { section: 'Aset', total: 100000000, accounts: [{ account_id: 'acc-1', account_code: '1101', account_name: 'Kas Besar', balance: 100000000 }] },
      liabilities: { section: 'Kewajiban', total: 20000000, accounts: [] },
      equity: { section: 'Ekuitas', total: 80000000, accounts: [] },
      total_assets: 100000000,
      total_liabilities: 20000000,
      total_equity: 80000000
    }
  }
  if (pathname === '/api/v1/accounting/cashflow') {
    return {
      operating: { section: 'Operasional', total: 50000000, items: [] },
      investing: { section: 'Investasi', total: 0, items: [] },
      financing: { section: 'Pendanaan', total: 0, items: [] },
      net_cashflow: 50000000,
      opening_balance: 40000000,
      closing_balance: 90000000
    }
  }
  if (pathname === '/api/v1/accounting/cost-recap') {
    return { total_cost: 75000000, groups: [] }
  }
  if (pathname === '/api/v1/accounting/monitoring') {
    return {
      rows: [],
      total_invoice: 0,
      total_modal: 0,
      total_oat: 0,
      total_gross_margin: 0,
      total_penghasilan: 0,
      total_operasional: 0,
      total_fee_manajemen: 0
    }
  }
  if (pathname === '/api/v1/accounting/daily-cash') {
    return { opening_balance: 40000000, closing_balance: 90000000, total_debit: 75000000, total_credit: 25000000, rows: [] }
  }
  if (pathname === '/api/v1/accounting/bank-interest') {
    return { total_principal: 50000000, total_interest: 500000, total_paid: 50500000, rows: [] }
  }
  if (pathname === '/api/v1/accounting/income-statement') {
    return {
      period_start: '2026-08-01',
      period_end: '2026-08-31',
      previous_start: null,
      previous_end: null,
      revenue: { section: 'Pendapatan', total: 150000000, previous_total: 0, accounts: [] },
      expenses: { section: 'Beban', total: 75000000, previous_total: 0, accounts: [] },
      total_revenue: 150000000,
      total_expenses: 75000000,
      gross_profit: 75000000,
      operating_profit: 75000000,
      net_income: 75000000,
      previous_total_revenue: 0,
      previous_total_expenses: 0,
      previous_net_income: 0,
      net_income_change: 0,
      net_income_change_percent: 0,
      profit_margin: 50,
      expense_ratio: 50,
      has_previous: false
    }
  }
  if (pathname === '/api/v1/accounting/comparison') {
    return {
      period_start: '2026-08-01',
      period_end: '2026-08-31',
      previous_start: null,
      previous_end: null,
      metrics: [],
      rows: []
    }
  }
  return {}
}

interface IconTrackers {
  iconifyRequests: string[]
  nuxtIconRequests: string[]
}

async function setupOfflineAndApiMocks(page: Page, withAuth = true): Promise<IconTrackers> {
  const iconifyRequests: string[] = []
  const nuxtIconRequests: string[] = []

  page.on('request', (req) => {
    const url = req.url()
    if (url.includes('api.iconify.design')) {
      iconifyRequests.push(url)
    }
    if (url.includes('/api/_nuxt_icon')) {
      nuxtIconRequests.push(url)
    }
  })

  await page.route('https://api.iconify.design/**', async (route) => {
    await route.abort()
  })

  await page.route('**/api/_nuxt_icon/**', async (route) => {
    await route.abort()
  })

  await page.route('**/api/v1/**', async (route) => {
    const reqUrl = new URL(route.request().url())
    const payload = buildApiMockPayload(reqUrl.pathname)
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(payload)
    })
  })

  if (withAuth) {
    await page.addInitScript((authPayload) => {
      localStorage.setItem('auth', JSON.stringify(authPayload))
      localStorage.setItem(
        'rbac_state',
        JSON.stringify({
          userId: authPayload.id,
          role: authPayload.role,
          allowedRoles: authPayload.allowed_roles,
          permissions: authPayload.permissions,
          catalog: null
        })
      )
    }, MOCK_ADMIN_AUTH)
  }

  return { iconifyRequests, nuxtIconRequests }
}

/**
 * Navigasi via client router Nuxt setelah load awal di /login agar seluruh
 * `useAsyncData` (termasuk yang tidak `server: false`) berjalan di browser dan
 * melewati `page.route` mock meskipun server eksternal berjalan tanpa backend.
 */
async function navigateClientSide(page: Page, baseUrl: string, route: string): Promise<void> {
  if (!page.url().startsWith(baseUrl)) {
    await page.goto(`${baseUrl}/login`, { waitUntil: 'networkidle' })
  }
  await page.evaluate(async (targetRoute) => {
    const root = document.querySelector('#__nuxt') as {
      __vue_app__?: {
        config?: {
          globalProperties?: {
            $router?: { push: (to: string) => Promise<unknown> }
          }
        }
      }
    } | null
    const router = root?.__vue_app__?.config?.globalProperties?.$router
    if (router) {
      await router.push(targetRoute)
    } else {
      window.location.href = targetRoute
    }
  }, route)
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(300)
}

interface IconViolation {
  selector: string
  className: string
  width: number
  height: number
  reason: string
}

async function assertAllVisibleIconsHealthy(page: Page, label: string, trackers: IconTrackers) {
  expect(trackers.iconifyRequests, `${label}: external api.iconify.design requests`).toEqual([])
  expect(trackers.nuxtIconRequests, `${label}: runtime /api/_nuxt_icon requests`).toEqual([])

  const result = await page.evaluate(() => {
    const selectors = 'span.iconify, [class*="i-lucide"], button svg, nav svg'
    const nodes = Array.from(document.querySelectorAll<HTMLElement | SVGElement>(selectors))
    const violations: IconViolation[] = []
    let checkedCount = 0

    for (const el of nodes) {
      const isCssVisible = typeof el.checkVisibility === 'function'
        ? el.checkVisibility({ checkVisibilityCSS: true, checkOpacity: false })
        : (el instanceof HTMLElement ? el.offsetParent !== null : true)
      if (!isCssVisible) continue

      const closedContainer = el.closest('[data-state="closed"], [hidden]')
      if (closedContainer) continue

      const rect = el.getBoundingClientRect()
      if (rect.right <= 0 || rect.left >= window.innerWidth) continue

      const style = window.getComputedStyle(el)
      if (style.opacity === '0') continue

      checkedCount += 1

      if (rect.width < 10 || rect.height < 10) {
        violations.push({
          selector: el.tagName.toLowerCase(),
          className: typeof el.className === 'string' ? el.className : '',
          width: Math.round(rect.width * 10) / 10,
          height: Math.round(rect.height * 10) / 10,
          reason: 'bounding box smaller than 10x10 (shrunk or collapsed)'
        })
        continue
      }

      if (el.matches('span.iconify, [class*="i-lucide"]')) {
        const mask = style.maskImage || style.webkitMaskImage || ''
        const bg = style.backgroundImage || ''
        const hasSvgChild = Boolean(el.querySelector('svg'))
        const hasIconImage = mask.includes('data:image/svg+xml') || bg.includes('data:image/svg+xml')
        if (!hasSvgChild && !hasIconImage) {
          violations.push({
            selector: el.tagName.toLowerCase(),
            className: typeof el.className === 'string' ? el.className : '',
            width: Math.round(rect.width * 10) / 10,
            height: Math.round(rect.height * 10) / 10,
            reason: 'no SVG child and no data:image/svg+xml mask/background'
          })
        }
      }
    }

    return { checkedCount, violations }
  })

  expect(result.checkedCount, `${label}: expected at least 1 visible icon`).toBeGreaterThan(0)
  expect(result.violations, `${label}: icon visibility violations`).toEqual([])
}

async function getFreePort(): Promise<number> {
  return await new Promise((resolvePort, reject) => {
    const srv = createNetServer()
    srv.listen(0, '127.0.0.1', () => {
      const addr = srv.address()
      if (!addr || typeof addr === 'string') {
        srv.close()
        reject(new Error('Failed to acquire free port'))
        return
      }
      const { port } = addr
      srv.close(() => resolvePort(port))
    })
    srv.on('error', reject)
  })
}

async function waitForServer(url: string, timeoutMs = 20000): Promise<void> {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url)
      if (res.status < 500) return
    } catch {
      // Server masih booting
    }
    await new Promise(r => setTimeout(r, 250))
  }
  throw new Error(`Nuxt server did not respond at ${url} within ${timeoutMs}ms`)
}

test.describe('Offline bundled icon visibility across routes, viewports, and states', () => {
  test.describe.configure({ mode: 'serial' })

  let serverProcess: ChildProcess | null = null
  let mockApiServer: HttpServer | null = null
  let baseUrl = process.env.PLAYWRIGHT_BASE_URL || ''

  test.beforeAll(async () => {
    if (baseUrl) return
    const apiPort = await getFreePort()
    mockApiServer = createHttpServer((req, res) => {
      const url = new URL(req.url || '/', `http://127.0.0.1:${apiPort}`)
      const payload = buildApiMockPayload(url.pathname)
      res.writeHead(200, { 'Content-Type': 'application/json' })
      res.end(JSON.stringify(payload))
    })
    await new Promise<void>((resolveListen) => {
      mockApiServer!.listen(apiPort, '127.0.0.1', () => resolveListen())
    })

    const port = await getFreePort()
    baseUrl = `http://127.0.0.1:${port}`
    const serverEntry = resolve(process.cwd(), '.output/server/index.mjs')
    serverProcess = spawn(process.execPath, [serverEntry], {
      env: {
        ...process.env,
        PORT: String(port),
        NITRO_PORT: String(port),
        HOST: '127.0.0.1',
        NUXT_API_PROXY_TARGET: `http://127.0.0.1:${apiPort}/api/v1`
      },
      stdio: 'ignore'
    })
    await waitForServer(`${baseUrl}/login`)
  })

  test.afterAll(async () => {
    if (serverProcess) {
      serverProcess.kill('SIGTERM')
      await new Promise(r => setTimeout(r, 300))
      if (!serverProcess.killed) serverProcess.kill('SIGKILL')
    }
    if (mockApiServer) {
      await new Promise<void>(resolveClose => mockApiServer!.close(() => resolveClose()))
    }
  })

  test('login page renders all icons offline across desktop, tablet, and mobile', async ({ page }) => {
    const trackers = await setupOfflineAndApiMocks(page, false)
    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height })
      await page.goto(`${baseUrl}/login`, { waitUntil: 'networkidle' })
      await expect(page.locator('button[type="submit"]')).toBeVisible()
      await assertAllVisibleIconsHealthy(page, `/login (${vp.name})`, trackers)
    }
  })

  for (const route of PROTECTED_ROUTES) {
    test(`${route} renders all icons offline across desktop, tablet, and mobile`, async ({ page }) => {
      const trackers = await setupOfflineAndApiMocks(page, true)
      for (const vp of VIEWPORTS) {
        await page.setViewportSize({ width: vp.width, height: vp.height })
        await navigateClientSide(page, baseUrl, route)
        await assertAllVisibleIconsHealthy(page, `${route} (${vp.name})`, trackers)
      }
    })
  }

  test('desktop sidebar expanded vs collapsed keeps all sidebar icons visible', async ({ page }) => {
    const trackers = await setupOfflineAndApiMocks(page, true)
    await page.setViewportSize({ width: 1280, height: 800 })
    await navigateClientSide(page, baseUrl, '/admin')

    await assertAllVisibleIconsHealthy(page, '/admin sidebar expanded', trackers)

    const collapseBtn = page.getByRole('button', { name: 'Collapse sidebar' }).first()
    await expect(collapseBtn).toBeVisible()
    await collapseBtn.click()
    await page.waitForTimeout(250)

    await assertAllVisibleIconsHealthy(page, '/admin sidebar collapsed', trackers)

    const expandBtn = page.getByRole('button', { name: 'Expand sidebar' }).first()
    await expect(expandBtn).toBeVisible()
    await assertAllVisibleIconsHealthy(page, '/admin sidebar expand toggle', trackers)
  })

  test('mobile drawer opens and renders all navigation icons cleanly', async ({ page }) => {
    const trackers = await setupOfflineAndApiMocks(page, true)
    await page.setViewportSize({ width: 375, height: 812 })
    await navigateClientSide(page, baseUrl, '/admin')

    const menuBtn = page.getByRole('button', { name: 'Open sidebar' }).first()
    await expect(menuBtn).toBeVisible()
    await menuBtn.click()
    await page.waitForTimeout(300)

    const drawerNav = page.locator('[role="dialog"] nav, aside nav').first()
    await expect(drawerNav).toBeVisible()
    await assertAllVisibleIconsHealthy(page, '/admin mobile drawer open', trackers)
  })

  test('admin card headers render icons inside #header flex rows', async ({ page }) => {
    const trackers = await setupOfflineAndApiMocks(page, true)
    await page.setViewportSize({ width: 1280, height: 800 })

    const checks: Array<{ route: string, expectedText: string }> = [
      { route: '/admin', expectedText: 'Pemasukan' },
      { route: '/admin/accounting', expectedText: 'Total Pemasukan' },
      { route: '/admin/finance', expectedText: 'Total Tagihan Invoice' },
      { route: '/admin/marketing', expectedText: 'Surat Penawaran' },
      { route: '/admin/operations', expectedText: 'Delivery Order' }
    ]

    for (const item of checks) {
      await navigateClientSide(page, baseUrl, item.route)
      await expect(page.getByText(item.expectedText).first()).toBeVisible()
      const headerIcons = await page.locator('[data-slot="header"] [class*="i-lucide"]').count()
      expect(headerIcons, `${item.route}: expected card #header icons`).toBeGreaterThan(0)
      await assertAllVisibleIconsHealthy(page, `${item.route} card headers`, trackers)
    }
  })

  test('/marketing/harga renders #empty slot icon when prices list is empty', async ({ page }) => {
    const trackers = await setupOfflineAndApiMocks(page, true)
    await page.setViewportSize({ width: 1280, height: 800 })
    await navigateClientSide(page, baseUrl, '/marketing/harga')

    await expect(page.getByText('Belum ada harga tersimpan.')).toBeVisible()
    const emptyIcon = page.locator('[class*="i-lucide:circle-off"]').first()
    await expect(emptyIcon).toBeVisible()
    const box = await emptyIcon.boundingBox()
    expect(box).not.toBeNull()
    expect(box!.width).toBeGreaterThanOrEqual(24)
    expect(box!.height).toBeGreaterThanOrEqual(24)
    await assertAllVisibleIconsHealthy(page, '/marketing/harga #empty', trackers)
  })

  test('FileUploader remove button CSS keeps delete icon visible on touch devices', async ({ browser }) => {
    const context = await browser.newContext({
      viewport: { width: 768, height: 1024 },
      hasTouch: true
    })
    const page = await context.newPage()
    const trackers = await setupOfflineAndApiMocks(page, true)

    await navigateClientSide(page, baseUrl, '/operations/delivery-order')
    await assertAllVisibleIconsHealthy(page, '/operations/delivery-order (touch)', trackers)

    const touchStyles = await page.evaluate(() => {
      const btn = document.createElement('button')
      btn.type = 'button'
      btn.className = 'flex size-6 items-center justify-center opacity-100 [@media(hover:hover)]:opacity-0 transition focus-visible:opacity-100'
      const icon = document.createElement('span')
      icon.className = 'inline-block size-4 shrink-0'
      btn.appendChild(icon)
      document.body.appendChild(btn)

      const btnStyle = window.getComputedStyle(btn)
      const buttonOpacity = btnStyle.opacity
      const iconRect = icon.getBoundingClientRect()
      const hoverMatches = window.matchMedia('(hover: hover)').matches

      btn.remove()
      return {
        hoverMatches,
        buttonOpacity,
        iconWidth: iconRect.width,
        iconHeight: iconRect.height
      }
    })

    expect(touchStyles.hoverMatches).toBe(false)
    expect(touchStyles.buttonOpacity).toBe('1')
    expect(touchStyles.iconWidth).toBeGreaterThanOrEqual(10)
    expect(touchStyles.iconHeight).toBeGreaterThanOrEqual(10)

    await context.close()
  })
})
