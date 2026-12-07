import type { NavigationMenuItem } from '@nuxt/ui'
import type { RbacActionKey, RbacCatalog, RbacMeResponse } from '~/types/rbac'
import {
  evaluatePathAccess,
  evaluatePermission,
  firstAllowedPath,
  isSameRbacUser,
  normalizeAllowedRoles,
  selectStoredRbacState,
  type StoredRbacState,
} from '~/utils/rbac'

const RBAC_STORAGE_KEY = 'rbac_state'

const ROLE_HOME_NAV: Record<string, { label: string, to: string, icon: string }> = {
  admin: { label: 'Overview Sistem (Admin)', to: '/admin', icon: 'i-lucide-shield' },
  finance: { label: 'Beranda Finance', to: '/finance', icon: 'i-lucide-house' },
  accounting: { label: 'Dashboard Accounting', to: '/accounting', icon: 'i-lucide-house' },
  marketing: { label: 'Beranda Marketing', to: '/marketing', icon: 'i-lucide-house' },
  operations: { label: 'Beranda Operations', to: '/operations', icon: 'i-lucide-house' },
}

interface AuthStoragePayload {
  id?: string
  role?: string
  allowed_roles?: string[]
  permissions?: Record<string, string[]>
}

function readAuthInfo(): AuthStoragePayload | null {
  if (!import.meta.client) return null
  try {
    const raw = localStorage.getItem('auth')
    if (!raw) return null
    return JSON.parse(raw) as AuthStoragePayload
  } catch {
    return null
  }
}

