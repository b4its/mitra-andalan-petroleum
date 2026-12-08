<script setup lang="ts">
import type {
  RbacActionKey,
  RbacFeatureMeta,
  RbacRolePermissionMap,
  RbacUserPermissionsResponse,
  RbacUsersListResponse,
  RbacUserSummary,
} from '~/types/rbac'
import { roleModules } from '~/utils/rbac'

definePageMeta({ layout: 'admin' })

const toast = useToast()
const { get, put, post } = useApi()
const { user: currentUser } = useAuth()
const { isAdmin, fetchMyPermissions } = useRbac()

// ── State utama ───────────────────────────────────────────────
const activeTab = ref<'users' | 'summary'>('users')

// Filter daftar user di panel pemilih (Tab 1)
const userRoleFilter = ref<string>('all')
const userSearch = ref('')
const selectedUserId = ref<string>('')

// Filter daftar ringkasan user (Tab 2)
const summaryRoleFilter = ref<string>('all')
const summarySearch = ref('')

// Filter fitur granular pada panel editor
const featureSearch = ref('')
const moduleFilter = ref<string>('all')
const accessFilter = ref<'all' | 'enabled' | 'disabled'>('all')

// Loading & modal states
const loadingUserDetail = ref(false)
const userDetailError = ref<string | null>(null)
const saving = ref(false)
const resetting = ref(false)
const copying = ref(false)
const updatingPrimaryRole = ref(false)
const copyModalOpen = ref(false)
const copySourceUserId = ref<string>('')
const resetConfirmOpen = ref(false)

// Data user terpilih (original vs draft lokal)
const selectedUserDetail = ref<RbacUserPermissionsResponse | null>(null)
const originalAllowedRoles = ref<string[]>([])
const draftAllowedRoles = ref<string[]>([])
const originalPermissions = ref<RbacRolePermissionMap>({})
const draftPermissions = ref<RbacRolePermissionMap>({})

const roleColorMap: Record<string, 'neutral' | 'info' | 'warning' | 'success' | 'error' | 'primary'> = {
  admin: 'error',
  finance: 'success',
  accounting: 'primary',
  marketing: 'info',
  operations: 'warning',
}

// ── Fetch daftar user & katalog RBAC ──────────────────────────
const {
  data: usersListData,
  pending: pendingUsers,
  error: usersListError,
  refresh: refreshUsersList,
} = await useAsyncData<RbacUsersListResponse>(
  'admin-rbac-users-list',
  () => get<RbacUsersListResponse>('/rbac/users'),
  { server: false },
)

const catalog = computed(() => usersListData.value?.catalog)
const roles = computed(() => catalog.value?.roles ?? [])
const modules = computed(() => catalog.value?.modules ?? [])
const actionsMeta = computed(() => catalog.value?.actions ?? [])
const features = computed(() => catalog.value?.features ?? [])
const allUsers = computed<RbacUserSummary[]>(() => usersListData.value?.items ?? [])
const roleCounts = computed<Record<string, number>>(() => usersListData.value?.role_counts ?? {})

const roleLabelMap = computed<Record<string, string>>(() => {
  const map: Record<string, string> = {}
  for (const r of roles.value) {
    map[r.key] = r.label
  }
  return map
})

const actionLabelMap = computed<Record<string, string>>(() => {
  const map: Record<string, string> = {}
  for (const a of actionsMeta.value) {
    map[a.key] = a.label
  }
  return map
})

// ── Filter daftar user ────────────────────────────────────────
function filterUserList(users: RbacUserSummary[], roleKey: string, queryText: string): RbacUserSummary[] {
  const q = queryText.trim().toLowerCase()
  return users.filter((u) => {
    if (roleKey !== 'all' && u.role !== roleKey) return false
    if (!q) return true
    return (
      u.name.toLowerCase().includes(q)
      || u.email.toLowerCase().includes(q)
      || u.role.toLowerCase().includes(q)
    )
  })
}

const filteredSelectorUsers = computed(() =>
  filterUserList(allUsers.value, userRoleFilter.value, userSearch.value),
)

const filteredSummaryUsers = computed(() =>
  filterUserList(allUsers.value, summaryRoleFilter.value, summarySearch.value),
)

const selectedUserSummary = computed(() =>
  allUsers.value.find(u => u.id === selectedUserId.value) ?? null,
)

const isSelectedUserLocked = computed(() =>
  Boolean(selectedUserDetail.value?.locked || selectedUserDetail.value?.user.role === 'admin'),
)

const primaryRole = computed(() => selectedUserDetail.value?.user.role ?? '')

// ── Sinkronisasi detail user terpilih ─────────────────────────
function clonePermMap(src: RbacRolePermissionMap): RbacRolePermissionMap {
  return JSON.parse(JSON.stringify(src || {}))
}

function applyUserDetail(detail: RbacUserPermissionsResponse) {
  selectedUserDetail.value = detail
  const allowed = detail.allowed_roles?.length
    ? Array.from(new Set([detail.user.role, ...detail.allowed_roles]))
    : [detail.user.role]
  originalAllowedRoles.value = [...allowed]
  draftAllowedRoles.value = [...allowed]
  originalPermissions.value = clonePermMap(detail.permissions)
  draftPermissions.value = clonePermMap(detail.permissions)
}

async function loadUserDetail(userId: string) {
  if (!userId) {
    selectedUserDetail.value = null
    return
  }
  loadingUserDetail.value = true
  userDetailError.value = null
  try {
    const res = await get<RbacUserPermissionsResponse>(`/rbac/users/${userId}`)
    applyUserDetail(res)
  } catch (err) {
    userDetailError.value = err instanceof Error ? err.message : 'Gagal memuat detail hak akses pengguna.'
  } finally {
    loadingUserDetail.value = false
  }
}

