<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  financeInvoiceFooterSchema,
  type FinanceInvoiceFooterState
} from '~/types/schemas'

defineProps<{
  hasPrevious: boolean | undefined
  isLoading?: boolean | undefined
}>()

const emit = defineEmits<{
  submit: []
  previous: []
  preview: []
}>()

const state = defineModel<FinanceInvoiceFooterState>({ required: true })

function emptyNote() {
  return { term: '' }
}

const termAndConditions = computed(() => state.value.termsAndCondition)

function addNote() {
  if (!state.value.termsAndCondition) {
    state.value.termsAndCondition = []
  }
  state.value.termsAndCondition.push(emptyNote())
}

function removeNote(index: number) {
  state.value.termsAndCondition.splice(index, 1)
}

function previous() {
  emit('previous')
}

function onPreview() {
  emit('preview')
}

function onSubmit(_event: FormSubmitEvent<FinanceInvoiceFooterState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="invoice-footer"
    :schema="financeInvoiceFooterSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8 min-w-0' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Rekening Pembayaran</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="bankName"
          label="Nama Bank"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.paymentInformation.bankName"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="accountNumber"
          label="Nomor Rekening"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.paymentInformation.accountNumber"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <UFormField
        name="accountName"
        label="Nama Rekening"
        class="w-full min-w-0"
        required
      >
        <UInput
          v-model="state.paymentInformation.accountName"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <div class="space-y-3">
        <p>Catatan Tambahan</p>

        <div
          v-for="(term, index) in termAndConditions"
          :key="`note-${index}`"
          class="flex items-end gap-2"
        >
          <UFormField
            :name="`note.${index}.name`"
            label="Ketentuan"
            class="w-full min-w-0"
            required
          >
            <UInput
              v-model="term.term"
              placeholder="Ketentuan 1"
              class="w-full"
            />
          </UFormField>

          <UButton
            icon="i-lucide-trash-2"
            color="error"
            variant="ghost"
            class="shrink-0"
            :disabled="state.termsAndCondition.length === 1"
            @click="removeNote(index)"
          />
        </div>

        <UButton
          icon="i-lucide-plus"
          color="neutral"
          variant="subtle"
          size="sm"
          label="Tambah Catatan"
          @click="addNote"
        />
      </div>

      <USeparator />

      <p>Tertanda Pengirim</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="companyName"
          label="Nama Perusahaan"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.signature.companyName"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <div class="flex flex-col gap-2 min-w-0">
          <UFormField
            name="createdBy"
            label="Dibuat Oleh"
            class="w-full min-w-0"
            required
          >
            <UInput
              v-model="state.signature.createdBy"
              type="text"
              autocomplete="off"
              class="w-full"
            />
          </UFormField>

          <UCheckbox
            v-model="state.signature.digitalSignature"
            label="Gunakan TTD Digital"
          />
        </div>
      </div>

      <div class="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3 pt-4">
        <UButton
          variant="ghost"
          color="neutral"
          leading-icon="i-lucide-arrow-left"
          class="w-full sm:w-auto justify-center"
          :disabled="!hasPrevious"
          @click="previous"
        >
          Sebelumnya
        </UButton>

        <div class="flex flex-wrap sm:flex-nowrap justify-end gap-2">
          <UButton
            color="info"
            variant="soft"
            leading-icon="i-lucide-eye"
            class="flex-1 sm:flex-none justify-center"
            @click="onPreview"
          >
            Preview Dokumen
          </UButton>

          <UButton
            :loading="isLoading"
            type="submit"
            trailing-icon="i-lucide-arrow-right"
            class="flex-1 sm:flex-none justify-center"
          >
            Selesai
          </UButton>
        </div>
      </div>
    </UPageCard>
  </UForm>
</template>
