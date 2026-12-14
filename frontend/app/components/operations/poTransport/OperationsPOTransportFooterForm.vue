<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  operationsPOTransportFooterSchema,
  type OperationsPOTransportFooterState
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

const state = defineModel<OperationsPOTransportFooterState>({ required: true })

function emptyContact() {
  return {
    name: '',
    phoneNumber: ''
  }
}

const companyContacts = computed(
  () => state.value.contactPerson.companyContactPerson
)

const customerContacts = computed(
  () => state.value.contactPerson.customerContactPerson
)

function addItem(item: 'companyContactPerson' | 'customerContactPerson') {
  if (!state.value.contactPerson[item]) {
    state.value.contactPerson[item] = []
  }
  state.value.contactPerson[item].push(emptyContact())
}

function removeItem(
  item: 'companyContactPerson' | 'customerContactPerson',
  index: number
) {
  if (!state.value.contactPerson[item]) {
    state.value.contactPerson[item] = []
  }

  state.value.contactPerson[item].splice(index, 1)
}

// function addItem() {
//   if (!state.value.contactPerson.companyContactPerson) {
//     state.value.contactPerson.companyContactPerson = [];
//   }
//   state.value.contactPerson.companyContactPerson.push(emptyContact());
// }

// function removeItem(index: number) {
//   if (!state.value.contactPerson.companyContactPerson) {
//     state.value.contactPerson.companyContactPerson = [];
//   }

//   state.value.contactPerson.companyContactPerson.splice(index, 1);
// }

function previous() {
  emit('previous')
}

function onPreview() {
  emit('preview')
}

function onSubmit(_event: FormSubmitEvent<OperationsPOTransportFooterState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="po-transport-footer"
    :schema="operationsPOTransportFooterSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Informasi Tambahan PO Transportir</p>

      <UFormField name="loadingInformation" label="Loading" required>
        <UInput
          v-model="state.loadingInformation"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <UFormField name="discharge" label="Discharge" required>
        <UTextarea
          v-model="state.discharge"
          class="w-full"
          :rows="4"
          autocomplete="off"
        />
      </UFormField>

      <UFormField name="receiver" label="Terms of Payment" required>
        <UInput
          v-model="state.termsOfPayment"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <UFormField name="shrinkageTolerance" label="Toleransi Susut" required>
        <UInput
          v-model="state.shrinkageTolerance"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />
      <p>Informasi Contact Person Perusahaan</p>

      <UFormField name="companyName" label="Nama Perusahaan" required>
        <UInput
          v-model="state.contactPerson.companyName"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <div
        v-for="(contact, index) in companyContacts"
        :key="`contact-${index}`"
        class="grid grid-cols-1 sm:grid-cols-[1fr_1fr_auto] items-end gap-2"
      >
        <UFormField
          :name="`contactPerson.companyContactPerson.${index}.name`"
          label="Nama"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="contact.name"
            placeholder="Nama kontak"
            class="w-full"
          />
        </UFormField>

        <UFormField
          :name="`contactPerson.companyContactPerson.${index}.phoneNumber`"
          label="Nomor Telepon"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="contact.phoneNumber"
            placeholder="Nomor Telepon"
            class="w-full"
          />
        </UFormField>

        <UButton
          icon="i-lucide-trash-2"
          color="error"
          variant="ghost"
          @click="removeItem('companyContactPerson', index)"
        />
      </div>

      <UButton
        icon="i-lucide-plus"
        color="neutral"
        variant="subtle"
        size="sm"
        label="Tambah kontak"
        @click="addItem('companyContactPerson')"
      />

      <USeparator />
      <p>Informasi Contact Person Customer</p>

      <UFormField name="companyName" label="Nama Perusahaan" required>
        <UInput
          v-model="state.contactPerson.customerName"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <div
        v-for="(contact, index) in customerContacts"
        :key="`contact-${index}`"
        class="grid grid-cols-1 sm:grid-cols-[1fr_1fr_auto] items-end gap-2"
      >
        <UFormField
          :name="`contactPerson.companyContactPerson.${index}.name`"
          label="Nama"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="contact.name"
            placeholder="Nama kontak"
            class="w-full"
          />
        </UFormField>

        <UFormField
          :name="`contactPerson.companyContactPerson.${index}.phoneNumber`"
          label="Nomor Telepon"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="contact.phoneNumber"
            placeholder="Nomor Telepon"
            class="w-full"
          />
        </UFormField>

        <UButton
          icon="i-lucide-trash-2"
          color="error"
          variant="ghost"
          @click="removeItem('customerContactPerson', index)"
        />
      </div>

      <UButton
        icon="i-lucide-plus"
        color="neutral"
        variant="subtle"
        size="sm"
        label="Tambah kontak"
        @click="addItem('customerContactPerson')"
      />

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
            Selanjutnya
          </UButton>
        </div>
      </div>
    </UPageCard>
  </UForm>
</template>