watch(
  allUsers,
  (list) => {
    if (!list.length) return
    const exists = list.some(u => u.id === selectedUserId.value)
    if (!exists) {
      const preferred = list.find(u => !u.locked) ?? list[0]
      if (preferred) {
        selectedUserId.value = preferred.id
      }
    }
  },
  { immediate: true },
)

watch(selectedUserId, (newId) => {
  if (newId) {
    loadUserDetail(newId)
  }
})

// ── Hitung perubahan belum disimpan ───────────────────────────
const pendingPermissionChanges = computed(() => {
  const changes: Array<{ feature_key: string, action: string, allowed: boolean }> = []
  for (const feat of features.value) {
    for (const act of feat.actions) {
      const dVal = Boolean(draftPermissions.value[feat.key]?.[act])
      const oVal = Boolean(originalPermissions.value[feat.key]?.[act])
      if (dVal !== oVal) {
        changes.push({ feature_key: feat.key, action: act, allowed: dVal })
      }
    }
  }
  return changes
})

const hasAllowedRolesChanged = computed(() => {
  const dSet = new Set(draftAllowedRoles.value)
  const oSet = new Set(originalAllowedRoles.value)
  if (dSet.size !== oSet.size) return true
  for (const r of dSet) {
    if (!oSet.has(r)) return true
  }
  return false
})

const pendingChangeCount = computed(
  () => pendingPermissionChanges.value.length + (hasAllowedRolesChanged.value ? 1 : 0),
)

const draftAllowedCount = computed(() => {
  let allowed = 0
  let total = 0
  for (const feat of features.value) {
    for (const act of feat.actions) {
      total++
      if (draftPermissions.value[feat.key]?.[act]) allowed++
    }
  }
  return { allowed, total }
})

// ── Filter fitur ──────────────────────────────────────────────
const filteredFeatures = computed(() => {
  const q = featureSearch.value.trim().toLowerCase()
  return features.value.filter((f) => {
    if (moduleFilter.value !== 'all' && f.module !== moduleFilter.value) {
      return false
    }

    const hasAny = f.actions.some(a => Boolean(draftPermissions.value[f.key]?.[a]))
    if (accessFilter.value === 'enabled' && !hasAny) return false
    if (accessFilter.value === 'disabled' && hasAny) return false

    if (!q) return true
    return (
      f.label.toLowerCase().includes(q)
      || f.description.toLowerCase().includes(q)
      || f.key.toLowerCase().includes(q)
      || f.routes.some(r => r.toLowerCase().includes(q))
    )
  })
})

const groupedFeatures = computed(() => {
  return modules.value
    .map(mod => ({
      module: mod,
      features: filteredFeatures.value.filter(f => f.module === mod.key),
    }))
    .filter(group => group.features.length > 0)
})

// ── Toggle Role yang Boleh Diakses ────────────────────────────
function defaultActionsForRole(feat: RbacFeatureMeta, roleKey: string): RbacActionKey[] {
  if (feat.admin_only) return []
  if (feat.default_roles && roleKey in feat.default_roles) {
    return feat.default_roles[roleKey] ?? []
  }
  return roleModules(roleKey).includes(feat.module) ? feat.actions : []
}

function ensureFeatureDraft(featureKey: string) {
  if (!draftPermissions.value[featureKey]) {
    draftPermissions.value[featureKey] = {}
  }
}

function isRoleAllowed(roleKey: string): boolean {
  return draftAllowedRoles.value.includes(roleKey)
}

function toggleAllowedRole(roleKey: string, enabled: boolean) {
  if (isSelectedUserLocked.value || !selectedUserDetail.value) return
  if (roleKey === primaryRole.value) return

  if (enabled) {
    if (!draftAllowedRoles.value.includes(roleKey)) {
      draftAllowedRoles.value = [...draftAllowedRoles.value, roleKey]
    }
    for (const feat of features.value) {
      if (feat.admin_only) continue
      const defaults = defaultActionsForRole(feat, roleKey)
      if (!defaults.length) continue
      ensureFeatureDraft(feat.key)
      const target = draftPermissions.value[feat.key]!
      for (const act of defaults) {
        target[act] = true
      }
    }
  } else {
    const remainingRoles = draftAllowedRoles.value.filter(r => r !== roleKey)
    draftAllowedRoles.value = remainingRoles
    for (const feat of features.value) {
      if (feat.admin_only) continue
      const belongedToRemoved = defaultActionsForRole(feat, roleKey).length > 0
      const coveredByRemaining = remainingRoles.some(r => defaultActionsForRole(feat, r).length > 0)
      if (belongedToRemoved && !coveredByRemaining) {
        ensureFeatureDraft(feat.key)
        const target = draftPermissions.value[feat.key]!
        for (const act of feat.actions) {
          target[act] = false
        }
      }
    }
  }
}

// ── Mutasi draft izin fitur & aksi ────────────────────────────
function isActionAllowed(featureKey: string, action: string): boolean {
  return Boolean(draftPermissions.value[featureKey]?.[action])
}

function isFeatureAnyEnabled(feat: RbacFeatureMeta): boolean {
  return feat.actions.some(a => isActionAllowed(feat.key, a))
}

function isFeatureAllEnabled(feat: RbacFeatureMeta): boolean {
  return feat.actions.length > 0 && feat.actions.every(a => isActionAllowed(feat.key, a))
}

function toggleAction(feat: RbacFeatureMeta, action: RbacActionKey, value: boolean) {
  if (isSelectedUserLocked.value || feat.admin_only) return
  ensureFeatureDraft(feat.key)
  const target = draftPermissions.value[feat.key]!

  target[action] = value

  // Bila mengaktifkan aksi selain 'view', otomatis aktifkan 'view'
  if (value && action !== 'view' && feat.actions.includes('view')) {
    target.view = true
  }
  // Bila menonaktifkan 'view', otomatis nonaktifkan aksi lain di fitur yang sama
  if (!value && action === 'view') {
    for (const act of feat.actions) {
      target[act] = false
    }
  }
}

