import type { NavigationMenuItem } from '@nuxt/ui'
import type { RbacActionKey, RbacCatalog, RbacMeResponse } from '~/types/rbac'
import { evaluatePathAccess, evaluatePermission } from '~/utils/rbac'

const RBAC_STORAGE_KEY = 'rbac_state'

interface StoredRbacState {
  role: string
  permissions: Record<string, string[]>
  catalog?: RbacCatalog | null
}

function readAuthRole(): string | null {
  if (!import.meta.client) return null
  try {
    const raw = localStorage.getItem('auth')
    if (!raw) return null
    const parsed = JSON.parse(raw) as { role?: string }
    return parsed.role || null
  } catch {
    return null
  }
}

export function useRbac() {
  const permissions = useState<Record<string, string[]>>('rbac-permissions', () => ({}))
  const catalog = useState<RbacCatalog | null>('rbac-catalog', () => null)
  const loaded = useState<boolean>('rbac-loaded', () => false)
  const loadedRole = useState<string | null>('rbac-role', () => null)
  const fetching = useState<boolean>('rbac-fetching', () => false)

  function hydrateFromStorage() {
    if (!import.meta.client) return
    const currentRole = readAuthRole()
    if (!currentRole) return
    if (loaded.value && loadedRole.value === currentRole) return

    try {
      const raw = localStorage.getItem(RBAC_STORAGE_KEY)
      if (raw) {
        const stored = JSON.parse(raw) as StoredRbacState
        if (stored.role === currentRole && stored.permissions) {
          permissions.value = stored.permissions
          if (stored.catalog) catalog.value = stored.catalog
          loadedRole.value = currentRole
          loaded.value = true
          return
        }
      }
      const authRaw = localStorage.getItem('auth')
      if (authRaw) {
        const authObj = JSON.parse(authRaw) as { role?: string, permissions?: Record<string, string[]> }
        if (authObj.role === currentRole && authObj.permissions) {
          permissions.value = authObj.permissions
          loadedRole.value = currentRole
          loaded.value = true
        }
      }
    } catch {
      /* abaikan storage korup */
    }
  }

  function persistToStorage(role: string, perms: Record<string, string[]>, cat: RbacCatalog | null) {
    if (!import.meta.client) return
    try {
      const payload: StoredRbacState = { role, permissions: perms, catalog: cat }
      localStorage.setItem(RBAC_STORAGE_KEY, JSON.stringify(payload))
    } catch {
      /* abaikan error kuota storage */
    }
  }

  function syncFromLogin(role: string, perms?: Record<string, string[]>) {
    loadedRole.value = role
    permissions.value = perms ?? {}
    loaded.value = Boolean(perms && Object.keys(perms).length > 0)
    persistToStorage(role, permissions.value, catalog.value)
  }

  function clearRbac() {
    permissions.value = {}
    catalog.value = null
    loaded.value = false
    loadedRole.value = null
    if (import.meta.client) {
      localStorage.removeItem(RBAC_STORAGE_KEY)
    }
  }

  async function fetchMyPermissions(force = false): Promise<void> {
    if (!import.meta.client) return
    const currentRole = readAuthRole()
    if (!currentRole) return
    if (fetching.value) return
    if (!force && loaded.value && loadedRole.value === currentRole && catalog.value) return

    fetching.value = true
    try {
      const { get } = useApi()
      const res = await get<RbacMeResponse>('/rbac/me')
      permissions.value = res.permissions || {}
      catalog.value = res.catalog || null
      loadedRole.value = res.role
      loaded.value = true
      persistToStorage(res.role, permissions.value, catalog.value)
    } catch {
      hydrateFromStorage()
    } finally {
      fetching.value = false
    }
  }

  function effectiveRole(): string | null {
    return readAuthRole() ?? loadedRole.value
  }

  const isAdmin = computed(() => effectiveRole() === 'admin')

  function can(featureKey: string, action: RbacActionKey = 'view'): boolean {
    hydrateFromStorage()
    return evaluatePermission(effectiveRole(), permissions.value, loaded.value, featureKey, action)
  }

  function canAny(checks: Array<[string, RbacActionKey?]>): boolean {
    return checks.some(([featureKey, action]) => can(featureKey, action ?? 'view'))
  }

  function canAccessPath(path: string): boolean {
    hydrateFromStorage()
    return evaluatePathAccess(path, effectiveRole(), permissions.value, loaded.value, catalog.value)
  }

  function firstAllowedRoute(): string {
    hydrateFromStorage()
    const role = effectiveRole()
    if (!role) return '/login'
    if (role === 'admin') return '/admin'

    if (can(`${role}.dashboard`, 'view')) {
      return `/${role}`
    }

    if (catalog.value?.features?.length) {
      for (const feat of catalog.value.features) {
        if (feat.admin_only) continue
        if (can(feat.key, 'view') && feat.nav_items.length > 0) {
          return feat.nav_items[0]!.to
        }
      }
    }

    return `/${role}/profile`
  }

  /**
   * Item navigasi lintas modul untuk role non-admin yang diberi akses
   * ke fitur dari modul/role lain oleh Admin.
   */
  function extraCrossModuleNavItems(currentModule: string): NavigationMenuItem[] {
    hydrateFromStorage()
    const role = effectiveRole()
    if (!role || role === 'admin' || !catalog.value?.features?.length) return []

    const extras: NavigationMenuItem[] = []
    const seen = new Set<string>()

    for (const feat of catalog.value.features) {
      if (feat.admin_only) continue
      if (feat.module === currentModule) continue
      if (!can(feat.key, 'view')) continue
      for (const nav of feat.nav_items) {
        if (seen.has(nav.to)) continue
        seen.add(nav.to)
        extras.push({
          label: nav.label,
          icon: nav.icon,
          to: nav.to,
          exact: true,
        })
      }
    }

    return extras
  }

  return {
    permissions,
    catalog,
    loaded,
    isAdmin,
    can,
    canAny,
    canAccessPath,
    firstAllowedRoute,
    extraCrossModuleNavItems,
    fetchMyPermissions,
    syncFromLogin,
    clearRbac,
  }
}
