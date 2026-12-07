<script setup lang="ts">
import { getPaginationRowModel } from '@tanstack/vue-table'
import { h, resolveComponent } from 'vue'
import type { TableColumn } from '@nuxt/ui'
import type { MarketingOfferingLetterOverview } from '~/types'
import type { OfferingLetters } from '~/types/marketing'

const UBadge = resolveComponent('UBadge')
const UButton = resolveComponent('UButton')
const table = useTemplateRef('table')
const columnPinning = ref({
  right: ['actions']
})

const { get } = useApi()

const { data: OlData, pending } = await useAsyncData<
  MarketingOfferingLetterOverview[]
>(
  'offering-letters-revision',
  async () => {
    const res = await get<{ items: OfferingLetters[] }>('/offering-letters', {
      page: 1,
      page_size: 50
    })
    return res.items.map(
      (ol: OfferingLetters): MarketingOfferingLetterOverview => ({
        id: ol.id,
        offeringLetterNumber: ol.offering_letter_number,
        customerName: ol.customer_name ?? '',
        fuelTotalPrice: ol.fuel_total_price,
        transportPrice: ol.transport_price,
        dateCreated: ol.created_at.toString(),
        dateChanged: ol.updated_at.toString(),
        status: ol.status
      })
    )
  },
  {
    default: () => []
  }
)

const columns: TableColumn<MarketingOfferingLetterOverview>[] = [
  {
    accessorKey: 'offeringLetterNumber',
    header: 'Nomor Penawaran',
    cell: ({ row }) => `${row.getValue('offeringLetterNumber')}`
  },
  {
    accessorKey: 'customerName',
    header: 'Customer ID',
    cell: ({ row }) => `${row.getValue('customerName')}`
  },
  {
    accessorKey: 'fuelTotalPrice',
    header: 'Harga Dasar',
    cell: ({ row }) => `${formatCurrency(row.getValue('fuelTotalPrice'))}`
  },
  {
    accessorKey: 'transportPrice',
    header: 'Ongkos Transportir',
    cell: ({ row }) => `${formatCurrency(row.getValue('transportPrice'))}`
  },
  {
    accessorKey: 'dateCreated',
    header: 'Penawaran Dibuat',
    cell: ({ row }) => `${formatDate(row.getValue('dateCreated'))}`
  },
  {
    accessorKey: 'dateChanged',
    header: 'Penawaran Direvisi',
    cell: ({ row }) => `${formatDate(row.getValue('dateChanged'))}`
  },
  {
    accessorKey: 'status',
    header: 'Status Penawaran',
    cell: ({ row }) => {
      const color = {
        created: 'info' as const,
        under_revision: 'warning' as const,
        po_received: 'success' as const
      }[row.getValue('status') as string]
      const status = statusLabel(row.getValue('status') as string)
      return h(
        UBadge,
        { class: 'capitalize', variant: 'soft', color },
        () => status
      )
    }
  },
  {
    id: 'actions',
    header: 'Aksi',
    size: 220
  }
]

const pagination = ref({
  pageIndex: 0,
  pageSize: 5
})
</script>

<template>
  <section class="flex flex-col gap-4 min-w-0">
    <div v-if="pending" class="space-y-3">
      <USkeleton v-for="i in 5" :key="i" class="h-12 rounded-lg" />
    </div>
    <div v-else class="w-full overflow-x-auto min-w-0">
      <UTable
        ref="table"
        v-model:pagination="pagination"
        :data="OlData"
        :columns="columns"
        :column-pinning="columnPinning"
        :ui="{
          base: 'min-w-full border-separate border-spacing-0',
          thead: '[&>tr]:bg-elevated/50 [&>tr]:after:content-none',
          tbody: '[&>tr]:last:[&>td]:border-b-0',
          th: 'first:rounded-l-lg last:rounded-r-lg border-y border-default first:border-l last:border-r whitespace-nowrap',
          td: 'border-b border-default whitespace-nowrap'
        }"
        :pagination-options="{ getPaginationRowModel: getPaginationRowModel() }"
      >
        <template #actions-cell="{ row }">
          <div class="flex items-center gap-2">
            <UButton
              :to="`/marketing/customer/surat-penawaran-${row.original.id}`"
              variant="solid"
              size="md"
              color="primary"
            >
              Lihat Surat
            </UButton>
            <UButton
              :to="`/marketing/customer/revisi-surat-penawaran-${row.original.id}`"
              variant="soft"
              size="md"
              color="neutral"
            >
              Revisi Penawaran
            </UButton>
          </div>
        </template>
      </UTable>
    </div>

    <div class="flex flex-wrap justify-end border-t border-default pt-4 px-2 sm:px-4">
      <UPagination
        :page="(table?.tableApi?.getState().pagination.pageIndex || 0) + 1"
        :items-per-page="table?.tableApi?.getState().pagination.pageSize"
        :total="table?.tableApi?.getFilteredRowModel().rows.length"
        @update:page="(p) => table?.tableApi?.setPageIndex(p - 1)"
      />
    </div>
  </section>
</template>
