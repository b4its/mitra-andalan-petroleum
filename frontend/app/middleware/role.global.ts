const PROTECTED_ROLES = ['admin', 'operations', 'marketing', 'finance', 'accounting']

export default defineNuxtRouteMiddleware(async (to) => {
  if (import.meta.server) return

  const raw = localStorage.getItem('auth')
  let user: { role?: string } | null = null
  if (raw) {
    try {
      user = JSON.parse(raw)
    } catch {
      localStorage.removeItem('auth')
      user = null
    }
  }

  const { fetchMyPermissions, canAccessPath, firstAllowedRoute } = useRbac()

  if (to.path === '/') {
    if (user?.role) {
      await fetchMyPermissions()
      return navigateTo(firstAllowedRoute())
    }
    return navigateTo('/login')
  }

  const firstSegment = to.path.split('/')[1]
  if (!PROTECTED_ROLES.includes(firstSegment || '')) return

  if (!user?.role) {
    return navigateTo('/login')
  }

  // Halaman RBAC khusus Administrator
  if (to.path === '/admin/rbac' || to.path.startsWith('/admin/rbac/')) {
    if (user.role !== 'admin') {
      await fetchMyPermissions()
      return navigateTo(firstAllowedRoute())
    }
    return
  }

  // Admin dapat mengakses seluruh halaman
  if (user.role === 'admin') return

  await fetchMyPermissions()

  if (to.path === `/${user.role}/profile`) return

  if (!canAccessPath(to.path)) {
    const fallback = firstAllowedRoute()
    if (fallback !== to.path) {
      return navigateTo(fallback)
    }
  }
})
