import * as z from 'zod'

export const addCustomerSchema = z.object({
  name: z.string().min(2, 'Too short'),
  email: z.email('Email tidak valid')
})

export type AddCustomerState = z.infer<typeof addCustomerSchema>

export const profileSchema = z.object({
  name: z.string().min(2, 'Too short'),
  email: z.email('Email tidak valid'),
  username: z.string().min(2, 'Too short'),
  avatar: z.string().optional(),
  bio: z.string().optional()
})

export type ProfileState = z.infer<typeof profileSchema>

export const passwordSchema = z.object({
  current: z.string().min(8, 'Minimal 8 karakter'),
  new: z.string().min(8, 'Minimal 8 karakter')
})

export type PasswordState = z.infer<typeof passwordSchema>

export const marketingPOCustomerSchema = z.object({
  selectedOfferingLetter: z.object(),
  poDocument: z.file().optional(),
  purchaseOrderNumber: z.string().min(1),
  total: z.number().min(1),
  poReceivedDate: z.string()
})

export type MarketingPOCustomerState = z.infer<
  typeof marketingPOCustomerSchema
>

export const operationsDOSchema = z.object({
  deliveryOrderNumber: z.string(),
  doDocument: z.file().optional(),
  shrinkageTolerancePercent: z.number().min(0, 'Min 0%').optional(),
  actualShrinkageLiter: z.number().min(0, 'Min 0 Liter').optional(),
  shrinkageClaimPrice: z.number().min(0, 'Min 0').optional(),
  shrinkageAmount: z.number().optional(),
  volumeReceivedByCustomer: z.number().min(0, 'Min 0 Liter').optional(),
  volumeBilledByCustomer: z.number().min(0, 'Min 0 Liter').optional(),
  volumePaidToTransport: z.number().min(0, 'Min 0 Liter').optional()
})

export type OperationsDOState = z.infer<typeof operationsDOSchema>

export const marketingOLHeaderSchema = z.object({
  location: z.string().min(2, 'Lokasi minimal 2 karakter').or(z.literal('')),
  date: z.iso.date('Tanggal dibuat wajib diisi'),
  offeringLetterNumber: z.string().trim().min(1, 'Nomor surat wajib diisi'),
  regarding: z.string().trim().min(1, 'Perihal surat wajib diisi'),
  receiver: z.string().trim().min(1, 'Yang Terhormat (Customer) wajib dipilih')
})

export type MarketingOLHeaderState = z.infer<typeof marketingOLHeaderSchema>

export const marketingOLDetailsSchema = z
  .object({
    supplyPoint: z.string().trim().min(1, 'Supply Point wajib diisi'),
    qualityAssurance: z.string().trim().min(1, 'Jaminan Kualitas wajib diisi'),
    custodyTransfer: z.string().trim().min(1, 'Custody Transfer wajib diisi'),
    unloadingProcedure: z
      .string()
      .trim()
      .min(1, 'Prosedur Bongkar wajib diisi'),
    volumeUnit: z.string().trim().min(1, 'Satuan Volume wajib diisi'),
    volumeTolerance: z
      .number({ error: 'Toleransi Volume wajib diisi' })
      .min(0, 'Toleransi Volume minimal 0%'),
    paymentMethod: z.enum(['cash', 'kredit'], {
      error: 'Metode Pembayaran wajib dipilih'
    }),
    cashMethod: z
      .enum(['cash_before_delivery', 'cash_after_delivery'])
      .optional(),
    paymentTerm: z.string().trim().min(1, 'Term Pembayaran wajib dipilih'),
    latePenalty: z
      .number({ error: 'Penalty Keterlambatan wajib diisi' })
      .min(0.01, 'Penalty Keterlambatan minimal 1%'),
    servicePattern: z.string().trim().min(1, 'Pola Pelayanan wajib diisi'),
    personInCharge: z.object({
      name: z.string().trim().min(1, 'Nama Penanggung Jawab wajib diisi'),
      phoneNumber: z
        .string()
        .trim()
        .min(1, 'Nomor Telepon Penanggung Jawab wajib diisi')
    }),
    paymentAddress: z.object({
      bankName: z.string().trim().min(1, 'Nama Bank wajib diisi'),
      accountNumber: z.string().trim().min(1, 'Nomor Rekening wajib diisi'),
      accountName: z.string().trim().min(1, 'Nama Rekening wajib diisi')
    }),
    fuelPrices: z.object({
      logisticInformation: z
        .string()
        .trim()
        .min(1, 'Informasi Logistik wajib diisi'),
      productName: z.string().trim().min(1, 'Produk wajib diisi'),
      hppPrice: z.number({ error: 'HPP wajib diisi' }).min(0, 'HPP minimal 0'),
      basePrice: z
        .number({ error: 'Harga Dasar Solar wajib diisi' })
        .min(0, 'Harga Dasar Solar minimal 0'),
      totalPrice: z.number(),
      sellingPrice: z.object({
        ppkb: z.number(),
        oat: z.number().nullable(),
        ppn: z.number(),
        pph: z.number().nullable().optional()
      }),
      percentageNum: z.object({
        ppkb: z
          .number({ error: 'Persentase PBBKB wajib diisi' })
          .min(0, 'Persentase PBBKB minimal 0%'),
        oat: z
          .number({ error: 'Persentase OAT wajib diisi' })
          .min(0, 'Persentase OAT minimal 0%'),
        ppn: z
          .number({ error: 'Persentase PPN wajib diisi' })
          .min(0, 'Persentase PPN minimal 0%'),
        pph: z.number().optional()
      })
    }),
    informasiTambahan: z.array(z.string()).optional()
  })
  .superRefine((val, ctx) => {
    if (val.paymentMethod === 'cash' && !val.cashMethod) {
      ctx.addIssue({
        code: 'custom',
        path: ['cashMethod'],
        message: 'Jenis Cash wajib dipilih'
      })
    }
  })