function toggleWholeFeature(feat: RbacFeatureMeta, value: boolean) {
  if (isSelectedUserLocked.value || feat.admin_only) return
  ensureFeatureDraft(feat.key)
  const target = draftPermissions.value[feat.key]!
  for (const act of feat.actions) {
    target[act] = value
  }
}

function isModuleAllEnabled(moduleKey: string): boolean {
  const modFeatures = features.value.filter(f => f.module === moduleKey && !f.admin_only)
  if (!modFeatures.length) return false
  return modFeatures.every(f => isFeatureAllEnabled(f))
}

function toggleWholeModule(moduleKey: string, value: boolean) {
  if (isSelectedUserLocked.value) return
  for (const feat of features.value) {
    if (feat.module !== moduleKey || feat.admin_only) continue
    toggleWholeFeature(feat, value)
  }
}

function toggleAllFeatures(value: boolean) {
  if (isSelectedUserLocked.value) return
  for (const feat of features.value) {
    if (feat.admin_only) continue
    toggleWholeFeature(feat, value)
  }
}

function discardDraft() {
  draftAllowedRoles.value = [...originalAllowedRoles.value]
  draftPermissions.value = clonePermMap(originalPermissions.value)
}

// ── Simpan / Reset / Salin / Ubah Role Utama ──────────────────
async function saveUserPermissions() {
  if (saving.value || isSelectedUserLocked.value || !selectedUserDetail.value) return
  const payloadItems: Array<{ feature_key: string, action: string, allowed: boolean }> = []

  for (const feat of features.value) {
    if (feat.admin_only) continue
    for (const act of feat.actions) {
      payloadItems.push({
        feature_key: feat.key,
        action: act,
        allowed: Boolean(draftPermissions.value[feat.key]?.[act]),
      })
    }
  }

  const targetUserId = selectedUserDetail.value.user.id
  saving.value = true
  try {
    const res = await put<
      RbacUserPermissionsResponse,
      { allowed_roles: string[], permissions: typeof payloadItems }
    >(`/rbac/users/${targetUserId}/permissions`, {
      allowed_roles: draftAllowedRoles.value,
      permissions: payloadItems,
    })
    applyUserDetail(res)
    toast.add({
      title: 'Hak Akses Disimpan',
      description: `Hak akses untuk "${res.user.name}" berhasil diperbarui.`,
      color: 'success',
      icon: 'i-lucide-shield-check',
    })
    await refreshUsersList()
    if (targetUserId === currentUser.value?.id) {
      await fetchMyPermissions(true)
    }
  } catch (err) {
    toast.add({
      title: 'Gagal Menyimpan',
      description: err instanceof Error ? err.message : 'Gagal memperbarui hak akses pengguna.',
      color: 'error',
    })
  } finally {
    saving.value = false
  }
}

async function confirmResetUser() {
  if (resetting.value || isSelectedUserLocked.value || !selectedUserDetail.value) return
  const targetUserId = selectedUserDetail.value.user.id
  resetting.value = true
  try {
    const res = await post<RbacUserPermissionsResponse, Record<string, never>>(
      `/rbac/users/${targetUserId}/reset`,
      {},
    )
    applyUserDetail(res)
    resetConfirmOpen.value = false
    toast.add({
      title: 'Hak Akses Direset',
      description: `Hak akses "${res.user.name}" dikembalikan ke default role "${roleLabelMap.value[res.user.role] || res.user.role}".`,
      color: 'success',
    })
    await refreshUsersList()
    if (targetUserId === currentUser.value?.id) {
      await fetchMyPermissions(true)
    }
  } catch (err) {
    toast.add({
      title: 'Gagal Reset',
      description: err instanceof Error ? err.message : 'Gagal mereset hak akses pengguna.',
      color: 'error',
    })
  } finally {
    resetting.value = false
  }
}

const copySourceCandidates = computed(() =>
  allUsers.value
    .filter(u => u.id !== selectedUserId.value)
    .map(u => ({
      label: `${u.name} (${roleLabelMap.value[u.role] || u.role})`,
      value: u.id,
    })),
)

function openCopyModal() {
  copySourceUserId.value = copySourceCandidates.value[0]?.value ?? ''
  copyModalOpen.value = true
}

async function confirmCopyUser() {
  if (copying.value || isSelectedUserLocked.value || !selectedUserDetail.value || !copySourceUserId.value) return
  const targetUserId = selectedUserDetail.value.user.id
  copying.value = true
  try {
    const res = await post<RbacUserPermissionsResponse, { source_user_id: string }>(
      `/rbac/users/${targetUserId}/copy`,
      { source_user_id: copySourceUserId.value },
    )
    applyUserDetail(res)
    copyModalOpen.value = false
    toast.add({
      title: 'Hak Akses Disalin',
      description: `Konfigurasi role dan izin fitur berhasil disalin ke "${res.user.name}".`,
      color: 'success',
    })
    await refreshUsersList()
    if (targetUserId === currentUser.value?.id) {
      await fetchMyPermissions(true)
    }
  } catch (err) {
    toast.add({
      title: 'Gagal Menyalin',
      description: err instanceof Error ? err.message : 'Gagal menyalin hak akses dari pengguna lain.',
      color: 'error',
    })
  } finally {
    copying.value = false
  }
}

