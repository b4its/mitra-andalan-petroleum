import { describe, it, expect } from 'vitest'
import {
  addCustomerSchema,
  profileSchema,
  passwordSchema,
  marketingOLHeaderSchema,
  marketingOLDetailsSchema,
  marketingOLFooterSchema,
  marketingPODetailsSchema,
  marketingPOAdditionalSchema,
  operationsDOFooterSchema,
  operationsPOTransportFooterSchema,
  financeInvoiceProductsSchema,
  financeInvoiceFooterSchema
} from '~/types/schemas'

describe('addCustomerSchema', () => {
  it('accepts valid data', () => {
    const result = addCustomerSchema.safeParse({
      name: 'PT ABC',
      email: 'abc@email.com'
    })
    expect(result.success).toBe(true)
  })

  it('rejects short name', () => {
    const result = addCustomerSchema.safeParse({
      name: 'A',
      email: 'a@b.com'
    })
    expect(result.success).toBe(false)
  })

  it('rejects invalid email', () => {
    const result = addCustomerSchema.safeParse({
      name: 'Test',
      email: 'not-an-email'
    })
    expect(result.success).toBe(false)
  })
})

describe('profileSchema', () => {
  it('accepts valid profile', () => {
    const result = profileSchema.safeParse({
      name: 'John Doe',
      email: 'john@email.com',
      username: 'johndoe'
    })
    expect(result.success).toBe(true)
  })

  it('accepts with optional avatar and bio', () => {
    const result = profileSchema.safeParse({
      name: 'John',
      email: 'john@email.com',
      username: 'john',
      avatar: 'https://example.com/avatar.jpg',
      bio: 'Hello world'
    })
    expect(result.success).toBe(true)
  })

  it('rejects missing email', () => {
    const result = profileSchema.safeParse({
      name: 'John',
      username: 'john'
    })
    expect(result.success).toBe(false)
  })
})

describe('passwordSchema', () => {
  it('accepts valid passwords', () => {
    const result = passwordSchema.safeParse({
      current: '12345678',
      new: 'abcdefgh'
    })
    expect(result.success).toBe(true)
  })

  it('rejects short current password', () => {
    const result = passwordSchema.safeParse({
      current: '123',
      new: 'abcdefgh'
    })
    expect(result.success).toBe(false)
  })

  it('rejects short new password', () => {
    const result = passwordSchema.safeParse({
      current: '12345678',
      new: 'abc'
    })
    expect(result.success).toBe(false)
  })
})

describe('marketingOLHeaderSchema', () => {
  it('accepts valid OL header', () => {
    const result = marketingOLHeaderSchema.safeParse({
      location: 'Samarinda',
      date: '2026-06-01',
      offeringLetterNumber: '001/OL/VI/2026',
      regarding: 'Penawaran BBM Solar',
      receiver: 'PT Surya Tambang Energi'
    })
    expect(result.success).toBe(true)
  })

  it('rejects short location', () => {
    const result = marketingOLHeaderSchema.safeParse({
      location: 'J',
      date: '2026-06-01',
      offeringLetterNumber: '001',
      regarding: 'Test',
      receiver: 'Test'
    })
    expect(result.success).toBe(false)
  })

  it('rejects invalid date', () => {
    const result = marketingOLHeaderSchema.safeParse({
      location: 'Samarinda',
      date: 'not-a-date',
      offeringLetterNumber: '001',
      regarding: 'Test',
      receiver: 'Test'
    })
    expect(result.success).toBe(false)
  })

  it('rejects empty required fields (offeringLetterNumber, regarding, receiver)', () => {
    const result = marketingOLHeaderSchema.safeParse({
      location: '',
      date: '2026-06-01',
      offeringLetterNumber: '   ',
      regarding: '',
      receiver: ''
    })
    expect(result.success).toBe(false)
    if (!result.success) {
      const paths = result.error.issues.map(i => i.path.join('.'))
      expect(paths).toContain('offeringLetterNumber')
      expect(paths).toContain('regarding')
      expect(paths).toContain('receiver')
    }
  })
})