export type MarketingOLDetailsState = z.infer<typeof marketingOLDetailsSchema>

export const marketingOLFooterSchema = z.object({
  purchaseOrderDeadline: z
    .string()
    .trim()
    .min(1, 'Tenggat Purchase Order wajib diisi'),
  offeror: z.object({
    name: z
      .string()
      .trim()
      .min(1, 'Hormat Kami (Nama Penandatangan) wajib diisi'),
    digitalSignature: z.boolean().optional()
  }),
  companyInformation: z.object({
    address: z.string().trim().min(1, 'Alamat Perusahaan wajib diisi'),
    phoneNumber: z
      .string()
      .trim()
      .min(1, 'Nomor Telepon Perusahaan wajib diisi'),
    email: z
      .string()
      .trim()
      .min(1, 'Alamat Email Perusahaan wajib diisi')
      .pipe(z.email('Format Alamat Email tidak valid'))
  })
})

export type MarketingOLFooterState = z.infer<typeof marketingOLFooterSchema>

export const marketingPOCompanySchema = z.object({
  companyInformation: z.object({
    name: z.string(),
    address: z.string(),
    npwp: z.string(),
    contactPerson: z.string(),
    email: z.email()
  })
})

export type MarketingPOCompanyState = z.infer<typeof marketingPOCompanySchema>

export const marketingPOAssociateSchema = z.object({
  receiver: z.object({
    id: z.string(),
    name: z.string(),
    address: z.string().optional(),
    npwp: z.string().optional(),
    contactPerson: z.string().optional(),
    email: z.email().optional()
  })
})

export type MarketingPOAssociateState = z.infer<
  typeof marketingPOAssociateSchema
>

export const marketingPODetailsSchema = z.object({
  po: z.object({
    date: z.iso.date(),
    number: z.string().min(1, 'Wajib diisi')
  }),
  vat: z.number(),
  paymentAddress: z.object({
    bankName: z.string(),
    accountNumber: z.string(),
    accountName: z.string()
  }),
  selectedOfferingLetter: z
    .object({
      id: z.string().optional(),
      offeringLetterNumber: z.string().optional(),
      customerName: z.string().nullable().optional(),
      customerId: z.string().nullable().optional(),
      fuelTotalPrice: z.number().optional(),
      transportPrice: z.number().optional(),
      ppkb: z.number().optional(),
      pph: z.number().optional(),
      ppn: z.number().optional(),
      dateCreated: z.string().optional(),
      dateChanged: z.string().optional(),
      status: z.string().optional()
    })
    .optional(),
  products: z
    .array(
      z.object({
        name: z.string().min(1, 'Wajib diisi'),
        qty: z.number().min(1, 'Min 1'),
        unit: z.string().min(1, 'Wajib diisi'),
        price: z.number().min(0, 'Min 0'),
        totalPrice: z.number(),
        ppkb: z.number().optional(),
        pph: z.number().optional(),
        ppn: z.number().optional()
      })
    )
    .min(1, 'Tambahkan minimal 1 produk'),
  totalProductsPrice: z.number()
})

