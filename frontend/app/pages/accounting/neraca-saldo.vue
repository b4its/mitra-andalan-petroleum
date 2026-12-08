<script setup lang="ts">
import { h, computed } from "vue";
import type { TableColumn } from "@nuxt/ui";
import type { AccountingTrialBalance, AccountingTrialBalanceRow } from "~/types/accounting";

const { get } = useApi();
const { toCSV, toExcel, toPDF } = useExport();

const search = ref("");
const debouncedSearch = refDebounced(search, 300);

const typeLabels: Record<string, string> = {
  asset: "Aset",
  liability: "Kewajiban",
  equity: "Ekuitas",
  revenue: "Pendapatan",
  expense: "Beban",
};

const {
  data: trial,
  refresh,
  pending,
} = await useAsyncData(
  "accounting-neraca-saldo",
  async () => get<AccountingTrialBalance>("/accounting/trial-balance"),
  { default: () => null, server: false },
);

const filtered = computed<AccountingTrialBalanceRow[]>(() => {
  const list = trial.value?.rows ?? [];
  if (!debouncedSearch.value) return list;
  const q = debouncedSearch.value.toLowerCase();
  return list.filter(
    (r) =>
      r.account_code.toLowerCase().includes(q) ||
      r.account_name.toLowerCase().includes(q) ||
      (typeLabels[r.account_type] ?? "").toLowerCase().includes(q),
  );
});

const isBalanced = computed(() => {
  if (!trial.value) return true;
  return Math.abs(trial.value.total_debit - trial.value.total_credit) < 1;
});

const columns: TableColumn<AccountingTrialBalanceRow>[] = [
  {
    accessorKey: "account_code",
    header: "Kode",
    cell: ({ row }) =>
      h("span", { class: "text-xs font-medium text-muted" }, row.getValue("account_code")),
  },
  {
    accessorKey: "account_name",
    header: "Nama Akun",
    cell: ({ row }) => h("span", { class: "text-sm" }, row.getValue("account_name")),
  },
  {
    accessorKey: "account_type",
    header: "Tipe",
    cell: ({ row }) => {
      const t = row.getValue("account_type") as string;
      return h(
        "span",
        { class: "text-xs px-2 py-0.5 rounded-full bg-elevated" },
        typeLabels[t] ?? t,
      );
    },
  },
  {
    accessorKey: "debit",
    header: "Debit",
    meta: { class: { th: "text-right", td: "text-right" } },
    cell: ({ row }) => {
      const v = Number(row.getValue("debit"));
      return v
        ? h("span", { class: "font-medium" }, formatCurrency(v))
        : h("span", { class: "text-muted" }, "—");
    },
  },
  {
    accessorKey: "credit",
    header: "Kredit",
    meta: { class: { th: "text-right", td: "text-right" } },
    cell: ({ row }) => {
      const v = Number(row.getValue("credit"));
      return v
        ? h("span", { class: "font-medium" }, formatCurrency(v))
        : h("span", { class: "text-muted" }, "—");
    },
  },
];

const tableUi = {
  base: "min-w-[640px] w-full border-separate border-spacing-0",
  thead: "[&>tr]:bg-elevated/50 [&>tr]:after:content-none",
  tbody: "[&>tr]:last:[&>td]:border-b-0",
  th: "first:rounded-l-lg last:rounded-r-lg border-y border-default first:border-l last:border-r",
  td: "border-b border-default",
} as const;

function onExport(kind: "excel" | "pdf" | "csv") {
  const rows = filtered.value;
  const columns = [
    { header: "Kode", accessor: (r: AccountingTrialBalanceRow) => r.account_code },
    { header: "Nama Akun", accessor: (r: AccountingTrialBalanceRow) => r.account_name },
    { header: "Tipe", accessor: (r: AccountingTrialBalanceRow) => typeLabels[r.account_type] ?? r.account_type },
    { header: "Debit", accessor: (r: AccountingTrialBalanceRow) => r.debit },
    { header: "Kredit", accessor: (r: AccountingTrialBalanceRow) => r.credit },
  ];
  const filename = `neraca-saldo-${new Date().toISOString().slice(0, 10)}`;
  const totals = trial.value
    ? [
        { label: "Total Debit", value: formatCurrency(trial.value.total_debit) },
        { label: "Total Kredit", value: formatCurrency(trial.value.total_credit) },
      ]
    : undefined;
  if (kind === "csv") toCSV(filename, columns, rows);
  else if (kind === "excel") toExcel(filename, "Neraca Saldo", columns, rows);
  else toPDF(filename, "Neraca Saldo", columns, rows, { subtitle: "Saldo debit/kredit seluruh akun aktif", totals });
}

