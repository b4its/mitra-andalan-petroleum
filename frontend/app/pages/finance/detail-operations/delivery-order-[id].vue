<script setup lang="ts">
import type { DeliveryOrdersDetails, Details } from '~/types/operations'
import { useDeliveryOrderPdf } from '~/composables/useDeliveryOrderPdf'

const pdfLink = ref<string | null>(null)
const route = useRoute()
const idDoLetter = route.params.id
const { get } = useApi()
const { buildDeliveryOrderPdf } = useDeliveryOrderPdf()

const { data: doDetails, pending } = await useAsyncData<DeliveryOrdersDetails | null>(
  'finance-delivery-orders-details',
  async () => {
    const res = await get<DeliveryOrdersDetails>(
      `/delivery-orders/${idDoLetter}`
    )
    return res
  },
  { default: () => null, server: false }
)

const details = computed<Details | null>(() => doDetails.value?.details ?? null)

const loadPdf = async () => {
  const d = details.value
  if (
    !d?.companyInformation
    || !d?.doInformation
    || !d?.transportInformation?.timeInformation
  ) {
    return
  }
  try {
    pdfLink.value = await buildDeliveryOrderPdf(d)
  } catch (error) {
    console.error('Gagal membangun PDF Delivery Order:', error)
    pdfLink.value = null
  }
}

watch(
  details,
  (d) => {
    if (d && !pdfLink.value) loadPdf()
  },
  { immediate: true }
)

onMounted(() => {
  loadPdf()
})
</script>

<template>
  <main class="h-[70vh] min-h-[420px] sm:h-180 w-full min-w-0">
    <div v-if="pending" class="h-full w-full space-y-4 p-4 sm:p-8">
      <USkeleton class="h-8 w-48 sm:w-64 max-w-full rounded" />
      <USkeleton class="h-4 w-60 sm:w-80 max-w-full rounded" />
      <USkeleton class="h-40 w-full rounded-lg" />
      <USkeleton class="h-32 w-full rounded-lg" />
      <USkeleton class="h-40 w-full rounded-lg" />
    </div>
    <iframe
      v-else-if="pdfLink"
      :src="pdfLink"
      class="h-full w-full rounded-lg border border-default"
    />
    <div
      v-else-if="!details?.companyInformation"
      class="flex flex-col items-center justify-center h-full gap-3 p-4 text-center text-muted"
    >
      <UIcon name="i-lucide-file-x" class="size-12" />
      <p class="text-sm font-medium">
        Data Delivery Order Belum Lengkap
      </p>
    </div>
  </main>
</template>
