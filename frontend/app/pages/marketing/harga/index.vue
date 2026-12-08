<script setup lang="ts">
import type { Price } from '~/components/marketing/price/MarketingPriceForm.vue'

const { get } = useApi()

const { data: prices, pending } = await useAsyncData<Price[]>(
  'prices-all',
  () => get<Price[]>('/prices'),
  { default: () => [] }
)

const categoryLabel: Record<string, string> = {
  fuel: 'Solar',
  shipping: 'Pengiriman'
}

const formatted = computed(() =>
  prices.value.map(p => ({
    id: p.id,
    nama: p.name,
    kategori: categoryLabel[p.category] || p.category,
    harga: formatCurrency(p.price),
    unit: p.unit,
    berlaku: p.effective_date ? formatDate(p.effective_date) : '-',
    catatan: p.notes || '-'
  }))
)

// ── Pagination (5 per halaman) ────────────────────────────────
const page = ref(1)
const PAGE_SIZE = 5
const pagedFormatted = computed(() => {
  const start = (page.value - 1) * PAGE_SIZE
  return formatted.value.slice(start, start + PAGE_SIZE)
})
</script>

<template>
  <UDashboardPanel id="price-history">
    <template #header>
      <UDashboardNavbar title="Rekap Histori Harga" />
    </template>

    <template #body>
      <UPageCard variant="subtle" class="min-w-0">
        <div class="w-full overflow-x-auto min-w-0">
          <UTable
            :columns="[{
              accessorKey: 'nama',
              header: 'Nama Harga'
            }, {
              accessorKey: 'kategori',
              header: 'Kategori'
            }, {
              accessorKey: 'harga',
              header: 'Harga'
            }, {
              accessorKey: 'unit',
              header: 'Satuan'
            }, {
              accessorKey: 'berlaku',
              header: 'Berlaku Mulai'
            }, {
              accessorKey: 'catatan',
              header: 'Catatan'
            }]"
            :data="pagedFormatted"
            :loading="pending"
          >
            <template #empty>
              <div class="flex flex-col items-center justify-center py-6 text-center">
                <UIcon name="i-lucide-circle-off" class="size-8 shrink-0 text-muted mx-auto mb-2" />
                <p class="text-sm font-medium text-highlighted">
                  Belum ada harga tersimpan.
                </p>
              </div>
            </template>
          </UTable>
        </div>
        <div
          v-if="formatted.length > PAGE_SIZE"
          class="flex flex-wrap justify-end pt-4 px-2 sm:px-4"
        >
          <UPagination
            v-model="page"
            :items-per-page="PAGE_SIZE"
            :total="formatted.length"
          />
        </div>
      </UPageCard>
    </template>
  </UDashboardPanel>
</template>
