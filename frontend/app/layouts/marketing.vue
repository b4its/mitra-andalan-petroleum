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

  // Jika admin yang sedang mengakses halaman marketing, tambah link kembali ke admin
  if (isAdmin.value) {
    items.push({
      label: 'Kembali ke Admin',
      icon: 'i-lucide-arrow-left',
      to: '/admin',
      exact: true,
      onSelect: closeNav
    })
  } else if (user.value?.role && user.value.role !== 'marketing') {
    items.push({
      label: 'Kembali ke Beranda',
      icon: 'i-lucide-arrow-left',
      to: `/${user.value.role}`,
      exact: true,
      onSelect: closeNav
    })
  }

  if (can('marketing.dashboard', 'view')) {
    items.push({
      label: 'Beranda',
      icon: 'i-lucide-house',
      to: '/marketing',
      onSelect: closeNav
    })
  }

  const customerChildren: NavigationMenuItem[] = []
  if (can('marketing.offering_letters', 'view')) {
    customerChildren.push({
      label: 'Rekap',
      to: '/marketing/customer',
      exact: true,
      onSelect: closeNav
    })
    customerChildren.push({
      label: 'Surat Penawaran Customer',
      to: '/marketing/customer/penawaran',
      exact: true,
      onSelect: closeNav
    })
  }
  if (can('marketing.purchase_orders_customer', 'view')) {
    customerChildren.push({
      label: 'Purchase Order Customer',
      to: '/marketing/customer/po',
      onSelect: closeNav
    })
  }
  if (customerChildren.length) {
    items.push({
      label: 'Customer',
      icon: 'i-lucide-users',
      defaultOpen: true,
      children: customerChildren
    })
  }

  if (can('marketing.purchase_orders_supplier', 'view')) {
    items.push({
      label: 'Supplier',
      icon: 'i-lucide-truck',
      defaultOpen: true,
      children: [
        {
          label: 'Rekap',
          to: '/marketing/supplier',
          exact: true,
          onSelect: closeNav
        },
        {
          label: 'Purchase Order Supplier',
          to: '/marketing/supplier/po',
          exact: true,
          onSelect: closeNav
        }
      ]
    })
  }

  if (can('marketing.prices', 'view')) {
    items.push({
      label: 'Harga',
      icon: 'i-lucide-tag',
      to: '/marketing/harga',
      onSelect: closeNav
    })
  }

  const extras = extraCrossModuleNavItems('marketing').map(item => ({
    ...item,
    onSelect: closeNav
  }))
  if (extras.length && user.value?.role === 'marketing') {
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
