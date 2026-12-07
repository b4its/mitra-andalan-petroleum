<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  operationsDOHeaderSchema,
  type OperationsDOHeaderState
} from '~/types/schemas'

defineProps<{
  poTransportirs: {
    label: string
    customerName: string
    subtitle: string
    value: Record<string, unknown>
  }[]
  hasPrevious: boolean | undefined
}>()

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<OperationsDOHeaderState>({ required: true })

function previous() {
  emit('previous')
}

function onSubmit(_event: FormSubmitEvent<OperationsDOHeaderState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="do-header"
    :schema="operationsDOHeaderSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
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
          name="companySubName"
          label="Sub Nama"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.companyInformation.nameSub"
            type="text"
            autocomplete="off"
            placeholder="contoh Distributor for Elnusa Petrofin"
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
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Informasi Surat Delivery Order</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="doNumber"
          label="Nomor Delivery Order"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.doInformation.doNumber"
            type="text"
            autocomplete="off"
            placeholder="001/DO/2026/VIII/12"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="doDateCreated"
          label="Tanggal Delivery Order"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.doInformation.doDateCreated"
            type="date"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <!-- <UFormField name="poCustomerNumber" label="Nomor Purchase Order Customer" required>
          <UInput
            v-model="state.doInformation.poCustomerNumber"
            type="text"
            autocomplete="off"
            placeholder="001/DO/2026/VIII/12"
          />
        </UFormField> -->

        <UFormField
          name="poCustomerNumber"
          label="Nomor Surat PO Transportir"
          class="w-full min-w-0"
          required
        >
          <USelectMenu
            v-model="state.doInformation.poCustomerNumber"
            :items="poTransportirs"
            placeholder="Pilih PO Transportir"
            value-key="value"
            :ui="{ content: 'min-w-fit' }"
            class="w-full"
            searchable
            :search-input="{ placeholder: 'Cari nomor PO Transportir...' }"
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
          name="soNumber"
          label="Nomor SO"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.doInformation.soNumber"
            type="text"
            autocomplete="off"
            placeholder="001/DO/2026/VIII/12"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <div class="flex flex-wrap items-center justify-between gap-3 pt-4">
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
