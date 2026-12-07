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

const props = withDefaults(
  defineProps<{
    range: RangeDate;
    compact?: boolean;
  }>(),
  { compact: false },
);

const { get } = useApi();
const { toCSV, toPDF } = useExport();

function toISODate(d: Date | undefined | null) {
  return d ? d.toISOString().split("T")[0] : undefined;
}

const {
  data: data,
  refresh: _refresh,
  pending,
} = await useAsyncData(
  "finance-financial-report",
  async () => {
    const params: Record<string, string> = {};
    const f = toISODate(props.range.start);
    const t = toISODate(props.range.end);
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
  {
    default: () => null,
    server: false,
    watch: [() => props.range],
  },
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

type ReportSection = { title: string; lines: { label: string; value: string; raw: number }[] };

const sections = computed<ReportSection[]>(() => {
  const d = data.value;
  if (!d) return [];
  const { income, balance, cashflow } = d;
  return [
    {
      title: "Laporan Laba Rugi",
      lines: [
        { label: "Total Pendapatan", value: formatCurrency(income.total_revenue), raw: income.total_revenue },
        { label: "Total Beban", value: formatCurrency(income.total_expenses), raw: income.total_expenses },
        { label: "Laba Kotor", value: formatCurrency(income.gross_profit), raw: income.gross_profit },
        { label: "Laba Operasi", value: formatCurrency(income.operating_profit), raw: income.operating_profit },
        { label: "Laba Bersih", value: formatCurrency(income.net_income), raw: income.net_income },
        { label: "Margin Laba", value: `${income.profit_margin.toFixed(2)}%`, raw: income.profit_margin },
        { label: "Rasio Beban", value: `${income.expense_ratio.toFixed(2)}%`, raw: income.expense_ratio },
      ],
    },
    {
      title: "Neraca (Posisi Keuangan)",
      lines: [
        { label: "Total Aset", value: formatCurrency(balance.total_assets), raw: balance.total_assets },
        { label: "Total Kewajiban", value: formatCurrency(balance.total_liabilities), raw: balance.total_liabilities },
        { label: "Total Ekuitas", value: formatCurrency(balance.total_equity), raw: balance.total_equity },
      ],
    },
    {
      title: "Arus Kas (Cashflow)",
      lines: [
        { label: "Saldo Kas Awal", value: formatCurrency(cashflow.opening_balance), raw: cashflow.opening_balance },
        { label: "Arus Kas Operasi", value: formatCurrency(cashflow.operating.total), raw: cashflow.operating.total },
        { label: "Arus Kas Bersih", value: formatCurrency(cashflow.net_cashflow), raw: cashflow.net_cashflow },
        { label: "Saldo Kas Akhir", value: formatCurrency(cashflow.closing_balance), raw: cashflow.closing_balance },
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
</script>

<template>
  <div class="flex flex-col gap-4 min-w-0">
    <div v-if="pending" class="flex flex-col gap-4">
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <USkeleton v-for="i in 4" :key="i" class="h-24 rounded-lg" />
      </div>
      <USkeleton v-for="i in 3" :key="'s' + i" class="h-52 rounded-lg" />
    </div>

    <template v-else-if="data">
      <!-- Highlight Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <UCard color="success" variant="subtle" class="min-w-0">
          <p class="text-sm text-neutral-500 dark:text-neutral-400">Pendapatan</p>
          <p class="text-2xl font-bold min-w-0">
            <CurrencyText :value="data.income.total_revenue" size="lg" />
          </p>
        </UCard>
        <UCard color="error" variant="subtle" class="min-w-0">
          <p class="text-sm text-neutral-500 dark:text-neutral-400">Beban</p>
          <p class="text-2xl font-bold min-w-0">
            <CurrencyText :value="data.income.total_expenses" size="lg" />
          </p>
        </UCard>
        <UCard
          :color="data.income.net_income >= 0 ? 'primary' : 'error'"
          variant="subtle"
          class="min-w-0"
        >
          <p class="text-sm text-neutral-500 dark:text-neutral-400">Laba Bersih</p>
          <p class="text-2xl font-bold min-w-0">
            <CurrencyText :value="data.income.net_income" size="lg" />
          </p>
        </UCard>
        <UCard color="info" variant="subtle" class="min-w-0">
          <p class="text-sm text-neutral-500 dark:text-neutral-400">Saldo Kas</p>
          <p class="text-2xl font-bold min-w-0">
            <CurrencyText :value="data.cashflow.closing_balance" size="lg" />
          </p>
        </UCard>
      </div>

      <UCard v-if="!isBalanced" color="warning" variant="soft">
        <div class="flex items-start sm:items-center gap-2">
          <UIcon name="i-lucide-alert-triangle" class="size-5 shrink-0 mt-0.5 sm:mt-0" />
          <span class="text-sm min-w-0 break-words">
            Neraca tidak balance: Aset ({{ formatCurrency(data.balance.total_assets) }}) ≠
            Kewajiban + Ekuitas ({{ formatCurrency(data.balance.total_liabilities + data.balance.total_equity) }})
          </span>
        </div>
      </UCard>

      <!-- Ringkasan per bagian -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <UCard v-for="sec in sections" :key="sec.title" class="min-w-0">
          <template #header>
            <span class="font-semibold">{{ sec.title }}</span>
          </template>
          <div class="flex flex-col divide-y divide-default text-sm">
            <div
              v-for="line in sec.lines"
              :key="line.label"
              class="flex items-center justify-between gap-3 py-2"
            >
              <span class="text-muted min-w-0">{{ line.label }}</span>
              <span class="font-medium shrink-0 text-right tabular-nums">{{ line.value }}</span>
            </div>
            <p v-if="!sec.lines.length" class="py-4 text-center text-sm text-neutral-500">
              Tidak ada data
            </p>
          </div>
        </UCard>
      </div>

      <!-- Perbandingan periode -->
      <UCard v-if="!compact" class="min-w-0">
        <template #header>
          <span class="font-semibold">Perbandingan dengan Periode Sebelumnya</span>
        </template>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div
            v-for="m in data.comparison.metrics"
            :key="m.label"
            class="rounded-lg border border-default p-3 min-w-0"
          >
            <p class="text-xs text-muted uppercase">{{ m.label }}</p>
            <p class="text-lg font-bold min-w-0">
              <CurrencyText :value="m.current" size="md" />
            </p>
            <p
              class="text-xs font-medium break-words"
              :class="m.change >= 0 ? 'text-success' : 'text-error'"
            >
              {{ m.change >= 0 ? "+" : "" }}{{ formatCurrency(m.change) }}
              ({{ m.change_percent >= 0 ? "+" : "" }}{{ m.change_percent.toFixed(2) }}%)
            </p>
            <p class="text-xs text-muted break-words">
              Periode lalu: {{ formatCurrency(m.previous) }}
            </p>
          </div>
        </div>
      </UCard>

      <!-- Rincian Laba Rugi per akun -->
      <UCard class="min-w-0">
        <template #header>
          <span class="font-semibold">Rincian Pendapatan &amp; Beban per Akun</span>
        </template>
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div class="min-w-0">
            <p class="mb-2 text-sm font-semibold text-success">Pendapatan</p>
            <div class="flex flex-col divide-y divide-default text-sm">
              <div
                v-for="a in data.income.revenue.accounts"
                :key="a.account_id"
                class="flex items-center justify-between gap-3 py-2"
              >
                <span class="text-muted min-w-0 break-words">{{ a.account_code }} - {{ a.account_name }}</span>
                <span class="font-medium shrink-0 text-right tabular-nums">{{ formatCurrency(a.amount) }}</span>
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
                class="flex items-center justify-between gap-3 py-2"
              >
                <span class="text-muted min-w-0 break-words">{{ a.account_code }} - {{ a.account_name }}</span>
                <span class="font-medium shrink-0 text-right tabular-nums">{{ formatCurrency(a.amount) }}</span>
              </div>
              <p v-if="!data.income.expenses.accounts.length" class="py-3 text-neutral-500">
                Belum ada
              </p>
            </div>
          </div>
        </div>
      </UCard>

      <!-- Neraca Saldo -->
      <UCard v-if="!compact" class="min-w-0">
        <template #header>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="font-semibold">Neraca Saldo</span>
            <span
              class="text-xs font-medium"
              :class="Math.abs(data.trial.total_debit - data.trial.total_credit) < 1 ? 'text-success' : 'text-error'"
            >
              {{
                Math.abs(data.trial.total_debit - data.trial.total_credit) < 1
                  ? "Seimbang"
                  : "Tidak seimbang"
              }}
            </span>
          </div>
        </template>
        <div class="overflow-x-auto">
          <div class="flex flex-col divide-y divide-default text-sm min-w-0">
            <div
              v-for="r in data.trial.rows"
              :key="r.account_id"
              class="flex items-center justify-between gap-3 py-2"
            >
              <span class="text-muted min-w-0 break-words">{{ r.account_code }} - {{ r.account_name }}</span>
              <span class="font-medium shrink-0 text-right tabular-nums">
                {{ r.debit ? `D ${formatCurrency(r.debit)}` : `K ${formatCurrency(r.credit)}` }}
              </span>
            </div>
            <p v-if="!data.trial.rows.length" class="py-4 text-center text-neutral-500">
              Belum ada data
            </p>
          </div>
        </div>
      </UCard>

      <!-- Export -->
      <div class="flex justify-end">
        <UDropdownMenu
          :items="[
            [{ label: 'Export Laporan Keuangan', type: 'label' }],
            [{ label: 'PDF', icon: 'i-lucide-file-text', onSelect: () => onExportPDF() }],
            [{ label: 'CSV', icon: 'i-lucide-file-code', onSelect: () => onExportCSV() }],
          ]"
        >
          <UButton
            label="Export"
            icon="i-lucide-download"
            color="neutral"
            variant="outline"
          />
        </UDropdownMenu>
      </div>
    </template>

    <UAlert
      v-else-if="!pending"
      title="Tidak ada data"
      description="Belum ada data laporan keuangan untuk periode ini."
      icon="i-lucide-info"
      color="info"
      variant="soft"
    />
  </div>
</template>
