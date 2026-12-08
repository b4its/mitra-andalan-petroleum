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
  "accounting-laporan-lengkap",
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

const isBalanced = computed(() => {
  const b = data.value?.balance;
  if (!b) return true;
  return Math.abs(b.total_assets - (b.total_liabilities + b.total_equity)) < 1;
});

const rangeLabel = computed(() => {
  const r = data.value?.income;
  if (!r || !r.period_start || !r.period_end) return "";
  return `${formatDateDoc(r.period_start)} s/d ${formatDateDoc(r.period_end)}`;
});

type ReportSection = { title: string; lines: { label: string; value: string }[] };

const sections = computed<ReportSection[]>(() => {
  const d = data.value;
  if (!d) return [];
  const { income, balance, cashflow, comparison } = d;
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
        {
          label: "Kewajiban + Ekuitas",
          value: formatCurrency(balance.total_liabilities + balance.total_equity),
        },
      ],
    },
    {
      title: "Arus Kas (Cashflow)",
      lines: [
        { label: "Saldo Kas Awal", value: formatCurrency(cashflow.opening_balance) },
        { label: "Arus Kas Operasi", value: formatCurrency(cashflow.operating.total) },
        { label: "Arus Kas Investasi", value: formatCurrency(cashflow.investing.total) },
        { label: "Arus Kas Pendanaan", value: formatCurrency(cashflow.financing.total) },
        { label: "Arus Kas Bersih", value: formatCurrency(cashflow.net_cashflow) },
        { label: "Saldo Kas Akhir", value: formatCurrency(cashflow.closing_balance) },
      ],
    },
    {
      title: "Perbandingan Periode Sebelumnya",
      lines: comparison.metrics.map((m) => ({
        label: m.label,
        value: `${formatCurrency(m.current)} (${m.change_percent >= 0 ? "+" : ""}${m.change_percent.toFixed(2)}%)`,
      })),
    },
  ];
});

function onExportCSV() {
  const d = data.value;
  if (!d) return;
  const rows = sections.value.flatMap((s) =>
    s.lines.map((l) => ({ section: s.title, label: l.label, value: l.value })),
  );
  const columns = [
    { header: "Bagian", accessor: (r: { section: string }) => r.section },
    { header: "Item", accessor: (r: { label: string }) => r.label },
    { header: "Nilai", accessor: (r: { value: string }) => r.value },
  ];
  toCSV(`laporan-keuangan-lengkap-${new Date().toISOString().slice(0, 10)}`, columns, rows);
}

function onExportPDF() {
  const d = data.value;
  if (!d) return;
  const rows = sections.value.flatMap((s) =>
    s.lines.map((l) => ({ section: s.title, label: l.label, value: l.value })),
  );
  const columns = [
    { header: "Bagian", accessor: (r: { section: string }) => r.section },
    { header: "Item", accessor: (r: { label: string }) => r.label },
    { header: "Nilai", accessor: (r: { value: string }) => r.value },
  ];
  toPDF(
    `laporan-keuangan-lengkap-${new Date().toISOString().slice(0, 10)}`,
    "Laporan Keuangan Lengkap",
    columns,
    rows,
    { subtitle: `Periode: ${rangeLabel.value}` },
  );
}

watch([range], () => refresh());

definePageMeta({ layout: "accounting" });
</script>