describe('marketingOLDetailsSchema & marketingOLFooterSchema required alerts', () => {
  const validDetails = {
    supplyPoint: 'Terminal BBM Balikpapan',
    qualityAssurance: 'Sesuai spesifikasi Pertamina',
    custodyTransfer: 'Flow meter',
    unloadingProcedure: 'Truk tangki',
    volumeUnit: 'LITER',
    volumeTolerance: 0.005,
    paymentMethod: 'kredit' as const,
    cashMethod: undefined,
    paymentTerm: '15-30',
    latePenalty: 0.01,
    servicePattern: 'Pengiriman truk tangki',
    personInCharge: { name: 'Nico Pratama', phoneNumber: '08123456789' },
    paymentAddress: { bankName: 'BCA', accountNumber: '123456', accountName: 'PT MAP' },
    fuelPrices: {
      logisticInformation: 'Truk Tangki',
      productName: 'Bio Diesel',
      hppPrice: 17450,
      basePrice: 17950,
      totalPrice: 20000,
      sellingPrice: { ppkb: 100, oat: 180, ppn: 1975, pph: 0 },
      percentageNum: { ppkb: 0.005, oat: 0.01, ppn: 0.11, pph: 0 }
    }
  }

  it('accepts valid OL details with 15-30 paymentTerm', () => {
    expect(marketingOLDetailsSchema.safeParse(validDetails).success).toBe(true)
  })

  it('rejects empty required OL details fields and missing cashMethod when paymentMethod is cash', () => {
    const result = marketingOLDetailsSchema.safeParse({
      ...validDetails,
      supplyPoint: '',
      paymentMethod: 'cash',
      cashMethod: undefined,
      paymentTerm: '',
      personInCharge: { name: '', phoneNumber: '' }
    })
    expect(result.success).toBe(false)
    if (!result.success) {
      const paths = result.error.issues.map(i => i.path.join('.'))
      expect(paths).toContain('supplyPoint')
      expect(paths).toContain('cashMethod')
      expect(paths).toContain('paymentTerm')
      expect(paths).toContain('personInCharge.name')
      expect(paths).toContain('personInCharge.phoneNumber')
    }
  })

  it('validates required OL footer fields while keeping digitalSignature optional', () => {
    expect(marketingOLFooterSchema.safeParse({
      purchaseOrderDeadline: '1 - 14',
      offeror: { name: 'Nico Pratama' },
      companyInformation: {
        address: 'Jl. Belatuk Samarinda',
        phoneNumber: '0541-2832313',
        email: 'cs@map.co.id'
      }
    }).success).toBe(true)

    const invalid = marketingOLFooterSchema.safeParse({
      purchaseOrderDeadline: '',
      offeror: { name: '' },
      companyInformation: { address: '', phoneNumber: '', email: '' }
    })
    expect(invalid.success).toBe(false)
    if (!invalid.success) {
      const paths = invalid.error.issues.map(i => i.path.join('.'))
      expect(paths).toContain('purchaseOrderDeadline')
      expect(paths).toContain('offeror.name')
      expect(paths).toContain('companyInformation.address')
      expect(paths).toContain('companyInformation.phoneNumber')
      expect(paths).toContain('companyInformation.email')
    }
  })
})

