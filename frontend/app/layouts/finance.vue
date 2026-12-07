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
  } else if (user.value?.role && user.value.role !== 'finance') {
    items.push({
      label: 'Kembali ke Beranda',
      icon: 'i-lucide-arrow-left',
      to: `/${user.value.role}`,
      exact: true,
      onSelect: closeNav
    })
  }

  if (can('finance.dashboard', 'view')) {
    items.push({
      label: 'Beranda',
      icon: 'i-lucide-house',
      to: '/finance',
      onSelect: closeNav
    })
  }

  if (can('finance.delivery_orders', 'view')) {
    items.push({
      label: 'Data Delivery Order',
      icon: 'i-lucide-truck',
      to: '/finance/do',
      onSelect: closeNav
    })
  }

  if (can('finance.financial_reports', 'view')) {
    items.push({
      label: 'Laporan Keuangan',
      icon: 'i-lucide-file-bar-chart',
      to: '/finance/laporan-keuangan',
      onSelect: closeNav
    })
  }

  const invChildren: NavigationMenuItem[] = []
  if (can('finance.invoices', 'create')) {
    invChildren.push({
      label: 'Pembuatan Invoice',
      to: '/finance/invoice/pembuatan-invoice',
      exact: true,
      onSelect: closeNav
    })
  }
  if (can('finance.invoices', 'view')) {
    invChildren.push({
      label: 'Data Invoice Customer',
      to: '/finance/invoice/data-invoice-customer',
      onSelect: closeNav
    })
  }
  if (invChildren.length) {
    items.push({
      label: 'Manajemen Invoice',
      icon: 'i-lucide-receipt',
      defaultOpen: true,
      children: invChildren
    })
  }

  const extras = extraCrossModuleNavItems('finance').map(item => ({
    ...item,
    onSelect: closeNav
  }))
  if (extras.length && user.value?.role === 'finance') {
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

    <slot />

  </UDashboardGroup>
</template>
