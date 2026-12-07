<script setup lang="ts">
import type { FormErrorEvent, FormSubmitEvent } from "@nuxt/ui";
import {
  marketingOLDetailsSchema,
  type MarketingOLDetailsState,
} from "~/types/schemas";

const emit = defineEmits<{
  submit: [];
  previous: [];
}>();

const state = defineModel<MarketingOLDetailsState>({ required: true });
const toast = useToast();
const showValidationAlert = ref(false);

const paymentTermOptions = [
  { label: "15-30", value: "15-30" },
  { label: "30-45", value: "30-45" },
  { label: "45-60", value: "45-60" },
  { label: "60-75", value: "60-75" },
  { label: "75-90", value: "75-90" },
];

const calculatePpkbPercent = computed(() => {
  return (
    state.value.fuelPrices.basePrice * state.value.fuelPrices.percentageNum.ppkb
  );
});

const calculateOatPercent = computed(() => {
  return (
    state.value.fuelPrices.basePrice * state.value.fuelPrices.percentageNum.oat
  );
});

const calculatePpnPercent = computed(() => {
  return (
    state.value.fuelPrices.basePrice * state.value.fuelPrices.percentageNum.ppn
  );
});

const calculatePphPercent = computed(() => {
  return (
    state.value.fuelPrices.basePrice *
    (state.value.fuelPrices.percentageNum.pph || 0)
  );
});

const totalFuelPrices = computed(() => {
  return (
    calculatePpkbPercent.value +
    calculateOatPercent.value +
    calculatePpnPercent.value +
    calculatePphPercent.value +
    state.value.fuelPrices.basePrice
  );
});

watch(
  [
    calculatePpkbPercent,
    calculateOatPercent,
    calculatePpnPercent,
    calculatePphPercent,
    totalFuelPrices,
  ],
  ([ppkb, oat, ppn, pph, total]) => {
    state.value.fuelPrices.sellingPrice.ppkb = ppkb;
    state.value.fuelPrices.sellingPrice.oat = oat;
    state.value.fuelPrices.sellingPrice.ppn = ppn;
    state.value.fuelPrices.sellingPrice.pph = pph;
    state.value.fuelPrices.totalPrice = total;
  },
  { immediate: true },
);

function previous() {
  emit("previous");
}

function addInformasiTambahan() {
  if (!state.value.informasiTambahan) {
    state.value.informasiTambahan = [];
  }
  state.value.informasiTambahan.push("");
}

function removeInformasiTambahan(index: number) {
  state.value.informasiTambahan?.splice(index, 1);
}

function onFormError(event: FormErrorEvent) {
  showValidationAlert.value = true;
  toast.add({
    title: "Data Wajib Belum Lengkap",
    description: `Mohon lengkapi ${event.errors.length} kolom wajib pada Rincian Penawaran sebelum melanjutkan.`,
    color: "error",
    icon: "i-lucide-circle-alert",
  });
}

function onSubmit(_event: FormSubmitEvent<MarketingOLDetailsState>) {
  showValidationAlert.value = false;
  emit("submit");
}
</script>