async function onChangePrimaryRole(newRole: string) {
  const detail = selectedUserDetail.value
  if (!detail || !newRole || newRole === detail.user.role || updatingPrimaryRole.value) return
  updatingPrimaryRole.value = true
  try {
    await put<{ id: string, role: string }, { role: string }>(
      `/rbac/users/${detail.user.id}/role`,
      { role: newRole },
    )
    toast.add({
      title: 'Role Utama Diperbarui',
      description: `${detail.user.name} sekarang memiliki role utama "${roleLabelMap.value[newRole] || newRole}".`,
      color: 'success',
    })
    await Promise.all([refreshUsersList(), loadUserDetail(detail.user.id)])
    if (detail.user.id === currentUser.value?.id) {
      await fetchMyPermissions(true)
    }
  } catch (err) {
    toast.add({
      title: 'Gagal Mengubah Role',
      description: err instanceof Error ? err.message : 'Tidak dapat mengubah role utama pengguna.',
      color: 'error',
    })
  } finally {
    updatingPrimaryRole.value = false
  }
}

function manageUserInEditor(userId: string) {
  selectedUserId.value = userId
  activeTab.value = 'users'
}

const tabItems = [
  { label: 'Hak Akses Per User', icon: 'i-lucide-user-cog', value: 'users' },
  { label: 'Ringkasan Akses User', icon: 'i-lucide-table-properties', value: 'summary' },
]

async function refreshAll() {
  await refreshUsersList()
  if (selectedUserId.value) {
    await loadUserDetail(selectedUserId.value)
  }
}
</script>

