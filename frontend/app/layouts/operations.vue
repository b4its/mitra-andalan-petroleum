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
  } else if (user.value?.role && user.value.role !== 'operations') {
    items.push({
      label: 'Kembali ke Beranda',
      icon: 'i-lucide-arrow-left',
      to: `/${user.value.role}`,
      exact: true,
      onSelect: closeNav
    })
  }

  if (can('operations.dashboard', 'view')) {
    items.push({
      label: 'Beranda',
      icon: 'i-lucide-house',
      to: '/operations',
      onSelect: closeNav
    })
  }

  const doChildren: NavigationMenuItem[] = []
  if (can('operations.delivery_orders', 'create')) {
    doChildren.push({
      label: 'Pembuatan Delivery Order',
      to: '/operations/delivery-order',
      onSelect: closeNav
    })
  }
  if (can('operations.delivery_order_returned', 'view')) {
    doChildren.push({
      label: 'Upload Delivery Order',
      to: '/operations/delivery-order-returned',
      onSelect: closeNav
    })
  }
  if (can('operations.delivery_orders', 'view')) {
    doChildren.push({
      label: 'Data Delivery Order',
      to: '/operations/rekap',
      onSelect: closeNav
    })
  }
  if (doChildren.length) {
    items.push({
      label: 'Manajemen Delivery Order',
      icon: 'i-lucide-truck',
      defaultOpen: true,
      children: doChildren
    })
  }

  const poTransChildren: NavigationMenuItem[] = []
  if (can('operations.po_transportir', 'create')) {
    poTransChildren.push({
      label: 'Pembuatan PO Transportir',
      to: '/operations/po-transportir',
      onSelect: closeNav
    })
  }
  if (can('operations.po_transportir', 'view')) {
    poTransChildren.push({
      label: 'Data PO Transportir',
      to: '/operations/rekap-po-transportir',
      onSelect: closeNav
    })
  }
  if (poTransChildren.length) {
    items.push({
      label: 'Manajemen PO Transportir',
      icon: 'i-lucide-warehouse',
      defaultOpen: true,
      children: poTransChildren
    })
  }

  const extras = extraCrossModuleNavItems('operations').map(item => ({
    ...item,
    onSelect: closeNav
  }))
  if (extras.length && user.value?.role === 'operations') {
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
