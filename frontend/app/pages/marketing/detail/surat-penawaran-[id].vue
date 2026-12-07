<script setup lang="ts">
import type { Customer, OfferingLetters } from '~/types/marketing'
import { useOfferingLetterPdf } from '~/composables/useOfferingLetterPdf'

const pdfLink = ref<string | null>(null)
const route = useRoute()
const { get } = useApi()
const { buildOfferingLetterPdf } = useOfferingLetterPdf()

const idOfferingLetter = route.params.id
const { data: offeringLetter, pending } = await useAsyncData(
  'offering-letter-details',
  async () => {
    const res = await get<OfferingLetters>(
      `/offering-letters/${idOfferingLetter}`
    )
    return res
  }
)

const { data: customerDetail, pending: pendingCustomer } = await useAsyncData(
  'customer-detail-surat',
  async () => {
    const cid = offeringLetter.value?.customer_id || offeringLetter.value?.details?.receiver
    if (!cid || !cid.includes('-') || cid.includes(' ')) return null
    return await get<Customer>(`/customers/${cid}`).catch(() => null)
  }
)

const details = offeringLetter.value?.details

const { user } = useAuth()

// Caption tanda tangan user (penanda siapa yang menandatangani)
const { data: userProfile } = await useAsyncData(
  'user-profile-caption',
  async () => {
    if (!user.value?.id) return null
    return get<{ signature_caption?: string | null }>(
      `/profiles/${user.value.id}`
    )
  },
  { default: () => null, server: false }
)

const signatureCaption = computed(
  () =>
    userProfile.value?.signature_caption
    || details?.offeror?.name
    || user.value?.name
    || ''
)

const loadPdf = async () => {
  if (!details) return
  pdfLink.value = await buildOfferingLetterPdf(
    details,
    customerDetail.value?.name || offeringLetter.value?.customer_name || details.receiver || '',
    { signatureCaption: signatureCaption.value }
  )
}

watch(
  [() => details, () => customerDetail.value],
  () => {
    if (details && !pdfLink.value) loadPdf()
  },
  { immediate: true }
)

onMounted(() => {
  loadPdf()
})
</script>

<template>
  <main class="h-[65vh] sm:h-[75vh] lg:h-180 min-h-[420px] w-full">
    <div v-if="pending || pendingCustomer" class="h-full w-full space-y-4 p-4 sm:p-8">
      <USkeleton class="h-8 w-full max-w-64 rounded" />
      <USkeleton class="h-6 w-full max-w-48 rounded" />
      <USkeleton class="h-4 w-full max-w-80 rounded" />
      <USkeleton class="h-40 w-full rounded-lg" />
      <USkeleton class="h-32 w-full rounded-lg" />
      <USkeleton class="h-40 w-full rounded-lg" />
    </div>
    <iframe v-else-if="pdfLink" :src="pdfLink" class="h-full w-full" />
  </main>
</template>
