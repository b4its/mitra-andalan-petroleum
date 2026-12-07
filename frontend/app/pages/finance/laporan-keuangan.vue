<script setup lang="ts">
import type { RangeDate } from "~/types";

const range = ref<RangeDate>({
  start: new Date(new Date().getFullYear(), new Date().getMonth(), 1),
  end: new Date(),
});

definePageMeta({ layout: "finance" });
</script>

<template>
  <UDashboardPanel id="finance-laporan-keuangan">
    <template #header>
      <UDashboardNavbar title="Laporan Keuangan" :ui="{ right: 'gap-3' }">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <div class="p-4 lg:p-6 min-w-0">
        <section class="flex flex-col gap-4 min-w-0">
          <UCard>
            <div class="flex flex-wrap items-end gap-3">
              <HomeDateRangePicker v-model="range" />
            </div>
          </UCard>

          <FinanceFinancialReport :range="range" />
        </section>
      </div>
    </template>
  </UDashboardPanel>
</template>