describe('digital signature option schemas', () => {
  it('marketingPOAdditionalSchema accepts omitted, false, and true digital signature flags', () => {
    const base = {
      termAndCondition: 'Net 30',
      delivery: { distance: 100 },
      forwarder: { trucking: 'Truk Tangki' },
      signed: { createdBy: 'Nico Pratama', approvedBy: 'Ahmad Fauzi' }
    }
    expect(marketingPOAdditionalSchema.safeParse(base).success).toBe(true)
    expect(marketingPOAdditionalSchema.safeParse({
      ...base,
      signed: {
        ...base.signed,
        createdByDigitalSignature: false,
        approvedByDigitalSignature: false
      }
    }).success).toBe(true)
    expect(marketingPOAdditionalSchema.safeParse({
      ...base,
      signed: {
        ...base.signed,
        createdByDigitalSignature: true,
        approvedByDigitalSignature: true
      }
    }).success).toBe(true)
  })

  it('operationsDOFooterSchema accepts omitted, false, and true digital signature flags', () => {
    const base = {
      companyCoordinator: 'Bambang Nugroho',
      distributionAdmin: 'Rina Marlina',
      receiver: 'Dedi Kurniawan',
      driver: 'Supriyanto'
    }
    expect(operationsDOFooterSchema.safeParse(base).success).toBe(true)
    expect(operationsDOFooterSchema.safeParse({
      ...base,
      companyCoordinatorDigitalSignature: false,
      distributionAdminDigitalSignature: false
    }).success).toBe(true)
    expect(operationsDOFooterSchema.safeParse({
      ...base,
      companyCoordinatorDigitalSignature: true,
      distributionAdminDigitalSignature: true
    }).success).toBe(true)
  })

  it('financeInvoiceFooterSchema accepts omitted, false, and true digital signature flag', () => {
    const base = {
      termsAndCondition: [{ term: 'Transfer BCA' }],
      paymentInformation: {
        bankName: 'BCA',
        accountNumber: '123456',
        accountName: 'PT MAP'
      },
      signature: {
        companyName: 'PT. Mitra Andalan Petroleum',
        createdBy: 'Alea Rahmawati'
      }
    }
    expect(financeInvoiceFooterSchema.safeParse(base).success).toBe(true)
    expect(financeInvoiceFooterSchema.safeParse({
      ...base,
      signature: { ...base.signature, digitalSignature: false }
    }).success).toBe(true)
    expect(financeInvoiceFooterSchema.safeParse({
      ...base,
      signature: { ...base.signature, digitalSignature: true }
    }).success).toBe(true)
  })

  it('marketingOLFooterSchema accepts omitted, false, and true digitalSignature flag', () => {
    const base = {
      purchaseOrderDeadline: '1 - 14',
      offeror: { name: 'Nico Pratama' },
      companyInformation: {
        address: 'Jl. Belatuk Samarinda',
        phoneNumber: '0541-2832313',
        email: 'cs@map.co.id'
      }
    }
    expect(marketingOLFooterSchema.safeParse(base).success).toBe(true)
    expect(marketingOLFooterSchema.safeParse({
      ...base,
      offeror: { ...base.offeror, digitalSignature: false }
    }).success).toBe(true)
    const withQr = marketingOLFooterSchema.safeParse({
      ...base,
      offeror: { ...base.offeror, digitalSignature: true }
    })
    expect(withQr.success).toBe(true)
    if (withQr.success) {
      expect(withQr.data.offeror.digitalSignature).toBe(true)
    }
  })

  it('operationsPOTransportFooterSchema accepts omitted, false, and true digitalSignature flag', () => {
    const base = {
      loadingInformation: 'Masbro, Pendingin, Kutai Kartanegara',
      discharge: 'Site MHU - Kutai Kartanegara',
      termsOfPayment: '30 Hari kerja',
      shrinkageTolerance: '0.3%',
      contactPerson: {
        companyName: 'PT. Mitra Andalan Petroleum',
        customerName: 'PT. Surya Tambang Energi',
        companyContactPerson: [{ name: 'Nico Pratama', phoneNumber: '0812 3456 7890' }]
      },
      offeror: { name: 'Nico Pratama' }
    }
    expect(operationsPOTransportFooterSchema.safeParse(base).success).toBe(true)
    expect(operationsPOTransportFooterSchema.safeParse({
      ...base,
      offeror: { ...base.offeror, digitalSignature: false }
    }).success).toBe(true)
    const withQr = operationsPOTransportFooterSchema.safeParse({
      ...base,
      offeror: { ...base.offeror, digitalSignature: true }
    })
    expect(withQr.success).toBe(true)
    if (withQr.success) {
      expect(withQr.data.offeror.digitalSignature).toBe(true)
    }
  })
})

