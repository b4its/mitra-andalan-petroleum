<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'
import {
  marketingPODetailsSchema,
  type MarketingPODetailsState
} from '~/types/schemas'

interface OfferingLetterOption {
  label: string
  customerName?: string
  olNumber?: string
  ppkb?: number
  pph?: number
  ppn?: number
  value: NonNullable<MarketingPODetailsState['selectedOfferingLetter']>
}

defineProps<{
  hasPrevious: boolean | undefined
  offeringLetters: OfferingLetterOption[]
  isSupplier?: boolean
}>()

const emit = defineEmits<{
  submit: []
  previous: []
}>()

const state = defineModel<MarketingPODetailsState>({ required: true })
function emptyProduct() {
  return {
    name: '',
    qty: 1,
    unit: '',
    price: 0,
    totalPrice: 0,
    ppkb:
      typeof state.value.selectedOfferingLetter?.ppkb === 'number'
        ? state.value.selectedOfferingLetter.ppkb
        : 0,
    pph:
      typeof state.value.selectedOfferingLetter?.pph === 'number'
        ? state.value.selectedOfferingLetter.pph
        : 0,
    ppn:
      typeof state.value.selectedOfferingLetter?.ppn === 'number'
        ? state.value.selectedOfferingLetter.ppn
        : 0
  }
}

function formatPphPercent(value: number): string {
  return `${Number(((value || 0) * 100).toFixed(2))}%`
}

const products = computed(() => state.value.products)

function addItem() {
  if (!state.value.products) {
    state.value.products = []
  }
  state.value.products.push(emptyProduct())
}

function removeItem(index: number) {
  state.value.products.splice(index, 1)
}

// Keep row totalPrice + grand total in sync
watch(
  () => state.value.products,
  (products) => {
    products?.forEach((p) => {
      p.totalPrice = (p.qty || 0) * (p.price || 0)
    })
    state.value.totalProductsPrice = (products || []).reduce(
      (sum, p) => sum + (p.totalPrice || 0),
      0
    )
  },
  { deep: true, immediate: true }
)

watch(
  () => state.value.selectedOfferingLetter,
  (selected) => {
    if (!selected) return
    state.value.products?.forEach((p) => {
      if (typeof selected.ppkb === 'number') {
        p.ppkb = selected.ppkb
      }
      if (typeof selected.pph === 'number') {
        p.pph = selected.pph
      }
      if (typeof selected.ppn === 'number') {
        p.ppn = selected.ppn
      }
    })
  }
)

function previous() {
  emit('previous')
}

function onSubmit(_event: FormSubmitEvent<MarketingPODetailsState>) {
  emit('submit')
}
</script>

