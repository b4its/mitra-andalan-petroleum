<script setup lang="ts">
import type { StepperItem } from '@nuxt/ui'
import type { Customer, OfferingLetterDetails, OfferingLetterPost, OfferingLetters } from '~/types/marketing'
import type {
  MarketingOLDetailsState,
  MarketingOLFooterState,
  MarketingOLHeaderState
} from '~/types/schemas'
import { useOfferingLetterPdf } from '~/composables/useOfferingLetterPdf'

const toast = useToast()
const { get, put } = useApi()
const previewOpen = ref(false)
const { buildOfferingLetterPdf } = useOfferingLetterPdf()

interface CustomerOption {
  id: string
  name: string
  npwp: string | null
  address: string
  phone: string
  email: string
}

const { data: customerList, pending: pendingCustomers } = await useAsyncData<CustomerOption[]>(
  'customers',
  async () => {
    const res = await get<Customer[]>('/customers')
    return res.map(
      (receiver: Customer): CustomerOption => ({
        id: receiver.id,
        name: receiver.name,
        npwp: receiver.npwp,
        address: receiver.address,
        phone: receiver.phone,
        email: receiver.email
      })
    )
  },
  { default: () => [] }
)

const receivers = computed(() =>
  customerList.value.map((receiver) => {
    return {
      label: receiver.name,
      value: receiver.id,
      npwp: receiver.npwp,
      address: receiver.address
    }
  })
)

const items: StepperItem[] = [
  { title: 'Kop Surat Penawaran', slot: 'letterHeader' },
  { title: 'Rincian Penawaran', slot: 'letterOfferDetails' },
  { title: 'Penutup Surat Penawaran', slot: 'letterFooter' }
]

// fetch data based on id and insert into each reactive
const route = useRoute()
const idOfferingLetter = route.params.id

const { data: offeringLetter, pending: pendingOL } = await useAsyncData(
  'offering-letter',
  async () => {
    const res = await get<OfferingLetters>(
      `/offering-letters/${idOfferingLetter}`
    )
    return res
  }
)

const validPaymentTerms = ['15-30', '30-45', '45-60', '60-75', '75-90']
const normalizedPaymentTerm = (offeringLetter.value?.details?.paymentTerm || '').replace(/\s*-\s*/, '-')

const letterHeader = reactive<MarketingOLHeaderState>({
  location: offeringLetter.value?.details?.location || '',
  date:
    new Date(offeringLetter.value?.details?.date || '2026-08-11')
      .toISOString()
      .split('T')[0] ?? '',
  offeringLetterNumber: offeringLetter.value?.offering_letter_number
    || '722/MAP/II-06/26',
  regarding: offeringLetter.value?.details?.regarding
    || 'Surat Penawaran Harga Bahan Bakar Minyak Bio Diesel',
  receiver: offeringLetter.value?.customer_id || offeringLetter.value?.details?.receiver || ''
})

const letterOfferDetails = reactive<MarketingOLDetailsState>({
  supplyPoint: offeringLetter.value?.details?.supplyPoint
    || 'Terminal BBM Balikpapan',
  qualityAssurance: offeringLetter.value?.details?.qualityAssurance
    || 'Sesuai spesifikasi produk Pertamina',
  custodyTransfer: offeringLetter.value?.details?.custodyTransfer
    || 'Alat ukur flow meter yang terkalibrasi',
  unloadingProcedure: offeringLetter.value?.details?.unloadingProcedure
    || 'Dibongkar dari truk tangki ke tangki timbun customer',
  volumeUnit: offeringLetter.value?.details?.volumeUnit || 'LITER',
  volumeTolerance: offeringLetter.value?.details?.volumeTolerance || 0.005,
  paymentMethod: (offeringLetter.value?.details?.paymentMethod as 'cash' | 'kredit') || 'kredit',
  cashMethod: (offeringLetter.value?.details?.cashMethod as 'cash_before_delivery' | 'cash_after_delivery' | undefined) || undefined,
  paymentTerm: validPaymentTerms.includes(normalizedPaymentTerm)
    ? normalizedPaymentTerm
    : '15-30',
  latePenalty: offeringLetter.value?.details?.latePenalty || 0.01,
  servicePattern: offeringLetter.value?.details?.servicePattern
    || 'Pengiriman truk tangki ke lokasi customer',
  personInCharge: {
    name: offeringLetter.value?.details?.personInCharge.name || 'Nico Pratama',
    phoneNumber: offeringLetter.value?.details?.personInCharge.phoneNumber
      || '0812 3456 7890'
  },
  paymentAddress: {
    bankName: offeringLetter.value?.details?.paymentAddress.bankName
      || 'BCA - Samarinda',
    accountNumber:
      offeringLetter.value?.details?.paymentAddress.accountNumber
      || '123456789',
    accountName: offeringLetter.value?.details?.paymentAddress.accountName
      || 'PT. Mitra Andalan Petroleum'
  },
  fuelPrices: {
    logisticInformation:
      offeringLetter.value?.details?.fuelPrices.logisticInformation
      || 'Truk Tangki',
    productName: offeringLetter.value?.details?.fuelPrices.productName
      || 'Bio Diesel',
    hppPrice: offeringLetter.value?.details?.fuelPrices.hppPrice || 17450,
    basePrice: offeringLetter.value?.details?.fuelPrices.basePrice || 17950,
    totalPrice: offeringLetter.value?.details?.fuelPrices.totalPrice || 0,
    sellingPrice: {
      ppkb: offeringLetter.value?.details?.fuelPrices.sellingPrice.ppkb || 0,
      oat: offeringLetter.value?.details?.fuelPrices.sellingPrice.oat || 0,
      ppn: offeringLetter.value?.details?.fuelPrices.sellingPrice.ppn || 0,
      pph: offeringLetter.value?.details?.fuelPrices.sellingPrice.pph || 0
    },
    percentageNum: {
      oat: offeringLetter.value?.details?.fuelPrices.percentageNum.oat || 0.01,
      ppkb: offeringLetter.value?.details?.fuelPrices.percentageNum.ppkb
        || 0.005,
      ppn: offeringLetter.value?.details?.fuelPrices.percentageNum.ppn || 0.11,
      pph: offeringLetter.value?.details?.fuelPrices.percentageNum.pph || 0
    }
  },
  informasiTambahan:
    offeringLetter.value?.details?.informasiTambahan
    || ['Harga dapat berubah mengikuti harga keekonomian Pertamina']
})

