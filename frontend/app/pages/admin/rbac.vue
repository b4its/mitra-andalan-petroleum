<script setup lang="ts">
import type {
  RbacActionKey,
  RbacFeatureMeta,
  RbacMatrixResponse,
  RbacRolePermissionMap,
  RbacRolePermissionsResponse,
} from '~/types/rbac'

definePageMeta({ layout: 'admin' })

const toast = useToast()
const { get, put, post } = useApi()
const { user: currentUser } = useAuth()
const { isAdmin, fetchMyPermissions } = useRbac()

interface UserItem {
  id: string
  name: string
  email: string
  role: string
}

// ── State utama ───────────────────────────────────────────────
const activeTab = ref<'permissions' | 'users' | 'matrix'>('permissions')
const selectedRole = ref<string>('finance')
const featureSearch = ref('')
const moduleFilter = ref<string>('all')
const accessFilter = ref<'all' | 'enabled' | 'disabled'>('all')

const saving = ref(false)
const resetting = ref(false)
const copying = ref(false)
const copyModalOpen = ref(false)
const copySourceRole = ref<string>('marketing')
const resetConfirmOpen = ref(false)

// Draft matriks lokal agar admin bisa mengedit & meninjau diff sebelum menyimpan
const draftMatrix = ref<Record<string, RbacRolePermissionMap>>({})
const originalMatrix = ref<Record<string, RbacRolePermissionMap>>({})

// ── Fetch matriks RBAC & daftar user ──────────────────────────
const {
  data: rbacData,
  pending,
  error: rbacError,
  refresh: refreshMatrix,
} = await useAsyncData<RbacMatrixResponse>(
  'admin-rbac-matrix',
  () => get<RbacMatrixResponse>('/rbac/matrix'),
  { server: false },
)

const {
  data: usersData,
  pending: pendingUsers,
  refresh: refreshUsers,
} = await useAsyncData<UserItem[]>(
  'admin-rbac-users',
  () => get<UserItem[]>('/profiles'),
  { default: () => [], server: false },
)

function cloneMatrix(src: Record<string, RbacRolePermissionMap>): Record<string, RbacRolePermissionMap> {
  return JSON.parse(JSON.stringify(src))
}

watch(
  rbacData,
  (val) => {
    if (!val?.matrix) return
    originalMatrix.value = cloneMatrix(val.matrix)
    draftMatrix.value = cloneMatrix(val.matrix)
  },
  { immediate: true },
)

const catalog = computed(() => rbacData.value?.catalog)
const roles = computed(() => catalog.value?.roles ?? [])
const modules = computed(() => catalog.value?.modules ?? [])
const actionsMeta = computed(() => catalog.value?.actions ?? [])
const features = computed(() => catalog.value?.features ?? [])
const userCounts = computed(() => rbacData.value?.user_counts ?? {})

const actionLabelMap = computed<Record<string, string>>(() => {
  const map: Record<string, string> = {}
  for (const a of actionsMeta.value) {
    map[a.key] = a.label
  }
  return map
})

const selectedRoleMeta = computed(() =>
  roles.value.find(r => r.key === selectedRole.value),
)

const isSelectedRoleLocked = computed(() => Boolean(selectedRoleMeta.value?.locked))

const currentRoleDraft = computed<RbacRolePermissionMap>(
  () => draftMatrix.value[selectedRole.value] ?? {},
)

const currentRoleOriginal = computed<RbacRolePermissionMap>(
  () => originalMatrix.value[selectedRole.value] ?? {},
)

// ── Hitung perubahan belum disimpan untuk role aktif ───────────
const pendingChanges = computed(() => {
  const changes: Array<{ feature_key: string, action: string, allowed: boolean }> = []
  const draft = currentRoleDraft.value
  const orig = currentRoleOriginal.value

  for (const feat of features.value) {
    for (const act of feat.actions) {
      const dVal = Boolean(draft[feat.key]?.[act])
      const oVal = Boolean(orig[feat.key]?.[act])
      if (dVal !== oVal) {
        changes.push({ feature_key: feat.key, action: act, allowed: dVal })
      }
    }
  }
  return changes
})

