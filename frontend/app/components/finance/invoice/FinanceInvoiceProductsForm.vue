<script setup lang="ts">
import type { FormSubmitEvent } from "@nuxt/ui";
import {
  financeInvoiceProductsSchema,
  type FinanceInvoiceProductsState,
} from "~/types/schemas";
import angkaTerbilang from "@develoka/angka-terbilang-js";
import { useChangeCase } from "@vueuse/integrations/useChangeCase";

defineProps<{
  hasPrevious: boolean | undefined;
}>();

const emit = defineEmits<{
  submit: [];
  previous: [];
}>();

const state = defineModel<FinanceInvoiceProductsState>({ required: true });

function emptyProduct() {
  return { name: "", qty: 1, unit: "", price: 0, totalPrice: 0 };
}

const products = computed(() => state.value.products);

const totalQtyLiter = computed(() =>
  (state.value.products || []).reduce(
    (sum, p) => sum + (Number(p.qty) || 0),
    0,
  ),
);

const shrinkageLimitLiter = computed(
  () =>
    totalQtyLiter.value *
    (state.value.priceSummary.shrinkageTolerancePercent || 0),
);

const excessShrinkageLiter = computed(() =>
  Math.max(
    0,
    (state.value.priceSummary.actualShrinkageLiter || 0) -
      shrinkageLimitLiter.value,
  ),
);

watch(
  [excessShrinkageLiter, () => state.value.priceSummary.shrinkageClaimPrice],
  ([excessLiter, claimPrice]) => {
    state.value.priceSummary.shrinkageAmount = Math.round(
      (excessLiter || 0) * (claimPrice || 0),
    );
  },
  { immediate: true },
);

watch(
  () => [
    state.value.priceSummary.subTotal,
    state.value.priceSummary.discount,
    state.value.priceSummary.prePaid,
    state.value.priceSummary.shrinkageAmount,
  ],
  ([subTotal, discount, prePaid, shrinkageAmount]) => {
    const ppn = Math.round((subTotal || 0) * 0.11);
    const grandTotal =
      (subTotal || 0) +
      ppn -
      (discount || 0) -
      (prePaid || 0) -
      (shrinkageAmount || 0);

    state.value.priceSummary.ppn = ppn;
    state.value.priceSummary.grandTotal = grandTotal;

    const spellNumber = angkaTerbilang(Math.max(0, Math.round(grandTotal)));

    state.value.priceSummary.spellNumber = useChangeCase(
      spellNumber,
      "capitalCase",
    ).value;
  },
  { immediate: true },
);

function addItem() {
  if (!state.value.products) {
    state.value.products = [];
  }
  state.value.products.push(emptyProduct());
}

function removeItem(index: number) {
  state.value.products.splice(index, 1);
}

// Keep row totalPrice, grand total, and spell number in sync
watch(
  () => state.value.products,
  (products) => {
    products?.forEach((p) => {
      p.totalPrice = (p.qty || 0) * (p.price || 0);
    });
    state.value.priceSummary.subTotal = (products || []).reduce(
      (sum, p) => sum + (p.totalPrice || 0),
      0,
    );
  },
  { deep: true, immediate: true },
);

function previous() {
  emit("previous");
}

function onSubmit(_event: FormSubmitEvent<FinanceInvoiceProductsState>) {
  emit("submit");
}
</script>

