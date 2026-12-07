<script setup lang="ts">
import { h, computed } from "vue";
import type { TableColumn } from "@nuxt/ui";
import type { RangeDate } from "~/types";
import type {
  IncomeStatementAccount,
  IncomeStatementResponse,
} from "~/types/accounting";

const { get } = useApi();
const { toCSV, toExcel, toPDF } = useExport();

const range = ref<RangeDate>({
  start: new Date(Date.now() - 30 * 86400000),
  end: new Date(),
});
const search = ref("");
const debouncedSearch = refDebounced(search, 300);

function toISODate(d: Date | undefined | null) {
  return d ? d.toISOString().split("T")[0] : undefined;
}

const {
  data: report,
  refresh,
  pending,
} = await useAsyncData(
  "accounting-income-statement",
  async () => {
    const params: Record<string, string> = {};
    const f = toISODate(range.value.start);
    const t = toISODate(range.value.end);
    if (f) params.date_from = f;
    if (t) params.date_to = t;
    return get<IncomeStatementResponse>("/accounting/income-statement", params);
  },
  { default: () => null, server: false },
);

const isProfitable = computed(() => (report.value?.net_income ?? 0) >= 0);

function filterAccounts(accounts: IncomeStatementAccount[]) {
  if (!debouncedSearch.value) return accounts;
  const q = debouncedSearch.value.toLowerCase();
  return accounts.filter(
    (a) =>
      a.account_code.toLowerCase().includes(q) ||
      a.account_name.toLowerCase().includes(q),
  );
}

type Row = IncomeStatementAccount;

function buildColumns(side: "debit" | "credit"): TableColumn<Row>[] {
  return [
    {
      accessorKey: "account_code",
      header: "Kode",
      cell: ({ row }) =>
        h("span", { class: "text-xs font-medium text-muted" }, row.getValue("account_code")),
    },
    {
      accessorKey: "account_name",
      header: "Akun",
      cell: ({ row }) => h("span", { class: "text-sm" }, row.getValue("account_name")),
    },
    {
      accessorKey: "amount",
      header: "Periode Ini",
      meta: { class: { th: "text-right", td: "text-right" } },
      cell: ({ row }) =>
        h(
          "span",
          { class: "font-semibold" },
          formatCurrency(Number(row.getValue("amount"))),
        ),
    },
    {
      accessorKey: "previous_amount",
      header: "Periode Lalu",
      meta: { class: { th: "text-right", td: "text-right" } },
      cell: ({ row }) =>
        h(
          "span",
          { class: "text-sm text-muted" },
          formatCurrency(Number(row.getValue("previous_amount"))),
        ),
    },
    {
      accessorKey: "change",
      header: "Selisih",
      meta: { class: { th: "text-right", td: "text-right" } },
      cell: ({ row }) => {
        const change = Number(row.getValue("change"));
        const color =
          (side === "credit" ? change >= 0 : change <= 0)
            ? "text-success"
            : "text-error";
        const sign = change > 0 ? "+" : "";
        return h("span", { class: `text-sm ${color}` }, `${sign}${formatCurrency(change)}`);
      },
    },
  ];
}

const revenueColumns = buildColumns("credit");
const expenseColumns = buildColumns("debit");

const tableUi = {
  base: "min-w-[640px] w-full border-separate border-spacing-0",
  thead: "[&>tr]:bg-elevated/50 [&>tr]:after:content-none",
  tbody: "[&>tr]:last:[&>td]:border-b-0",
  th: "first:rounded-l-lg last:rounded-r-lg border-y border-default first:border-l last:border-r",
  td: "border-b border-default",
} as const;

const rangeLabel = computed(() => {
  const r = report.value;
  if (!r || !r.period_start || !r.period_end) return "";
  return `${formatDateDoc(r.period_start)} s/d ${formatDateDoc(r.period_end)}`;
});

function onExport(kind: "excel" | "pdf" | "csv") {
  if (!report.value) return;
  const rows = [...report.value.revenue.accounts, ...report.value.expenses.accounts];
  const columns = [
    { header: "Kode", accessor: (r: IncomeStatementAccount) => r.account_code },
    { header: "Akun", accessor: (r: IncomeStatementAccount) => r.account_name },
    { header: "Periode Ini", accessor: (r: IncomeStatementAccount) => r.amount },
    { header: "Periode Lalu", accessor: (r: IncomeStatementAccount) => r.previous_amount },
    { header: "Selisih", accessor: (r: IncomeStatementAccount) => r.change },
  ];
  const filename = "laporan-laba-rugi";
  const title = "Laporan Laba Rugi";
  const subtitle = `Periode: ${rangeLabel.value}`;
  const totals = [
    { label: "Total Pendapatan", value: formatCurrency(report.value.total_revenue) },
    { label: "Total Beban", value: formatCurrency(report.value.total_expenses) },
    { label: "Laba Bersih", value: formatCurrency(report.value.net_income) },
  ];
  if (kind === "csv") toCSV(filename, columns, rows);
  else if (kind === "excel") toExcel(filename, "Laba Rugi", columns, rows);
  else toPDF(filename, title, columns, rows, { subtitle, totals });
}

watch([range], () => refresh());

definePageMeta({ layout: "accounting" });
</script>