const letterFooter = reactive<MarketingOLFooterState>({
  purchaseOrderDeadline:
    offeringLetter.value?.details?.purchaseOrderDeadline || '1 - 14',
  offeror: {
    name: offeringLetter.value?.details?.offeror?.name || 'Nico Pratama',
    digitalSignature: Boolean(offeringLetter.value?.details?.offeror?.digitalSignature)
  },
  companyInformation: {
    address: offeringLetter.value?.details?.companyInformation.address
      || '',
    phoneNumber:
      offeringLetter.value?.details?.companyInformation.phoneNumber
      || '0541-2832313', // add masking
    email: offeringLetter.value?.details?.companyInformation.email
      || 'cs@map.co.id'
  }
})

const stepper = useTemplateRef('stepper')

function previousNavigation() {
  stepper.value?.prev()
}

function onHeaderSubmit() {
  stepper.value?.next()
}

function onDetailsSubmit() {
  stepper.value?.next()
}

async function buildPreviewPdf() {
  const details = {
    ...letterHeader,
    ...letterOfferDetails,
    ...letterFooter
  }
  const customerName = customerList.value.find(
    c => c.id === letterHeader.receiver
  )?.name || offeringLetter.value?.customer_name || ''
  return await buildOfferingLetterPdf(
    details as unknown as OfferingLetterDetails,
    customerName
  )
}

async function onFooterSubmit() {
  try {
    await put<unknown, OfferingLetterPost>(
      `/offering-letters/${idOfferingLetter}`,
      {
        customer_id: letterHeader.receiver,
        date: letterHeader.date,
        location: letterHeader.location,
        offering_letter_number: letterHeader.offeringLetterNumber,
        regarding: letterHeader.regarding,
        receiver: letterHeader.receiver,
        status: 'under_revision',
        transport_price: letterOfferDetails.fuelPrices.sellingPrice.oat ?? 0,
        fuel_total_price: letterOfferDetails.fuelPrices.totalPrice,
        details: {
          ...letterHeader,
          ...letterOfferDetails,
          ...letterFooter
        }
      }
    )

    await refreshNuxtData()

    toast.add({
      title: 'Sukses',
      icon: 'i-lucide-check-circle',
      description: 'Data Penawaran berhasil direvisi',
      color: 'success'
    })
  } catch (e: unknown) {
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
  <div v-if="pendingOL || pendingCustomers" class="space-y-4 py-4">
    <div v-for="i in 3" :key="i" class="space-y-2">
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
    <template #letterHeader>
      <MarketingOLHeaderForm
        v-model="letterHeader"
        :receivers="receivers"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onHeaderSubmit"
      />
    </template>

    <template #letterOfferDetails>
      <MarketingOLDetailsForm
        v-model="letterOfferDetails"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onDetailsSubmit"
      />
    </template>

    <template #letterFooter>
      <MarketingOLFooterForm
        v-model="letterFooter"
        v-model:location="letterHeader.location"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @preview="previewOpen = true"
        @submit="onFooterSubmit"
      />
    </template>
  </UStepper>

  <DocumentPreviewModal
    :open="previewOpen"
    title="Preview Revisi Surat Penawaran"
    :build-pdf="buildPreviewPdf"
    @close="previewOpen = false"
  />
</template>
