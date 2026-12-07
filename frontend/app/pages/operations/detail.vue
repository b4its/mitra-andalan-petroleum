<script setup lang="ts">
import type { NavigationMenuItem } from "@nuxt/ui";
import type { DeliveryOrdersDetails, Details } from "~/types/operations";

const route = useRoute();
const idDoLetter = route.params.id;
const { get } = useApi();

const { data: doDetails, pending } =
  await useAsyncData<DeliveryOrdersDetails | null>(
    "delivery-orders-details",
    async () => {
      const res = await get<DeliveryOrdersDetails>(
        `/delivery-orders/${idDoLetter}`,
      );
      return res;
    },
    { default: () => null, server: false },
  );
const details = computed<Details | null>(
  () => doDetails.value?.details ?? null,
);

const links = [
  [
    {
      label: "Detail Surat Delivery Order",
      icon: "i-lucide-truck",
      to: `/operations/detail/delivery-order-${idDoLetter}`,
    },
  ],
] satisfies NavigationMenuItem[][];

const navbarTitle = computed(() => {
  if (pending.value) return "Surat Delivery Order (…)";
  return `Surat Delivery Order (${details.value?.doInformation?.doNumber || "-"})`;
});

definePageMeta({ layout: "operations" });
</script>

<template>
  <UDashboardPanel id="delivery-order" :ui="{ body: 'lg:py-12' }">
    <template #header>
      <UDashboardNavbar :title="navbarTitle">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
      </UDashboardNavbar>

      <UDashboardToolbar>
        <!-- NOTE: The `-mx-1` class is used to align with the `DashboardSidebarCollapse` button here. -->
        <UNavigationMenu :items="links" highlight class="-mx-1 flex-1 overflow-x-auto" />
      </UDashboardToolbar>
    </template>

    <template #body>
      <div class="flex flex-col gap-4 sm:gap-6 lg:gap-12 w-full min-w-0 px-4 lg:px-6">
        <NuxtPage />
      </div>
    </template>
  </UDashboardPanel>
</template>
