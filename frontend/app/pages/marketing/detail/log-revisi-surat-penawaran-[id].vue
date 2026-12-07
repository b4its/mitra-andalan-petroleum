<script setup lang="ts">
import type { TimelineItem } from '@nuxt/ui'
import type { OfferingLetters } from '~/types/marketing'

interface ActivityRecord {
  id: string
  user_id: string | null
  actor_name: string
  actor_role: string
  action: string
  resource_type: string
  resource_id: string | null
  resource_name: string | null
  old_values: string | null
  new_values: string | null
  details: string | null
  created_at: string
}

interface PaginatedActivities {
  items: ActivityRecord[]
  total: number
  page: number
  page_size: number
}

interface FieldDiff {
  label: string
  before: string
  after: string
}

interface RevisionTimelineItem extends TimelineItem {
  id: string
  isCreate: boolean
  revisionNumber: number | null
  actorName: string
  actorRole: string
  summary: string
  diffs: FieldDiff[]
}

const route = useRoute()
const idOfferingLetter = computed(() => String(route.params.id || ''))
const { get } = useApi()

const { data: offeringLetter, pending: pendingOL } = await useAsyncData(
  () => `offering-letter-log-ol-${idOfferingLetter.value}`,
  async () => {
    if (!idOfferingLetter.value) return null
    return await get<OfferingLetters>(
      `/offering-letters/${idOfferingLetter.value}`
    )
  },
  { watch: [idOfferingLetter] }
)

const {
  data: activitiesRes,
  pending: pendingLogs,
  refresh
} = await useAsyncData<PaginatedActivities>(
  () => `offering-letter-revisions-${idOfferingLetter.value}`,
  async () => {
    if (!idOfferingLetter.value) {
      return { items: [], total: 0, page: 1, page_size: 100 }
    }
    return await get<PaginatedActivities>('/activities', {
      resource_type: 'offering_letter',
      resource_id: idOfferingLetter.value,
      page: 1,
      page_size: 100
    })
  },
  {
    default: () => ({ items: [], total: 0, page: 1, page_size: 100 }),
    watch: [idOfferingLetter]
  }
)

function parseJsonSafe(raw: unknown): Record<string, unknown> | null {
  if (!raw) return null
  if (typeof raw === 'object') return raw as Record<string, unknown>
  if (typeof raw !== 'string') return null
  try {
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object'
      ? (parsed as Record<string, unknown>)
      : null
  } catch {
    return null
  }
}

function getNestedValue(
  obj: Record<string, unknown> | null,
  path: string
): unknown {
  if (!obj) return undefined
  return path.split('.').reduce<unknown>((acc, key) => {
    if (
      acc
      && typeof acc === 'object'
      && key in (acc as Record<string, unknown>)
    ) {
      return (acc as Record<string, unknown>)[key]
    }
    return undefined
  }, obj)
}

function formatPaymentMethod(val: unknown): string {
  if (val === 'cash') return 'Tunai'
  if (val === 'kredit') return 'Kredit'
  return val ? String(val) : '-'
}

function formatCashMethod(val: unknown): string {
  if (val === 'cash_before_delivery') return 'Tunai Sebelum Pengiriman (CBD)'
  if (val === 'cash_after_delivery') return 'Tunai Setelah Pengiriman (CAD)'
  return val ? String(val) : '-'
}

function formatFieldValue(
  val: unknown,
  kind:
    | 'text'
    | 'currency'
    | 'percent'
    | 'status'
    | 'paymentMethod'
    | 'cashMethod'
    | 'list'
    | 'boolean'
): string {
  if (kind === 'boolean') return val ? 'Aktif' : 'Tidak Aktif'
  if (val === null || val === undefined || val === '') return '-'
  if (kind === 'currency') return formatCurrency(Number(val) || 0)
  if (kind === 'percent') return formatPercent(Number(val) || 0)
  if (kind === 'status') return statusLabel(String(val))
  if (kind === 'paymentMethod') return formatPaymentMethod(val)
  if (kind === 'cashMethod') return formatCashMethod(val)
  if (kind === 'list') {
    return Array.isArray(val)
      ? val.filter(Boolean).join('; ') || '-'
      : String(val)
  }
  return String(val)
}

