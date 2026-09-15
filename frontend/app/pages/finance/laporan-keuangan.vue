<script setup lang="ts">
import { computed } from "vue";
import type { RangeDate } from "~/types";
import type {
  AccountingTrialBalance,
  BalanceSheetResponse,
  CashflowResponse,
  IncomeStatementResponse,
  PeriodComparisonResponse,
} from "~/types/accounting";

const { get } = useApi();
const { toCSV, toPDF } = useExport();

const range = ref<RangeDate>({
  start: new Date(Date.now() - 30 * 86400000),
  end: new Date(),
});

function toISODate(d: Date | undefined | null) {
  return d ? d.toISOString().split("T")[0] : undefined;
}

const {
  data: data,
  refresh,
  pending,
} = await useAsyncData(
  "finance-laporan-keuangan",
  async () => {
    const params: Record<string, string> = {};
    const f = toISODate(range.value.start);
    const t = toISODate(range.value.end);
    if (f) params.date_from = f;
    if (t) params.date_to = t;

    const [income, balance, trial, cashflow, comparison] = await Promise.all([
      get<IncomeStatementResponse>("/accounting/income-statement", params),
      get<BalanceSheetResponse>("/accounting/balance-sheet", params),
      get<AccountingTrialBalance>("/accounting/trial-balance"),
      get<CashflowResponse>("/accounting/cashflow", params),
      get<PeriodComparisonResponse>("/accounting/comparison", params),
    ]);
    return { income, balance, trial, cashflow, comparison };
  },
  { default: () => null, server: false },
);

const rangeLabel = computed(() => {
  const r = data.value?.income;
  if (!r || !r.period_start || !r.period_end) return "";
  return `${formatDateDoc(r.period_start)} s/d ${formatDateDoc(r.period_end)}`;
});

type ReportSection = { title: string; lines: { label: string; value: string }[] };

const sections = computed<ReportSection[]>(() => {
  const d = data.value;
  if (!d) return [];
  const { income, balance, cashflow } = d;
  return [
    {
      title: "Laporan Laba Rugi",
      lines: [
        { label: "Total Pendapatan", value: formatCurrency(income.total_revenue) },
        { label: "Total Beban", value: formatCurrency(income.total_expenses) },
        { label: "Laba Kotor", value: formatCurrency(income.gross_profit) },
        { label: "Laba Operasi", value: formatCurrency(income.operating_profit) },
        { label: "Laba Bersih", value: formatCurrency(income.net_income) },
        { label: "Margin Laba", value: `${income.profit_margin.toFixed(2)}%` },
        { label: "Rasio Beban", value: `${income.expense_ratio.toFixed(2)}%` },
      ],
    },
    {
      title: "Neraca (Posisi Keuangan)",
      lines: [
        { label: "Total Aset", value: formatCurrency(balance.total_assets) },
        { label: "Total Kewajiban", value: formatCurrency(balance.total_liabilities) },
        { label: "Total Ekuitas", value: formatCurrency(balance.total_equity) },
      ],
    },
    {
      title: "Arus Kas (Cashflow)",
      lines: [
        { label: "Saldo Kas Awal", value: formatCurrency(cashflow.opening_balance) },
        { label: "Arus Kas Operasi", value: formatCurrency(cashflow.operating.total) },
        { label: "Arus Kas Bersih", value: formatCurrency(cashflow.net_cashflow) },
        { label: "Saldo Kas Akhir", value: formatCurrency(cashflow.closing_balance) },
      ],
    },
  ];
});

function exportRows() {
  return sections.value.flatMap((s) =>
    s.lines.map((l) => ({ section: s.title, label: l.label, value: l.value })),
  );
}

function onExportCSV() {
  const columns = [
    { header: "Bagian", accessor: (r: { section: string }) => r.section },
    { header: "Item", accessor: (r: { label: string }) => r.label },
    { header: "Nilai", accessor: (r: { value: string }) => r.value },
  ];
  toCSV(`laporan-keuangan-${new Date().toISOString().slice(0, 10)}`, columns, exportRows());
}

function onExportPDF() {
  const columns = [
    { header: "Bagian", accessor: (r: { section: string }) => r.section },
    { header: "Item", accessor: (r: { label: string }) => r.label },
    { header: "Nilai", accessor: (r: { value: string }) => r.value },
  ];
  toPDF(
    `laporan-keuangan-${new Date().toISOString().slice(0, 10)}`,
    "Laporan Keuangan",
    columns,
    exportRows(),
    { subtitle: `Periode: ${rangeLabel.value}` },
  );
}

