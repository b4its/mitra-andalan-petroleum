<script setup lang="ts">
import type { FormSubmitEvent, SelectMenuItem } from '@nuxt/ui'
import {
  financeInvoiceDetailsSchema,
  type FinanceInvoiceDetailsState
} from '~/types/schemas'

interface PurchaseOrderOption {
  label: string
  value: unknown
  customerName?: string | null
}

defineProps<{
  purchaseOrders: PurchaseOrderOption[]
  deliveryOrderGroups: SelectMenuItem[][]
  hasPrevious: boolean | undefined
}>()

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<FinanceInvoiceDetailsState>({ required: true })

function previous() {
  emit('previous')
}

function onSubmit(_event: FormSubmitEvent<FinanceInvoiceDetailsState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="invoice-details"
    :schema="financeInvoiceDetailsSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8 min-w-0' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Informasi Invoice</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="invoiceNumber"
          label="Nomor Invoice"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.invoiceInformation.invoiceNumber"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="invoiceTerms"
          label="Terms Day After Delivery"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.invoiceInformation.terms"
            class="w-full"
            :min="1"
            locale="id-ID"
            :format-options="{
              style: 'unit',
              unit: 'day',
              unitDisplay: 'long'
            }"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="invoiceDate"
          label="Tanggal Invoice"
          required
          class="w-full min-w-0"
        >
          <UInput
            v-model="state.invoiceInformation.invoiceDate"
            type="date"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="invoiceDueDate"
          label="Jatuh Tempo Invoice"
          required
          class="w-full min-w-0"
        >
          <UInput
            v-model="state.invoiceInformation.invoiceDueDate"
            type="date"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Informasi Pembelian Customer</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <!-- <UFormField
          name="customerPurchaseOrderNumber"
          label="No. PO Customer"
          required
        >
          <UInput
            v-model="
              state.customerPurchaseInformation.customerPurchaseOrderNumber
            "
            type="text"
            autocomplete="off"
          />
        </UFormField> -->

        <UFormField
          name="purchaseOrderCustomer"
          label="Nomor Purchase Order"
          class="w-full min-w-0"
          required
        >
          <USelectMenu
            v-model="
              state.customerPurchaseInformation.customerPurchaseOrderNumber
            "
            :items="purchaseOrders"
            placeholder="Pilih Surat Purchase Order Customer"
            value-key="value"
            :ui="{ content: 'min-w-fit max-w-[calc(100vw-2rem)]' }"
            class="w-full"
          >
            <template #item-label="{ item }">
              {{ item.label }}

              <span class="text-muted text-xs">
                ({{ item.customerName }})
              </span>
            </template>
          </USelectMenu>
        </UFormField>

        <UFormField
          name="taxInvoiceNumber"
          label="Tax No (Faktur Pajak)"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.customerPurchaseInformation.taxInvoiceNumber"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <UFormField
        name="deliveryOrderNumberData"
        label="Nomor Delivery Order"
        class="w-full min-w-0"
        required
      >
        <USelectMenu
          v-model="state.customerPurchaseInformation.deliveryOrderNumberData"
          multiple
          value-key="value"
          placeholder="Pilih nomor Delivery Order"
          :items="deliveryOrderGroups"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <div class="flex flex-wrap items-center justify-between gap-2 pt-4">
        <UButton
          variant="ghost"
          color="neutral"
          leading-icon="i-lucide-arrow-left"
          :disabled="!hasPrevious"
          @click="previous"
        >
          Sebelumnya
        </UButton>

        <UButton type="submit" trailing-icon="i-lucide-arrow-right">
          Selanjutnya
        </UButton>
      </div>
    </UPageCard>
  </UForm>
</template>