interface TrackedField {
  label: string
  source: 'root' | 'details'
  path: string
  kind:
    | 'text'
    | 'currency'
    | 'percent'
    | 'status'
    | 'paymentMethod'
    | 'cashMethod'
    | 'list'
    | 'boolean'
}

const TRACKED_FIELDS: TrackedField[] = [
  {
    label: 'Nomor Surat',
    source: 'root',
    path: 'offering_letter_number',
    kind: 'text'
  },
  { label: 'Status Penawaran', source: 'root', path: 'status', kind: 'status' },
  { label: 'Tanggal Surat', source: 'root', path: 'date', kind: 'text' },
  { label: 'Lokasi', source: 'root', path: 'location', kind: 'text' },
  { label: 'Perihal Surat', source: 'root', path: 'regarding', kind: 'text' },
  {
    label: 'Supply Point',
    source: 'details',
    path: 'supplyPoint',
    kind: 'text'
  },
  {
    label: 'Jaminan Kualitas',
    source: 'details',
    path: 'qualityAssurance',
    kind: 'text'
  },
  {
    label: 'Custody Transfer',
    source: 'details',
    path: 'custodyTransfer',
    kind: 'text'
  },
  {
    label: 'Prosedur Bongkar',
    source: 'details',
    path: 'unloadingProcedure',
    kind: 'text'
  },
  {
    label: 'Satuan Volume',
    source: 'details',
    path: 'volumeUnit',
    kind: 'text'
  },
  {
    label: 'Toleransi Volume',
    source: 'details',
    path: 'volumeTolerance',
    kind: 'percent'
  },
  {
    label: 'Metode Pembayaran',
    source: 'details',
    path: 'paymentMethod',
    kind: 'paymentMethod'
  },
  {
    label: 'Jenis Cash',
    source: 'details',
    path: 'cashMethod',
    kind: 'cashMethod'
  },
  {
    label: 'Term Pembayaran',
    source: 'details',
    path: 'paymentTerm',
    kind: 'text'
  },
  {
    label: 'Penalty Keterlambatan',
    source: 'details',
    path: 'latePenalty',
    kind: 'percent'
  },
  {
    label: 'Pola Pelayanan',
    source: 'details',
    path: 'servicePattern',
    kind: 'text'
  },
  {
    label: 'Nama PIC',
    source: 'details',
    path: 'personInCharge.name',
    kind: 'text'
  },
  {
    label: 'Telepon PIC',
    source: 'details',
    path: 'personInCharge.phoneNumber',
    kind: 'text'
  },
  {
    label: 'Nama Bank',
    source: 'details',
    path: 'paymentAddress.bankName',
    kind: 'text'
  },
  {
    label: 'Nomor Rekening',
    source: 'details',
    path: 'paymentAddress.accountNumber',
    kind: 'text'
  },
  {
    label: 'Nama Rekening',
    source: 'details',
    path: 'paymentAddress.accountName',
    kind: 'text'
  },
  {
    label: 'Informasi Logistik',
    source: 'details',
    path: 'fuelPrices.logisticInformation',
    kind: 'text'
  },
  {
    label: 'Produk BBM',
    source: 'details',
    path: 'fuelPrices.productName',
    kind: 'text'
  },
  {
    label: 'HPP',
    source: 'details',
    path: 'fuelPrices.hppPrice',
    kind: 'currency'
  },
  {
    label: 'Harga Dasar Solar',
    source: 'details',
    path: 'fuelPrices.basePrice',
    kind: 'currency'
  },
  {
    label: 'Persentase PBBKB',
    source: 'details',
    path: 'fuelPrices.percentageNum.ppkb',
    kind: 'percent'
  },
  {
    label: 'Persentase OAT',
    source: 'details',
    path: 'fuelPrices.percentageNum.oat',
    kind: 'percent'
  },
  {
    label: 'Persentase PPN',
    source: 'details',
    path: 'fuelPrices.percentageNum.ppn',
    kind: 'percent'
  },
  {
    label: 'Persentase PPH',
    source: 'details',
    path: 'fuelPrices.percentageNum.pph',
    kind: 'percent'
  },
  {
    label: 'Total Harga BBM',
    source: 'root',
    path: 'fuel_total_price',
    kind: 'currency'
  },
  {
    label: 'Tenggat Purchase Order',
    source: 'details',
    path: 'purchaseOrderDeadline',
    kind: 'text'
  },
  {
    label: 'Hormat Kami',
    source: 'details',
    path: 'offeror.name',
    kind: 'text'
  },
  {
    label: 'TTD Digital (QR Code)',
    source: 'details',
    path: 'offeror.digitalSignature',
    kind: 'boolean'
  },
  {
    label: 'Alamat Perusahaan',
    source: 'details',
    path: 'companyInformation.address',
    kind: 'text'
  },
  {
    label: 'Telepon Perusahaan',
    source: 'details',
    path: 'companyInformation.phoneNumber',
    kind: 'text'
  },
  {
    label: 'Email Perusahaan',
    source: 'details',
    path: 'companyInformation.email',
    kind: 'text'
  },
  {
    label: 'Informasi Tambahan',
    source: 'details',
    path: 'informasiTambahan',
    kind: 'list'
  }
]

