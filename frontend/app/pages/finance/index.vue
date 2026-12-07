<script setup lang="ts">
import { sub } from "date-fns";
import type { Period, RangeDate } from "~/types";

const range = shallowRef<RangeDate>({
  start: sub(new Date(), { days: 14 }),
  end: new Date(),
});
const period = ref<Period>("daily");

// Periode laporan keuangan (default: awal bulan berjalan s/d hari ini).
const reportRange = ref<RangeDate>({
  start: new Date(new Date().getFullYear(), new Date().getMonth(), 1),
  end: new Date(),
});

definePageMeta({ layout: "finance" });
</script>

<template>
  <UDashboardPanel id="home">
    <template #header>
      <UDashboardNavbar title="Beranda" :ui="{ right: 'gap-3' }">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <div class="p-4 lg:p-6 space-y-6 min-w-0">
        <h1 class="text-2xl sm:text-3xl font-bold dark:text-neutral-50 text-neutral-900">
          Rekap Data Finance
        </h1>
        <FinanceStats :period="period" :range="range" />

        <div class="flex flex-col gap-4 min-w-0">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div class="min-w-0">
              <h2 class="text-xl font-semibold text-neutral-900 dark:text-neutral-50">
                Laporan Keuangan
              </h2>
              <p class="text-sm text-neutral-500 dark:text-neutral-400">
                Laba rugi, neraca, arus kas, dan perbandingan periode
              </p>
            </div>
            <HomeDateRangePicker v-model="reportRange" />
          </div>

          <FinanceFinancialReport :range="reportRange" />
        </div>
      </div>
    </template>
  </UDashboardPanel>
</template>
