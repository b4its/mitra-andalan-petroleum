<script setup lang="ts">
const { user, loadUser } = useAuth()
const { fetchMyPermissions, firstAllowedRoute } = useRbac()

onMounted(async () => {
  loadUser()
  // Cegah redirect ke `/undefined` bila role user tidak dikenal/korup.
  if (user.value?.role) {
    await fetchMyPermissions()
    navigateTo(firstAllowedRoute())
  } else {
    navigateTo('/login')
  }
})
</script>

<template>
  <UDashboardPanel id="root">
    <template #header>
      <UDashboardNavbar title="Beranda" :ui="{ right: 'gap-3' }" />
    </template>

    <template #body>
      <h1 class="text-xl sm:text-2xl lg:text-3xl font-bold dark:text-neutral-50 text-neutral-900">
        Dashboard Mitra Andalan Petroleum
      </h1>
    </template>
  </UDashboardPanel>
</template>