export function useRbac() {
  const permissions = useState<Record<string, string[]>>('rbac-permissions', () => ({}))
  const catalog = useState<RbacCatalog | null>('rbac-catalog', () => null)
  const loaded = useState<boolean>('rbac-loaded', () => false)
  const loadedRole = useState<string | null>('rbac-role', () => null)
  const loadedUserId = useState<string | null>('rbac-user-id', () => null)
  const allowedRoles = useState<string[]>('rbac-allowed-roles', () => [])
  const fetching = useState<boolean>('rbac-fetching', () => false)

  function persistToStorage(
    role: string,
    perms: Record<string, string[]>,
    cat: RbacCatalog | null,
    userId: string | null,
    roles: string[],
  ) {
    if (!import.meta.client) return
    try {
      const payload: StoredRbacState = {
        userId,
        role,
        allowedRoles: roles,
        permissions: perms,
        catalog: cat,
      }
      localStorage.setItem(RBAC_STORAGE_KEY, JSON.stringify(payload))
    } catch {
      /* abaikan error kuota storage */
    }
  }

  function hydrateFromStorage() {
    if (!import.meta.client) return
    const authInfo = readAuthInfo()
    const currentRole = authInfo?.role || null
    const currentUserId = authInfo?.id || null
    if (!currentRole) return

    const userMatches = isSameRbacUser(
      loadedUserId.value,
      loadedRole.value,
      currentUserId,
      currentRole,
    )

    if (loaded.value && userMatches) return

    // Pastikan izin user sebelumnya tidak terbawa saat akun berganti
    if (!userMatches) {
      permissions.value = {}
      allowedRoles.value = normalizeAllowedRoles(currentRole, authInfo?.allowed_roles)
      loaded.value = false
      loadedRole.value = currentRole
      loadedUserId.value = currentUserId
    }

    try {
      const raw = localStorage.getItem(RBAC_STORAGE_KEY)
      if (raw) {
        const parsed = JSON.parse(raw) as StoredRbacState
        const stored = selectStoredRbacState(parsed, currentUserId, currentRole)
        if (stored) {
          permissions.value = stored.permissions
          if (stored.catalog) catalog.value = stored.catalog
          allowedRoles.value = normalizeAllowedRoles(
            currentRole,
            stored.allowedRoles?.length ? stored.allowedRoles : authInfo?.allowed_roles,
          )
          loadedRole.value = currentRole
          loadedUserId.value = currentUserId
          loaded.value = true
          return
        }
      }

      if (authInfo?.permissions) {
        permissions.value = authInfo.permissions
        allowedRoles.value = normalizeAllowedRoles(currentRole, authInfo.allowed_roles)
        loadedRole.value = currentRole
        loadedUserId.value = currentUserId
        loaded.value = true
      }
    } catch {
      /* abaikan storage korup */
    }
  }

  function syncFromLogin(
    role: string,
    perms?: Record<string, string[]>,
    userId?: string | null,
    roles?: string[],
  ) {
    const resolvedUserId = userId ?? readAuthInfo()?.id ?? null
    const resolvedRoles = normalizeAllowedRoles(role, roles)
    loadedRole.value = role
    loadedUserId.value = resolvedUserId
    allowedRoles.value = resolvedRoles
    permissions.value = perms ?? {}
    loaded.value = Boolean(perms && Object.keys(perms).length > 0)
    persistToStorage(role, permissions.value, catalog.value, resolvedUserId, resolvedRoles)
  }

  function clearRbac() {
    permissions.value = {}
    catalog.value = null
    loaded.value = false
    loadedRole.value = null
    loadedUserId.value = null
    allowedRoles.value = []
    if (import.meta.client) {
      localStorage.removeItem(RBAC_STORAGE_KEY)
    }
  }

  async function fetchMyPermissions(force = false): Promise<void> {
    if (!import.meta.client) return
    const authInfo = readAuthInfo()
    const currentRole = authInfo?.role || null
    const currentUserId = authInfo?.id || null
    if (!currentRole) return
    if (fetching.value) return

    const userMatches = isSameRbacUser(
      loadedUserId.value,
      loadedRole.value,
      currentUserId,
      currentRole,
    )

    if (!force && loaded.value && userMatches && catalog.value) return

    fetching.value = true
    try {
      const { get } = useApi()
      const res = await get<RbacMeResponse>('/rbac/me')
      permissions.value = res.permissions || {}
      catalog.value = res.catalog || null
      loadedRole.value = res.role
      loadedUserId.value = res.user_id ?? currentUserId
      allowedRoles.value = normalizeAllowedRoles(res.role, res.allowed_roles)
      loaded.value = true
      persistToStorage(
        res.role,
        permissions.value,
        catalog.value,
        loadedUserId.value,
        allowedRoles.value,
      )
    } catch {
      hydrateFromStorage()
    } finally {
      fetching.value = false
    }
  }

  function effectiveRole(): string | null {
    return readAuthInfo()?.role ?? loadedRole.value
  }

  function effectiveAllowedRoles(): string[] {
    const role = effectiveRole()
    const fromAuth = readAuthInfo()?.allowed_roles
    const base = allowedRoles.value.length ? allowedRoles.value : (fromAuth ?? [])
    return normalizeAllowedRoles(role, base)
  }

  const isAdmin = computed(() => effectiveRole() === 'admin')

  function can(featureKey: string, action: RbacActionKey = 'view'): boolean {
    hydrateFromStorage()
    return evaluatePermission(
      effectiveRole(),
      permissions.value,
      loaded.value,
      featureKey,
      action,
      effectiveAllowedRoles(),
    )
  }

  function canAny(checks: Array<[string, RbacActionKey?]>): boolean {
    return checks.some(([featureKey, action]) => can(featureKey, action ?? 'view'))
  }

  function canAccessPath(path: string): boolean {
    hydrateFromStorage()
    return evaluatePathAccess(
      path,
      effectiveRole(),
      permissions.value,
      loaded.value,
      catalog.value,
      effectiveAllowedRoles(),
    )
  }

  function firstAllowedRoute(): string {
    hydrateFromStorage()
    return firstAllowedPath(
      effectiveRole(),
      permissions.value,
      loaded.value,
      catalog.value,
      effectiveAllowedRoles(),
    )
  }

  /**
   * Item navigasi lintas modul untuk user non-admin yang diberi akses
   * ke role atau fitur dari modul lain oleh Admin.
   */
  function extraCrossModuleNavItems(currentModule: string): NavigationMenuItem[] {
    hydrateFromStorage()
    const role = effectiveRole()
    if (!role || role === 'admin') return []

    const extras: NavigationMenuItem[] = []
    const seen = new Set<string>()
    const features = catalog.value?.features ?? []

    // 1. Tautan beranda untuk setiap role yang diizinkan (di luar modul aktif)
    for (const allowedRole of effectiveAllowedRoles()) {
      if (allowedRole === currentModule) continue
      if (!can(`${allowedRole}.dashboard`, 'view')) continue

      const dashFeat = features.find(f => f.key === `${allowedRole}.dashboard` && !f.admin_only)
      const navItem = dashFeat?.nav_items[0] ?? ROLE_HOME_NAV[allowedRole]
      if (!navItem || seen.has(navItem.to)) continue

      seen.add(navItem.to)
      extras.push({
        label: navItem.label,
        icon: navItem.icon,
        to: navItem.to,
        exact: true,
      })
    }

    // 2. Fitur lintas modul yang diizinkan (tanpa duplikasi dan tanpa admin.rbac)
    for (const feat of features) {
      if (feat.admin_only || feat.key === 'admin.rbac') continue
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
    loadedUserId,
    allowedRoles,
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
