<script setup lang="ts">
import { Time } from '@internationalized/date'
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  operationsDODetailsTransportSchema,
  type OperationsDODetailsTransportState
} from '~/types/schemas'

const emit = defineEmits<{
  submit: []
  previous: []
}>()

// Vehicle Number Regex masking
// const options = {
//   mask: ["A #### AA", "A #### AAA", "AA #### AA", "AA #### AAA"],
//   tokens: {
//     A: {
//       pattern: /[A-Za-z]/,
//       transform: (chunk: string) => chunk.toUpperCase(),
//     },
//     "#": { pattern: /[0-9]/ },
//   },
// };

const state = defineModel<OperationsDODetailsTransportState>({
  required: true
})

function previous() {
  emit('previous')
}

function toTime(value: string | undefined): Time | null {
  if (!value) return null
  const match = /^(\d{1,2}):(\d{2})(?::(\d{2}))?$/.exec(value)
  if (!match) return null
  return new Time(Number(match[1]), Number(match[2]), match[3] ? Number(match[3]) : 0)
}

function fromTime(value: unknown): string | undefined {
  if (!value) return undefined
  if (typeof value === 'string') return value
  if (typeof (value as { toString?: unknown }).toString === 'function') {
    return (value as { toString: () => string }).toString()
  }
  return undefined
}

function onSubmit(_event: FormSubmitEvent<OperationsDODetailsTransportState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="do-details-transport"
    :schema="operationsDODetailsTransportSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Informasi Detail Pengiriman</p>

      <UFormField name="dueDate" label="Tanggal Berlaku" required>
        <UInput
          v-model="state.dueDate"
          type="date"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <UFormField name="total" label="Jumlah (Liter)" required>
        <UInputNumber v-model="state.total" class="w-full" :min="1" />
      </UFormField>

      <USeparator />

      <p>Pilih Item yang Diantar</p>
      <p class="text-sm text-muted mb-2">
        Pilih satu atau lebih item dari PO Transportir yang akan diantar.
      </p>

      <div v-if="(state.products || []).length" class="flex flex-col gap-2">
        <label
          v-for="(product, index) in state.products"
          :key="index"
          class="flex flex-wrap sm:flex-nowrap items-center gap-3 rounded-lg border px-3 py-2 cursor-pointer hover:bg-elevated/50"
          :class="product.delivered
            ? 'border-default bg-elevated/40 opacity-60 cursor-not-allowed'
            : 'border-default'"
        >
          <UCheckbox
            :model-value="product.delivered ? true : product.selected"
            :disabled="Boolean(product.delivered)"
            @update:model-value="(v: boolean | 'indeterminate') => { if (!product.delivered && v !== 'indeterminate') product.selected = v }"
          />
          <div class="min-w-0">
            <p class="text-sm font-medium truncate" :class="product.delivered ? 'line-through text-muted' : ''">
              {{ product.name }}
            </p>
            <p class="text-xs text-muted">
              {{ product.qty || 0 }} Liter
              <span
                v-if="product.delivered"
                class="ml-1 rounded bg-success/10 px-1.5 py-0.5 text-[10px] font-medium text-success"
              >
                Sudah Diantar
              </span>
              <span
                v-else-if="product.delivered_at"
                class="ml-1 text-[10px]"
              >
                · {{ product.delivered_at }}
              </span>
            </p>
          </div>
          <span class="ml-auto text-sm font-semibold" :class="product.delivered ? 'text-muted' : ''">
            {{ product.qty ? `${formatNumber(Number(product.qty))} L` : '-' }}
          </span>
        </label>
      </div>
      <p v-else class="text-sm text-muted py-2">
        Belum ada item. Pilih PO Transportir terlebih dahulu di langkah "Kop
        Surat Delivery Order".
      </p>

      <USeparator />

      <p>Informasi Produk</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="productInformation.name"
          label="Nama Produk"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.productInformation.name"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="productInformation.qty"
          label="Volume/Kuantitas (Liter)"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.productInformation.qty"
            class="w-full"
            :min="1"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="productInformation.topSeal"
          label="Segel Atas"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.productInformation.topSeal"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="productInformation.bottomSeal"
          label="Segel Bawah"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.productInformation.bottomSeal"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <UFormField name="productInformation.temperature" label="Temperature" required>
        <UInputNumber
          v-model="state.productInformation.temperature"
          class="w-full"
          :format-options="{
            style: 'unit',
            unit: 'celsius',
            unitDisplay: 'short'
          }"
        />
      </UFormField>

      <USeparator />

      <p>Informasi Agen/Transportir</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="transportInformation.transportType"
          label="Dikirim Dengan"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.transportInformation.transportType"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="transportInformation.transportNumber"
          label="No. Kendaraan"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.transportInformation.transportNumber"
            type="text"
            autocomplete="off"
            placeholder="contoh KT 1832 AJ"
            class="w-full"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-3 w-full gap-4">
        <UFormField
          name="transportInformation.startKm"
          label="Km. Awal"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.transportInformation.startKm"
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

        <UFormField
          name="transportInformation.endKm"
          label="Km. Akhir"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.transportInformation.endKm"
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

        <UFormField
          name="transportInformation.sgMeter"
          label="SG Meter"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.transportInformation.sgMeter"
            class="w-full"
            label="contoh: 0.841"
            :increment="false"
            :decrement="false"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          class="w-full min-w-0"
          name="transportInformation.timeInformation.departureTime"
          label="Jam Berangkat"
        >
          <UInputTime
            :model-value="toTime(state.transportInformation.timeInformation.departureTime)"
            class="w-full justify-center"
            :hour-cycle="24"
            @update:model-value="state.transportInformation.timeInformation.departureTime = fromTime($event)"
          />
        </UFormField>

        <UFormField
          class="w-full min-w-0"
          name="transportInformation.timeInformation.arrivalTime"
          label="Jam Tiba"
        >
          <UInputTime
            :model-value="toTime(state.transportInformation.timeInformation.arrivalTime)"
            class="w-full justify-center"
            :hour-cycle="24"
            @update:model-value="state.transportInformation.timeInformation.arrivalTime = fromTime($event)"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          class="w-full min-w-0"
          name="transportInformation.timeInformation.unloadingTime"
          label="Jam Mulai Pembongkaran"
        >
          <UInputTime
            :model-value="toTime(state.transportInformation.timeInformation.unloadingTime)"
            class="w-full justify-center"
            :hour-cycle="24"
            @update:model-value="state.transportInformation.timeInformation.unloadingTime = fromTime($event)"
          />
        </UFormField>

        <UFormField
          class="w-full min-w-0"
          name="transportInformation.timeInformation.depotArrivalTime"
          label="Jam Tiba di Depo"
        >
          <UInputTime
            :model-value="toTime(state.transportInformation.timeInformation.depotArrivalTime)"
            class="w-full justify-center"
            :hour-cycle="24"
            @update:model-value="state.transportInformation.timeInformation.depotArrivalTime = fromTime($event)"
          />
        </UFormField>
      </div>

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
