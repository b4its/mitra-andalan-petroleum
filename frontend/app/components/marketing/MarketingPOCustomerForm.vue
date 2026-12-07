<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  marketingPOCustomerSchema,
  type MarketingPOCustomerState
} from '~/types/schemas'

interface OfferingLetterOption {
  label: string
  value: unknown
  olNumber?: string
}

defineProps<{
  offeringLetters: OfferingLetterOption[]
}>()

const emit = defineEmits<{
  submit: []
}>()

const state = defineModel<MarketingPOCustomerState>({ required: true })

function onSubmit(_event: FormSubmitEvent<MarketingPOCustomerState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="po-customer"
    :schema="marketingPOCustomerSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <UFormField name="offeringLetter" label="Nomor Surat Penawaran" required>
        <USelectMenu
          v-model="state.selectedOfferingLetter"
          :items="offeringLetters"
          placeholder="Pilih Surat Penawaran"
          value-key="value"
          :ui="{ content: 'min-w-fit' }"
          class="w-full"
        >
          <template #item-label="{ item }">
            {{ item.label }}

            <span class="text-muted text-xs"> ({{ item.olNumber }}) </span>
          </template>
        </USelectMenu>
      </UFormField>

      <UFormField
        name="purchaseOrderNumber"
        label="Nomor Purchase Order Customer"
        required
      >
        <UInput
          v-model="state.purchaseOrderNumber"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <UFormField
          name="total"
          label="Total (Liter)"
          class="w-full min-w-0"
          required
        >
          <UInputNumber v-model="state.total" class="w-full" :min="1" />
        </UFormField>

        <UFormField
          name="poReceivedDate"
          label="Purchase Order Customer Diterima"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.poReceivedDate"
            type="date"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <UFormField name="poFile" label="File Purchase Order Customer" required>
        <UFileUpload
          v-model="state.poDocument"
          label="Upload File Purchase Order"
          description="Format PDF, gambar (.jpg, .png), Word (.doc, .docx), Excel (.xls, .xlsx) — max 50MB"
        />
      </UFormField>

      <div class="flex flex-wrap justify-end pt-4">
        <UButton
          type="submit"
          trailing-icon="i-lucide-arrow-right"
          class="w-full sm:w-auto justify-center"
        >
          Upload Purchase Order Customer
        </UButton>
      </div>
    </UPageCard>
  </UForm>
</template>
