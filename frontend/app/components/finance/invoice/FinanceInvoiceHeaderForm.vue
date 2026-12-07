<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  financeInvoiceHeaderSchema,
  type FinanceInvoiceHeaderState
} from '~/types/schemas'

defineProps<{
  hasPrevious: boolean | undefined
}>()

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<FinanceInvoiceHeaderState>({ required: true })

function previous() {
  emit('previous')
}

function onSubmit(_event: FormSubmitEvent<FinanceInvoiceHeaderState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="invoice-header"
    :schema="financeInvoiceHeaderSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8 min-w-0' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Informasi Perusahaan</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="companyName"
          label="Nama"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.companyInformation.name"
            type="text"
            autocomplete="off"
            placeholder="PT. XYZ"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="companyEmail"
          label="Email"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.companyInformation.email"
            type="mail"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="address"
          label="Alamat"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.companyInformation.address"
            type="text"
            autocomplete="off"
            placeholder="PT. XYZ"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="phoneNumber"
          label="Nomor Telepon"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.companyInformation.phoneNumber"
            v-maska="'0541-#######'"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Ditagih Kepada &amp; Titik Pengiriman</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="billTo"
          label="Ditagih Kepada"
          class="w-full min-w-0"
          required
        >
          <UTextarea
            v-model="state.billToInformation"
            class="w-full"
            :rows="4"
          />
        </UFormField>

        <UFormField
          name="deliveryPoint"
          label="Delivery Point"
          class="w-full min-w-0"
          required
        >
          <UTextarea
            v-model="state.deliveryPointInformation"
            class="w-full"
            :rows="4"
          />
        </UFormField>
      </div>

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