function computeRevisionDiffs(
  oldValues: string | null,
  newValues: string | null
): FieldDiff[] {
  const oldRoot = parseJsonSafe(oldValues)
  const newRoot = parseJsonSafe(newValues)
  if (!oldRoot || !newRoot) return []

  const oldDetails = parseJsonSafe(oldRoot.details)
  const newDetails = parseJsonSafe(newRoot.details)
  const diffs: FieldDiff[] = []

  for (const field of TRACKED_FIELDS) {
    const beforeRaw
      = field.source === 'root'
        ? getNestedValue(oldRoot, field.path)
        : getNestedValue(oldDetails, field.path)
    const afterRaw
      = field.source === 'root'
        ? getNestedValue(newRoot, field.path)
        : getNestedValue(newDetails, field.path)

    const beforeFormatted = formatFieldValue(beforeRaw, field.kind)
    const afterFormatted = formatFieldValue(afterRaw, field.kind)
    if (beforeFormatted !== afterFormatted) {
      diffs.push({
        label: field.label,
        before: beforeFormatted,
        after: afterFormatted
      })
    }
  }

  return diffs
}

function formatDateTime(dateInput: string | Date | undefined | null): string {
  if (!dateInput) return '-'
  const d = new Date(dateInput)
  if (Number.isNaN(d.getTime())) return String(dateInput)
  return new Intl.DateTimeFormat('id-ID', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  }).format(d)
}

const matchingActivities = computed(() =>
  (activitiesRes.value?.items || [])
    .filter(item => item.resource_id === idOfferingLetter.value)
    .sort(
      (a, b) =>
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
    )
)

const revisionCount = computed(
  () =>
    matchingActivities.value.filter(item => item.action === 'update').length
)

