<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import type { DeliveryOrders } from '~/types/operations'
import { operationsDOSchema, type OperationsDOState } from '~/types/schemas'

const emit = defineEmits<{
  submit: []
}>()

const state = defineModel<OperationsDOState>({ required: true })
const { get } = useApi()

const { data: deliveryOrderList, pending } = await useAsyncData(
  'operations-returned-delivery-orders',
  async () => {
    const res = await get<{ items: DeliveryOrders[] }>('/delivery-orders', {
      page: 1,
      page_size: 100
    })
    return res.items || []
  },
  { default: () => [], server: false }
)

const deliveryOrders = computed(() =>
  deliveryOrderList.value.map((deliveryOrder: DeliveryOrders) => ({
    label: deliveryOrder.customer_name || deliveryOrder.do_number,
    value: deliveryOrder.id,
    doNumber: deliveryOrder.do_number
  }))
)

watch(
  () => [state.value.shrinkageClaimPrice, state.value.actualShrinkageLiter],
  ([shrinkageClaimPrice, actualShrinkageLiter]) => {
    state.value.shrinkageAmount
      = (shrinkageClaimPrice || 0) * (actualShrinkageLiter || 0)
  },
  { immediate: true }
)

function onSubmit(_event: FormSubmitEvent<OperationsDOState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="po-customer"
    :schema="operationsDOSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <div v-if="pending" class="space-y-4 py-2">
        <div class="space-y-2">
          <USkeleton class="h-4 w-40 rounded" />
          <USkeleton class="h-10 w-full rounded-lg" />
        </div>
        <div class="space-y-2">
          <USkeleton class="h-4 w-40 rounded" />
          <USkeleton class="h-10 w-full rounded-lg" />
        </div>
      </div>
      <template v-else>
        <UFormField name="deliveryOrder" label="Nomor Delivery Order" required>
          <USelect
            v-model="state.deliveryOrderNumber"
            :items="deliveryOrders"
            placeholder="Pilih "
            value-key="value"
            :ui="{ content: 'min-w-fit' }"
            class="w-full"
          >
            <template #item-label="{ item }">
              {{ item.label }}

              <span class="text-muted text-xs"> ({{ item.doNumber }}) </span>
            </template>
          </USelect>
        </UFormField>

        <UFormField
          name="doFile"
          label="File Delivery Order Yang Dikembalikan"
          required
        >
          <UFileUpload
            v-model="state.doDocument"
            label="Upload File Delivery Order"
            description="Format file .pdf dengan max 50MB"
          />
        </UFormField>

        <div class="flex w-full gap-4">
          <UFormField
            name="priceSummary.shrinkageTolerancePercent"
            label="Toleransi Susut (%)"
            class="w-full"
          >
            <UInputNumber
              v-model="state.shrinkageTolerancePercent"
              class="w-full"
              locale="id-ID"
              :min="0"
              :step="0.001"
              :format-options="{
                style: 'percent',
                minimumFractionDigits: 1
              }"
            />
          </UFormField>

          <UFormField
            name="priceSummary.actualShrinkageLiter"
            label="Susut Aktual (Liter)"
            class="w-full"
          >
            <UInputNumber
              v-model="state.actualShrinkageLiter"
              class="w-full"
              locale="id-ID"
              :min="0"
              :step="1"
              :format-options="{
                maximumFractionDigits: 2
              }"
            />
          </UFormField>
        </div>

        <div class="flex w-full gap-4">
          <UFormField
            name="priceSummary.shrinkageClaimPrice"
            label="Harga Klaim Susut / Liter"
            class="w-full"
          >
            <UInputNumber
              v-model="state.shrinkageClaimPrice"
              class="w-full"
              locale="id-ID"
              :min="0"
              :step="1000"
              :format-options="{
                style: 'currency',
                currency: 'IDR',
                currencyDisplay: 'narrowSymbol'
              }"
            />
          </UFormField>

          <UFormField
            name="priceSummary.shrinkageAmount"
            label="Potongan Susut"
            class="w-full"
          >
            <UInputNumber
              v-model="state.shrinkageAmount"
              class="w-full"
              locale="id-ID"
              :format-options="{
                style: 'currency',
                currency: 'IDR',
                currencyDisplay: 'narrowSymbol'
              }"
              disabled
            />
          </UFormField>
        </div>

        <USeparator />

        <p>Informasi Volume</p>

        <div class="flex w-full gap-4">
          <UFormField
            name="priceSummary.volumeReceivedByCustomer"
            label="Volume Diterima Customer (Liter)"
            class="w-full"
          >
            <UInputNumber
              v-model="state.volumeReceivedByCustomer"
              class="w-full"
              locale="id-ID"
              :min="0"
              :step="1"
              :format-options="{
                maximumFractionDigits: 2
              }"
            />
          </UFormField>

          <UFormField
            name="priceSummary.volumeBilledByCustomer"
            label="Volume Ditagihkan ke Customer (Liter)"
            class="w-full"
          >
            <UInputNumber
              v-model="state.volumeBilledByCustomer"
              class="w-full"
              locale="id-ID"
              :min="0"
              :step="1"
              :format-options="{
                maximumFractionDigits: 2
              }"
            />
          </UFormField>
        </div>

        <UFormField
          name="priceSummary.volumePaidToTransport"
          label="Volume Dibayarkan ke Transportir (Liter)"
          class="w-full"
        >
          <UInputNumber
            v-model="state.volumePaidToTransport"
            class="w-full"
            locale="id-ID"
            :min="0"
            :step="1"
            :format-options="{
              maximumFractionDigits: 2
            }"
          />
        </UFormField>

        <div class="flex flex-wrap justify-end pt-4">
          <UButton
            type="submit"
            trailing-icon="i-lucide-arrow-right"
            class="w-full sm:w-auto justify-center"
          >
            Upload Delivery Order
          </UButton>
        </div>
      </template>
    </UPageCard>
  </UForm>
</template>