watch([range], () => refresh());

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
      <div class="p-4 lg:p-6">
        <section class="flex flex-col lg:gap-4">
          <UCard>
            <div class="flex flex-wrap items-end gap-3">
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
                  [{ label: 'PDF', icon: 'i-lucide-file-text', onSelect: () => onExportPDF() }],
                  [{ label: 'CSV', icon: 'i-lucide-file-code', onSelect: () => onExportCSV() }],
                ]"
              >
                <UButton
                  label="Export"
                  icon="i-lucide-download"
                  color="neutral"
                  variant="outline"
                  :disabled="!data"
                />
              </UDropdownMenu>
            </div>
          </UCard>

          <div v-if="pending" class="flex flex-col gap-4">
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <USkeleton v-for="i in 4" :key="i" class="h-24 rounded-lg" />
            </div>
            <USkeleton v-for="i in 3" :key="'s' + i" class="h-52 rounded-lg" />
          </div>

          <template v-else-if="data">
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <UCard color="success" variant="subtle">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Pendapatan</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.income.total_revenue" size="lg" />
                </p>
              </UCard>
              <UCard color="error" variant="subtle">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Beban</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.income.total_expenses" size="lg" />
                </p>
              </UCard>
              <UCard :color="data.income.net_income >= 0 ? 'primary' : 'error'" variant="subtle">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Laba Bersih</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.income.net_income" size="lg" />
                </p>
              </UCard>
              <UCard color="info" variant="subtle">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Saldo Kas</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.cashflow.closing_balance" size="lg" />
                </p>
              </UCard>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
              <UCard v-for="sec in sections" :key="sec.title">
                <template #header>
                  <span class="font-semibold">{{ sec.title }}</span>
                </template>
                <div class="flex flex-col divide-y divide-default text-sm">
                  <div
                    v-for="line in sec.lines"
                    :key="line.label"
                    class="flex items-center justify-between py-2"
                  >
                    <span class="text-muted">{{ line.label }}</span>
                    <span class="font-medium">{{ line.value }}</span>
                  </div>
                  <p v-if="!sec.lines.length" class="py-4 text-center text-sm text-neutral-500">
                    Tidak ada data
                  </p>
                </div>
              </UCard>
            </div>

            <!-- Perbandingan periode -->
            <UCard>
              <template #header>
                <span class="font-semibold">Perbandingan dengan Periode Sebelumnya</span>
              </template>
              <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <div
                  v-for="m in data.comparison.metrics"
                  :key="m.label"
                  class="rounded-lg border border-default p-3"
                >
                  <p class="text-xs text-muted uppercase">{{ m.label }}</p>
                  <p class="text-lg font-bold">
                    <CurrencyText :value="m.current" size="md" />
                  </p>
                  <p
                    class="text-xs font-medium"
                    :class="m.change >= 0 ? 'text-success' : 'text-error'"
                  >
                    {{ m.change >= 0 ? "+" : "" }}{{ formatCurrency(m.change) }}
                    ({{ m.change_percent >= 0 ? "+" : "" }}{{ m.change_percent.toFixed(2) }}%)
                  </p>
                  <p class="text-xs text-muted">
                    Periode lalu: {{ formatCurrency(m.previous) }}
                  </p>
                </div>
              </div>
            </UCard>

            <!-- Rincian Laba Rugi per akun -->
            <UCard>
              <template #header>
                <span class="font-semibold">Rincian Pendapatan & Beban per Akun</span>
              </template>
              <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div>
                  <p class="mb-2 text-sm font-semibold text-success">Pendapatan</p>
                  <div class="flex flex-col divide-y divide-default text-sm">
                    <div
                      v-for="a in data.income.revenue.accounts"
                      :key="a.account_id"
                      class="flex items-center justify-between py-2"
                    >
                      <span class="text-muted">{{ a.account_code }} - {{ a.account_name }}</span>
                      <span class="font-medium">{{ formatCurrency(a.amount) }}</span>
                    </div>
                    <p v-if="!data.income.revenue.accounts.length" class="py-3 text-neutral-500">
                      Belum ada
                    </p>
                  </div>
                </div>
                <div>
                  <p class="mb-2 text-sm font-semibold text-error">Beban</p>
                  <div class="flex flex-col divide-y divide-default text-sm">
                    <div
                      v-for="a in data.income.expenses.accounts"
                      :key="a.account_id"
                      class="flex items-center justify-between py-2"
                    >
                      <span class="text-muted">{{ a.account_code }} - {{ a.account_name }}</span>
                      <span class="font-medium">{{ formatCurrency(a.amount) }}</span>
                    </div>
                    <p v-if="!data.income.expenses.accounts.length" class="py-3 text-neutral-500">
                      Belum ada
                    </p>
                  </div>
                </div>
              </div>
            </UCard>
          </template>

          <UAlert
            v-else-if="!pending"
            title="Tidak ada data"
            description="Pilih rentang tanggal lalu tekan 'Tampilkan' untuk melihat laporan keuangan."
            icon="i-lucide-info"
            color="info"
            variant="soft"
          />
        </section>
      </div>
    </template>
  </UDashboardPanel>
</template>
