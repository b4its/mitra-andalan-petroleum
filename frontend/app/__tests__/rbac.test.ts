import { describe, it, expect } from 'vitest'
import type { RbacCatalog } from '~/types/rbac'
import {
  evaluatePathAccess,
  evaluatePermission,
  firstAllowedPath,
  isSameRbacUser,
  matchFeaturesForPath,
  roleModules,
  selectStoredRbacState,
} from '~/utils/rbac'

const sampleCatalog: RbacCatalog = {
  roles: [],
  modules: [],
  actions: [],
  features: [
    {
      key: 'finance.dashboard',
      module: 'finance',
      label: 'Dashboard Finance',
      description: '',
      routes: ['/finance'],
      actions: ['view'],
      admin_only: false,
      nav_items: [{ label: 'Beranda Finance', to: '/finance', icon: 'i-lucide-house' }],
    },
    {
      key: 'finance.invoices',
      module: 'finance',
      label: 'Invoice',
      description: '',
      routes: ['/finance/invoice/pembuatan-invoice', '/finance/invoice/data-invoice-customer'],
      actions: ['view', 'create'],
      admin_only: false,
      nav_items: [
        { label: 'Pembuatan Invoice', to: '/finance/invoice/pembuatan-invoice', icon: 'i-lucide-receipt' },
      ],
    },
    {
      key: 'accounting.dashboard',
      module: 'accounting',
      label: 'Dashboard Accounting',
      description: '',
      routes: ['/accounting'],
      actions: ['view'],
      admin_only: false,
      nav_items: [{ label: 'Dashboard Accounting', to: '/accounting', icon: 'i-lucide-house' }],
    },
    {
      key: 'admin.rbac',
      module: 'admin',
      label: 'RBAC',
      description: '',
      routes: ['/admin/rbac'],
      actions: ['view', 'update'],
      admin_only: true,
      nav_items: [{ label: 'Hak Akses (RBAC)', to: '/admin/rbac', icon: 'i-lucide-shield-check' }],
    },
  ],
}

