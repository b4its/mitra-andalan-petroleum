<script setup lang="ts">
import type { StepperItem } from "@nuxt/ui";
import type {
  OfferingLetterPost,
  Customer,
  OfferingLetterDetails,
} from "~/types/marketing";
import type {
  MarketingOLDetailsState,
  MarketingOLFooterState,
  MarketingOLHeaderState,
} from "~/types/schemas";
import { useOfferingLetterPdf } from "~/composables/useOfferingLetterPdf";

const { user } = useAuth();
const { get, post, del } = useApi();
const toast = useToast();
const previewOpen = ref(false);
const loading = ref(false);
const { buildOfferingLetterPdf } = useOfferingLetterPdf();

interface CustomerOption {
  id: string;
  name: string;
  npwp: string | null;
  address: string;
  phone: string;
  email: string;
}

const { data: customerList, pending } = await useAsyncData<CustomerOption[]>(
  "customers",
  async () => {
    const res = await get<Customer[]>("/customers");
    return res.map(
      (receiver: Customer): CustomerOption => ({
        id: receiver.id,
        name: receiver.name,
        npwp: receiver.npwp,
        address: receiver.address,
        phone: receiver.phone,
        email: receiver.email,
      }),
    );
  },
  { default: () => [] },
);

const { data: userProfile } = await useAsyncData(
  "ol-create-profile-caption",
  async () => {
    if (!user.value?.id) return null;
    return get<{ signature_caption?: string | null }>(
      `/profiles/${user.value.id}`,
    );
  },
  { default: () => null, server: false, watch: [user] },
);

const receivers = computed(() =>
  customerList.value.map((receiver) => {
    return {
      label: receiver.name,
      value: receiver.id,
      npwp: receiver.npwp,
      address: receiver.address,
    };
  }),
);

const items: StepperItem[] = [
  { title: "Kop Surat Penawaran", slot: "letterHeader" },
  { title: "Rincian Penawaran", slot: "letterOfferDetails" },
  { title: "Penutup Surat Penawaran", slot: "letterFooter" },
];

const letterHeader = reactive<MarketingOLHeaderState>({
  location: "",
  date: "2026-08-11",
  offeringLetterNumber: "722/MAP/II-06/26",
  regarding: "Surat Penawaran Harga Bahan Bakar Minyak Bio Diesel",
  receiver: "",
});

const letterOfferDetails = reactive<MarketingOLDetailsState>({
  supplyPoint: "Terminal Bahan Bakar Minyak (TBBM) Palaran",
  qualityAssurance: "Sesuai dengan spesifikasi SK Dirjen Migas",
  custodyTransfer:
    "Flowmeter terkalibrasi oleh instansi berwenang di TBBM Palaran",
  unloadingProcedure: "Jarum Tera/Sounding Tanki Truck di lokasi penerima",
  volumeUnit: "Liter Observed",
  volumeTolerance: 0.005,
  paymentMethod: "kredit",
  cashMethod: undefined,
  paymentTerm: "15-30",
  latePenalty: 0.01,
  servicePattern: "Franco Penerima",
  personInCharge: {
    name: user.value?.name || "Pengguna",
    phoneNumber: "",
  },
  paymentAddress: {
    bankName: "BCA - Samarinda",
    accountNumber: "123456789",
    accountName: "PT. Mitra Andalan Petroleum",
  },
  fuelPrices: {
    logisticInformation: "Truk Tangki",
    productName: "Bio Diesel",
    hppPrice: 17450,
    basePrice: 17950,
    totalPrice: 0,
    sellingPrice: {
      ppkb: 0,
      oat: 0,
      ppn: 0,
      pph: 0,
    },
    percentageNum: {
      oat: 0.01,
      ppkb: 0.005,
      ppn: 0.11,
      pph: 0,
    },
  },
  informasiTambahan: [
    "Harga dapat berubah mengikuti harga keekonomian Pertamina",
  ],
});

const letterFooter = reactive<MarketingOLFooterState>({
  purchaseOrderDeadline: "1 - 14",
  offeror: {
    name: user.value?.name || "Pengguna",
    digitalSignature: false,
  },
  companyInformation: {
    address: "",
    phoneNumber: "0541-2832313",
    email: "cs@map.co.id",
  },
});

