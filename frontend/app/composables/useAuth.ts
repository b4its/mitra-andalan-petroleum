import type { AuthUser } from '~/types'

export function useAuth() {
  const user = ref<AuthUser | null>(null)

  function loadUser() {
    if (import.meta.server) return
    const raw = localStorage.getItem('auth')
    if (!raw) {
      user.value = null
      return
    }
    try {
      user.value = JSON.parse(raw)
    } catch {
      // localStorage berisi data korup — buang agar tidak crash startup.
      localStorage.removeItem('auth')
      user.value = null
    }
  }

  function setUser(newUser: AuthUser) {
    localStorage.setItem('auth', JSON.stringify(newUser))
    user.value = newUser
    const { syncFromLogin } = useRbac()
    syncFromLogin(newUser.role, newUser.permissions, newUser.id, newUser.allowed_roles)
  }

  function logout() {
    localStorage.removeItem('auth')
    user.value = null
    const { clearRbac } = useRbac()
    clearRbac()
  }

  const isLoggedIn = computed(() => !!user.value)

  onMounted(loadUser)

  return { user, isLoggedIn, loadUser, setUser, logout }
}