describe('marketingPODetailsSchema offering letter PBBKB integration', () => {
  const baseDetails = {
    po: {
      date: '2026-08-11',
      number: '0543/PO/MAP/I/05/26'
    },
    vat: 0.11,
    paymentAddress: {
      bankName: 'BCA - Samarinda',
      accountNumber: '123456789',
      accountName: 'PT. Mitra Andalan Petroleum'
    },
    products: [
      {
        name: 'Bio Diesel',
        qty: 10000,
        unit: 'LITER',
        price: 17950,
        totalPrice: 179500000,
        ppkb: 900,
        pph: 0,
        ppn: 0
      }
    ],
    totalProductsPrice: 179500000
  }

  it('accepts undefined selectedOfferingLetter', () => {
    const result = marketingPODetailsSchema.safeParse({
      ...baseDetails,
      selectedOfferingLetter: undefined
    })
    expect(result.success).toBe(true)
  })

  it('preserves selectedOfferingLetter properties including ppkb and id', () => {
    const result = marketingPODetailsSchema.safeParse({
      ...baseDetails,
      selectedOfferingLetter: {
        id: 'ol-1',
        offeringLetterNumber: '722/MAP/II-06/26',
        customerName: 'PT. Surya Tambang Energi',
        ppkb: 900
      }
    })
    expect(result.success).toBe(true)
    if (result.success) {
      expect(result.data.selectedOfferingLetter?.id).toBe('ol-1')
      expect(result.data.selectedOfferingLetter?.ppkb).toBe(900)
    }
  })
})

describe('financeInvoiceProductsSchema shrinkage tolerance', () => {
  const baseProducts = {
    products: [
      {
        qty: 10000,
        unit: 'Liter',
        name: 'Solar Industri (B35)',
        price: 18000,
        totalPrice: 180000000
      }
    ],
    priceSummary: {
      subTotal: 180000000,
      prePaid: 0,
      discount: 0,
      ppn: 19800000,
      grandTotal: 199800000,
      spellNumber: 'Seratus Sembilan Puluh Sembilan Juta Delapan Ratus Ribu'
    }
  }

  it('accepts omitted shrinkage fields for backward compatibility', () => {
    expect(financeInvoiceProductsSchema.safeParse(baseProducts).success).toBe(true)
  })

  it('preserves shrinkage tolerance, actual liter, claim price, and shrinkage amount', () => {
    const result = financeInvoiceProductsSchema.safeParse({
      ...baseProducts,
      priceSummary: {
        ...baseProducts.priceSummary,
        shrinkageTolerancePercent: 0.003,
        actualShrinkageLiter: 50,
        shrinkageClaimPrice: 25000,
        shrinkageAmount: 500000,
        grandTotal: 199300000
      }
    })
    expect(result.success).toBe(true)
    if (result.success) {
      expect(result.data.priceSummary.shrinkageTolerancePercent).toBe(0.003)
      expect(result.data.priceSummary.actualShrinkageLiter).toBe(50)
      expect(result.data.priceSummary.shrinkageClaimPrice).toBe(25000)
      expect(result.data.priceSummary.shrinkageAmount).toBe(500000)
    }
  })

  it('rejects negative actualShrinkageLiter or shrinkageClaimPrice', () => {
    const negLiter = financeInvoiceProductsSchema.safeParse({
      ...baseProducts,
      priceSummary: {
        ...baseProducts.priceSummary,
        actualShrinkageLiter: -5
      }
    })
    expect(negLiter.success).toBe(false)
  })
})