<template>
  <UForm
    id="letter-associate"
    :schema="marketingPODetailsSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-4xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Deskripsi Purchase Order Produk</p>

      <UFormField
        v-if="isSupplier"
        name="selectedOfferingLetter"
        label="Nomor Surat Penawaran"
      >
        <USelectMenu
          v-model="state.selectedOfferingLetter"
          :items="offeringLetters"
          placeholder="Pilih Surat Penawaran"
          value-key="value"
          :ui="{ content: 'min-w-fit' }"
          class="w-full"
        >
          <template #item-label="{ item }">
            <span>{{ item.customerName || item.olNumber }}</span>
            <span
              v-if="item.customerName && item.olNumber"
              class="text-muted text-xs"
            >
              ({{ item.olNumber }})
            </span>
            <span class="text-muted text-xs">
              · PBBKB {{ formatCurrency(item.ppkb ?? 0) }} · PPH {{ formatPphPercent(item.pph ?? 0) }} · PPN {{ formatCurrency(item.ppn ?? 0) }}
            </span>
          </template>
        </USelectMenu>
      </UFormField>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="po.date"
          label="Tanggal Dibuat"
          required
          class="w-full min-w-0"
        >
          <UInput
            v-model="state.po.date"
            type="date"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="po.number"
          label="Nomor Purchase Order"
          required
          class="w-full min-w-0"
        >
          <UInput
            v-model="state.po.number"
            type="text"
            autocomplete="off"
            placeholder="Contoh 0543/PO/MAP/I/05/26"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Rekening Pembayaran</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="bankName"
          label="Nama Bank"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.paymentAddress.bankName"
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
            v-model="state.paymentAddress.accountNumber"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="accountName"
          label="Nama Rekening"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.paymentAddress.accountName"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          label="VAT"
          name="vat"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.vat"
            :ui="{
              root: 'w-full'
            }"
            orientation="vertical"
            :step="0.01"
            :format-options="{
              style: 'percent'
            }"
          />
        </UFormField>
      </div>

      <USeparator />

      <div class="space-y-3">
        <p class="font-medium">
          Daftar Produk
        </p>

        <div
          v-for="(product, index) in products"
          :key="`product-${index}`"
          class="flex flex-col space-y-6"
        >
          <UCard :ui="{ body: 'flex flex-col gap-3' }" variant="subtle">
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
              <UFormField
                :name="`products.${index}.name`"
                label="Produk"
                class="w-full min-w-0"
                required
              >
                <UInput
                  v-model="product.name"
                  placeholder="Nama produk"
                  class="w-full"
                />
              </UFormField>

              <UFormField
                :name="`products.${index}.qty`"
                label="Jumlah"
                class="w-full min-w-0"
                required
              >
                <UInputNumber
                  v-model="product.qty"
                  :min="1"
                  class="w-full"
                />
              </UFormField>

              <UFormField
                :name="`products.${index}.unit`"
                label="Satuan"
                class="w-full min-w-0"
                required
              >
                <UInput
                  v-model="product.unit"
                  placeholder="pcs"
                  class="w-full"
                />
              </UFormField>

              <UFormField
                :name="`products.${index}.price`"
                label="Harga Unit"
                class="w-full min-w-0"
                required
              >
                <UInputNumber
                  v-model="product.price"
                  locale="id-ID"
                  :format-options="{
                    style: 'currency',
                    currency: 'IDR',
                    currencyDisplay: 'narrowSymbol'
                  }"
                  :step="1"
                  :min="0"
                  :increment="false"
                  :decrement="false"
                  class="w-full"
                />
              </UFormField>

              <UFormField
                :name="`products.${index}.totalPrice`"
                label="Total"
                class="w-full min-w-0 sm:col-span-2 lg:col-span-1"
                required
              >
                <UInputNumber
                  v-model="product.totalPrice"
                  locale="id-ID"
                  :format-options="{
                    style: 'currency',
                    currency: 'IDR',
                    currencyDisplay: 'narrowSymbol'
                  }"
                  :decrement="false"
                  :increment="false"
                  class="w-full"
                  disabled
                />
              </UFormField>
            </div>

            <div v-if="isSupplier" class="grid grid-cols-1 sm:grid-cols-[1fr_1fr_1fr_auto] items-end gap-3">
              <UFormField
                :name="`products.${index}.ppkb`"
                label="PBBKB"
                class="w-full min-w-0"
              >
                <UInputNumber
                  v-model="product.ppkb"
                  locale="id-ID"
                  :format-options="{
                    style: 'currency',
                    currency: 'IDR',
                    currencyDisplay: 'narrowSymbol'
                  }"
                  :step="1"
                  :min="0"
                  class="w-full"
                />
              </UFormField>

              <UFormField
                :name="`products.${index}.pph`"
                label="PPH (%)"
                class="w-full min-w-0"
              >
                <UInputNumber
                  v-model="product.pph"
                  :min="0"
                  :step="0.001"
                  :format-options="{
                    style: 'percent',
                    minimumFractionDigits: 1,
                    maximumFractionDigits: 2
                  }"
                  class="w-full"
                />
              </UFormField>

              <UFormField
                :name="`products.${index}.ppn`"
                label="PPN"
                class="w-full min-w-0"
              >
                <UInputNumber
                  v-model="product.ppn"
                  locale="id-ID"
                  :format-options="{
                    style: 'currency',
                    currency: 'IDR',
                    currencyDisplay: 'narrowSymbol'
                  }"
                  :step="1"
                  :min="0"
                  class="w-full"
                />
              </UFormField>

              <UButton
                icon="i-lucide-trash-2"
                color="error"
                variant="ghost"
                :disabled="state.products.length === 1"
                @click="removeItem(index)"
              />
            </div>
          </UCard>
        </div>

        <UButton
          icon="i-lucide-plus"
          color="neutral"
          variant="subtle"
          size="sm"
          label="Tambah produk"
          @click="addItem"
        />

        <div class="flex justify-end pt-2 font-semibold">
          SubTotal: {{ formatCurrency(state.totalProductsPrice) }}
        </div>
      </div>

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