<template>
  <UForm
    id="invoice-products"
    :schema="financeInvoiceProductsSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-4xl mx-auto mt-4 sm:mt-8 min-w-0' }"
    @submit="onSubmit"
  >
    <UPageCard variant="soft">
      <p>Daftar Produk</p>

      <div class="space-y-3">
        <div
          v-for="(product, index) in products"
          :key="`product-${index}`"
          class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-[2.5fr_1.3fr_1fr_2fr_2fr_auto] items-end gap-3 rounded-lg border border-default/60 p-3 lg:border-0 lg:p-0"
        >
          <UFormField
            :name="`products.${index}.name`"
            label="Produk"
            class="w-full min-w-0 sm:col-span-2 lg:col-span-1"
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
              class="w-full"
              locale="id-ID"
              :format-options="{
                style: 'currency',
                currency: 'IDR',
                currencyDisplay: 'narrowSymbol',
              }"
              :min="0"
            />
          </UFormField>

          <UFormField
            :name="`products.${index}.totalPrice`"
            label="Total"
            class="w-full min-w-0"
            required
          >
            <UInputNumber
              v-model="product.totalPrice"
              class="w-full"
              locale="id-ID"
              :format-options="{
                style: 'currency',
                currency: 'IDR',
                currencyDisplay: 'narrowSymbol',
              }"
              :decrement="false"
              :increment="false"
              disabled
            />
          </UFormField>

          <div class="flex justify-end sm:col-span-2 lg:col-span-1 lg:justify-center">
            <UButton
              icon="i-lucide-trash-2"
              color="error"
              variant="ghost"
              :disabled="state.products.length === 1"
              @click="removeItem(index)"
            />
          </div>
        </div>

        <UButton
          icon="i-lucide-plus"
          color="neutral"
          variant="subtle"
          size="sm"
          label="Tambah produk"
          @click="addItem"
        />
      </div>

      <USeparator />

      <p>Ringkasan Harga</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="priceSubtotal"
          label="Sub Total"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.priceSummary.subTotal"
            class="w-full"
            locale="id-ID"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
            disabled
          />
        </UFormField>

        <UFormField
          name="pricePpn"
          label="PPn"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.priceSummary.ppn"
            class="w-full"
            locale="id-ID"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
            disabled
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="pricePrePaid"
          label="Terbayar"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.priceSummary.prePaid"
            class="w-full"
            locale="id-ID"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
          />
        </UFormField>

        <UFormField
          name="priceDiscount"
          label="Diskon"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.priceSummary.discount"
            class="w-full"
            locale="id-ID"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="priceSummary.shrinkageTolerancePercent"
          label="Toleransi Susut (%)"
          class="w-full min-w-0"
        >
          <UInputNumber
            v-model="state.priceSummary.shrinkageTolerancePercent"
            class="w-full"
            locale="id-ID"
            :min="0"
            :step="0.001"
            :format-options="{
              style: 'percent',
              minimumFractionDigits: 1,
            }"
          />
        </UFormField>

        <UFormField
          name="priceSummary.actualShrinkageLiter"
          label="Susut Aktual (Liter)"
          class="w-full min-w-0"
        >
          <UInputNumber
            v-model="state.priceSummary.actualShrinkageLiter"
            class="w-full"
            locale="id-ID"
            :min="0"
            :step="1"
            :format-options="{
              maximumFractionDigits: 2,
            }"
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="priceSummary.shrinkageClaimPrice"
          label="Harga Klaim Susut / Liter"
          class="w-full min-w-0"
        >
          <UInputNumber
            v-model="state.priceSummary.shrinkageClaimPrice"
            class="w-full"
            locale="id-ID"
            :min="0"
            :step="100"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
          />
        </UFormField>

        <UFormField
          name="priceSummary.shrinkageAmount"
          label="Potongan Susut"
          class="w-full min-w-0"
        >
          <UInputNumber
            v-model="state.priceSummary.shrinkageAmount"
            class="w-full"
            locale="id-ID"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
            disabled
          />
        </UFormField>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="priceGrandTotal"
          label="Total Keseluruhan"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.priceSummary.grandTotal"
            class="w-full"
            locale="id-ID"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
            }"
            :decrement="false"
            :increment="false"
            disabled
          />
        </UFormField>

        <UFormField
          name="priceSpellNumber"
          label="Jumlah Terbilang"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.priceSummary.spellNumber"
            class="w-full"
            type="text"
            disabled
          />
        </UFormField>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-2 pt-4">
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