const timelineItems = computed<RevisionTimelineItem[]>(() => {
  const chronological: RevisionTimelineItem[] = []
  let revCounter = 0
  let hasCreateEntry = false

  for (const act of matchingActivities.value) {
    if (act.action === 'create') {
      hasCreateEntry = true
      chronological.push({
        id: act.id,
        date: formatDateTime(act.created_at),
        title: 'Surat Penawaran Dibuat',
        icon: 'i-lucide-file-plus-2',
        isCreate: true,
        revisionNumber: null,
        actorName: act.actor_name || 'System',
        actorRole: act.actor_role || 'system',
        summary:
          act.details
          || `Surat penawaran ${act.resource_name || ''} pertama kali dibuat.`,
        diffs: []
      })
    } else if (act.action === 'update') {
      revCounter += 1
      const diffs = computeRevisionDiffs(act.old_values, act.new_values)
      chronological.push({
        id: act.id,
        date: formatDateTime(act.created_at),
        title: `Revisi #${revCounter}`,
        icon: 'i-lucide-file-pen',
        isCreate: false,
        revisionNumber: revCounter,
        actorName: act.actor_name || 'System',
        actorRole: act.actor_role || 'system',
        summary:
          act.details
          || `Surat penawaran ${act.resource_name || ''} diperbarui.`,
        diffs
      })
    }
  }

  if (!hasCreateEntry && offeringLetter.value) {
    chronological.unshift({
      id: `ol-created-${offeringLetter.value.id}`,
      date: formatDateTime(offeringLetter.value.created_at),
      title: 'Surat Penawaran Dibuat',
      icon: 'i-lucide-file-plus-2',
      isCreate: true,
      revisionNumber: null,
      actorName: offeringLetter.value.details?.offeror?.name || 'Marketing',
      actorRole: 'marketing',
      summary: `Surat penawaran ${offeringLetter.value.offering_letter_number} dibuat.`,
      diffs: []
    })
  }

  return chronological.reverse().map((item, idx) => ({
    ...item,
    value: idx
  }))
})

definePageMeta({ layout: 'marketing' })
</script>

<template>
  <UCard class="w-full max-w-4xl mx-auto min-w-0">
    <template #header>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2.5">
          <UIcon name="i-lucide-history" class="size-5 text-primary" />
          <div>
            <h2 class="text-base font-semibold text-highlighted">
              Riwayat Revisi Surat Penawaran
            </h2>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <UBadge
            :color="revisionCount > 0 ? 'warning' : 'neutral'"
            variant="subtle"
          >
            {{
              revisionCount > 0 ? `${revisionCount} Revisi` : "Belum Ada Revisi"
            }}
          </UBadge>

          <UButton
            icon="i-lucide-refresh-cw"
            size="sm"
            color="neutral"
            variant="soft"
            :loading="pendingLogs"
            @click="refresh()"
          >
            Muat Ulang
          </UButton>
        </div>
      </div>
    </template>

    <div v-if="pendingOL || pendingLogs" class="space-y-4 py-2">
      <USkeleton v-for="i in 3" :key="i" class="h-20 w-full rounded-lg" />
    </div>

    <div v-else class="space-y-6">
      <UTimeline
        v-if="timelineItems.length > 0"
        :items="timelineItems"
        :default-value="0"
        color="primary"
        size="md"
      >
        <template #title="{ item }">
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-semibold text-highlighted">
              {{ item.title }}
            </span>
          </div>
        </template>

        <template #description="{ item }">
          <div class="mt-1 space-y-2.5">
            <p class="text-sm text-muted">
              {{ item.summary }}
            </p>

            <div
              v-if="item.diffs.length > 0"
              class="rounded-lg border border-default bg-elevated/40 p-3 space-y-1.5"
            >
              <p class="text-xs font-medium text-highlighted">
                Perubahan Data ({{ item.diffs.length }} kolom):
              </p>
              <div
                v-for="(diff, idx) in item.diffs"
                :key="`${item.id}-${diff.label}-${idx}`"
                class="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 text-xs border-t border-default/60 pt-1.5 first:border-t-0 first:pt-0"
              >
                <span class="font-medium text-highlighted min-w-36">
                  {{ diff.label }}:
                </span>
                <span class="line-through text-error/80 break-all">
                  {{ diff.before }}
                </span>
                <UIcon
                  name="i-lucide-arrow-right"
                  class="size-3 text-muted shrink-0"
                />
                <span class="font-medium text-success break-all">
                  {{ diff.after }}
                </span>
              </div>
            </div>
          </div>
        </template>
      </UTimeline>

      <div v-else class="py-10 text-center text-sm text-muted">
        Data riwayat surat penawaran tidak ditemukan.
      </div>
    </div>
  </UCard>
</template>
