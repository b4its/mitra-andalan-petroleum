<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  operationsDOTransportSchema,
  type OperationsDOTransportState
} from '~/types/schemas'

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<OperationsDOTransportState>({ required: true })

const regionProvince = ref('')
const regionCity = ref('')
const baseStreet = ref('')

watch(
  () => state.value.transportAddress,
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
  if (regionCity.value) {
    state.value.transportAddress = [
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

function onSubmit(_event: FormSubmitEvent<OperationsDOTransportState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="do-transport"
    :schema="operationsDOTransportSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Informasi Agen/Transportir</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="transportName"
          label="Nama Agen/Transportir"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.transportName"
            type="text"
            autocomplete="off"
            placeholder="PT. XYZ"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="transportId"
          label="ID Agen/Transportir"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.transportId"
            type="text"
            autocomplete="off"
            placeholder="PT. XYZ"
            class="w-full"
          />
        </UFormField>
      </div>

      <UFormField name="transportAddress" label="Alamat" required>
        <UTextarea
          v-model="state.transportAddress"
          autocomplete="off"
          :rows="3"
          class="w-full"
        />
      </UFormField>

      <WilayahLocationPicker
        v-model:province="regionProvince"
        v-model:city="regionCity"
      />

      <USeparator />

      <p>Informasi Penerima</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="driverInformation.name"
          label="Nama Driver"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.driverInformation.name"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="driverInformation.phoneNumber"
          label="Nomor Telepon"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.driverInformation.phoneNumber"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <UFormField name="transportDateReceived" label="Tanggal Diterima" required>
        <UInput
          v-model="state.transportDateReceived"
          type="date"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <div class="flex flex-wrap items-center justify-between gap-3 pt-4">
        <UButton
          variant="ghost"
          color="neutral"
          leading-icon="i-lucide-arrow-left"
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
