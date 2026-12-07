<script setup lang="ts">
import type { FormErrorEvent, FormSubmitEvent } from '@nuxt/ui'
import {
  marketingOLFooterSchema,
  type MarketingOLFooterState
} from '~/types/schemas'

const emit = defineEmits<{
  submit: []
  previous: []
  preview: []
}>()

const state = defineModel<MarketingOLFooterState>({ required: true })
const location = defineModel<string>('location', { default: '' })
const toast = useToast()
const showValidationAlert = ref(false)

function onPreview() {
  emit('preview')
}

const deadlineOptions = [
  { label: '15-30', value: '15-30' },
  { label: '30-45', value: '30-45' },
  { label: '45-60', value: '45-60' },
  { label: '60-75', value: '60-75' },
  { label: '75-90', value: '75-90' },
  { label: 'Custom...', value: '__custom__' }
]

const presetDeadlineValues = deadlineOptions
  .filter(o => o.value !== '__custom__')
  .map(o => o.value)

const isCustomDeadline = ref(
  Boolean(
    state.value.purchaseOrderDeadline
    && !presetDeadlineValues.includes(state.value.purchaseOrderDeadline)
  )
)

const selectedDeadlineOption = ref(
  isCustomDeadline.value
    ? '__custom__'
    : state.value.purchaseOrderDeadline || '1 - 14'
)

const deadlineCustom = ref(
  isCustomDeadline.value ? state.value.purchaseOrderDeadline : ''
)

watch(selectedDeadlineOption, (value) => {
  if (value === '__custom__') {
    isCustomDeadline.value = true
    state.value.purchaseOrderDeadline = deadlineCustom.value
  } else {
    isCustomDeadline.value = false
    deadlineCustom.value = ''
    state.value.purchaseOrderDeadline = value
  }
})

watch(deadlineCustom, (value) => {
  if (isCustomDeadline.value) {
    state.value.purchaseOrderDeadline = value
  }
})

const regionProvince = ref('')
const regionCity = ref('')
const baseStreet = ref('')

watch(
  () => state.value.companyInformation.address,
  (value) => {
    const suffix = [regionCity.value, regionProvince.value]
      .filter(Boolean)
      .join(', ')
    if (suffix && value && value.endsWith(suffix)) {
      baseStreet.value = value
        .slice(0, value.length - suffix.length)
        .replace(/[, ]+$/, '')
    } else {
      baseStreet.value = value
    }
  }
)

watch([regionProvince, regionCity], () => {
  location.value = regionCity.value
  if (regionCity.value) {
    state.value.companyInformation.address = [
      baseStreet.value,
      regionCity.value,
      regionProvince.value
    ]
      .filter(Boolean)
      .join(', ')
  }
})

function previous() {
  emit('previous')
}

function onFormError(event: FormErrorEvent) {
  showValidationAlert.value = true
  toast.add({
    title: 'Data Wajib Belum Lengkap',
    description: `Mohon lengkapi ${event.errors.length} kolom wajib pada Penutup Surat Penawaran sebelum melanjutkan.`,
    color: 'error',
    icon: 'i-lucide-circle-alert'
  })
}

function onSubmit(_event: FormSubmitEvent<MarketingOLFooterState>) {
  showValidationAlert.value = false
  emit('submit')
}
</script>

<template>
  <UForm
    id="letter-footer"
    v-slot="{ errors }"
    :schema="marketingOLFooterSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
    @error="onFormError"
  >
    <UPageCard variant="soft">
      <UFormField
        name="purchaseOrderDeadline"
        label="Tenggat Purchase Order"
        required
      >
        <USelect
          v-model="selectedDeadlineOption"
          :items="deadlineOptions"
          value-key="value"
          placeholder="Pilih periode tenggat"
          class="w-full"
        />
      </UFormField>

      <UFormField
        v-if="isCustomDeadline"
        name="purchaseOrderDeadline"
        label="Range Custom (hari)"
        required
      >
        <UInput
          v-model="deadlineCustom"
          type="text"
          placeholder="Contoh: 5 - 20 atau 30"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <p>Tanda Tangan</p>

      <div class="flex flex-col gap-2">
        <UFormField name="offeror.name" label="Hormat Kami" required>
          <UInput
            v-model="state.offeror.name"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UCheckbox
          v-model="state.offeror.digitalSignature"
          label="Gunakan TTD Digital"
        />
      </div>

      <USeparator />

      <p>Informasi Perusahaan</p>

      <UFormField name="companyInformation.address" label="Alamat" required>
        <UTextarea
          v-model="state.companyInformation.address"
          autocomplete="off"
          :rows="3"
          class="w-full"
        />
      </UFormField>

      <div class="w-full">
        <p class="text-sm font-medium text-muted mb-1.5">
          Lokasi (Opsional — otomatis melengkapi Kota & Provinsi ke Alamat)
        </p>
        <WilayahLocationPicker
          v-model:province="regionProvince"
          v-model:city="regionCity"
        />
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="companyInformation.phoneNumber"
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

        <UFormField
          name="companyInformation.email"
          label="Alamat Email"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.companyInformation.email"
            type="email"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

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
          @click="previous"
        >
          Sebelumnya
        </UButton>

        <div class="flex flex-wrap gap-2">
          <UButton
            type="button"
            color="info"
            variant="soft"
            leading-icon="i-lucide-eye"
            @click="onPreview"
          >
            Preview Dokumen
          </UButton>

          <UButton type="submit" trailing-icon="i-lucide-arrow-right">
            Selesai
          </UButton>
        </div>
      </div>
    </UPageCard>
  </UForm>
</template>
