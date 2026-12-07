import type { RbacActionKey, RbacCatalog } from '~/types/rbac'

/**
 * Fallback pemetaan rute -> featureKey bila katalog belum dimuat.
 */
export const FALLBACK_ROUTE_RULES: Array<{ prefix: string, exact?: boolean, feature: string }> = [
  { prefix: '/admin/rbac', feature: 'admin.rbac' },
  { prefix: '/admin/users', feature: 'admin.users' },
  { prefix: '/admin/activities', feature: 'admin.activities' },
  { prefix: '/admin/database', feature: 'admin.database' },
  { prefix: '/admin/customers', feature: 'master.customers' },
  { prefix: '/admin/suppliers', feature: 'master.suppliers' },
  { prefix: '/admin/companies', feature: 'master.companies' },
  { prefix: '/admin/data-po-supplier', feature: 'admin.po_supplier_release' },
  { prefix: '/admin/data-do', feature: 'admin.data_do' },
  { prefix: '/admin/marketing', feature: 'admin.rekap_modules' },
  { prefix: '/admin/operations', feature: 'admin.rekap_modules' },
  { prefix: '/admin/finance', feature: 'admin.rekap_modules' },
  { prefix: '/admin/accounting', feature: 'admin.rekap_modules' },
  { prefix: '/admin', exact: true, feature: 'admin.dashboard' },

  { prefix: '/marketing', exact: true, feature: 'marketing.dashboard' },
  { prefix: '/marketing/customer/penawaran', feature: 'marketing.offering_letters' },
  { prefix: '/marketing/detail/surat-penawaran-', feature: 'marketing.offering_letters' },
  { prefix: '/marketing/detail/revisi-surat-penawaran-', feature: 'marketing.offering_letters' },
  { prefix: '/marketing/customer/po', feature: 'marketing.purchase_orders_customer' },
  { prefix: '/marketing/customer', feature: 'marketing.offering_letters' },
  { prefix: '/marketing/supplier/po', feature: 'marketing.purchase_orders_supplier' },
  { prefix: '/marketing/detail-supplier', feature: 'marketing.purchase_orders_supplier' },
  { prefix: '/marketing/supplier', feature: 'marketing.purchase_orders_supplier' },
  { prefix: '/marketing/harga', feature: 'marketing.prices' },

  { prefix: '/operations', exact: true, feature: 'operations.dashboard' },
  { prefix: '/operations/delivery-order-returned', feature: 'operations.delivery_order_returned' },
  { prefix: '/operations/delivery-order', feature: 'operations.delivery_orders' },
  { prefix: '/operations/rekap-po-transportir', feature: 'operations.po_transportir' },
  { prefix: '/operations/rekap', feature: 'operations.delivery_orders' },
  { prefix: '/operations/detail-transport', feature: 'operations.po_transportir' },
  { prefix: '/operations/detail', feature: 'operations.delivery_orders' },
  { prefix: '/operations/po-transportir', feature: 'operations.po_transportir' },

  { prefix: '/finance', exact: true, feature: 'finance.dashboard' },
  { prefix: '/finance/do', feature: 'finance.delivery_orders' },
  { prefix: '/finance/detail-operations', feature: 'finance.delivery_orders' },
  { prefix: '/finance/invoice', feature: 'finance.invoices' },
  { prefix: '/finance/detail', feature: 'finance.invoices' },
  { prefix: '/finance/laporan-keuangan', feature: 'finance.financial_reports' },

  { prefix: '/accounting', exact: true, feature: 'accounting.dashboard' },
  { prefix: '/accounting/akun', feature: 'accounting.accounts' },
  { prefix: '/accounting/jurnal-umum', feature: 'accounting.journals' },
  { prefix: '/accounting/buku-besar', feature: 'accounting.ledger' },
  { prefix: '/accounting/kas-harian', feature: 'accounting.ledger' },
  { prefix: '/accounting/pemasukan', feature: 'accounting.cashflow_analysis' },
  { prefix: '/accounting/pengeluaran', feature: 'accounting.cashflow_analysis' },
  { prefix: '/accounting/rekap-bunga-bank', feature: 'accounting.cashflow_analysis' },
  { prefix: '/accounting/laporan-lengkap', feature: 'accounting.reports' },
  { prefix: '/accounting/laba-rugi', feature: 'accounting.reports' },
  { prefix: '/accounting/neraca-saldo', feature: 'accounting.reports' },
  { prefix: '/accounting/neraca', feature: 'accounting.reports' },
  { prefix: '/accounting/rekap-cashflow', feature: 'accounting.reports' },
  { prefix: '/accounting/rekap-biaya', feature: 'accounting.reports' },
  { prefix: '/accounting/rekap-monitoring', feature: 'accounting.reports' },
  { prefix: '/accounting/notifikasi', feature: 'accounting.notifications' },
]

export function roleModules(role: string): string[] {
  if (role === 'admin') return ['admin', 'master']
  return [role]
}

export function normalizeAllowedRoles(role: string | null, allowedRoles?: string[]): string[] {
  const set = new Set<string>()
  if (role) set.add(role)
  if (allowedRoles) {
    for (const r of allowedRoles) {
      if (r) set.add(r)
    }
  }
  return Array.from(set)
}

