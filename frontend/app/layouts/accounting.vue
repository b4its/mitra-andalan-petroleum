<script setup lang="ts">
import type { NavigationMenuItem } from '@nuxt/ui'

const open = ref(false)

const { user } = useAuth()
const { can, isAdmin, fetchMyPermissions, extraCrossModuleNavItems } = useRbac()

onMounted(() => fetchMyPermissions())

const closeNav = () => {
  open.value = false
}

const links = computed<NavigationMenuItem[][]>(() => {
  const items: NavigationMenuItem[] = []

  if (isAdmin.value) {
    items.push({
      label: 'Kembali ke Admin',
      icon: 'i-lucide-arrow-left',
      to: '/admin',
      exact: true,
      onSelect: closeNav
    })
  } else if (user.value?.role && user.value.role !== 'accounting') {
    items.push({
      label: 'Kembali ke Beranda',
      icon: 'i-lucide-arrow-left',
      to: `/${user.value.role}`,
      exact: true,
      onSelect: closeNav
    })
  }

  if (can('accounting.dashboard', 'view')) {
    items.push({
      label: 'Dashboard',
      icon: 'i-lucide-house',
      to: '/accounting',
      exact: true,
      onSelect: closeNav
    })
  }

  if (can('accounting.reports', 'view')) {
    items.push({
      label: 'Laporan Keuangan',
      icon: 'i-lucide-file-bar-chart',
      defaultOpen: true,
      children: [
        { label: 'Laporan Lengkap', icon: 'i-lucide-files', to: '/accounting/laporan-lengkap', onSelect: closeNav },
        { label: 'Laba Rugi', icon: 'i-lucide-trending-up', to: '/accounting/laba-rugi', onSelect: closeNav },
        { label: 'Neraca', icon: 'i-lucide-scale', to: '/accounting/neraca', onSelect: closeNav },
        { label: 'Neraca Saldo', icon: 'i-lucide-list-checks', to: '/accounting/neraca-saldo', onSelect: closeNav },
        { label: 'Rekap Cashflow', icon: 'i-lucide-arrow-left-right', to: '/accounting/rekap-cashflow', onSelect: closeNav },
        { label: 'Rekap Biaya', icon: 'i-lucide-receipt', to: '/accounting/rekap-biaya', onSelect: closeNav },
        { label: 'Rekap Monitoring', icon: 'i-lucide-monitor', to: '/accounting/rekap-monitoring', onSelect: closeNav }
      ]
    })
  }

  const journalChildren: NavigationMenuItem[] = []
  if (can('accounting.journals', 'view')) {
    journalChildren.push({ label: 'Jurnal Umum', icon: 'i-lucide-book-open', to: '/accounting/jurnal-umum', onSelect: closeNav })
  }
  if (can('accounting.ledger', 'view')) {
    journalChildren.push(
      { label: 'Buku Besar', icon: 'i-lucide-book-copy', to: '/accounting/buku-besar', onSelect: closeNav },
      { label: 'Kas Harian', icon: 'i-lucide-wallet', to: '/accounting/kas-harian', onSelect: closeNav }
    )
  }
  if (journalChildren.length) {
    items.push({
      label: 'Jurnal & Buku Besar',
      icon: 'i-lucide-book-open-text',
      defaultOpen: true,
      children: journalChildren
    })
  }

  if (can('accounting.cashflow_analysis', 'view')) {
    items.push({
      label: 'Analisis Keuangan',
      icon: 'i-lucide-chart-column',
      defaultOpen: true,
      children: [
        { label: 'Pemasukan', icon: 'i-lucide-trending-up', to: '/accounting/pemasukan', onSelect: closeNav },
        { label: 'Pengeluaran', icon: 'i-lucide-trending-down', to: '/accounting/pengeluaran', onSelect: closeNav },
        { label: 'Rekap Bunga Bank', icon: 'i-lucide-percent', to: '/accounting/rekap-bunga-bank', onSelect: closeNav }
      ]
    })
  }

  const settingChildren: NavigationMenuItem[] = []
  if (can('accounting.accounts', 'view')) {
    settingChildren.push({ label: 'Bagan Akun', icon: 'i-lucide-list-tree', to: '/accounting/akun', onSelect: closeNav })
  }
  if (isAdmin.value || user.value?.role === 'accounting') {
    settingChildren.push({ label: 'Profil', icon: 'i-lucide-user', to: '/accounting/profile', onSelect: closeNav })
  }
  if (settingChildren.length) {
    items.push({
      label: 'Pengaturan',
      icon: 'i-lucide-cog',
      defaultOpen: true,
      children: settingChildren
    })
  }

  const extras = extraCrossModuleNavItems('accounting').map(item => ({
    ...item,
    onSelect: closeNav
  }))
  if (extras.length && user.value?.role === 'accounting') {
    items.push({
      label: 'Akses Lintas Role',
      icon: 'i-lucide-shield-check',
      defaultOpen: false,
      children: extras
    })
  }

  return [items] satisfies NavigationMenuItem[][]
})
</script>

<template>
  <UDashboardGroup unit="rem">
    <UDashboardSidebar
      id="default"
      v-model:open="open"
      collapsible
      resizable
      class="bg-elevated/25"
      :ui="{ footer: 'lg:border-t lg:border-default' }"
    >
      <template #header="{ collapsed }">
        <UserMenu :collapsed="collapsed" />
      </template>

      <template #default="{ collapsed }">
        <UNavigationMenu
          :collapsed="collapsed"
          :items="links[0]"
          orientation="vertical"
          tooltip
          popover
        />
      </template>

      <template #footer="{ collapsed }">
        <SidebarNotifications :collapsed="collapsed" />
      </template>
    </UDashboardSidebar>

    <UDashboardPanel id="accounting-main">
      <template #header>
        <UDashboardNavbar :ui="{ right: 'gap-2' }" />
      </template>

      <template #body>
        <slot />
      </template>
    </UDashboardPanel>

  </UDashboardGroup>
</template>
