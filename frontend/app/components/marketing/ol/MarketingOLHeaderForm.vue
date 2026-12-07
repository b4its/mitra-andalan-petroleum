<script setup lang="ts">
import type { FormErrorEvent, FormSubmitEvent } from '@nuxt/ui'
import {
  marketingOLHeaderSchema,
  type MarketingOLHeaderState
} from '~/types/schemas'

interface ReceiverOption {
  label: string
  value: unknown
  npwp?: string | null
  address?: string | null
}

defineProps<{
  hasPrevious: boolean | undefined
  receivers: ReceiverOption[]
}>()

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<MarketingOLHeaderState>({ required: true })
const toast = useToast()
const showValidationAlert = ref(false)

function previous() {
  emit('previous')
}

function onFormError(event: FormErrorEvent) {
  showValidationAlert.value = true
  toast.add({
    title: 'Data Wajib Belum Lengkap',
    description: `Mohon lengkapi ${event.errors.length} kolom wajib pada Kop Surat Penawaran sebelum melanjutkan.`,
    color: 'error',
    icon: 'i-lucide-circle-alert'
  })
}

function onSubmit(_event: FormSubmitEvent<MarketingOLHeaderState>) {
  showValidationAlert.value = false
  emit('submit')
}
</script>

<template>
  <UForm
    id="letter-header"
    v-slot="{ errors }"
    :schema="marketingOLHeaderSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
    @error="onFormError"
  >
    <UPageCard variant="soft">
      <UFormField name="date" label="Tanggal Dibuat" required>
        <UInput
          v-model="state.date"
          type="date"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <UFormField name="regarding" label="Perihal Surat" required>
        <UInput
          v-model="state.regarding"
          type="text"
          autocomplete="off"
          placeholder="Surat Penawaran Harga Bahan Bakar Minyak Bio diesel"
          class="w-full"
        />
      </UFormField>

      <UFormField name="offeringLetterNumber" label="Nomor Surat" required>
        <UInput
          v-model="state.offeringLetterNumber"
          placeholder="Contoh 722/MAP/II-06/26"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <!-- <UFormField name="receiver" label="Yang Terhormat" required>
        <UInput
          v-model="state.receiver"
          type="text"
          autocomplete="off"
          placeholder="PT. XYZ"
        />
      </UFormField> -->

      <UFormField name="receiver" label="Yang Terhormat" required>
        <USelectMenu
          v-model="state.receiver"
          :items="receivers"
          placeholder="Pilih Customer"
          value-key="value"
          :ui="{ content: 'min-w-fit' }"
          class="w-full"
        >
          <template #item-label="{ item }">
            {{ item.label }}

            <span v-if="item.npwp" class="text-muted text-xs">
              · NPWP {{ item.npwp }}
            </span>
            <span v-if="item.address" class="text-muted text-xs">
              ({{ item.address }})
            </span>
          </template>
        </USelectMenu>
      </UFormField>

      <UAlert
        v-if="showValidationAlert && errors.length > 0"
        color="error"
        variant="subtle"
        icon="i-lucide-circle-alert"
        title="Mohon lengkapi data wajib berikut sebelum melanjutkan:"
      >
        <template #description>
          <ul class="list-disc pl-4 mt-1 space-y-0.5 text-xs">
            <li v-for="(err, idx) in errors" :key="err.name || idx">
              {{ err.message }}
            </li>
          </ul>
        </template>
      </UAlert>

      <div class="flex flex-wrap items-center justify-between gap-3 pt-4">
        <UButton
          type="button"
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
