<script setup lang="ts">
import type { StepperItem, SelectMenuItem } from '@nuxt/ui'
import type { FinanceDeliveryOrders, InvoicePost, InvoiceDetailsData } from '~/types/finance'
import type { PurchaseOrdersSupplier, Product } from '~/types/marketing'
import type {
  FinanceInvoiceDetailsState,
  FinanceInvoiceFooterState,
  FinanceInvoiceHeaderState,
  FinanceInvoiceProductsState
} from '~/types/schemas'
import { useInvoicePdf } from '~/composables/useInvoicePdf'

const { get, post } = useApi()
const toast = useToast()
const { user } = useAuth()
const loading = ref(false)
const previewOpen = ref(false)
const { buildInvoicePdf } = useInvoicePdf()

const { data: poCustomer } = await useAsyncData(
  'purchase-orders-customer',
  async () => {
    const res = await get<{ items: PurchaseOrdersSupplier[] }>(
      '/purchase-orders',
      { page: 1, page_size: 50, type: 'customer' }
    )
    return res.items.map((purchaseOrder: PurchaseOrdersSupplier) => ({
      id: purchaseOrder.id,
      purchaseOrderNumber: purchaseOrder.po_number,
      customerName: purchaseOrder.customer_name,
      customerId: purchaseOrder.customer_id,
      fuelTotalQty: purchaseOrder.total,
      dateCreated: purchaseOrder.created_at.toString(),
      dateChanged: purchaseOrder.updated_at.toString(),
      status: purchaseOrder.status,
      products: purchaseOrder.details?.products || []
    }))
  },
  { default: () => [] }
)

const { data: doCustomer, refresh } = await useAsyncData(
  'delivery-orders-customer',
  async () => {
    const res = await get<{ items: FinanceDeliveryOrders[] }>(
      '/delivery-orders',
      { page: 1, page_size: 50 }
    )
    return res.items.map((d: FinanceDeliveryOrders) => ({
      id: d.id,
      deliveryOrderNumber: d.do_number,
      customerName: d.customer_name,
      purchaseOrderNumber: d.po_number,
      transportName: d.transport_name,
      dateCreated: d.created_at.toString(),
      dateChanged: d.updated_at.toString(),
      status: d.status
    }))
  },
  { default: () => [], immediate: true }
)

const items: StepperItem[] = [
  { title: 'Kop Invoice', slot: 'invoiceHeader' },
  { title: 'Informasi Invoice', slot: 'invoiceDetails' },
  { title: 'Rincian Produk', slot: 'invoiceProducts' },
  { title: 'Penutup Invoice', slot: 'invoiceFooter' }
]

const today = new Date()
const romanMonths = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
const toISODate = (date: Date) => `${date.toISOString().split('T')[0]}`

const financeHeader = reactive<FinanceInvoiceHeaderState>({
  billToInformation: '',
  deliveryPointInformation: '',
  companyInformation: {
    name: 'PT. Mitra Andalan Petroleum',
    nameSub: 'Distributor BBM Elnusa Petrofin',
    address: 'Jl. Poros Samarinda-Balikpapan KM 23, Samarinda',
    phoneNumber: '0541-1234567',
    email: 'marketing.mapetroleum@gmail.com'
  }
})
const financeDetails = reactive<FinanceInvoiceDetailsState>({
  invoiceInformation: {
    invoiceNumber: `INV/${today.getFullYear()}/${romanMonths[today.getMonth()]}/001`,
    invoiceDate: toISODate(today),
    invoiceDueDate: toISODate(
      new Date(today.getTime() + 30 * 24 * 60 * 60 * 1000)
    ),
    terms: 30
  },
  customerPurchaseInformation: {
    deliveryOrderNumberData: [],
    customerPurchaseOrderNumber: {}, // needs to be dropdown like do data
    taxInvoiceNumber: ''
  }
})
const financeProducts = reactive<FinanceInvoiceProductsState>({
  products: [
    {
      name: 'Solar Industri (B35)',
      qty: 1,
      unit: 'Liter',
      price: 0,
      totalPrice: 0
    }
  ],
  priceSummary: {
    grandTotal: 0,
    subTotal: 0,
    ppn: 0,
    spellNumber: '',
    discount: undefined,
    prePaid: undefined,
    shrinkageTolerancePercent: 0.003,
    actualShrinkageLiter: 0,
    shrinkageClaimPrice: 25000,
    shrinkageAmount: 0
  }
})
const financeFooter = reactive<FinanceInvoiceFooterState>({
  termsAndCondition: [
    { term: 'Pembayaran dilakukan transfer ke rekening BANK BCA' },
    { term: 'Invoice jatuh tempo 30 hari setelah diterbitkan' }
  ],
  paymentInformation: {
    bankName: 'BANK BCA',
    accountNumber: '1234567890',
    accountName: 'PT. Mitra Andalan Petroleum'
  },
  signature: {
    companyName: 'PT. Mitra Andalan Petroleum',
    createdBy: `${user.value?.name || ''}`,
    digitalSignature: false
  }
})

watch(
  user,
  (u) => {
    if (u?.name && !financeFooter.signature.createdBy) {
      financeFooter.signature.createdBy = u.name
    }
  },
  { immediate: true }
)

const purchaseOrders = ref(
  poCustomer.value.map((po) => {
    return {
      label: po.purchaseOrderNumber,
      value: {
        id: po.id,
        purchaseOrderNumber: po.purchaseOrderNumber,
        customerName: po.customerName,
        customerId: po.customerId,
        dateCreated: po.dateCreated,
        dateChanged: po.dateChanged,
        fuelTotalQty: po.fuelTotalQty,
        products: po.products
      },
      customerName: po.customerName
    }
  })
)

