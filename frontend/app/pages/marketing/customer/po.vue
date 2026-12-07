<script setup lang="ts">
import type { StepperItem } from '@nuxt/ui'
import type { ResUploads } from '~/types'
import type {
  OfferingLetters,
  PurchaseOrdersCustomerPost
} from '~/types/marketing'
import type { MarketingPOCustomerState } from '~/types/schemas'

const { user } = useAuth()

const items: StepperItem[] = [
  {
    title: 'Upload Purchase Order Customer',
    slot: 'poCustomer',
    icon: 'i-lucide-receipt-text'
  }
]

const { get, put, post, postFile, del } = useApi()

const { data: OlData, pending } = await useAsyncData(
  'offering-letters-po',
  async () => {
    const res = await get<{ items: OfferingLetters[] }>('/offering-letters', {
      page: 1,
      page_size: 50
    })
    return res.items.map((ol: OfferingLetters) => ({
      id: ol.id,
      offeringLetterNumber: ol.offering_letter_number,
      customerName: ol.customer_name,
      customerId: ol.customer_id,
      fuelTotalPrice: ol.fuel_total_price,
      transportPrice: ol.transport_price,
      dateCreated: ol.created_at.toString(),
      dateChanged: ol.updated_at.toString(),
      status: ol.status
    }))
  },
  {
    default: () => []
  }
)

const offeringLetters = computed(() =>
  OlData.value
    .filter(ol => ol.status !== 'po_received')
    .map((ol) => {
      return {
        label: ol.customerName || '',
        value: {
          id: ol.id,
          offeringLetterNumber: ol.offeringLetterNumber,
          customerName: ol.customerName,
          customerId: ol.customerId,
          fuelTotalPrice: ol.fuelTotalPrice,
          transportPrice: ol.transportPrice,
          dateCreated: ol.dateCreated,
          dateChanged: ol.dateChanged,
          status: ol.status
        },
        olNumber: ol.offeringLetterNumber
      }
    })
)

const poCustomer = reactive<MarketingPOCustomerState>({
  selectedOfferingLetter: {},
  poDocument: undefined,
  purchaseOrderNumber: '0543/PO/MAP/I/05/26',
  poReceivedDate: '2026-08-11',
  total: 10000
})

const toast = useToast()
async function onPoCustomerSubmit() {
  let createdId: string | null = null
  const selectedOfferingLetter = poCustomer.selectedOfferingLetter as {
    id?: string
    status?: string
  }
  const previousStatus = selectedOfferingLetter?.status ?? 'created'
  try {
    const poData = {
      ...poCustomer
    }
    const poPost: PurchaseOrdersCustomerPost = {
      po_number: poData.purchaseOrderNumber,
      type: 'customer',
      customer_id: poData.selectedOfferingLetter.customerId || '',
      supplier_id: null,
      date: poData.poReceivedDate,
      total: poData.total,
      status: 'created',
      created_by: user.value?.id ?? null,
      // Simpan ID OL yang terpilih sebagai JSON array
      id_offering_letters: JSON.stringify(
        [poData.selectedOfferingLetter.id].filter(Boolean)
      )
    }

    const res = await post<{ id: string }, PurchaseOrdersCustomerPost>(
      '/purchase-orders',
      poPost
    )
    createdId = res.id

    await put<unknown, { status: 'po_received' }>(
      `/offering-letters/${poData.selectedOfferingLetter.id}`,
      {
        status: 'po_received'
      }
    )

    console.log('Data submitted')
    console.log(res)

    const poDocument = poCustomer.poDocument
    if (!poDocument) {
      throw new Error('Tanda tangan belum diunggah')
    }

    const resUpload = await postFile<ResUploads[]>('/upload', {
      files: [poDocument],
      folder: 'marketing',
      document_type: 'po',
      document_id: res.id
    })
    console.log(resUpload)

    // console.log(poDocument);
    // console.log(poPost);
    toast.add({
      title: 'Sukses',
      icon: 'i-lucide-check-circle',
      description: 'Data Purchase Order Customer berhasil ditambahkan',
      color: 'success'
    })
  } catch (e: unknown) {
    if (createdId) {
      await del(`/purchase-orders/${createdId}`).catch(() => undefined)
      const olId = poCustomer.selectedOfferingLetter?.id
      if (olId) {
        await put<unknown, { status: string }>(`/offering-letters/${olId}`, {
          status: previousStatus
        }).catch(() => undefined)
      }
    }
    toast.add({
      title: 'Gagal',
      description: e instanceof Error ? e.message : String(e),
      color: 'error'
    })
  }
}

definePageMeta({ layout: 'marketing' })
</script>

<template>
  <div v-if="pending" class="space-y-4 py-4">
    <div class="space-y-2">
      <USkeleton class="h-4 w-32 rounded" />
      <USkeleton class="h-10 w-full rounded-lg" />
    </div>
  </div>
  <UStepper
    v-else
    ref="stepper"
    disabled
    :items="items"
    class="w-full min-w-0"
    :ui="{ header: 'overflow-x-auto pb-2' }"
  >
    <template #poCustomer>
      <MarketingPOCustomerForm
        v-model="poCustomer"
        :offering-letters="offeringLetters"
        @submit="onPoCustomerSubmit"
      />
    </template>
  </UStepper>
</template>