<template>
  <UDashboardPanel id="accounting-laba-rugi">
    <template #header>
      <UDashboardNavbar>
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
        <template #title>
          <div class="min-w-0">
            <p class="text-base font-semibold truncate">Laporan Laba Rugi</p>
            <p class="hidden sm:block text-xs text-neutral-500 dark:text-neutral-400 truncate">
              Pendapatan, beban, dan laba bersih periode terpilih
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
                placeholder="Cari kode atau nama akun..."
                class="w-full sm:w-64"
              />
              <HomeDateRangePicker v-model="range" />
              <UButton
                icon="i-lucide-refresh-cw"
                color="neutral"
                variant="outline"
                :loading="pending"
                @click="() => refresh()"
              >
                Tampilkan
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
                  :disabled="!report"
                />
              </UDropdownMenu>
            </div>
          </UCard>

          <div v-if="pending" class="flex flex-col gap-4">
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <USkeleton v-for="i in 4" :key="i" class="h-24 rounded-lg" />
            </div>
            <USkeleton class="h-64 rounded-lg" />
            <USkeleton class="h-64 rounded-lg" />
          </div>

          <template v-else-if="report">
            <!-- Highlight Cards -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <UCard color="success" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Total Pendapatan</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="report.total_revenue" size="lg" />
                </p>
              </UCard>
              <UCard color="error" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Total Beban</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="report.total_expenses" size="lg" />
                </p>
              </UCard>
              <UCard :color="isProfitable ? 'primary' : 'error'" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Laba Bersih</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="report.net_income" size="lg" />
                </p>
              </UCard>
              <UCard color="info" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Margin Laba</p>
                <p class="text-2xl font-bold">{{ report.profit_margin.toFixed(2) }}%</p>
              </UCard>
            </div>

            <!-- Comparison Banner -->
            <UCard v-if="report.has_previous" variant="soft">
              <div class="flex flex-wrap items-center gap-x-8 gap-y-2 text-sm">
                <div>
                  <span class="text-muted">Periode ini: </span>
                  <span class="font-semibold">{{ formatCurrency(report.net_income) }}</span>
                </div>
                <div>
                  <span class="text-muted">Periode lalu: </span>
                  <span class="font-semibold">{{ formatCurrency(report.previous_net_income) }}</span>
                </div>
                <div class="flex items-center gap-1">
                  <span class="text-muted">Perubahan: </span>
                  <span
                    class="font-semibold"
                    :class="report.net_income_change >= 0 ? 'text-success' : 'text-error'"
                  >
                    {{ report.net_income_change >= 0 ? "+" : "" }}{{ formatCurrency(report.net_income_change) }}
                    ({{ report.net_income_change_percent >= 0 ? "+" : "" }}{{ report.net_income_change_percent.toFixed(2) }}%)
                  </span>
                </div>
                <div>
                  <span class="text-muted">Rasio Beban: </span>
                  <span class="font-semibold">{{ report.expense_ratio.toFixed(2) }}%</span>
                </div>
              </div>
            </UCard>

            <!-- Pendapatan -->
            <UCard>
              <template #header>
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="font-semibold text-success">Pendapatan</span>
                  <span class="font-bold text-lg">
                    <CurrencyText :value="report.revenue.total" size="md" />
                  </span>
                </div>
              </template>
              <div class="overflow-x-auto">
                <UTable :data="filterAccounts(report.revenue.accounts)" :columns="revenueColumns" :ui="tableUi" />
              </div>
              <p
                v-if="!report.revenue.accounts.length"
                class="py-6 text-center text-sm text-neutral-500"
              >
                Belum ada data pendapatan pada periode ini
              </p>
            </UCard>

            <!-- Beban -->
            <UCard>
              <template #header>
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="font-semibold text-error">Beban</span>
                  <span class="font-bold text-lg">
                    <CurrencyText :value="report.expenses.total" size="md" />
                  </span>
                </div>
              </template>
              <div class="overflow-x-auto">
                <UTable :data="filterAccounts(report.expenses.accounts)" :columns="expenseColumns" :ui="tableUi" />
              </div>
              <p
                v-if="!report.expenses.accounts.length"
                class="py-6 text-center text-sm text-neutral-500"
              >
                Belum ada data beban pada periode ini
              </p>
            </UCard>

            <!-- Ringkasan Laba Rugi -->
            <UCard>
              <template #header>
                <span class="font-semibold">Ringkasan Laba Rugi</span>
              </template>
              <div class="flex flex-col divide-y divide-default text-sm">
                <div class="flex items-center justify-between gap-2 py-3">
                  <span class="text-muted">Total Pendapatan</span>
                  <span class="font-semibold text-success shrink-0">
                    <CurrencyText :value="report.total_revenue" size="sm" />
                  </span>
                </div>
                <div class="flex items-center justify-between gap-2 py-3">
                  <span class="text-muted">Total Beban</span>
                  <span class="font-semibold text-error shrink-0">
                    (<CurrencyText :value="report.total_expenses" size="sm" />)
                  </span>
                </div>
                <div class="flex items-center justify-between gap-2 py-3">
                  <span class="font-semibold">Laba Kotor</span>
                  <span class="font-bold shrink-0">
                    <CurrencyText :value="report.gross_profit" size="sm" />
                  </span>
                </div>
                <div class="flex items-center justify-between gap-2 py-3">
                  <span class="font-semibold">Laba Operasi</span>
                  <span class="font-bold shrink-0">
                    <CurrencyText :value="report.operating_profit" size="sm" />
                  </span>
                </div>
                <div class="flex items-center justify-between gap-2 py-3">
                  <span class="text-base font-bold">Laba Bersih</span>
                  <span
                    class="text-base font-bold shrink-0"
                    :class="isProfitable ? 'text-success' : 'text-error'"
                  >
                    <CurrencyText :value="report.net_income" size="md" />
                  </span>
                </div>
              </div>
            </UCard>
          </template>

          <UAlert
            v-else-if="!pending"
            title="Tidak ada data"
            description="Pilih rentang tanggal lalu tekan 'Tampilkan' untuk melihat laporan laba rugi."
            icon="i-lucide-info"
            color="info"
            variant="soft"
          />
        </section>
      </div>
    </template>
  </UDashboardPanel>
</template>