export type MarketingPODetailsState = z.infer<typeof marketingPODetailsSchema>

export const marketingPOAdditionalSchema = z.object({
  termAndCondition: z.string(),
  delivery: z.object({
    loadingTerminal: z.string().optional(),
    loadingDate: z.iso.date().optional(),
    picOperationMap: z.string().optional(),
    distance: z.number()
  }),
  details: z.string().optional(),
  forwarder: z.object({
    trucking: z.string()
  }),
  signed: z.object({
    createdBy: z.string(),
    approvedBy: z.string(),
    createdByDigitalSignature: z.boolean().optional(),
    approvedByDigitalSignature: z.boolean().optional()
  })
})

export type MarketingPOAdditionalState = z.infer<
  typeof marketingPOAdditionalSchema
>

// Operations Delivery Order
export const operationsDOHeaderSchema = z.object({
  companyInformation: z.object({
    name: z.string(),
    nameSub: z.string().optional(),
    address: z.string(),
    phoneNumber: z.string()
  }),
  doInformation: z.object({
    doNumber: z.string(),
    doDateCreated: z.iso.date(),
    poCustomerNumber: z.object(),
    soNumber: z.string().optional()
  })
})
export const operationsDOReceiverSchema = z.object({
  customerName: z.string(),
  customerId: z.string(),
  customerAddress: z.string(),
  receiverInformation: z.object({
    name: z.string().optional(),
    phoneNumber: z.string().optional()
  }),
  receiverDateReceived: z.iso.date()
})
export const operationsDOTransportSchema = z.object({
  transportName: z.string(),
  transportId: z.string().optional(),
  transportAddress: z.string(),
  driverInformation: z.object({
    name: z.string().optional(),
    phoneNumber: z.string().optional()
  }),
  helperName: z.string().optional(),
  transportDateReceived: z.iso.date()
})
export const operationsDODetailsTransportSchema = z.object({
  dueDate: z.iso.date().optional(),
  // Banyak item produk yang dipilih untuk diantar (dari PO Transportir)
  products: z
    .array(
      z.object({
        name: z.string().optional(),
        qty: z.coerce.number().optional(),
        selected: z.boolean().optional(),
        delivered: z.boolean().optional(),
        delivered_at: z.string().optional()
      })
    )
    .optional(),
  productInformation: z.object({
    name: z.string().optional(),
    qty: z.coerce.number().optional(),
    temperature: z.coerce.number().optional(),
    topSeal: z.string().optional(),
    bottomSeal: z.string().optional()
  }),
  transportInformation: z.object({
    transportType: z.string().optional(),
    transportNumber: z.string().optional(),
    startKm: z.coerce.number().optional(),
    endKm: z.coerce.number().optional(),
    sgMeter: z.coerce.number().optional(),
    // isWaterFree: z.boolean().optional(), // need to discuss
    timeInformation: z.object({
      departureTime: z.string().optional(),
      arrivalTime: z.string().optional(),
      unloadingTime: z.string().optional(),
      depotArrivalTime: z.string().optional()
    })
  }),
  total: z.coerce.number()
})
export const operationsDOAdditionalSchema = z.object({
  notes: z.array(
    z.object({
      note: z.string().optional()
    })
  ),
  t2Depot: z.coerce.number().optional(),
  t2Unloading: z.coerce.number().optional(),
  indexSensitivity: z.coerce.number().optional(),
  fuelReceived: z.coerce.number().optional()
})
export const operationsDOFooterSchema = z.object({
  companyCoordinator: z.string(),
  companyCoordinatorDigitalSignature: z.boolean().optional(),
  distributionAdmin: z.string(),
  distributionAdminDigitalSignature: z.boolean().optional(),
  receiver: z.string().optional(),
  driver: z.string().optional()
})

export type OperationsDOHeaderState = z.infer<typeof operationsDOHeaderSchema>
export type OperationsDOReceiverState = z.infer<
  typeof operationsDOReceiverSchema
>
export type OperationsDOTransportState = z.infer<
  typeof operationsDOTransportSchema
>
export type OperationsDODetailsTransportState = z.infer<
  typeof operationsDODetailsTransportSchema
>
export type OperationsDOAdditionalState = z.infer<
  typeof operationsDOAdditionalSchema