<template>
  <UDashboardPanel id="accounting-laporan-lengkap">
    <template #header>
      <UDashboardNavbar>
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
        <template #title>
          <div class="min-w-0">
            <p class="text-base font-semibold truncate">Laporan Keuangan Lengkap</p>
            <p class="hidden sm:block text-xs text-neutral-500 dark:text-neutral-400 truncate">
              Laba rugi, neraca, arus kas, neraca saldo & perbandingan periode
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
            <!-- Highlight Cards -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <UCard color="success" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Pendapatan</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.income.total_revenue" size="lg" />
                </p>
              </UCard>
              <UCard color="error" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Beban</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.income.total_expenses" size="lg" />
                </p>
              </UCard>
              <UCard :color="data.income.net_income >= 0 ? 'primary' : 'error'" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Laba Bersih</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.income.net_income" size="lg" />
                </p>
              </UCard>
              <UCard color="info" variant="subtle" class="min-w-0">
                <p class="text-sm text-neutral-500 dark:text-neutral-400">Saldo Kas Akhir</p>
                <p class="text-2xl font-bold">
                  <CurrencyText :value="data.cashflow.closing_balance" size="lg" />
                </p>
              </UCard>
            </div>

            <UCard v-if="!isBalanced" color="warning" variant="soft">
              <div class="flex items-center gap-2">
                <UIcon name="i-lucide-alert-triangle" class="size-5 shrink-0" />
                <span class="text-sm">
                  Neraca tidak balance: Aset ({{ formatCurrency(data.balance.total_assets) }}) ≠
                  Kewajiban + Ekuitas ({{ formatCurrency(data.balance.total_liabilities + data.balance.total_equity) }})
                </span>
              </div>
            </UCard>

            <!-- Ringkasan per bagian -->
            <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <UCard v-for="sec in sections" :key="sec.title" class="min-w-0">
                <template #header>
                  <span class="font-semibold">{{ sec.title }}</span>
                </template>
                <div class="flex flex-col divide-y divide-default text-sm">
                  <div
                    v-for="line in sec.lines"
                    :key="line.label"
                    class="flex items-center justify-between gap-2 py-2"
                  >
                    <span class="text-muted min-w-0 truncate">{{ line.label }}</span>
                    <span class="font-medium shrink-0">{{ line.value }}</span>
                  </div>
                  <p v-if="!sec.lines.length" class="py-4 text-center text-sm text-neutral-500">
                    Tidak ada data
                  </p>
                </div>
              </UCard>
            </div>

            <!-- Rincian Laba Rugi per akun -->
            <UCard class="min-w-0">
              <template #header>
                <span class="font-semibold">Rincian Pendapatan & Beban per Akun</span>
              </template>
              <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div class="min-w-0">
                  <p class="mb-2 text-sm font-semibold text-success">Pendapatan</p>
                  <div class="flex flex-col divide-y divide-default text-sm">
                    <div
                      v-for="a in data.income.revenue.accounts"
                      :key="a.account_id"
                      class="flex items-center justify-between gap-2 py-2"
                    >
                      <span class="text-muted min-w-0 truncate">{{ a.account_code }} - {{ a.account_name }}</span>
                      <span class="font-medium shrink-0">{{ formatCurrency(a.amount) }}</span>
                    </div>
                    <p v-if="!data.income.revenue.accounts.length" class="py-3 text-neutral-500">
                      Belum ada
                    </p>
                  </div>
                </div>
                <div class="min-w-0">
                  <p class="mb-2 text-sm font-semibold text-error">Beban</p>
                  <div class="flex flex-col divide-y divide-default text-sm">
                    <div
                      v-for="a in data.income.expenses.accounts"
                      :key="a.account_id"
                      class="flex items-center justify-between gap-2 py-2"
                    >
                      <span class="text-muted min-w-0 truncate">{{ a.account_code }} - {{ a.account_name }}</span>
                      <span class="font-medium shrink-0">{{ formatCurrency(a.amount) }}</span>
                    </div>
                    <p v-if="!data.income.expenses.accounts.length" class="py-3 text-neutral-500">
                      Belum ada
                    </p>
                  </div>
                </div>
              </div>
            </UCard>

            <UCard class="min-w-0">
              <template #header>
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="font-semibold">Neraca Saldo</span>
                  <span
                    class="text-xs font-medium"
                    :class="
                      Math.abs(data.trial.total_debit - data.trial.total_credit) < 1
                        ? 'text-success'
                        : 'text-error'
                    "
                  >
                    {{
                      Math.abs(data.trial.total_debit - data.trial.total_credit) < 1
                        ? "Seimbang"
                        : "Tidak seimbang"
                    }}
                  </span>
                </div>
              </template>
              <div class="flex flex-col divide-y divide-default text-sm">
                <div
                  v-for="r in data.trial.rows"
                  :key="r.account_id"
                  class="flex items-center justify-between gap-2 py-2"
                >
                  <span class="text-muted min-w-0 truncate">{{ r.account_code }} - {{ r.account_name }}</span>
                  <span class="font-medium shrink-0">
                    {{ r.debit ? `D ${formatCurrency(r.debit)}` : `K ${formatCurrency(r.credit)}` }}
                  </span>
                </div>
                <p v-if="!data.trial.rows.length" class="py-4 text-center text-neutral-500">
                  Belum ada data
                </p>
              </div>
            </UCard>
          </template>

          <UAlert
            v-else-if="!pending"
            title="Tidak ada data"
            description="Pilih rentang tanggal lalu tekan 'Tampilkan' untuk melihat laporan keuangan lengkap."
            icon="i-lucide-info"
            color="info"
            variant="soft"
          />
        </section>
      </div>
    </template>
  </UDashboardPanel>
</template>