watch(
  user,
  (u) => {
    if (u?.name) {
      if (
        !letterOfferDetails.personInCharge.name ||
        letterOfferDetails.personInCharge.name === "Pengguna"
      ) {
        letterOfferDetails.personInCharge.name = u.name;
      }
      if (
        !letterFooter.offeror.name ||
        letterFooter.offeror.name === "Pengguna"
      ) {
        letterFooter.offeror.name = u.name;
      }
    }
  },
  { immediate: true },
);

const stepper = useTemplateRef("stepper");

function previousNavigation() {
  stepper.value?.prev();
}

function onHeaderSubmit() {
  stepper.value?.next();
}

function onDetailsSubmit() {
  stepper.value?.next();
}

async function buildPreviewPdf() {
  const details = {
    ...letterHeader,
    ...letterOfferDetails,
    ...letterFooter,
  };
  const customerName =
    customerList.value.find((c) => c.id === letterHeader.receiver)?.name ||
    letterFooter.companyInformation?.email ||
    "";
  return await buildOfferingLetterPdf(
    details as unknown as OfferingLetterDetails,
    customerName,
    {
      signatureCaption:
        userProfile.value?.signature_caption || letterFooter.offeror.name,
    },
  );
}

async function onFooterSubmit() {
  if (loading.value) return;
  loading.value = true;
  let createdId: string | null = null;
  try {
    const res = await post<{ id: string }, OfferingLetterPost>(
      "/offering-letters",
      {
        customer_id: letterHeader.receiver,
        date: letterHeader.date,
        location: letterHeader.location,
        offering_letter_number: letterHeader.offeringLetterNumber,
        regarding: letterHeader.regarding,
        receiver: letterHeader.receiver,
        status: "created",
        transport_price: letterOfferDetails.fuelPrices.sellingPrice.oat ?? 0,
        fuel_total_price: letterOfferDetails.fuelPrices.totalPrice,
        created_by: user.value?.id ?? null,
        details: {
          ...letterHeader,
          ...letterOfferDetails,
          ...letterFooter,
        },
      },
    );
    createdId = res.id;

    toast.add({
      title: "Sukses",
      icon: "i-lucide-check-circle",
      description: "Data Penawaran berhasil dibuat",
      color: "success",
    });

    await navigateTo(`/marketing/detail/surat-penawaran-${res.id}`);
  } catch (e: unknown) {
    if (createdId) {
      await del(`/offering-letters/${createdId}`).catch(() => undefined);
    }
    toast.add({
      title: "Gagal",
      description: e instanceof Error ? e.message : String(e),
      color: "error",
    });
  } finally {
    loading.value = false;
  }
}

definePageMeta({ layout: "marketing" });
</script>

<template>
  <div v-if="pending" class="space-y-4 py-4">
    <div v-for="i in 3" :key="i" class="space-y-2">
      <USkeleton class="h-4 w-32 rounded" />
      <USkeleton class="h-10 w-full rounded-lg" />
    </div>
  </div>
  <UStepper
    v-else
    ref="stepper"
    disabled
    :items="items"
    class="w-full min-w-0"
    :ui="{ header: 'overflow-x-auto pb-2' }"
  >
    <template #letterHeader>
      <MarketingOLHeaderForm
        v-model="letterHeader"
        :receivers="receivers"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onHeaderSubmit"
      />
    </template>

    <template #letterOfferDetails>
      <MarketingOLDetailsForm
        v-model="letterOfferDetails"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @submit="onDetailsSubmit"
      />
    </template>

    <template #letterFooter>
      <MarketingOLFooterForm
        v-model="letterFooter"
        v-model:location="letterHeader.location"
        :has-previous="stepper?.hasPrev"
        @previous="previousNavigation"
        @preview="previewOpen = true"
        @submit="onFooterSubmit"
      />
    </template>
  </UStepper>

  <DocumentPreviewModal
    :open="previewOpen"
    title="Preview Surat Penawaran"
    :build-pdf="buildPreviewPdf"
    @close="previewOpen = false"
  />
</template>