function roleUnsavedCount(roleKey: string): number {
  const draft = draftMatrix.value[roleKey] ?? {}
  const orig = originalMatrix.value[roleKey] ?? {}
  let count = 0
  for (const feat of features.value) {
    for (const act of feat.actions) {
      if (Boolean(draft[feat.key]?.[act]) !== Boolean(orig[feat.key]?.[act])) {
        count++
      }
    }
  }
  return count
}

function countRoleAllowedActions(roleKey: string): { allowed: number, total: number } {
  const map = draftMatrix.value[roleKey] ?? {}
  let allowed = 0
  let total = 0
  for (const feat of features.value) {
    for (const act of feat.actions) {
      total++
      if (map[feat.key]?.[act]) allowed++
    }
  }
  return { allowed, total }
}

// ── Filter fitur ──────────────────────────────────────────────
const filteredFeatures = computed(() => {
  const q = featureSearch.value.trim().toLowerCase()
  const draft = currentRoleDraft.value

  return features.value.filter((f) => {
    if (moduleFilter.value !== 'all' && f.module !== moduleFilter.value) {
      return false
    }

    const hasAny = f.actions.some(a => Boolean(draft[f.key]?.[a]))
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

// ── Mutasi draft izin ─────────────────────────────────────────
function ensureFeatureMap(roleKey: string, featureKey: string) {
  if (!draftMatrix.value[roleKey]) draftMatrix.value[roleKey] = {}
  if (!draftMatrix.value[roleKey]![featureKey]) draftMatrix.value[roleKey]![featureKey] = {}
}

function isActionAllowed(featureKey: string, action: string, roleKey = selectedRole.value): boolean {
  return Boolean(draftMatrix.value[roleKey]?.[featureKey]?.[action])
}

function isFeatureAnyEnabled(feat: RbacFeatureMeta, roleKey = selectedRole.value): boolean {
  return feat.actions.some(a => isActionAllowed(feat.key, a, roleKey))
}

function isFeatureAllEnabled(feat: RbacFeatureMeta, roleKey = selectedRole.value): boolean {
  return feat.actions.length > 0 && feat.actions.every(a => isActionAllowed(feat.key, a, roleKey))
}

function toggleAction(feat: RbacFeatureMeta, action: RbacActionKey, value: boolean) {
  if (isSelectedRoleLocked.value || feat.admin_only) return
  ensureFeatureMap(selectedRole.value, feat.key)
  const target = draftMatrix.value[selectedRole.value]![feat.key]!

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
  if (isSelectedRoleLocked.value || feat.admin_only) return
  ensureFeatureMap(selectedRole.value, feat.key)
  const target = draftMatrix.value[selectedRole.value]![feat.key]!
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
  if (isSelectedRoleLocked.value) return
  for (const feat of features.value) {
    if (feat.module !== moduleKey || feat.admin_only) continue
    toggleWholeFeature(feat, value)
  }
}

function toggleAllForSelectedRole(value: boolean) {
  if (isSelectedRoleLocked.value) return
  for (const feat of features.value) {
    if (feat.admin_only) continue
    toggleWholeFeature(feat, value)
  }
}

function discardDraftForSelectedRole() {
  if (!originalMatrix.value[selectedRole.value]) return
  draftMatrix.value[selectedRole.value] = JSON.parse(
    JSON.stringify(originalMatrix.value[selectedRole.value]),
  )
}

// ── Simpan / Reset / Salin ke Backend ─────────────────────────
async function saveRolePermissions() {
  if (saving.value || isSelectedRoleLocked.value) return
  const payloadItems: Array<{ feature_key: string, action: string, allowed: boolean }> = []
  const draft = currentRoleDraft.value

  for (const feat of features.value) {
    if (feat.admin_only) continue
    for (const act of feat.actions) {
      payloadItems.push({
        feature_key: feat.key,
        action: act,
        allowed: Boolean(draft[feat.key]?.[act]),
      })
    }
  }

  saving.value = true
  try {
    const res = await put<RbacRolePermissionsResponse, { permissions: typeof payloadItems }>(
      `/rbac/roles/${selectedRole.value}`,
      { permissions: payloadItems },
    )
    originalMatrix.value[selectedRole.value] = JSON.parse(JSON.stringify(res.permissions))
    draftMatrix.value[selectedRole.value] = JSON.parse(JSON.stringify(res.permissions))
    toast.add({
      title: 'Hak Akses Disimpan',
      description: `Konfigurasi RBAC untuk role "${selectedRoleMeta.value?.label || selectedRole.value}" berhasil diperbarui.`,
      color: 'success',
      icon: 'i-lucide-shield-check',
    })
    await fetchMyPermissions(true)
  } catch (err) {
    toast.add({
      title: 'Gagal Menyimpan',
      description: err instanceof Error ? err.message : 'Gagal memperbarui hak akses role.',
      color: 'error',
    })
  } finally {
    saving.value = false
  }
}

async function confirmResetRole() {
  if (resetting.value || isSelectedRoleLocked.value) return
  resetting.value = true
  try {
    const res = await post<RbacRolePermissionsResponse, Record<string, never>>(
      `/rbac/roles/${selectedRole.value}/reset`,
      {},
    )
    originalMatrix.value[selectedRole.value] = JSON.parse(JSON.stringify(res.permissions))
    draftMatrix.value[selectedRole.value] = JSON.parse(JSON.stringify(res.permissions))
    resetConfirmOpen.value = false
    toast.add({
      title: 'Role Direset',
      description: `Hak akses "${selectedRoleMeta.value?.label}" dikembalikan ke pengaturan default.`,
      color: 'success',
    })
  } catch (err) {
    toast.add({
      title: 'Gagal Reset',
      description: err instanceof Error ? err.message : 'Gagal mereset hak akses role.',
      color: 'error',
    })
  } finally {
    resetting.value = false
  }
}

function openCopyModal() {
  const candidates = roles.value.filter(r => r.key !== selectedRole.value && !r.locked)
  copySourceRole.value = candidates[0]?.key || 'marketing'
  copyModalOpen.value = true
}

async function confirmCopyRole() {
  if (copying.value || isSelectedRoleLocked.value) return
  copying.value = true
  try {
    const res = await post<RbacRolePermissionsResponse, { source_role: string }>(
      `/rbac/roles/${selectedRole.value}/copy`,
      { source_role: copySourceRole.value },
    )
    originalMatrix.value[selectedRole.value] = JSON.parse(JSON.stringify(res.permissions))
    draftMatrix.value[selectedRole.value] = JSON.parse(JSON.stringify(res.permissions))
    copyModalOpen.value = false
    toast.add({
      title: 'Hak Akses Disalin',
      description: `Izin dari "${copySourceRole.value}" berhasil disalin ke "${selectedRole.value}".`,
      color: 'success',
    })
  } catch (err) {
    toast.add({
      title: 'Gagal Menyalin',
      description: err instanceof Error ? err.message : 'Gagal menyalin hak akses role.',
      color: 'error',
    })
  } finally {
    copying.value = false
  }
}

// ── Tab 2: Penetapan Role Pengguna ────────────────────────────
const userSearch = ref('')
const userRoleFilter = ref('all')
const updatingUserId = ref<string | null>(null)

const filteredUsers = computed(() => {
  const q = userSearch.value.trim().toLowerCase()
  return (usersData.value ?? []).filter((u) => {
    if (userRoleFilter.value !== 'all' && u.role !== userRoleFilter.value) return false
    if (!q) return true
    return (
      u.name.toLowerCase().includes(q)
      || u.email.toLowerCase().includes(q)
      || u.role.toLowerCase().includes(q)
    )
  })
})

const roleColorMap: Record<string, 'neutral' | 'info' | 'warning' | 'success' | 'error' | 'primary'> = {
  admin: 'error',
  finance: 'success',
  accounting: 'primary',
  marketing: 'info',
  operations: 'warning',
}

async function onChangeUserRole(user: UserItem, newRole: string) {
  if (!newRole || newRole === user.role || updatingUserId.value) return
  updatingUserId.value = user.id
  try {
    await put<UserItem, { role: string }>(`/rbac/users/${user.id}/role`, { role: newRole })
    toast.add({
      title: 'Role Pengguna Diperbarui',
      description: `${user.name} sekarang memiliki role "${newRole}".`,
      color: 'success',
    })
    await Promise.all([refreshUsers(), refreshMatrix()])
  } catch (err) {
    toast.add({
      title: 'Gagal Mengubah Role',
      description: err instanceof Error ? err.message : 'Tidak dapat mengubah role pengguna.',
      color: 'error',
    })
  } finally {
    updatingUserId.value = null
  }
}

// ── Tab 3: Helper Matriks Lintas Role ─────────────────────────
function featureSummaryBadge(roleKey: string, feat: RbacFeatureMeta) {
  const map = draftMatrix.value[roleKey]?.[feat.key] ?? {}
  const enabledCount = feat.actions.filter(a => Boolean(map[a])).length
  const totalCount = feat.actions.length
  if (enabledCount === 0) {
    return { label: 'Tidak Ada', color: 'neutral' as const }
  }
  if (enabledCount === totalCount) {
    return { label: `Penuh (${enabledCount}/${totalCount})`, color: 'success' as const }
  }
  if (enabledCount === 1 && map.view) {
    return { label: 'Hanya Lihat', color: 'info' as const }
  }
  return { label: `Parsial (${enabledCount}/${totalCount})`, color: 'warning' as const }
}

function jumpToRoleFeature(roleKey: string, modKey: string) {
  selectedRole.value = roleKey
  moduleFilter.value = modKey
  activeTab.value = 'permissions'
}

const tabItems = [
  { label: 'Hak Akses Per Role & Fitur', icon: 'i-lucide-sliders-horizontal', value: 'permissions' },
  { label: 'Penetapan Role Pengguna', icon: 'i-lucide-user-cog', value: 'users' },
  { label: 'Matriks Lintas Role', icon: 'i-lucide-grid-2x2', value: 'matrix' },
]

async function refreshAll() {
  await Promise.all([refreshMatrix(), refreshUsers()])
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
          <UBadge v-if="pendingChanges.length > 0" color="warning" variant="subtle">
            {{ pendingChanges.length }} perubahan belum disimpan
          </UBadge>
          <UButton
            icon="i-lucide-refresh-cw"
            color="neutral"
            variant="ghost"
            :loading="pending"
            @click="refreshAll()"
          >
            Muat Ulang
          </UButton>
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <div class="space-y-6 p-4 lg:p-6">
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
          <!-- Error banner jika gagal memuat -->
          <UAlert
            v-if="rbacError"
            color="error"
            variant="subtle"
            icon="i-lucide-alert-triangle"
            title="Gagal Memuat Data RBAC"
            :description="rbacError.message"
          />

          <!-- Banner info & ringkasan -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <UCard>
              <div class="flex items-center justify-between">
                <div>
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Total Role
                  </p>
                  <p class="mt-1 text-2xl font-bold">
                    {{ roles.length }}
                  </p>
                </div>
                <div class="rounded-lg bg-primary/10 p-2.5 text-primary">
                  <UIcon name="i-lucide-shield" class="size-5" />
                </div>
              </div>
            </UCard>

            <UCard>
              <div class="flex items-center justify-between">
                <div>
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Fitur Terkelola
                  </p>
                  <p class="mt-1 text-2xl font-bold">
                    {{ features.length }}
                  </p>
                </div>
                <div class="rounded-lg bg-info/10 p-2.5 text-info">
                  <UIcon name="i-lucide-layers" class="size-5" />
                </div>
              </div>
            </UCard>

            <UCard>
              <div class="flex items-center justify-between">
                <div>
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Role Terpilih
                  </p>
                  <p class="mt-1 text-2xl font-bold capitalize">
                    {{ selectedRoleMeta?.label || selectedRole }}
                  </p>
                  <p class="text-xs text-muted">
                    {{ countRoleAllowedActions(selectedRole).allowed }} / {{ countRoleAllowedActions(selectedRole).total }} izin aktif
                  </p>
                </div>
                <div class="rounded-lg bg-success/10 p-2.5 text-success">
                  <UIcon name="i-lucide-key-round" class="size-5" />
                </div>
              </div>
            </UCard>

            <UCard>
              <div class="flex items-center justify-between">
                <div>
                  <p class="text-xs font-medium text-muted uppercase tracking-wide">
                    Pengguna di Role Ini
                  </p>
                  <p class="mt-1 text-2xl font-bold">
                    {{ userCounts[selectedRole] ?? 0 }}
                  </p>
                  <p class="text-xs text-muted">
                    Total {{ usersData?.length ?? 0 }} akun terdaftar
                  </p>
                </div>
                <div class="rounded-lg bg-warning/10 p-2.5 text-warning">
                  <UIcon name="i-lucide-users" class="size-5" />
                </div>
              </div>
            </UCard>
          </div>

          <!-- Navigasi Tab -->
          <UTabs v-model="activeTab" :items="tabItems" class="w-full" />

          <!-- ════════════════════════════════════════════════════════
               TAB 1: KONFIGURASI PER ROLE & FITUR
               ════════════════════════════════════════════════════════ -->
          <div v-if="activeTab === 'permissions'" class="space-y-5">
            <!-- Pemilih Role -->
            <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <button
                v-for="role in roles"
                :key="role.key"
                type="button"
                class="text-left rounded-xl border p-3.5 transition-all cursor-pointer"
                :class="
                  selectedRole === role.key
                    ? 'border-primary bg-primary/5 ring-2 ring-primary/25'
                    : 'border-default bg-default hover:border-primary/40 hover:bg-elevated/40'
                "
                @click="selectedRole = role.key"
              >
                <div class="flex items-center justify-between gap-2">
                  <UBadge :color="role.color" variant="subtle" class="capitalize font-semibold">
                    {{ role.label }}
                  </UBadge>
                  <div class="flex items-center gap-1">
                    <UBadge
                      v-if="roleUnsavedCount(role.key) > 0"
                      color="warning"
                      variant="solid"
                      size="xs"
                    >
                      {{ roleUnsavedCount(role.key) }}
                    </UBadge>
                    <UIcon
                      v-if="role.locked"
                      name="i-lucide-lock"
                      class="size-4 text-muted"
                    />
                  </div>
                </div>
                <p class="mt-2 text-xs text-muted line-clamp-2">
                  {{ role.description }}
                </p>
                <div class="mt-3 flex items-center justify-between text-[11px] text-muted">
                  <span>{{ userCounts[role.key] ?? 0 }} user</span>
                  <span class="font-medium text-highlighted">
                    {{ countRoleAllowedActions(role.key).allowed }}/{{ countRoleAllowedActions(role.key).total }} izin
                  </span>
                </div>
              </button>
            </div>

            <!-- Info bila Admin terpilih -->
            <UAlert
              v-if="isSelectedRoleLocked"
              color="info"
              variant="subtle"
              icon="i-lucide-lock"
              title="Role Admin Terkunci (Akses Penuh)"
              description="Role Administrator selalu memiliki akses penuh ke seluruh fitur termasuk halaman RBAC ini agar sistem tidak pernah terkunci. Pilih role Finance, Accounting, Marketing, atau Operations untuk mengatur hak aksesnya."
            />

            <!-- Toolbar filter & aksi role -->
            <UCard>
              <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                <div class="flex flex-wrap items-center gap-2.5">
                  <UInput
                    v-model="featureSearch"
                    icon="i-lucide-search"
                    placeholder="Cari fitur, modul, atau rute..."
                    class="w-full sm:w-64"
                  />
                  <USelect
                    v-model="moduleFilter"
                    :items="[
                      { label: 'Semua Modul', value: 'all' },
                      ...modules.map(m => ({ label: m.label, value: m.key })),
                    ]"
                    class="w-full sm:w-48"
                  />
                  <USelect
                    v-model="accessFilter"
                    :items="[
                      { label: 'Semua Status', value: 'all' },
                      { label: 'Hanya Diizinkan', value: 'enabled' },
                      { label: 'Hanya Dibatasi', value: 'disabled' },
                    ]"
                    class="w-full sm:w-44"
                  />
                </div>

                <div v-if="!isSelectedRoleLocked" class="flex flex-wrap items-center gap-2">
                  <UButton
                    size="sm"
                    color="neutral"
                    variant="outline"
                    icon="i-lucide-check-square"
                    @click="toggleAllForSelectedRole(true)"
                  >
                    Aktifkan Semua
                  </UButton>
                  <UButton
                    size="sm"
                    color="neutral"
                    variant="outline"
                    icon="i-lucide-square"
                    @click="toggleAllForSelectedRole(false)"
                  >
                    Nonaktifkan Semua
                  </UButton>
                  <UButton
                    size="sm"
                    color="neutral"
                    variant="soft"
                    icon="i-lucide-copy"
                    @click="openCopyModal"
                  >
                    Salin Role
                  </UButton>
                  <UButton
                    size="sm"
                    color="warning"
                    variant="soft"
                    icon="i-lucide-rotate-ccw"
                    @click="resetConfirmOpen = true"
                  >
                    Reset Default
                  </UButton>
                  <UButton
                    v-if="pendingChanges.length > 0"
                    size="sm"
                    color="neutral"
                    variant="ghost"
                    @click="discardDraftForSelectedRole"
                  >
                    Batal
                  </UButton>
                  <UButton
                    size="sm"
                    color="primary"
                    icon="i-lucide-save"
                    :loading="saving"
                    :disabled="pendingChanges.length === 0"
                    @click="saveRolePermissions"
                  >
                    Simpan Perubahan
                    <template v-if="pendingChanges.length > 0" #trailing>
                      <UBadge size="xs" color="neutral" variant="solid">
                        {{ pendingChanges.length }}
                      </UBadge>
                    </template>
                  </UButton>
                </div>
              </div>
            </UCard>

            <!-- Loading skeleton -->
            <div v-if="pending" class="space-y-4">
              <USkeleton v-for="i in 4" :key="i" class="h-44 rounded-xl" />
            </div>

            <!-- Empty state -->
            <UEmpty
              v-else-if="groupedFeatures.length === 0"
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
                            v-if="group.module.key === selectedRole"
                            color="primary"
                            variant="subtle"
                            size="xs"
                          >
                            Modul Utama
                          </UBadge>
                        </div>
                        <p class="text-xs text-muted">
                          {{ group.module.description }}
                        </p>
                      </div>
                    </div>

                    <div v-if="!isSelectedRoleLocked" class="flex items-center gap-2">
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
                      <!-- Toggle per aksi -->
                      <label
                        v-for="act in feat.actions"
                        :key="act"
                        class="flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs transition-colors"
                        :class="[
                          isActionAllowed(feat.key, act)
                            ? 'border-primary/40 bg-primary/5 text-highlighted'
                            : 'border-default bg-default text-muted',
                          isSelectedRoleLocked || feat.admin_only
                            ? 'opacity-65 cursor-not-allowed'
                            : 'cursor-pointer hover:border-primary/60',
                        ]"
                      >
                        <USwitch
                          size="xs"
                          :model-value="isActionAllowed(feat.key, act)"
                          :disabled="isSelectedRoleLocked || feat.admin_only"
                          @update:model-value="(val: boolean) => toggleAction(feat, act, val)"
                        />
                        <span class="font-medium select-none">
                          {{ actionLabelMap[act] || act }}
                        </span>
                      </label>

                      <!-- Master switch fitur -->
                      <div
                        v-if="!isSelectedRoleLocked && !feat.admin_only && feat.actions.length > 1"
                        class="flex items-center gap-1.5 pl-2 border-l border-default"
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
          </div>

          <!-- ════════════════════════════════════════════════════════
               TAB 2: PENETAPAN ROLE PENGGUNA
               ════════════════════════════════════════════════════════ -->
          <div v-else-if="activeTab === 'users'" class="space-y-4">
            <UCard>
              <div class="flex flex-wrap items-center justify-between gap-3">
                <div class="flex flex-wrap items-center gap-2.5">
                  <UInput
                    v-model="userSearch"
                    icon="i-lucide-search"
                    placeholder="Cari nama atau email pengguna..."
                    class="w-full sm:w-72"
                  />
                  <USelect
                    v-model="userRoleFilter"
                    :items="[
                      { label: 'Semua Role', value: 'all' },
                      ...roles.map(r => ({ label: r.label, value: r.key })),
                    ]"
                    class="w-full sm:w-48"
                  />
                </div>
                <UButton
                  to="/admin/users"
                  color="neutral"
                  variant="soft"
                  icon="i-lucide-users"
                  size="sm"
                >
                  Buka Manajemen Pengguna Lengkap
                </UButton>
              </div>
            </UCard>

            <UCard>
              <div v-if="pendingUsers" class="space-y-3">
                <USkeleton v-for="i in 5" :key="i" class="h-12 rounded-lg" />
              </div>
              <div v-else-if="filteredUsers.length === 0" class="py-8">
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
                      <th class="py-3 px-4">Nama</th>
                      <th class="py-3 px-4">Email</th>
                      <th class="py-3 px-4">Role Saat Ini</th>
                      <th class="py-3 px-4 text-right">Ubah Role</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-default">
                    <tr v-for="u in filteredUsers" :key="u.id" class="hover:bg-elevated/30">
                      <td class="py-3 px-4 font-medium">
                        {{ u.name }}
                        <UBadge
                          v-if="u.id === currentUser?.id"
                          color="neutral"
                          variant="soft"
                          size="xs"
                          class="ml-1.5"
                        >
                          Anda
                        </UBadge>
                      </td>
                      <td class="py-3 px-4 text-muted">
                        {{ u.email }}
                      </td>
                      <td class="py-3 px-4">
                        <UBadge
                          :color="roleColorMap[u.role] ?? 'neutral'"
                          variant="subtle"
                          class="capitalize"
                        >
                          {{ u.role }}
                        </UBadge>
                      </td>
                      <td class="py-3 px-4 text-right">
                        <div class="inline-flex items-center gap-2">
                          <USelect
                            :model-value="u.role"
                            :items="roles.map(r => ({ label: r.label, value: r.key }))"
                            :disabled="updatingUserId === u.id || u.id === currentUser?.id"
                            class="w-40"
                            @update:model-value="(val: string) => onChangeUserRole(u, val)"
                          />
                        </div>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </UCard>
          </div>

          <!-- ════════════════════════════════════════════════════════
               TAB 3: MATRIKS LINTAS ROLE (RINGKASAN)
               ════════════════════════════════════════════════════════ -->
          <div v-else-if="activeTab === 'matrix'" class="space-y-4">
            <UCard>
              <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div>
                  <h3 class="font-semibold">
                    Ringkasan Hak Akses Lintas Role
                  </h3>
                  <p class="text-xs text-muted">
                    Klik badge pada sel mana pun untuk langsung mengatur detail izin fitur pada role tersebut.
                  </p>
                </div>
                <USelect
                  v-model="moduleFilter"
                  :items="[
                    { label: 'Semua Modul', value: 'all' },
                    ...modules.map(m => ({ label: m.label, value: m.key })),
                  ]"
                  class="w-full sm:w-52"
                />
              </div>

              <div class="overflow-x-auto">
                <table class="w-full text-sm border-collapse">
                  <thead>
                    <tr class="border-b border-default bg-elevated/40 text-left text-xs uppercase tracking-wide text-muted">
                      <th class="py-3 px-3 min-w-56">Fitur</th>
                      <th class="py-3 px-3">Modul</th>
                      <th
                        v-for="r in roles"
                        :key="r.key"
                        class="py-3 px-3 text-center"
                      >
                        <UBadge :color="r.color" variant="subtle" class="capitalize">
                          {{ r.label }}
                        </UBadge>
                      </th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-default">
                    <tr
                      v-for="feat in features.filter(f => moduleFilter === 'all' || f.module === moduleFilter)"
                      :key="feat.key"
                      class="hover:bg-elevated/30"
                    >
                      <td class="py-2.5 px-3">
                        <div class="font-medium text-highlighted">
                          {{ feat.label }}
                        </div>
                        <div class="font-mono text-[11px] text-muted">
                          {{ feat.key }}
                        </div>
                      </td>
                      <td class="py-2.5 px-3 capitalize text-xs text-muted">
                        {{ feat.module }}
                      </td>
                      <td
                        v-for="r in roles"
                        :key="r.key"
                        class="py-2.5 px-3 text-center"
                      >
                        <button
                          type="button"
                          class="cursor-pointer"
                          @click="jumpToRoleFeature(r.key, feat.module)"
                        >
                          <UBadge
                            :color="featureSummaryBadge(r.key, feat).color"
                            variant="soft"
                            size="xs"
                          >
                            {{ featureSummaryBadge(r.key, feat).label }}
                          </UBadge>
                        </button>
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

  <!-- Modal Salin dari Role Lain -->
  <UModal v-model:open="copyModalOpen" :ui="{ content: 'max-w-md' }">
    <template #title>
      Salin Hak Akses ke Role "{{ selectedRoleMeta?.label }}"
    </template>
    <template #body>
      <div class="space-y-4">
        <p class="text-sm text-muted">
          Seluruh konfigurasi izin per fitur dari role sumber akan disalin ke role
          <span class="font-semibold text-highlighted">{{ selectedRoleMeta?.label }}</span>
          (fitur khusus Admin tetap terkunci).
        </p>
        <UFormField label="Pilih Role Sumber">
          <USelect
            v-model="copySourceRole"
            :items="roles.filter(r => r.key !== selectedRole).map(r => ({ label: r.label, value: r.key }))"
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
        <UButton color="primary" :loading="copying" @click="confirmCopyRole">
          Salin Hak Akses
        </UButton>
      </div>
    </template>
  </UModal>

  <!-- Modal Konfirmasi Reset Default -->
  <UModal v-model:open="resetConfirmOpen" :ui="{ content: 'max-w-md' }">
    <template #title>
      Reset Hak Akses "{{ selectedRoleMeta?.label }}"?
    </template>
    <template #body>
      <p class="text-sm text-muted">
        Semua penyesuaian izin untuk role
        <span class="font-semibold text-highlighted">{{ selectedRoleMeta?.label }}</span>
        akan dikembalikan ke pengaturan default bawaan sistem.
      </p>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <UButton color="neutral" variant="ghost" @click="resetConfirmOpen = false">
          Batal
        </UButton>
        <UButton color="warning" :loading="resetting" @click="confirmResetRole">
          Ya, Reset Default
        </UButton>
      </div>
    </template>
  </UModal>
</template>
