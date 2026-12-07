<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  marketingPOAdditionalSchema,
  type MarketingPOAdditionalState
} from '~/types/schemas'

defineProps<{
  isLoading: boolean | undefined
}>()

const emit = defineEmits<{
  submit: []
  previous: []
  preview: []
}>()

const state = defineModel<MarketingPOAdditionalState>({ required: true })

function previous() {
  emit('previous')
}

function onPreview() {
  emit('preview')
}

function onSubmit(_event: FormSubmitEvent<MarketingPOAdditionalState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="letter-footer"
    :schema="marketingPOAdditionalSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="termAndCondition"
          label="Term & Condition"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.termAndCondition"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="details"
          label="Rincian"
          class="w-full min-w-0"
        >
          <UInput
            v-model="state.details"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Pengiriman</p>

      <UFormField name="distanceKm" label="Jarak KM" required>
        <UInputNumber
          v-model="state.delivery.distance"
          class="w-full"
          :min="1"
          :format-options="{
            style: 'unit',
            unit: 'kilometer',
            unitDisplay: 'short'
          }"
          :increment="false"
          :decrement="false"
        />
      </UFormField>

      <UFormField name="loadingTerminal" label="Terminal Loading">
        <UInput
          v-model="state.delivery.loadingTerminal"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <UFormField name="loadingDate" label="Tanggal Loading">
        <UInput
          v-model="state.delivery.loadingDate"
          type="date"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <UFormField name="picOperationMap" label="PIC OPERATION MAP">
        <UInput
          v-model="state.delivery.picOperationMap"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <p>Ekspedisi</p>

      <UFormField name="trucking" label="Trucking" required>
        <UInput
          v-model="state.forwarder.trucking"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <p>Tanda Tangan</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <div class="flex flex-col gap-2">
          <UFormField name="createdBy" label="Dibuat Oleh" required>
            <UInput
              v-model="state.signed.createdBy"
              type="text"
              autocomplete="off"
              class="w-full"
            />
          </UFormField>

          <UCheckbox
            v-model="state.signed.createdByDigitalSignature"
            label="Gunakan TTD Digital"
          />
        </div>

        <div class="flex flex-col gap-2">
          <UFormField name="approvedBy" label="Disetujui Oleh">
            <UInput
              v-model="state.signed.approvedBy"
              type="text"
              autocomplete="off"
              class="w-full"
            />
          </UFormField>

          <UCheckbox
            v-model="state.signed.approvedByDigitalSignature"
            label="Gunakan TTD Digital"
          />
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 pt-4">
        <UButton
          variant="ghost"
          color="neutral"
          leading-icon="i-lucide-arrow-left"
          @click="previous"
        >
          Sebelumnya
        </UButton>

        <div class="flex flex-wrap gap-2">
          <UButton
            color="info"
            variant="soft"
            leading-icon="i-lucide-eye"
            @click="onPreview"
          >
            Preview Dokumen
          </UButton>

          <UButton
            :loading="isLoading"
            type="submit"
            trailing-icon="i-lucide-arrow-right"
          >
            {{ isLoading ? "Sedang Mengirim Data..." : "Selesai" }}
          </UButton>
        </div>
      </div>
    </UPageCard>
  </UForm>
</template>
