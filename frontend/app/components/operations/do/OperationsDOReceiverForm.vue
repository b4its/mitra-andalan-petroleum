<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  operationsDOReceiverSchema,
  type OperationsDOReceiverState
} from '~/types/schemas'

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<OperationsDOReceiverState>({ required: true })

function previous() {
  emit('previous')
}

function onSubmit(_event: FormSubmitEvent<OperationsDOReceiverState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="do-receiver"
    :schema="operationsDOReceiverSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Informasi Customer</p>

      <UFormField
        name="customerName"
        label="Nama Customer"
        class="w-full min-w-0"
        required
      >
        <UInput
          v-model="state.customerName"
          type="text"
          autocomplete="off"
          placeholder="PT. XYZ"
          class="w-full"
        />
      </UFormField>

      <UFormField name="customerAddress" label="Alamat" required>
        <UInput
          v-model="state.customerAddress"
          type="text"
          autocomplete="off"
          placeholder="Samarinda"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <p>Informasi Penerima</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="receiverInformation.name"
          label="Nama Penerima"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.receiverInformation.name"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="receiverInformation.phoneNumber"
          label="Nomor Telepon"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.receiverInformation.phoneNumber"
            v-maska="'#### #### ####'"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <UFormField name="receiverDateReceived" label="Tanggal Diterima" required>
        <UInput
          v-model="state.receiverDateReceived"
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