describe('RBAC permission & path evaluation', () => {
  it('always grants full access to admin including /admin/rbac', () => {
    expect(evaluatePermission('admin', {}, true, 'admin.rbac', 'view')).toBe(true)
    expect(evaluatePermission('admin', {}, true, 'finance.invoices', 'delete')).toBe(true)
    expect(evaluatePathAccess('/admin/rbac', 'admin', {}, true)).toBe(true)
    expect(evaluatePathAccess('/finance/invoice/pembuatan-invoice', 'admin', {}, true)).toBe(true)
  })

  it('strictly blocks non-admin roles from /admin/rbac and admin.rbac feature', () => {
    const spoofedPerms = { 'admin.rbac': ['view', 'update'], 'finance.invoices': ['view'] }
    expect(evaluatePermission('finance', spoofedPerms, true, 'admin.rbac', 'view')).toBe(false)
    expect(evaluatePathAccess('/admin/rbac', 'finance', spoofedPerms, true)).toBe(false)
    expect(evaluatePathAccess('/admin/rbac/', 'accounting', spoofedPerms, true)).toBe(false)
    expect(evaluatePathAccess('/admin/rbac', 'marketing', spoofedPerms, true)).toBe(false)
    expect(evaluatePermission('finance', {}, false, 'admin.rbac', 'view', ['finance', 'admin'])).toBe(false)
    expect(evaluatePathAccess('/admin/rbac', 'finance', {}, false, null, ['finance', 'admin'])).toBe(false)
  })

  it('enforces granular per-feature and per-action permissions', () => {
    const perms = {
      'finance.dashboard': ['view'],
      'finance.invoices': ['view', 'create'],
    }
    expect(evaluatePermission('finance', perms, true, 'finance.invoices', 'view')).toBe(true)
    expect(evaluatePermission('finance', perms, true, 'finance.invoices', 'create')).toBe(true)
    expect(evaluatePermission('finance', perms, true, 'finance.invoices', 'delete')).toBe(false)
    expect(evaluatePermission('finance', perms, true, 'finance.delivery_orders', 'view')).toBe(false)

    expect(evaluatePathAccess('/finance', 'finance', perms, true)).toBe(true)
    expect(evaluatePathAccess('/finance/invoice/pembuatan-invoice', 'finance', perms, true)).toBe(true)
    expect(evaluatePathAccess('/finance/do', 'finance', perms, true)).toBe(false)
  })

  it('supports cross-role access when granted by admin', () => {
    const perms = {
      'finance.dashboard': ['view'],
      'accounting.reports': ['view', 'export'],
      'master.customers': ['view'],
    }
    expect(evaluatePathAccess('/accounting/laba-rugi', 'finance', perms, true)).toBe(true)
    expect(evaluatePathAccess('/admin/customers', 'finance', perms, true)).toBe(true)
    expect(evaluatePathAccess('/accounting/jurnal-umum', 'finance', perms, true)).toBe(false)
  })

  it('supports allowedRoles fallback before permissions are loaded', () => {
    expect(roleModules('admin')).toEqual(['admin', 'master'])
    expect(roleModules('finance')).toEqual(['finance'])

    expect(evaluatePermission('finance', {}, false, 'marketing.prices', 'view', ['finance', 'marketing'])).toBe(true)
    expect(evaluatePermission('finance', {}, false, 'accounting.reports', 'view', ['finance', 'marketing'])).toBe(false)

    // Role 'admin' di allowedRoles membuka modul admin & master kecuali admin.rbac
    expect(evaluatePermission('finance', {}, false, 'admin.users', 'view', ['finance', 'admin'])).toBe(true)
    expect(evaluatePermission('finance', {}, false, 'master.customers', 'view', ['finance', 'admin'])).toBe(true)
    expect(evaluatePermission('finance', {}, false, 'admin.rbac', 'view', ['finance', 'admin'])).toBe(false)

    expect(evaluatePathAccess('/marketing/harga', 'finance', {}, false, null, ['finance', 'marketing'])).toBe(true)
    expect(evaluatePathAccess('/admin/customers', 'finance', {}, false, null, ['finance', 'admin'])).toBe(true)
    expect(evaluatePathAccess('/admin/rbac', 'finance', {}, false, null, ['finance', 'admin'])).toBe(false)
  })

  it('resolves firstAllowedPath using primary role, allowedRoles, nav_items, and profile fallback', () => {
    expect(firstAllowedPath(null, {}, false, sampleCatalog)).toBe('/login')
    expect(firstAllowedPath('admin', {}, true, sampleCatalog)).toBe('/admin')

    // Primary role dashboard aktif
    expect(firstAllowedPath('finance', { 'finance.dashboard': ['view'] }, true, sampleCatalog, ['finance', 'accounting'])).toBe('/finance')

    // Primary dashboard nonaktif, dashboard role di allowedRoles aktif
    expect(firstAllowedPath('finance', { 'accounting.dashboard': ['view'] }, true, sampleCatalog, ['finance', 'accounting'])).toBe('/accounting')

    // Semua dashboard nonaktif, pakai nav_items fitur pertama yang diizinkan
    expect(firstAllowedPath('finance', { 'finance.invoices': ['view'] }, true, sampleCatalog, ['finance'])).toBe('/finance/invoice/pembuatan-invoice')

    // Tidak ada fitur diizinkan -> fallback profil role utama
    expect(firstAllowedPath('finance', {}, true, sampleCatalog, ['finance'])).toBe('/finance/profile')
  })

  it('keys cached RBAC state by userId so same-role users never share stale permissions', () => {
    expect(isSameRbacUser('user-1', 'finance', 'user-1', 'finance')).toBe(true)
    expect(isSameRbacUser('user-1', 'finance', 'user-2', 'finance')).toBe(false)
    expect(isSameRbacUser(null, 'finance', 'user-2', 'finance')).toBe(false)

    const cachedForUser1 = {
      userId: 'user-1',
      role: 'finance',
      allowedRoles: ['finance', 'marketing'],
      permissions: { 'finance.dashboard': ['view'], 'marketing.prices': ['view'] },
      catalog: sampleCatalog,
    }

    expect(selectStoredRbacState(cachedForUser1, 'user-1', 'finance')).toEqual(cachedForUser1)
    expect(selectStoredRbacState(cachedForUser1, 'user-2', 'finance')).toBeNull()
    expect(selectStoredRbacState(cachedForUser1, 'user-1', 'marketing')).toBeNull()
  })

  it('matches dynamic detail routes correctly', () => {
    expect(matchFeaturesForPath('/marketing/detail/surat-penawaran-123')).toContain('marketing.offering_letters')
    expect(matchFeaturesForPath('/operations/detail/delivery-order-abc')).toContain('operations.delivery_orders')
    expect(matchFeaturesForPath('/finance/detail/invoice-xyz')).toContain('finance.invoices')
  })
})
