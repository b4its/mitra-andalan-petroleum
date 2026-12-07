<script setup lang="ts">
import type { NavigationMenuItem } from "@nuxt/ui";

const open = ref(false);
const notificationsOpen = ref(false);

const { user } = useAuth();
const { can, isAdmin, fetchMyPermissions } = useRbac();
const { unreadCount, fetchNotifications } = useNotifications();

onMounted(() => {
  fetchNotifications();
  fetchMyPermissions();
});

const closeNav = () => {
  open.value = false;
};

const links = computed<NavigationMenuItem[][]>(() => {
  const items: NavigationMenuItem[] = [];

  if (!isAdmin.value && user.value?.role) {
    items.push({
      label: "Kembali ke Beranda",
      icon: "i-lucide-arrow-left",
      to: `/${user.value.role}`,
      exact: true,
      onSelect: closeNav,
    });
  }

  if (can("admin.dashboard", "view")) {
    items.push({
      label: "Dashboard",
      icon: "i-lucide-house",
      to: "/admin",
      onSelect: closeNav,
    });
  }

  const marketingChildren: NavigationMenuItem[] = [];
  if (can("admin.rekap_modules", "view")) {
    marketingChildren.push({ label: "Rekap Keseluruhan", to: "/admin/marketing", exact: true, onSelect: closeNav });
  }
  if (can("admin.po_supplier_release", "view")) {
    marketingChildren.push({ label: "Data Purchase Order Supplier", to: "/admin/data-po-supplier", exact: true, onSelect: closeNav });
  }
  if (isAdmin.value || can("marketing.dashboard", "view")) {
    marketingChildren.push({
      label: "Halaman Marketing",
      icon: "i-lucide-square-arrow-out-up-right",
      to: "/marketing",
      exact: true,
      onSelect: closeNav,
    });
  }
  if (marketingChildren.length) {
    items.push({ label: "Marketing", icon: "i-lucide-flag-triangle-right", defaultOpen: true, children: marketingChildren });
  }

  const opsChildren: NavigationMenuItem[] = [];
  if (can("admin.rekap_modules", "view")) {
    opsChildren.push({ label: "Rekap Keseluruhan", to: "/admin/operations", exact: true, onSelect: closeNav });
  }
  if (can("admin.data_do", "view")) {
    opsChildren.push({ label: "Data Delivery Order", to: "/admin/data-do", exact: true, onSelect: closeNav });
  }
  if (isAdmin.value || can("operations.dashboard", "view")) {
    opsChildren.push({
      label: "Halaman Operations",
      icon: "i-lucide-square-arrow-out-up-right",
      to: "/operations",
      exact: true,
      onSelect: closeNav,
    });
  }
  if (opsChildren.length) {
    items.push({ label: "Operations", icon: "i-lucide-truck", defaultOpen: true, children: opsChildren });
  }

  const finChildren: NavigationMenuItem[] = [];
  if (can("admin.rekap_modules", "view")) {
    finChildren.push({ label: "Rekap Keseluruhan", to: "/admin/finance", exact: true, onSelect: closeNav });
  }
  if (isAdmin.value || can("finance.dashboard", "view")) {
    finChildren.push({
      label: "Halaman Finance",
      icon: "i-lucide-square-arrow-out-up-right",
      to: "/finance",
      exact: true,
      onSelect: closeNav,
    });
  }
  if (finChildren.length) {
    items.push({ label: "Finance", icon: "i-lucide-receipt-text", defaultOpen: true, children: finChildren });
  }

  const accChildren: NavigationMenuItem[] = [];
  if (can("admin.rekap_modules", "view")) {
    accChildren.push({ label: "Rekap Keseluruhan", to: "/admin/accounting", exact: true, onSelect: closeNav });
  }
  if (isAdmin.value || can("accounting.dashboard", "view")) {
    accChildren.push({
      label: "Halaman Accounting",
      icon: "i-lucide-square-arrow-out-up-right",
      to: "/accounting",
      exact: true,
      onSelect: closeNav,
    });
  }
  if (accChildren.length) {
    items.push({ label: "Accounting", icon: "i-lucide-book-open", defaultOpen: true, children: accChildren });
  }

  const masterChildren: NavigationMenuItem[] = [];
  if (can("master.customers", "view")) {
    masterChildren.push({ label: "Customer", to: "/admin/customers", exact: true, onSelect: closeNav });
  }
  if (can("master.suppliers", "view")) {
    masterChildren.push({ label: "Supplier", to: "/admin/suppliers", exact: true, onSelect: closeNav });
  }
  if (can("master.companies", "view")) {
    masterChildren.push({ label: "Perusahaan", to: "/admin/companies", exact: true, onSelect: closeNav });
  }
  if (can("admin.activities", "view")) {
    masterChildren.push({ label: "Aktivitas", to: "/admin/activities", exact: true, onSelect: closeNav });
  }
  if (can("admin.database", "view")) {
    masterChildren.push({ label: "Konfigurasi Database", to: "/admin/database", exact: true, onSelect: closeNav });
  }
  if (masterChildren.length) {
    items.push({ label: "Master Data", icon: "i-lucide-database", defaultOpen: true, children: masterChildren });
  }

  if (can("admin.users", "view")) {
    items.push({
      label: "Pengguna",
      icon: "i-lucide-users",
      to: "/admin/users",
      onSelect: closeNav,
    });
  }

  if (isAdmin.value) {
    items.push({
      label: "Hak Akses (RBAC)",
      icon: "i-lucide-shield-check",
      to: "/admin/rbac",
      onSelect: closeNav,
    });
  }

  if (isAdmin.value) {
    items.push({
      label: "Profil",
      icon: "i-lucide-user",
      to: "/admin/profile",
      onSelect: closeNav,
    });
  }

  return [items] satisfies NavigationMenuItem[][];
});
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
        <UButton
          :icon="'i-lucide-bell'"
          :label="collapsed ? undefined : 'Notifikasi'"
          color="neutral"
          variant="ghost"
          :square="collapsed"
          class="w-full"
          :class="collapsed ? 'justify-center' : 'justify-start'"
          @click="notificationsOpen = true"
        >
          <template v-if="!collapsed && unreadCount" #trailing>
            <UBadge size="xs" color="error" variant="solid">
              {{ unreadCount > 99 ? "99+" : unreadCount }}
            </UBadge>
          </template>
        </UButton>
      </template>
    </UDashboardSidebar>

    <slot />

    <AdminNotificationsModal v-model:open="notificationsOpen" />

  </UDashboardGroup>
</template>
