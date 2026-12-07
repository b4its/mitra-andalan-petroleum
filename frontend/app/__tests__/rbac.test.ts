import { describe, it, expect } from 'vitest'
import { evaluatePathAccess, evaluatePermission, matchFeaturesForPath } from '~/utils/rbac'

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

  it('matches dynamic detail routes correctly', () => {
    expect(matchFeaturesForPath('/marketing/detail/surat-penawaran-123')).toContain('marketing.offering_letters')
    expect(matchFeaturesForPath('/operations/detail/delivery-order-abc')).toContain('operations.delivery_orders')
    expect(matchFeaturesForPath('/finance/detail/invoice-xyz')).toContain('finance.invoices')
  })
})