<template>
  <UForm
    id="letter-details"
    v-slot="{ errors }"
    :schema="marketingOLDetailsSchema"
    :state="state"
    :ui="{ base: 'w-full max-w-2xl mx-auto mt-4 sm:mt-8' }"
    @submit="onSubmit"
    @error="onFormError"
  >
    <UPageCard variant="soft">
      <UFormField name="supplyPoint" label="Supply Point" required>
        <UInput
          v-model="state.supplyPoint"
          type="text"
          autocomplete="off"
          placeholder="PT. XYZ"
          class="w-full"
        />
      </UFormField>

      <UFormField name="qualityAssurance" label="Jaminan Kualitas" required>
        <UInput
          v-model="state.qualityAssurance"
          type="text"
          autocomplete="off"
          placeholder="PT. XYZ"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <UFormField name="custodyTransfer" label="Custody Transfer" required>
        <UInput
          v-model="state.custodyTransfer"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <UFormField name="unloadingProcedure" label="Prosedur Bongkar" required>
        <UInput
          v-model="state.unloadingProcedure"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="volumeUnit"
          label="Satuan Volume"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.volumeUnit"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="volumeTolerance"
          label="Toleransi Volume"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.volumeTolerance"
            :ui="{
              root: 'w-full',
            }"
            orientation="vertical"
            :step="0.005"
            :format-options="{
              style: 'percent',
              minimumFractionDigits: 1,
            }"
          />
        </UFormField>
      </div>

      <USeparator />

      <UFormField name="paymentMethod" label="Metode Pembayaran" required>
        <USelect
          v-model="state.paymentMethod"
          :items="[
            { label: 'Tunai', value: 'cash' },
            { label: 'Kredit', value: 'kredit' },
          ]"
          value-key="value"
          placeholder="Pilih metode pembayaran"
          class="w-full"
        />
      </UFormField>

      <UFormField
        v-if="state.paymentMethod === 'cash'"
        name="cashMethod"
        label="Jenis Cash"
        required
      >
        <USelect
          v-model="state.cashMethod"
          :items="[
            {
              label: 'Tunai Sebelum Pengiriman (CBD)',
              value: 'cash_before_delivery',
            },
            {
              label: 'Tunai Setelah Pengiriman (CAD)',
              value: 'cash_after_delivery',
            },
          ]"
          value-key="value"
          placeholder="Pilih jenis cash"
          class="w-full"
        />
      </UFormField>

      <UFormField
        name="paymentTerm"
        :label="
          state.paymentMethod === 'cash'
            ? 'Term Pembayaran (Cash)'
            : 'Term Pembayaran (Kredit)'
        "
        required
      >
        <USelect
          v-model="state.paymentTerm"
          :items="paymentTermOptions"
          value-key="value"
          placeholder="Pilih periode tenggat pembayaran"
          class="w-full"
        />
      </UFormField>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="latePenalty"
          label="Penalty Keterlambatan"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.latePenalty"
            :ui="{
              root: 'w-full',
            }"
            orientation="vertical"
            :step="0.01"
            :format-options="{
              style: 'percent',
            }"
          />
        </UFormField>

        <UFormField
          name="servicePattern"
          label="Pola Pelayanan"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.servicePattern"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Penanggung Jawab</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="personInCharge.name"
          label="Nama"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.personInCharge.name"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="personInCharge.phoneNumber"
          label="Nomor Telepon"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.personInCharge.phoneNumber"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <USeparator />

      <p>Rekening Pembayaran</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="paymentAddress.bankName"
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
          name="paymentAddress.accountNumber"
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

      <UFormField
        name="paymentAddress.accountName"
        label="Nama Rekening"
        required
      >
        <UInput
          v-model="state.paymentAddress.accountName"
          type="text"
          autocomplete="off"
          class="w-full"
        />
      </UFormField>

      <USeparator />

      <p>Harga Bahan Bakar Minyak</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="fuelPrices.logisticInformation"
          label="Informasi Logistik"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.fuelPrices.logisticInformation"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>

        <UFormField
          name="fuelPrices.productName"
          label="Produk"
          class="w-full min-w-0"
          required
        >
          <UInput
            v-model="state.fuelPrices.productName"
            type="text"
            autocomplete="off"
            class="w-full"
          />
        </UFormField>
      </div>

      <UFormField name="fuelPrices.hppPrice" label="HPP" required>
        <UInputNumber
          v-model="state.fuelPrices.hppPrice"
          :ui="{
            root: 'w-full',
          }"
          :increment="false"
          :decrement="false"
          :format-options="{
            style: 'currency',
            currency: 'IDR',
            currencyDisplay: 'narrowSymbol',
            currencySign: 'standard',
          }"
        />
      </UFormField>

      <UFormField
        name="fuelPrices.basePrice"
        label="Harga Dasar Solar"
        required
      >
        <UInputNumber
          v-model="state.fuelPrices.basePrice"
          :ui="{
            root: 'w-full',
          }"
          :increment="false"
          :decrement="false"
          :format-options="{
            style: 'currency',
            currency: 'IDR',
            currencyDisplay: 'narrowSymbol',
            currencySign: 'standard',
          }"
        />
      </UFormField>

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="fuelPrices.percentageNum.ppkb"
          label="Persentase PBBKB"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.fuelPrices.percentageNum.ppkb"
            :ui="{
              root: 'w-full',
            }"
            orientation="vertical"
            :step="0.001"
            :format-options="{
              style: 'percent',
              minimumFractionDigits: 1,
            }"
          />
        </UFormField>

        <UFormField
          name="fuelPrices.percentageNum.oat"
          label="Persentase OAT"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            v-model="state.fuelPrices.percentageNum.oat"
            :ui="{
              root: 'w-full',
            }"
            orientation="vertical"
            :step="0.001"
            :format-options="{
              style: 'percent',
              minimumFractionDigits: 1,
            }"
          />
        </UFormField>
      </div>

      <UFormField
        name="fuelPrices.percentageNum.ppn"
        label="Persentase PPN"
        required
      >
        <UInputNumber
          v-model="state.fuelPrices.percentageNum.ppn"
          :ui="{
            root: 'w-full',
          }"
          orientation="vertical"
          :step="0.001"
          :format-options="{
            style: 'percent',
            minimumFractionDigits: 1,
          }"
        />
      </UFormField>

      <UFormField
        name="fuelPrices.percentageNum.pph"
        label="Persentase PPH"
        description="Kosongkan (0) jika tidak ada PPH — kalkulasi tetap seperti biasa"
      >
        <UInputNumber
          v-model="state.fuelPrices.percentageNum.pph"
          :ui="{
            root: 'w-full',
          }"
          orientation="vertical"
          :step="0.001"
          :format-options="{
            style: 'percent',
            minimumFractionDigits: 1,
          }"
        />
      </UFormField>

      <USeparator />

      <div class="grid grid-cols-1 sm:grid-cols-2 w-full gap-4">
        <UFormField
          name="ppkb"
          label="PBBKB"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            :ui="{
              root: 'w-full',
            }"
            :model-value="calculatePpkbPercent"
            :increment="false"
            :decrement="false"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
              currencySign: 'standard',
            }"
            disabled
          />
        </UFormField>

        <UFormField
          name="oat"
          label="OAT"
          class="w-full min-w-0"
          required
        >
          <UInputNumber
            :ui="{
              root: 'w-full',
            }"
            :model-value="calculateOatPercent"
            :increment="false"
            :decrement="false"
            :format-options="{
              style: 'currency',
              currency: 'IDR',
              currencyDisplay: 'narrowSymbol',
              currencySign: 'standard',
            }"
            disabled
          />
        </UFormField>
      </div>

      <UFormField
        name="ppn"
        label="PPN"
        description="Harga Jual & Ongkos Angkut"
        required
      >
        <UInputNumber
          :ui="{
            root: 'w-full',
          }"
          :model-value="calculatePpnPercent"
          :increment="false"
          :decrement="false"
          :format-options="{
            style: 'currency',
            currency: 'IDR',
            currencyDisplay: 'narrowSymbol',
            currencySign: 'standard',
          }"
          disabled
        />
      </UFormField>

      <UFormField
        name="pph"
        label="PPH"
        description="Kosong jika tidak ada PPH"
      >
        <UInputNumber
          :ui="{
            root: 'w-full',
          }"
          :model-value="calculatePphPercent"
          :increment="false"
          :decrement="false"
          :format-options="{
            style: 'currency',
            currency: 'IDR',
            currencyDisplay: 'narrowSymbol',
            currencySign: 'standard',
          }"
          disabled
        />
      </UFormField>

      <UFormField name="total" label="Total">
        <UInputNumber
          :ui="{
            root: 'w-full',
          }"
          :model-value="totalFuelPrices"
          :increment="false"
          :decrement="false"
          :format-options="{
            style: 'currency',
            currency: 'IDR',
            currencyDisplay: 'narrowSymbol',
            currencySign: 'standard',
          }"
          disabled
        />
      </UFormField>

      <USeparator />

      <div class="space-y-3">
        <p>Informasi Tambahan</p>

        <div
          v-for="(item, index) in state.informasiTambahan || []"
          :key="`informasi-${index}`"
          class="flex items-end gap-2"
        >
          <UFormField
            :name="`informasiTambahan.${index}`"
            label="Keterangan"
            class="w-full min-w-0"
          >
            <UInput
              v-model="state.informasiTambahan![index]"
              placeholder="Informasi tambahan 1"
              class="w-full"
            />
          </UFormField>

          <UButton
            icon="i-lucide-trash-2"
            color="error"
            variant="ghost"
            @click="removeInformasiTambahan(index)"
          />
        </div>

        <UButton
          icon="i-lucide-plus"
          color="neutral"
          variant="subtle"
          size="sm"
          label="Tambah Informasi"
          @click="addInformasiTambahan"
        />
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

        <UButton type="submit" trailing-icon="i-lucide-arrow-right">
          Selanjutnya
        </UButton>
      </div>
    </UPageCard>
  </UForm>
</template>