<template>
  <UDashboardPanel id="admin-rbac">
    <template #header>
      <UDashboardNavbar title="Hak Akses (RBAC)" :ui="{ right: 'gap-2' }">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
        <template #right>
          <UBadge v-if="pendingChangeCount > 0" color="warning" variant="subtle">
            <span class="sm:hidden">{{ pendingChangeCount }} ubah</span>
            <span class="hidden sm:inline">{{ pendingChangeCount }} perubahan belum disimpan</span>
          </UBadge>
          <UButton
            icon="i-lucide-refresh-cw"
            color="neutral"
            variant="ghost"
            :loading="pendingUsers || loadingUserDetail"
            @click="refreshAll()"
          >
            <span class="hidden sm:inline">Muat Ulang</span>
          </UButton>
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <div class="space-y-6 p-4 lg:p-6 min-w-0">
        <!-- Guard ketat jika bukan Admin -->
        <UAlert
          v-if="!isAdmin"
          color="error"
          variant="subtle"
          icon="i-lucide-shield-alert"
          title="Akses Ditolak"
          description="Halaman manajemen Role-Based Access Control (RBAC) hanya dapat diakses oleh Administrator."
        />

        <template v-else>
          <!-- Error banner jika gagal memuat daftar user -->
          <UAlert
            v-if="usersListError"
            color="error"
            variant="subtle"
            icon="i-lucide-alert-triangle"
            title="Gagal Memuat Data RBAC"
            :description="usersListError.message"
          />

          <!-- Ringkasan Atas -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <UCard class="min-w-0">
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Total Pengguna
                  </p>
                  <p class="mt-1 text-2xl font-bold">
                    {{ roleCounts.all ?? allUsers.length }}
                  </p>
                </div>
                <div class="rounded-lg bg-primary/10 p-2.5 shrink-0 text-primary">
                  <UIcon name="i-lucide-users" class="size-5" />
                </div>
              </div>
            </UCard>

            <UCard class="min-w-0">
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Fitur Terkelola
                  </p>
                  <p class="mt-1 text-2xl font-bold">
                    {{ features.length }}
                  </p>
                </div>
                <div class="rounded-lg bg-info/10 p-2.5 shrink-0 text-info">
                  <UIcon name="i-lucide-layers" class="size-5" />
                </div>
              </div>
            </UCard>

            <UCard class="min-w-0">
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Pengguna Terpilih
                  </p>
                  <p class="mt-1 text-lg font-bold truncate">
                    {{ selectedUserDetail?.user.name || selectedUserSummary?.name || '-' }}
                  </p>
                  <p class="text-xs text-muted capitalize">
                    Role utama: {{ roleLabelMap[primaryRole] || primaryRole || '-' }}
                  </p>
                </div>
                <div class="rounded-lg bg-warning/10 p-2.5 shrink-0 text-warning">
                  <UIcon name="i-lucide-user-check" class="size-5" />
                </div>
              </div>
            </UCard>

            <UCard class="min-w-0">
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Akses Aktif User Ini
                  </p>
                  <p class="mt-1 text-2xl font-bold">
                    {{ draftAllowedRoles.length }} Role
                  </p>
                  <p class="text-xs text-muted">
                    {{ draftAllowedCount.allowed }} / {{ draftAllowedCount.total }} izin fitur aktif
                  </p>
                </div>
                <div class="rounded-lg bg-success/10 p-2.5 shrink-0 text-success">
                  <UIcon name="i-lucide-key-round" class="size-5" />
                </div>
              </div>
            </UCard>
          </div>

          <!-- Navigasi Tab -->
          <UTabs v-model="activeTab" :items="tabItems" class="w-full" />

          <!-- ════════════════════════════════════════════════════════
               TAB 1: HAK AKSES PER USER
               ════════════════════════════════════════════════════════ -->
          <div v-if="activeTab === 'users'" class="grid grid-cols-1 gap-6 xl:grid-cols-12">
            <!-- Panel Kiri: Filter Role + Pencarian + Daftar User -->
            <div class="xl:col-span-4 space-y-4 min-w-0">
              <UCard>
                <template #header>
                  <div class="flex items-center justify-between gap-2">
                    <div>
                      <h3 class="font-semibold text-base">
                        Pilih Pengguna
                      </h3>
                      <p class="text-xs text-muted">
                        Filter berdasarkan role utama atau cari nama/email.
                      </p>
                    </div>
                    <UBadge color="neutral" variant="subtle">
                      {{ filteredSelectorUsers.length }} user
                    </UBadge>
                  </div>
                </template>

                <div class="space-y-3">
                  <!-- Filter Role dengan jumlah user -->
                  <div class="flex flex-wrap gap-1.5">
                    <UButton
                      size="xs"
                      :color="userRoleFilter === 'all' ? 'primary' : 'neutral'"
                      :variant="userRoleFilter === 'all' ? 'solid' : 'soft'"
                      @click="userRoleFilter = 'all'"
                    >
                      Semua Role ({{ roleCounts.all ?? allUsers.length }})
                    </UButton>
                    <UButton
                      v-for="r in roles"
                      :key="r.key"
                      size="xs"
                      :color="userRoleFilter === r.key ? 'primary' : 'neutral'"
                      :variant="userRoleFilter === r.key ? 'solid' : 'soft'"
                      @click="userRoleFilter = r.key"
                    >
                      {{ r.label }} ({{ roleCounts[r.key] ?? 0 }})
                    </UButton>
                  </div>

                  <!-- Search Input -->
                  <UInput
                    v-model="userSearch"
                    icon="i-lucide-search"
                    placeholder="Cari nama atau email pengguna..."
                    class="w-full"
                  />

                  <!-- Daftar User -->
                  <div v-if="pendingUsers" class="space-y-2 pt-1">
                    <USkeleton v-for="i in 5" :key="i" class="h-16 rounded-lg" />
                  </div>
                  <div v-else-if="filteredSelectorUsers.length === 0" class="py-6">
                    <UEmpty
                      icon="i-lucide-user-x"
                      title="Pengguna tidak ditemukan"
                      description="Ubah filter role atau kata kunci pencarian."
                    />
                  </div>
                  <div v-else class="space-y-2 max-h-[34rem] overflow-y-auto pr-1">
                    <button
                      v-for="u in filteredSelectorUsers"
                      :key="u.id"
                      type="button"
                      class="w-full text-left rounded-xl border p-3 transition-all cursor-pointer"
                      :class="
                        selectedUserId === u.id
                          ? 'border-primary bg-primary/5 ring-2 ring-primary/25'
                          : 'border-default bg-default hover:border-primary/40 hover:bg-elevated/40'
                      "
                      @click="selectedUserId = u.id"
                    >
                      <div class="flex items-start justify-between gap-2">
                        <div class="min-w-0">
                          <div class="flex items-center gap-1.5">
                            <span class="font-medium text-sm text-highlighted truncate">
                              {{ u.name }}
                            </span>
                            <UBadge
                              v-if="u.id === currentUser?.id"
                              color="neutral"
                              variant="soft"
                              size="xs"
                            >
                              Anda
                            </UBadge>
                          </div>
                          <p class="text-xs text-muted truncate">
                            {{ u.email }}
                          </p>
                        </div>
                        <UIcon
                          v-if="u.locked"
                          name="i-lucide-lock"
                          class="size-4 text-muted shrink-0 mt-0.5"
                        />
                      </div>

                      <div class="mt-2.5 flex flex-wrap items-center justify-between gap-2">
                        <UBadge
                          :color="roleColorMap[u.role] ?? 'neutral'"
                          variant="subtle"
                          size="xs"
                          class="capitalize"
                        >
                          {{ roleLabelMap[u.role] || u.role }}
                        </UBadge>
                        <div class="flex items-center gap-2 text-[11px] text-muted">
                          <span>{{ u.allowed_roles.length }} Role</span>
                          <span>•</span>
                          <span class="font-medium text-highlighted">
                            {{ u.allowed_count }}/{{ u.total_count }} izin
                          </span>
                        </div>
                      </div>
                    </button>
                  </div>
                </div>
              </UCard>
            </div>

            <!-- Panel Kanan: Editor Hak Akses Per User -->
            <div class="xl:col-span-8 space-y-5 min-w-0">
              <UAlert
                v-if="userDetailError"
                color="error"
                variant="subtle"
                icon="i-lucide-alert-triangle"
                title="Gagal Memuat Detail Pengguna"
                :description="userDetailError"
              />

              <div v-if="loadingUserDetail && !selectedUserDetail" class="space-y-4">
                <USkeleton v-for="i in 4" :key="i" class="h-36 rounded-xl" />
              </div>

              <UEmpty
                v-else-if="!selectedUserDetail"
                icon="i-lucide-mouse-pointer-click"
                title="Belum ada pengguna terpilih"
                description="Pilih pengguna di daftar sebelah kiri untuk mengatur hak aksesnya."
              />

              <template v-else>
                <!-- Header Identitas User & Role Utama -->
                <UCard>
                  <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <div class="space-y-1">
                      <div class="flex flex-wrap items-center gap-2">
                        <h2 class="text-lg font-bold text-highlighted">
                          {{ selectedUserDetail.user.name }}
                        </h2>
                        <UBadge
                          :color="roleColorMap[selectedUserDetail.user.role] ?? 'neutral'"
                          variant="subtle"
                          class="capitalize"
                        >
                          {{ roleLabelMap[selectedUserDetail.user.role] || selectedUserDetail.user.role }}
                        </UBadge>
                        <UBadge
                          v-if="selectedUserDetail.user.id === currentUser?.id"
                          color="neutral"
                          variant="soft"
                          size="xs"
                        >
                          Akun Anda
                        </UBadge>
                      </div>
                      <p class="text-sm text-muted">
                        {{ selectedUserDetail.user.email }}
                      </p>
                    </div>

                    <div class="flex flex-wrap items-center gap-2 w-full sm:w-auto">
                      <span class="text-xs font-medium text-muted">Role Utama:</span>
                      <USelect
                        :model-value="selectedUserDetail.user.role"
                        :items="roles.map(r => ({ label: r.label, value: r.key }))"
                        :disabled="updatingPrimaryRole || selectedUserDetail.user.id === currentUser?.id"
                        class="w-full sm:w-44"
                        @update:model-value="(val: string) => onChangePrimaryRole(val)"
                      />
                    </div>
                  </div>
                </UCard>

                <!-- Info bila user memiliki role utama Admin -->
                <UAlert
                  v-if="isSelectedUserLocked"
                  color="info"
                  variant="subtle"
                  icon="i-lucide-lock"
                  title="Akun Administrator Terkunci (Akses Penuh)"
                  description="Pengguna dengan role utama Admin selalu memiliki akses penuh ke seluruh role dan fitur termasuk halaman RBAC ini agar sistem tidak pernah terkunci. Pilih pengguna non-admin untuk mengatur role yang boleh diakses dan izin fiturnya."
                />

                <!-- Bagian 1: Role yang Boleh Diakses -->
                <UCard>
                  <template #header>
                    <div class="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h3 class="font-semibold text-base">
                          Role yang Boleh Diakses
                        </h3>
                        <p class="text-xs text-muted">
                          Pilih role mana saja yang dapat diakses pengguna ini. Mencentang role otomatis mengaktifkan izin default role tersebut di matriks fitur di bawah.
                        </p>
                      </div>
                      <UBadge color="primary" variant="subtle">
                        {{ draftAllowedRoles.length }} role aktif
                      </UBadge>
                    </div>
                  </template>

                  <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    <label
                      v-for="r in roles"
                      :key="r.key"
                      class="flex items-start gap-3 rounded-xl border p-3.5 transition-all"
                      :class="[
                        isRoleAllowed(r.key)
                          ? 'border-primary bg-primary/5'
                          : 'border-default bg-default',
                        isSelectedUserLocked || r.key === primaryRole
                          ? 'opacity-80 cursor-not-allowed'
                          : 'cursor-pointer hover:border-primary/50',
                      ]"
                    >
                      <UCheckbox
                        :model-value="isRoleAllowed(r.key)"
                        :disabled="isSelectedUserLocked || r.key === primaryRole"
                        class="mt-0.5"
                        @update:model-value="(val: boolean | 'indeterminate') => toggleAllowedRole(r.key, val === true)"
                      />
                      <div class="min-w-0 flex-1 space-y-1">
                        <div class="flex flex-wrap items-center gap-1.5">
                          <UBadge
                            :color="r.color"
                            variant="subtle"
                            size="xs"
                            class="capitalize font-semibold"
                          >
                            {{ r.label }}
                          </UBadge>
                          <UBadge
                            v-if="r.key === primaryRole"
                            color="primary"
                            variant="soft"
                            size="xs"
                          >
                            Role Utama
                          </UBadge>
                        </div>
                        <p class="text-xs text-muted line-clamp-2">
                          {{ r.description }}
                        </p>
                      </div>
                    </label>
                  </div>
                </UCard>

                <!-- Bagian 2: Toolbar & Matriks Hak Akses Fitur & Aksi -->
                <UCard>
                  <template #header>
                    <div>
                      <h3 class="font-semibold text-base">
                        Hak Akses Fitur &amp; Aksi
                      </h3>
                      <p class="text-xs text-muted">
                        Atur izin detail per fitur dan aksi untuk pengguna terpilih, lalu klik Simpan Perubahan.
                      </p>
                    </div>
                  </template>

                  <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                    <div class="flex flex-wrap items-center gap-2.5 w-full lg:w-auto">
                      <UInput
                        v-model="featureSearch"
                        icon="i-lucide-search"
                        placeholder="Cari fitur, modul, atau rute..."
                        class="w-full sm:w-60"
                      />
                      <USelect
                        v-model="moduleFilter"
                        :items="[
                          { label: 'Semua Modul', value: 'all' },
                          ...modules.map(m => ({ label: m.label, value: m.key })),
                        ]"
                        class="w-full sm:w-44"
                      />
                      <USelect
                        v-model="accessFilter"
                        :items="[
                          { label: 'Semua Status', value: 'all' },
                          { label: 'Aktif', value: 'enabled' },
                          { label: 'Nonaktif', value: 'disabled' },
                        ]"
                        class="w-full sm:w-36"
                      />
                    </div>

                    <div v-if="!isSelectedUserLocked" class="flex flex-wrap items-center gap-2">
                      <UButton
                        size="sm"
                        color="neutral"
                        variant="outline"
                        icon="i-lucide-check-square"
                        @click="toggleAllFeatures(true)"
                      >
                        Aktifkan Semua
                      </UButton>
                      <UButton
                        size="sm"
                        color="neutral"
                        variant="outline"
                        icon="i-lucide-square"
                        @click="toggleAllFeatures(false)"
                      >
                        Nonaktifkan Semua
                      </UButton>
                      <UButton
                        size="sm"
                        color="neutral"
                        variant="soft"
                        icon="i-lucide-copy"
                        :disabled="copySourceCandidates.length === 0"
                        @click="openCopyModal"
                      >
                        Salin dari User Lain
                      </UButton>
                      <UButton
                        size="sm"
                        color="warning"
                        variant="soft"
                        icon="i-lucide-rotate-ccw"
                        @click="resetConfirmOpen = true"
                      >
                        Reset Default Role
                      </UButton>
                      <UButton
                        v-if="pendingChangeCount > 0"
                        size="sm"
                        color="neutral"
                        variant="ghost"
                        @click="discardDraft"
                      >
                        Batal
                      </UButton>
                      <UButton
                        size="sm"
                        color="primary"
                        icon="i-lucide-save"
                        :loading="saving"
                        :disabled="pendingChangeCount === 0"
                        @click="saveUserPermissions"
                      >
                        Simpan Perubahan
                        <template v-if="pendingChangeCount > 0" #trailing>
                          <UBadge size="xs" color="neutral" variant="solid">
                            {{ pendingChangeCount }}
                          </UBadge>
                        </template>
                      </UButton>
                    </div>
                  </div>
                </UCard>

                <!-- Empty state fitur -->
                <UEmpty
                  v-if="groupedFeatures.length === 0"
                  icon="i-lucide-search-x"
                  title="Fitur tidak ditemukan"
                  description="Ubah kata kunci pencarian atau filter modul untuk melihat fitur RBAC."
                />

                <!-- Daftar Modul & Fitur Granular -->
                <div v-else class="space-y-4">
                  <UCard
                    v-for="group in groupedFeatures"
                    :key="group.module.key"
                  >
                    <template #header>
                      <div class="flex flex-wrap items-center justify-between gap-3">
                        <div class="flex items-center gap-3">
                          <div class="rounded-lg bg-primary/10 p-2 text-primary">
                            <UIcon :name="group.module.icon" class="size-5" />
                          </div>
                          <div>
                            <div class="flex items-center gap-2">
                              <h3 class="font-semibold text-base">
                                Modul {{ group.module.label }}
                              </h3>
                              <UBadge
                                v-if="group.module.key === primaryRole"
                                color="primary"
                                variant="subtle"
                                size="xs"
                              >
                                Modul Utama
                              </UBadge>
                              <UBadge
                                v-else-if="isRoleAllowed(group.module.key)"
                                color="success"
                                variant="subtle"
                                size="xs"
                              >
                                Role Diizinkan
                              </UBadge>
                            </div>
                            <p class="text-xs text-muted">
                              {{ group.module.description }}
                            </p>
                          </div>
                        </div>

                        <div v-if="!isSelectedUserLocked" class="flex items-center gap-2">
                          <span class="text-xs text-muted">Semua di modul ini:</span>
                          <USwitch
                            :model-value="isModuleAllEnabled(group.module.key)"
                            @update:model-value="(val: boolean) => toggleWholeModule(group.module.key, val)"
                          />
                        </div>
                      </div>
                    </template>

                    <div class="divide-y divide-default">
                      <div
                        v-for="feat in group.features"
                        :key="feat.key"
                        class="py-4 first:pt-0 last:pb-0 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between"
                      >
                        <!-- Info Fitur -->
                        <div class="space-y-1 max-w-xl">
                          <div class="flex flex-wrap items-center gap-2">
                            <span class="font-medium text-sm text-highlighted">
                              {{ feat.label }}
                            </span>
                            <UBadge
                              color="neutral"
                              variant="soft"
                              size="xs"
                              class="font-mono"
                            >
                              {{ feat.key }}
                            </UBadge>
                            <UBadge
                              v-if="feat.admin_only"
                              color="error"
                              variant="subtle"
                              size="xs"
                              icon="i-lucide-lock"
                            >
                              Khusus Admin
                            </UBadge>
                            <UBadge
                              v-else-if="isFeatureAnyEnabled(feat)"
                              color="success"
                              variant="subtle"
                              size="xs"
                            >
                              Aktif
                            </UBadge>
                          </div>
                          <p class="text-xs text-muted">
                            {{ feat.description }}
                          </p>
                          <div class="flex flex-wrap gap-1 pt-0.5">
                            <span
                              v-for="route in feat.routes"
                              :key="route"
                              class="inline-flex items-center rounded bg-elevated px-1.5 py-0.5 font-mono text-[10px] text-muted"
                            >
                              {{ route }}
                            </span>
                          </div>
                        </div>

                        <!-- Kontrol Aksi Granular -->
                        <div class="flex flex-wrap items-center gap-3 lg:justify-end">
                          <label
                            v-for="act in feat.actions"
                            :key="act"
                            class="flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs transition-colors"
                            :class="[
                              isActionAllowed(feat.key, act)
                                ? 'border-primary/40 bg-primary/5 text-highlighted'
                                : 'border-default bg-default text-muted',
                              isSelectedUserLocked || feat.admin_only
                                ? 'opacity-65 cursor-not-allowed'
                                : 'cursor-pointer hover:border-primary/60',
                            ]"
                          >
                            <USwitch
                              size="xs"
                              :model-value="isActionAllowed(feat.key, act)"
                              :disabled="isSelectedUserLocked || feat.admin_only"
                              @update:model-value="(val: boolean) => toggleAction(feat, act, val)"
                            />
                            <span class="font-medium select-none">
                              {{ actionLabelMap[act] || act }}
                            </span>
                          </label>

                          <div
                            v-if="!isSelectedUserLocked && !feat.admin_only && feat.actions.length > 1"
                            class="flex items-center gap-1.5 sm:pl-2 sm:border-l border-default"
                          >
                            <UButton
                              size="xs"
                              color="neutral"
                              variant="ghost"
                              @click="toggleWholeFeature(feat, !isFeatureAllEnabled(feat))"
                            >
                              {{ isFeatureAllEnabled(feat) ? 'Matikan' : 'Pilih Semua' }}
                            </UButton>
                          </div>
                        </div>
                      </div>
                    </div>
                  </UCard>
                </div>
              </template>
            </div>
          </div>

          <!-- ════════════════════════════════════════════════════════
               TAB 2: RINGKASAN AKSES USER
               ════════════════════════════════════════════════════════ -->
          <div v-else-if="activeTab === 'summary'" class="space-y-4">
            <UCard>
              <div class="flex flex-wrap items-center justify-between gap-3">
                <div class="flex flex-wrap items-center gap-2.5 w-full sm:w-auto">
                  <UInput
                    v-model="summarySearch"
                    icon="i-lucide-search"
                    placeholder="Cari nama atau email pengguna..."
                    class="w-full sm:w-72"
                  />
                  <USelect
                    v-model="summaryRoleFilter"
                    :items="[
                      { label: `Semua Role (${roleCounts.all ?? allUsers.length})`, value: 'all' },
                      ...roles.map(r => ({ label: `${r.label} (${roleCounts[r.key] ?? 0})`, value: r.key })),
                    ]"
                    class="w-full sm:w-52"
                  />
                </div>
                <UButton
                  to="/admin/users"
                  color="neutral"
                  variant="soft"
                  icon="i-lucide-users"
                  size="sm"
                >
                  Buka Manajemen Pengguna
                </UButton>
              </div>
            </UCard>

            <UCard>
              <div v-if="pendingUsers" class="space-y-3">
                <USkeleton v-for="i in 5" :key="i" class="h-12 rounded-lg" />
              </div>
              <div v-else-if="filteredSummaryUsers.length === 0" class="py-8">
                <UEmpty
                  icon="i-lucide-users"
                  title="Pengguna tidak ditemukan"
                  description="Tidak ada pengguna yang cocok dengan filter."
                />
              </div>
              <div v-else class="overflow-x-auto">
                <table class="w-full text-sm">
                  <thead>
                    <tr class="border-b border-default text-left text-xs uppercase tracking-wide text-muted">
                      <th class="py-3 px-4">
                        Pengguna
                      </th>
                      <th class="py-3 px-4">
                        Role Utama
                      </th>
                      <th class="py-3 px-4">
                        Role yang Boleh Diakses
                      </th>
                      <th class="py-3 px-4">
                        Fitur / Aksi Aktif
                      </th>
                      <th class="py-3 px-4 text-right">
                        Aksi
                      </th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-default">
                    <tr v-for="u in filteredSummaryUsers" :key="u.id" class="hover:bg-elevated/30">
                      <td class="py-3 px-4">
                        <div class="flex items-center gap-1.5 font-medium text-highlighted">
                          <span>{{ u.name }}</span>
                          <UBadge
                            v-if="u.id === currentUser?.id"
                            color="neutral"
                            variant="soft"
                            size="xs"
                          >
                            Anda
                          </UBadge>
                          <UIcon
                            v-if="u.locked"
                            name="i-lucide-lock"
                            class="size-3.5 shrink-0 text-muted"
                          />
                        </div>
                        <div class="text-xs text-muted">
                          {{ u.email }}
                        </div>
                      </td>
                      <td class="py-3 px-4">
                        <UBadge
                          :color="roleColorMap[u.role] ?? 'neutral'"
                          variant="subtle"
                          class="capitalize"
                        >
                          {{ roleLabelMap[u.role] || u.role }}
                        </UBadge>
                      </td>
                      <td class="py-3 px-4">
                        <div class="flex flex-wrap gap-1.5">
                          <UBadge
                            v-for="ar in u.allowed_roles"
                            :key="ar"
                            :color="roleColorMap[ar] ?? 'neutral'"
                            :variant="ar === u.role ? 'solid' : 'soft'"
                            size="xs"
                            class="capitalize"
                          >
                            {{ roleLabelMap[ar] || ar }}
                          </UBadge>
                        </div>
                      </td>
                      <td class="py-3 px-4">
                        <UBadge color="neutral" variant="subtle" size="xs">
                          {{ u.allowed_count }} / {{ u.total_count }} izin
                        </UBadge>
                      </td>
                      <td class="py-3 px-4 text-right">
                        <UButton
                          size="xs"
                          color="primary"
                          variant="soft"
                          icon="i-lucide-sliders-horizontal"
                          @click="manageUserInEditor(u.id)"
                        >
                          Kelola Akses
                        </UButton>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </UCard>
          </div>
        </template>
      </div>
    </template>
  </UDashboardPanel>

  <!-- Modal Salin dari User Lain -->
  <UModal v-model:open="copyModalOpen" :ui="{ content: 'w-[calc(100vw-2rem)] sm:max-w-md' }">
    <template #title>
      Salin Hak Akses ke "{{ selectedUserDetail?.user.name }}"
    </template>
    <template #body>
      <div class="space-y-4">
        <p class="text-sm text-muted">
          Daftar role yang boleh diakses dan seluruh izin fitur dari pengguna sumber akan disalin ke
          <span class="font-semibold text-highlighted">{{ selectedUserDetail?.user.name }}</span>
          (role utama tetap dipertahankan dan fitur khusus Admin tetap terkunci).
        </p>
        <UFormField label="Pilih Pengguna Sumber">
          <USelectMenu
            v-model="copySourceUserId"
            value-key="value"
            :items="copySourceCandidates"
            placeholder="Cari atau pilih pengguna..."
            class="w-full"
          />
        </UFormField>
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <UButton color="neutral" variant="ghost" @click="copyModalOpen = false">
          Batal
        </UButton>
        <UButton
          color="primary"
          :loading="copying"
          :disabled="!copySourceUserId"
          @click="confirmCopyUser"
        >
          Salin Hak Akses
        </UButton>
      </div>
    </template>
  </UModal>

  <!-- Modal Konfirmasi Reset Default Role -->
  <UModal v-model:open="resetConfirmOpen" :ui="{ content: 'w-[calc(100vw-2rem)] sm:max-w-md' }">
    <template #title>
      Reset Hak Akses "{{ selectedUserDetail?.user.name }}"?
    </template>
    <template #body>
      <p class="text-sm text-muted">
        Semua akses role tambahan dan penyesuaian izin untuk
        <span class="font-semibold text-highlighted">{{ selectedUserDetail?.user.name }}</span>
        akan dikembalikan ke pengaturan default role utama
        <span class="font-semibold text-highlighted">{{ roleLabelMap[primaryRole] || primaryRole }}</span>.
      </p>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <UButton color="neutral" variant="ghost" @click="resetConfirmOpen = false">
          Batal
        </UButton>
        <UButton color="warning" :loading="resetting" @click="confirmResetUser">
          Ya, Reset Default Role
        </UButton>
      </div>
    </template>
  </UModal>
</template>