const deliveryOrderGroups = computed<SelectMenuItem[][]>(() => {
  const selectedPO
    = financeDetails.customerPurchaseInformation.customerPurchaseOrderNumber

  // 1. If no DOs exist, or no PO is selected yet, return an empty array
  if (
    !doCustomer.value
    || doCustomer.value.length === 0
    || !selectedPO?.purchaseOrderNumber
  ) {
    return []
  }

  // 2. Client-Side Filter: Only keep DOs that match the selected PO number
  const filteredDOs = doCustomer.value.filter(
    doItem => doItem.purchaseOrderNumber === selectedPO.purchaseOrderNumber
  )

  // If there are no matching DOs, return empty
  if (filteredDOs.length === 0) return []

  // 3. Group the filtered array by customerName
  const grouped = filteredDOs.reduce(
    (acc, curr) => {
      if (!acc[curr.customerName]) {
        acc[curr.customerName] = []
      }

      acc[curr.customerName]!.push({
        label: curr.deliveryOrderNumber,
        value: curr.deliveryOrderNumber
      })

      return acc
    },
    {} as Record<string, SelectMenuItem[]>
  )

  // 4. Transform into the SelectMenuItem[][] structure Nuxt UI expects
  return Object.keys(grouped).map((customerName) => {
    return [
      {
        type: 'label',
        label: customerName
      },
      ...(grouped[customerName] ?? [])
    ]
  })
})

watch(
  () => financeDetails.customerPurchaseInformation.customerPurchaseOrderNumber,
  (newValue, oldValue) => {
    // Check if the user actually selected a new, different PO
    if (
      newValue
      && newValue.purchaseOrderNumber !== oldValue?.purchaseOrderNumber
    ) {
      // 1. Clear any selected DOs in the form state to prevent mismatched data
      financeDetails.customerPurchaseInformation.deliveryOrderNumberData = []

      // 2. (Optional) You can still call refresh() here if you want to ensure
      // your client-side pool of DO data is perfectly up to date with the server
      refresh()
    }
  }
)

watch(
  () => financeDetails.customerPurchaseInformation.customerPurchaseOrderNumber,
  (value) => {
    if (value) {
      console.log(value)
      // Konek otomatis daftar produk dari PO ke Invoice
      const poProducts = (value as { products?: Product[] })?.products || []
      if (Array.isArray(poProducts) && poProducts.length > 0) {
        financeProducts.products = poProducts.map((p: Product) => ({
          name: p.name || '',
          qty: p.qty ?? 1,
          unit: p.unit || '',
          price: p.price ?? 0,
          totalPrice: p.totalPrice ?? (p.qty ?? 0) * (p.price ?? 0)
        }))
      } else {
        financeProducts.products[0]!.qty = value.fuelTotalQty ?? 0
      }
    }
  }
)

const stepper = useTemplateRef('stepper')
const currentStep = ref(0)

function previousNavigation() {
  stepper.value?.prev()
}

function onFormSubmitToNext() {
  stepper.value?.next()
}

async function buildPreviewPdf() {
  const invoiceData = {
    ...financeHeader,
    ...financeDetails,
    ...financeProducts,
    ...financeFooter
  }
  return await buildInvoicePdf(invoiceData as unknown as InvoiceDetailsData)
}

async function onFormSubmit() {
  try {
    if (loading.value) return

    loading.value = true

    const invoiceData = {
      ...financeHeader,
      ...financeDetails,
      ...financeProducts,
      ...financeFooter
    }

    await post<unknown, InvoicePost>('/invoices', {
      customer_id:
        invoiceData.customerPurchaseInformation.customerPurchaseOrderNumber
          .customerId || '',
      deadline_status: 'due_soon',
      invoice_status: 'unpaid',
      grand_total: invoiceData.priceSummary.grandTotal,
      invoice_number: invoiceData.invoiceInformation.invoiceNumber,
      terms_day: invoiceData.invoiceInformation.terms,
      details: invoiceData
    })

    toast.add({
      title: 'Berhasil',
      icon: 'i-lucide-check-circle',
      description: 'Invoice berhasil dibuat',
      color: 'success'
    })
  } catch (e: unknown) {
    toast.add({
      title: 'Gagal',
      description: e instanceof Error ? e.message : String(e),
      icon: 'i-lucide-alert-triangle',
      color: 'error'
    })
  } finally {
    loading.value = false
  }
}

definePageMeta({ layout: 'finance' })
</script>

<template>
  <UStepper
    ref="stepper"
    v-model="currentStep"
    disabled
    :items
    :ui="{
      root: 'w-full min-w-0',
      header: 'overflow-x-auto pb-2 sm:overflow-visible sm:pb-0',
      item: 'min-w-24 sm:min-w-0',
      title: 'text-xs sm:text-sm'
    }"
  >
    <template #invoiceHeader>
      <FinanceInvoiceHeaderForm
        v-model="financeHeader"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onFormSubmitToNext"
      />
    </template>

    <template #invoiceDetails>
      <FinanceInvoiceDetailsForm
        v-model="financeDetails"
        :delivery-order-groups="deliveryOrderGroups"
        :purchase-orders="purchaseOrders"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onFormSubmitToNext"
      />
    </template>

    <template #invoiceProducts>
      <FinanceInvoiceProductsForm
        v-model="financeProducts"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onFormSubmitToNext"
      />
    </template>

    <template #invoiceFooter>
      <FinanceInvoiceFooterForm
        v-model="financeFooter"
        :is-loading="loading"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @preview="previewOpen = true"
        @submit="onFormSubmit"
      />
    </template>
  </UStepper>

  <DocumentPreviewModal
    :open="previewOpen"
    title="Preview Invoice"
    :build-pdf="buildPreviewPdf"
    @close="previewOpen = false"
  />
</template>
