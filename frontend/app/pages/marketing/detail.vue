<script setup lang="ts">
import type { NavigationMenuItem } from '@nuxt/ui'
import type { Customer, OfferingLetters } from '~/types/marketing'

const route = useRoute()
const idOfferingLetter = computed(() => String(route.params.id || ''))
const { get } = useApi()

const { data: offeringLetterDetails, pending: pendingOL } = await useAsyncData(
  () => `offering-letter-detail-${idOfferingLetter.value}`,
  async () => {
    if (!idOfferingLetter.value) return null
    return await get<OfferingLetters>(
      `/offering-letters/${idOfferingLetter.value}`
    )
  },
  { watch: [idOfferingLetter] }
)

const { data: customerDetail, pending: pendingCustomer } = await useAsyncData(
  () => `customer-detail-offering-${idOfferingLetter.value}`,
  async () => {
    const cid = offeringLetterDetails.value?.customer_id || offeringLetterDetails.value?.details?.receiver
    if (!cid || !cid.includes('-') || cid.includes(' ')) return null
    return await get<Customer>(`/customers/${cid}`).catch(() => null)
  },
  { watch: [offeringLetterDetails] }
)

const customerDisplayName = computed(
  () => customerDetail.value?.name || offeringLetterDetails.value?.customer_name || ''
)

const navbarTitle = computed(() => {
  if (pendingOL.value || pendingCustomer.value) {
    return 'Surat Penawaran Customer (…)'
  }
  const olNumber = offeringLetterDetails.value?.details?.offeringLetterNumber
    || offeringLetterDetails.value?.offering_letter_number
    || '-'
  return customerDisplayName.value
    ? `Surat Penawaran Customer (${olNumber}) | ${customerDisplayName.value}`
    : `Surat Penawaran Customer (${olNumber})`
})

const links = computed<NavigationMenuItem[][]>(() => [
  [
    {
      label: 'Revisi Surat Penawaran Customer',
      icon: 'i-lucide-file-user',
      to: `/marketing/detail/revisi-surat-penawaran-${idOfferingLetter.value}`
    },
    {
      label: 'Detail Surat Penawaran Customer',
      icon: 'i-lucide-receipt-text',
      to: `/marketing/detail/surat-penawaran-${idOfferingLetter.value}`
    },
    {
      label: 'Log Revisi Surat Penawaran',
      icon: 'i-lucide-history',
      to: `/marketing/detail/log-revisi-surat-penawaran-${idOfferingLetter.value}`
    }
  ]
])

definePageMeta({ layout: 'marketing' })
</script>

<template>
  <UDashboardPanel id="offering-letter" :ui="{ body: 'lg:py-12' }">
    <template #header>
      <UDashboardNavbar :title="navbarTitle">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>
      </UDashboardNavbar>

      <UDashboardToolbar>
        <!-- NOTE: The `-mx-1` class is used to align with the `DashboardSidebarCollapse` button here. -->
        <UNavigationMenu :items="links" highlight class="-mx-1 flex-1 overflow-x-auto" />
      </UDashboardToolbar>
    </template>

    <template #body>
      <div
        v-if="pendingOL || pendingCustomer"
        class="flex flex-col gap-4 w-full min-w-0 px-4 lg:px-6"
      >
        <div class="space-y-3">
          <USkeleton v-for="i in 6" :key="i" class="h-12 rounded-lg" />
        </div>
      </div>
      <div
        v-else
        class="flex flex-col gap-4 sm:gap-6 lg:gap-12 w-full min-w-0 px-4 lg:px-6"
      >
        <NuxtPage />
      </div>
    </template>
  </UDashboardPanel>
</template>
