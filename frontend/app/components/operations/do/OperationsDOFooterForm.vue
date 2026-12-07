<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  operationsDOFooterSchema,
  type OperationsDOFooterState
} from '~/types/schemas'

defineProps<{
  isLoading: boolean | undefined
}>()

const emit = defineEmits<{
  submit: []
  previous: []
  preview: []
}>()

const state = defineModel<OperationsDOFooterState>({ required: true })

function previous() {
  emit('previous')
}

function onPreview() {
  emit('preview')
}

function onSubmit(_event: FormSubmitEvent<OperationsDOFooterState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="do-footer"
    :schema="operationsDOFooterSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Tertanda Pengirim</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <div class="flex flex-col gap-2">
          <UFormField
            name="companyCoordinator"
            label="Koordinator MAP"
            required
          >
            <UInput
              v-model="state.companyCoordinator"
              type="text"
              autocomplete="off"
              class="w-full"
            />
          </UFormField>

          <UCheckbox
            v-model="state.companyCoordinatorDigitalSignature"
            label="Gunakan TTD Digital"
          />
        </div>

        <div class="flex flex-col gap-2">
          <UFormField
            name="distributionAdmin"
            label="Admin Distribusi"
            required
          >
            <UInput
              v-model="state.distributionAdmin"
              type="text"
              autocomplete="off"
              class="w-full"
            />
          </UFormField>

          <UCheckbox
            v-model="state.distributionAdminDigitalSignature"
            label="Gunakan TTD Digital"
          />
        </div>
      </div>

      <USeparator />

      <p>Tertanda Penerima dan Transportir</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="receiver"
          label="Penerima"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.receiver"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="driver"
          label="Driver/Officer"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.driver"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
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
            Selesai
          </UButton>
        </div>
      </div>
    </UPageCard>
  </UForm>
</template>