export function evaluatePermission(
  role: string | null,
  permissions: Record<string, string[]>,
  loaded: boolean,
  featureKey: string,
  action: RbacActionKey = 'view',
  allowedRoles?: string[],
): boolean {
  if (!role) return false
  if (role === 'admin') return true
  if (featureKey === 'admin.rbac') return false

  const allowed = permissions[featureKey]
  if (!allowed) {
    if (!loaded) {
      const effectiveRoles = normalizeAllowedRoles(role, allowedRoles)
      return effectiveRoles.some(r =>
        roleModules(r).some(mod => featureKey.startsWith(`${mod}.`)),
      )
    }
    return false
  }
  return allowed.includes(action)
}

export function matchFeaturesForPath(
  path: string,
  catalog?: RbacCatalog | null,
): string[] {
  const cleanPath = path.split('?')[0]?.replace(/\/+$/, '') || '/'
  const matched = new Set<string>()

  if (catalog?.features?.length) {
    for (const feat of catalog.features) {
      for (const r of feat.routes) {
        if (r.endsWith('-')) {
          if (cleanPath.startsWith(r)) matched.add(feat.key)
        } else if (cleanPath === r) {
          matched.add(feat.key)
        }
      }
    }
  }

  if (matched.size === 0) {
    for (const rule of FALLBACK_ROUTE_RULES) {
      if (rule.exact) {
        if (cleanPath === rule.prefix) {
          matched.add(rule.feature)
          break
        }
      } else if (rule.prefix.endsWith('-')) {
        if (cleanPath.startsWith(rule.prefix)) {
          matched.add(rule.feature)
          break
        }
      } else if (cleanPath === rule.prefix || cleanPath.startsWith(`${rule.prefix}/`)) {
        matched.add(rule.feature)
        break
      }
    }
  }

  return Array.from(matched)
}

export function evaluatePathAccess(
  path: string,
  role: string | null,
  permissions: Record<string, string[]>,
  loaded: boolean,
  catalog?: RbacCatalog | null,
  allowedRoles?: string[],
): boolean {
  if (!role) return false

  const cleanPath = path.split('?')[0]?.replace(/\/+$/, '') || '/'

  // Halaman RBAC khusus Administrator
  if (cleanPath === '/admin/rbac' || cleanPath.startsWith('/admin/rbac/')) {
    return role === 'admin'
  }

  if (role === 'admin') return true

  // Profil pribadi dan lampiran selalu dapat diakses user login
  if (cleanPath === `/${role}/profile` || cleanPath.startsWith('/lampiran/')) {
    return true
  }

  const features = matchFeaturesForPath(cleanPath, catalog)
  if (features.length === 0) {
    const effectiveRoles = normalizeAllowedRoles(role, allowedRoles)
    return effectiveRoles.some(r => cleanPath === `/${r}` || cleanPath.startsWith(`/${r}/`))
  }

  return features.some(fk => evaluatePermission(role, permissions, loaded, fk, 'view', allowedRoles))
}

export function firstAllowedPath(
  role: string | null,
  permissions: Record<string, string[]>,
  loaded: boolean,
  catalog?: RbacCatalog | null,
  allowedRoles?: string[],
): string {
  if (!role) return '/login'
  if (role === 'admin') return '/admin'

  // 1. Cek dashboard role utama terlebih dahulu
  if (evaluatePermission(role, permissions, loaded, `${role}.dashboard`, 'view', allowedRoles)) {
    return `/${role}`
  }

  // 2. Cek dashboard untuk setiap role yang diizinkan (selain role utama)
  if (allowedRoles?.length) {
    for (const allowedRole of allowedRoles) {
      if (!allowedRole || allowedRole === role) continue
      if (evaluatePermission(role, permissions, loaded, `${allowedRole}.dashboard`, 'view', allowedRoles)) {
        return `/${allowedRole}`
      }
    }
  }

  // 3. Cek nav_items pertama yang diizinkan di katalog
  if (catalog?.features?.length) {
    for (const feat of catalog.features) {
      if (feat.admin_only) continue
      if (
        evaluatePermission(role, permissions, loaded, feat.key, 'view', allowedRoles)
        && feat.nav_items.length > 0
      ) {
        return feat.nav_items[0]!.to
      }
    }
  }

  return `/${role}/profile`
}

export interface StoredRbacState {
  userId?: string | null
  role: string
  allowedRoles?: string[]
  permissions: Record<string, string[]>
  catalog?: RbacCatalog | null
}

export function isSameRbacUser(
  loadedUserId: string | null | undefined,
  loadedRole: string | null | undefined,
  currentUserId: string | null | undefined,
  currentRole: string | null | undefined,
): boolean {
  if (!currentRole || loadedRole !== currentRole) return false
  if (currentUserId) return loadedUserId === currentUserId
  return !loadedUserId
}

export function selectStoredRbacState(
  stored: StoredRbacState | null | undefined,
  currentUserId: string | null | undefined,
  currentRole: string | null | undefined,
): StoredRbacState | null {
  if (!stored || !stored.permissions || !currentRole) return null
  if (!isSameRbacUser(stored.userId, stored.role, currentUserId, currentRole)) {
    return null
  }
  return stored
}