definePageMeta({ layout: "accounting" });
</script>

<template>
  <UDashboardPanel id="accounting-neraca-saldo">
    <template #header>
      <UDashboardNavbar>
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
        <template #title>
          <div class="min-w-0">
            <p class="text-base font-semibold truncate">Neraca Saldo (Trial Balance)</p>
            <p class="hidden sm:block text-xs text-neutral-500 dark:text-neutral-400 truncate">
              Saldo debit/kredit seluruh akun aktif
            </p>
          </div>
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <div class="p-4 lg:p-6 min-w-0">
        <section class="flex flex-col gap-4 min-w-0">
          <UCard>
            <div class="flex flex-wrap items-end gap-3">
              <UInput
                v-model="search"
                icon="i-lucide-search"
                placeholder="Cari kode, nama akun, atau tipe..."
                class="w-full sm:w-72"
              />
              <UButton
                icon="i-lucide-refresh-cw"
                color="neutral"
                variant="outline"
                :loading="pending"
                @click="() => refresh()"
              >
                Muat Ulang
              </UButton>
              <UDropdownMenu
                :items="[
                  [{ label: 'Export', type: 'label' }],
                  [{ label: 'Excel', icon: 'i-lucide-file-spreadsheet', onSelect: () => onExport('excel') }],
                  [{ label: 'PDF', icon: 'i-lucide-file-text', onSelect: () => onExport('pdf') }],
                  [{ label: 'CSV', icon: 'i-lucide-file-code', onSelect: () => onExport('csv') }],
                ]"
              >
                <UButton
                  label="Export"
                  icon="i-lucide-download"
                  color="neutral"
                  variant="outline"
                  :disabled="!trial"
                />
              </UDropdownMenu>
            </div>
          </UCard>

          <div v-if="pending" class="flex flex-col gap-4">
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <USkeleton v-for="i in 3" :key="i" class="h-24 rounded-lg" />
            </div>
            <USkeleton class="h-64 rounded-lg" />
          </div>

          <template v-else-if="trial">
            <UCard :color="isBalanced ? 'success' : 'warning'" variant="soft">
              <div class="flex items-center gap-2">
                <UIcon
                  :name="isBalanced ? 'i-lucide-check-circle' : 'i-lucide-alert-triangle'"
                  class="size-5 shrink-0"
                />
                <span class="text-sm">
                  {{
                    isBalanced
                      ? "Neraca saldo seimbang: Total Debit = Total Kredit"
                      : `Tidak seimbang: Debit ${formatCurrency(trial.total_debit)} ≠ Kredit ${formatCurrency(trial.total_credit)}`
                  }}
                </span>
              </div>
            </UCard>

            <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <UCard color="info" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Total Debit</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="trial.total_debit" size="lg" />
                </p>
              </UCard>
              <UCard color="warning" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Total Kredit</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="trial.total_credit" size="lg" />
                </p>
              </UCard>
              <UCard color="primary" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Jumlah Akun</p>
                <p class="text-2xl font-bold">{{ trial.rows.length }}</p>
              </UCard>
            </div>

            <UCard>
              <template #header>
                <span class="font-semibold">Rincian Saldo per Akun</span>
              </template>
              <div class="overflow-x-auto">
                <UTable :data="filtered" :columns="columns" :ui="tableUi" />
              </div>
              <p
                v-if="!filtered.length"
                class="py-6 text-center text-sm text-neutral-500"
              >
                Tidak ada akun dengan saldo pada filter ini
              </p>
            </UCard>
          </template>

          <UAlert
            v-else-if="!pending"
            title="Tidak ada data"
            description="Neraca saldo akan tampil setelah ada jurnal tercatat."
            icon="i-lucide-info"
            color="info"
            variant="soft"
          />
        </section>
      </div>
    </template>
  </UDashboardPanel>
</template>