>
export type OperationsDOFooterState = z.infer<typeof operationsDOFooterSchema>

// Finance Invoice
export const financeInvoiceHeaderSchema = z.object({
  companyInformation: z.object({
    name: z.string(),
    nameSub: z.string().optional(),
    address: z.string(),
    phoneNumber: z.string(),
    email: z.email()
  }),
  billToInformation: z.string(),
  deliveryPointInformation: z.string()
})

export const financeInvoiceDetailsSchema = z.object({
  invoiceInformation: z.object({
    invoiceNumber: z.string(),
    invoiceDate: z.iso.date(),
    terms: z.number(),
    invoiceDueDate: z.iso.date()
  }),
  customerPurchaseInformation: z.object({
    deliveryOrderNumberData: z.array(z.string()),
    customerPurchaseOrderNumber: z.object(),
    taxInvoiceNumber: z.string()
  })
})
export const financeInvoiceProductsSchema = z.object({
  products: z
    .array(
      z.object({
        qty: z.number().min(1, 'Min 1'),
        unit: z.string().min(1, 'Wajib diisi'),
        name: z.string().min(1, 'Wajib diisi'),
        price: z.number().min(0, 'Min 0'),
        totalPrice: z.number()
      })
    )
    .min(1, 'Tambahkan minimal 1 produk'),
  priceSummary: z.object({
    subTotal: z.number(),
    prePaid: z.number().optional(),
    discount: z.number().optional(),
    ppn: z.number(),
    grandTotal: z.number(),
    spellNumber: z.string()
  })
})
export const financeInvoiceFooterSchema = z.object({
  termsAndCondition: z.array(
    z.object({
      term: z.string()
    })
  ),
  paymentInformation: z.object({
    bankName: z.string(),
    accountNumber: z.string(),
    accountName: z.string()
  }),
  signature: z.object({
    companyName: z.string(),
    createdBy: z.string(),
    digitalSignature: z.boolean().optional()
  })
})

export type FinanceInvoiceHeaderState = z.infer<
  typeof financeInvoiceHeaderSchema
>
export type FinanceInvoiceDetailsState = z.infer<
  typeof financeInvoiceDetailsSchema
>
export type FinanceInvoiceProductsState = z.infer<
  typeof financeInvoiceProductsSchema
>
export type FinanceInvoiceFooterState = z.infer<
  typeof financeInvoiceFooterSchema
>

export const operationsPOTransportHeaderSchema = z.object({
  date: z.iso.date(),
  poTransportNumber: z.string(),
  regarding: z.string(),
  receiver: z.string(),
  picPerson: z.string()
})
export const operationsPOTransportDetailsSchema = z.object({
  products: z
    .array(
      z.object({
        name: z.string().min(1, 'Wajib diisi'),
        qty: z.number().min(1, 'Min 1'),
        ratePrice: z.number().min(0, 'Min 0'),
        totalPrice: z.number(),
        loadingDate: z.iso.date().optional(),
        unloadingDate: z.iso.date().optional()
      })
    )
    .min(1, 'Tambahkan minimal 1 produk'),
  priceSummary: z.object({
    subTotal: z.number(),
    ppn: z.number(),
    grandTotal: z.number()
  }),
  percentageNum: z.object({
    ppn: z.number()
  })
})
export const operationsPOTransportFooterSchema = z.object({
  loadingInformation: z.string(),
  discharge: z.string(),
  termsOfPayment: z.string(),
  shrinkageTolerance: z.string(),
  contactPerson: z.object({
    companyName: z.string(),
    customerName: z.string(),
    companyContactPerson: z
      .array(
        z.object({
          name: z.string(),
          phoneNumber: z.string()
        })
      )
      .optional(),
    customerContactPerson: z
      .array(
        z.object({
          name: z.string(),
          phoneNumber: z.string()
        })
      )
      .optional()
  }),
  offeror: z.object({
    name: z.string().trim().min(1, 'Hormat Kami wajib diisi'),
    digitalSignature: z.boolean().optional()
  })
})

export type OperationsPOTransportHeaderState = z.infer<
  typeof operationsPOTransportHeaderSchema
>
export type OperationsPOTransportDetailsState = z.infer<
  typeof operationsPOTransportDetailsSchema
>
export type OperationsPOTransportFooterState = z.infer<
  typeof operationsPOTransportFooterSchema
>
