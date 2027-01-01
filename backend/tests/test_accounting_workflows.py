from starlette.testclient import TestClient


def _account_balances(client: TestClient) -> dict[str, float]:
    accounts = client.get("/api/v1/accounting/accounts").json()
    balances: dict[str, float] = {}
    for acc in accounts:
        detail = client.get(f"/api/v1/accounting/accounts/{acc['id']}/detail").json()
        balances[acc["code"]] = detail["balance"]
    return balances


# ── PO Supplier (2 tahap) ──────────────────────────────────────

def test_po_supplier_two_stage_accounting(client: TestClient, seeded_db):
    supp_id = client.get("/api/v1/suppliers").json()[0]["id"]

    # Tahap 1: Pembuatan PO Supplier -> Persediaan BBM & Hutang Usaha bertambah, Kas belum berubah
    create_resp = client.post("/api/v1/purchase-orders", json={
        "po_number": "PO-SUP/TEST/001",
        "type": "supplier",
        "supplier_id": supp_id,
        "date": "2026-08-01",
        "total": 50_000_000,
    })
    assert create_resp.status_code == 201
    po = create_resp.json()

    balances = _account_balances(client)
    assert balances["1-1300"] == 50_000_000
    assert balances["2-1000"] == 50_000_000
    assert balances.get("1-1000", 0) == 0

    summary = client.get("/api/v1/accounting/summary").json()
    assert summary["cash_balance"] == 0

    # Update nominal sebelum rilis dana -> sinkronisasi jurnal hutang
    upd_resp = client.put(f"/api/v1/purchase-orders/{po['id']}", json={"total": 55_000_000})
    assert upd_resp.status_code == 200
    balances = _account_balances(client)
    assert balances["1-1300"] == 55_000_000
    assert balances["2-1000"] == 55_000_000

    # Tahap 2: Rilis dana -> Hutang Usaha lunas, Kas berkurang
    rilis_resp = client.post(f"/api/v1/purchase-orders/{po['id']}/rilis-dana")
    assert rilis_resp.status_code == 200
    assert rilis_resp.json()["status_rilis_dana"] is True

    balances = _account_balances(client)
    assert balances["2-1000"] == 0
    assert balances["1-1000"] == -55_000_000

    summary = client.get("/api/v1/accounting/summary").json()
    assert summary["cash_balance"] == -55_000_000

    # Rilis dana kedua kali harus ditolak dan tidak menggandakan jurnal
    dup_resp = client.post(f"/api/v1/purchase-orders/{po['id']}/rilis-dana")
    assert dup_resp.status_code == 400
    assert _account_balances(client)["1-1000"] == -55_000_000

    # Hapus PO Supplier -> jurnal otomatis ikut terhapus
    del_resp = client.delete(f"/api/v1/purchase-orders/{po['id']}")
    assert del_resp.status_code == 200
    balances = _account_balances(client)
    assert balances["1-1300"] == 0
    assert balances["2-1000"] == 0
    assert balances["1-1000"] == 0


def test_po_customer_does_not_create_hutang_or_kas(client: TestClient, seeded_db):
    cust_id = client.get("/api/v1/customers").json()[0]["id"]
    resp = client.post("/api/v1/purchase-orders", json={
        "po_number": "PO-CUST/TEST/001",
        "type": "customer",
        "customer_id": cust_id,
        "total": 40_000_000,
    })
    assert resp.status_code == 201
    assert _account_balances(client) == {}


# ── PO Transportir + Lunas Ongkir DO (2 tahap) ─────────────────

def test_po_transportir_and_lunas_ongkir_two_stage_accounting(client: TestClient, seeded_db):
    cust_id = client.get("/api/v1/customers").json()[0]["id"]

    # Tahap 1: Buat PO Transportir -> Beban Transportasi & Hutang Usaha bertambah
    pt_resp = client.post("/api/v1/po-transportir", json={
        "po_number": "301/PO-TRANS/TEST/2026",
        "date": "2026-08-02",
        "pic_person": "Bpk Bambang",
        "receiver": "PT Armada Kaltim Sejahtera",
        "total": 4_440_000,
        "status": "created",
        "customer_id": cust_id,
        "details": {
            "products": [
                {"name": "Solar", "qty": 8000, "ratePrice": 500, "totalPrice": 4_000_000,
                 "loadingDate": "2026-08-02", "unloadingDate": "2026-08-03"}
            ]
        },
    })
    assert pt_resp.status_code == 201
    pt = pt_resp.json()

    balances = _account_balances(client)
    assert balances["5-1010"] == 4_440_000
    assert balances["2-1000"] == 4_440_000
    assert balances.get("1-1000", 0) == 0

    # Buat DO -> ready-order -> selesai-dikirim -> lunas-ongkir
    do_resp = client.post("/api/v1/delivery-orders", json={
        "do_number": "301/DO/TEST/2026",
        "id_po_transportir": pt["id"],
        "details": {"selectedProducts": [{"name": "Solar", "qty": 8000}]},
    })
    assert do_resp.status_code == 201
    do_id = do_resp.json()["id"]

    assert client.post(f"/api/v1/delivery-orders/{do_id}/ready-order").status_code == 200
    assert client.post(f"/api/v1/delivery-orders/{do_id}/selesai-dikirim").status_code == 200

    # Tahap 2: Lunas ongkir -> Hutang Usaha lunas, Kas berkurang
    lunas_resp = client.post(f"/api/v1/delivery-orders/{do_id}/lunas-ongkir")
    assert lunas_resp.status_code == 200

    balances = _account_balances(client)
    assert balances["2-1000"] == 0
    assert balances["1-1000"] == -4_440_000
    assert balances["5-1010"] == 4_440_000


def test_po_transportir_multi_do_partial_lunas_ongkir(client: TestClient, seeded_db):
    cust_id = client.get("/api/v1/customers").json()[0]["id"]
    pt_resp = client.post("/api/v1/po-transportir", json={
        "po_number": "302/PO-TRANS/TEST/2026",
        "date": "2026-08-03",
        "receiver": "PT Armada Kaltim Sejahtera",
        "total": 3_330_000,
        "status": "created",
        "customer_id": cust_id,
        "details": {
            "products": [
                {"name": "Solar A", "qty": 2000, "ratePrice": 500, "totalPrice": 1_000_000},
                {"name": "Solar B", "qty": 4000, "ratePrice": 500, "totalPrice": 2_000_000},
            ]
        },
    })
    assert pt_resp.status_code == 201
    pt_id = pt_resp.json()["id"]

    do1_id = client.post("/api/v1/delivery-orders", json={
        "do_number": "302A/DO/TEST/2026",
        "id_po_transportir": pt_id,
        "details": {"selectedProducts": [{"name": "Solar A", "qty": 2000}]},
    }).json()["id"]
    do2_id = client.post("/api/v1/delivery-orders", json={
        "do_number": "302B/DO/TEST/2026",
        "id_po_transportir": pt_id,
        "details": {"selectedProducts": [{"name": "Solar B", "qty": 4000}]},
    }).json()["id"]

    for do_id in (do1_id, do2_id):
        assert client.post(f"/api/v1/delivery-orders/{do_id}/ready-order").status_code == 200
        assert client.post(f"/api/v1/delivery-orders/{do_id}/selesai-dikirim").status_code == 200

    assert client.post(f"/api/v1/delivery-orders/{do1_id}/lunas-ongkir").status_code == 200
    assert _account_balances(client)["1-1000"] == -1_110_000
    assert _account_balances(client)["2-1000"] == 2_220_000

    assert client.post(f"/api/v1/delivery-orders/{do2_id}/lunas-ongkir").status_code == 200
    assert _account_balances(client)["1-1000"] == -3_330_000
    assert _account_balances(client)["2-1000"] == 0


# ── Invoice + Pelunasan Tagihan Finance (2 tahap) ──────────────

def test_invoice_two_stage_accounting(client: TestClient, seeded_db):
    cust_id = client.get("/api/v1/customers").json()[0]["id"]

    # Tahap 1: Buat Invoice unpaid -> Piutang Usaha & Pendapatan bertambah, Kas 0
    inv_resp = client.post("/api/v1/invoices", json={
        "invoice_number": "INV/TEST/2026/001",
        "customer_id": cust_id,
        "terms_day": 30,
        "grand_total": 75_000_000,
        "invoice_status": "unpaid",
    })
    assert inv_resp.status_code == 201
    inv_id = inv_resp.json()["id"]

    balances = _account_balances(client)
    assert balances["1-1200"] == 75_000_000
    assert balances["4-1000"] == 75_000_000
    assert balances.get("1-1000", 0) == 0

    # Tahap 2: Pelunasan tagihan -> Kas bertambah, Piutang berkurang
    pay_resp = client.put(f"/api/v1/invoices/{inv_id}", json={"invoice_status": "paid"})
    assert pay_resp.status_code == 200

    balances = _account_balances(client)
    assert balances["1-1000"] == 75_000_000
    assert balances["1-1200"] == 0
    assert balances["4-1000"] == 75_000_000

    # Update ulang saat sudah paid tidak boleh menggandakan jurnal kas
    reput_resp = client.put(f"/api/v1/invoices/{inv_id}", json={"invoice_status": "paid", "terms_day": 45})
    assert reput_resp.status_code == 200
    assert _account_balances(client)["1-1000"] == 75_000_000

    # Kembalikan ke unpaid -> jurnal pelunasan dibatalkan
    revert_resp = client.put(f"/api/v1/invoices/{inv_id}", json={"invoice_status": "unpaid"})
    assert revert_resp.status_code == 200
    balances = _account_balances(client)
    assert balances["1-1000"] == 0
    assert balances["1-1200"] == 75_000_000

    # Hapus invoice -> semua jurnal terkait ikut terhapus
    assert client.delete(f"/api/v1/invoices/{inv_id}").status_code == 200
    balances = _account_balances(client)
    assert balances["1-1000"] == 0
    assert balances["1-1200"] == 0
    assert balances["4-1000"] == 0


def test_invoice_created_already_paid(client: TestClient, seeded_db):
    cust_id = client.get("/api/v1/customers").json()[0]["id"]
    inv_resp = client.post("/api/v1/invoices", json={
        "invoice_number": "INV/TEST/2026/002",
        "customer_id": cust_id,
        "terms_day": 0,
        "grand_total": 25_000_000,
        "invoice_status": "paid",
    })
    assert inv_resp.status_code == 201

    balances = _account_balances(client)
    assert balances["1-1000"] == 25_000_000
    assert balances["1-1200"] == 0
    assert balances["4-1000"] == 25_000_000


# ── End-to-End Cashflow & Trial Balance ────────────────────────

def test_combined_workflows_balance_and_cashflow(client: TestClient, seeded_db):
    cust_id = client.get("/api/v1/customers").json()[0]["id"]
    supp_id = client.get("/api/v1/suppliers").json()[0]["id"]

    # 1. Invoice 75jt -> lunas (+75jt kas)
    inv_id = client.post("/api/v1/invoices", json={
        "invoice_number": "INV/E2E/001",
        "customer_id": cust_id,
        "grand_total": 75_000_000,
        "invoice_status": "unpaid",
    }).json()["id"]
    assert client.put(f"/api/v1/invoices/{inv_id}", json={"invoice_status": "paid"}).status_code == 200

    # 2. PO Supplier 50jt -> rilis dana (-50jt kas)
    po_sup_id = client.post("/api/v1/purchase-orders", json={
        "po_number": "PO-SUP/E2E/001",
        "type": "supplier",
        "supplier_id": supp_id,
        "date": "2026-08-10",
        "total": 50_000_000,
    }).json()["id"]
    assert client.post(f"/api/v1/purchase-orders/{po_sup_id}/rilis-dana").status_code == 200

    # 3. PO Transportir 4.44jt -> DO -> lunas ongkir (-4.44jt kas)
    pt_id = client.post("/api/v1/po-transportir", json={
        "po_number": "PT/E2E/001",
        "date": "2026-08-10",
        "receiver": "PT Armada",
        "total": 4_440_000,
        "customer_id": cust_id,
    }).json()["id"]
    do_id = client.post("/api/v1/delivery-orders", json={
        "do_number": "DO/E2E/001",
        "id_po_transportir": pt_id,
    }).json()["id"]
    assert client.post(f"/api/v1/delivery-orders/{do_id}/ready-order").status_code == 200
    assert client.post(f"/api/v1/delivery-orders/{do_id}/selesai-dikirim").status_code == 200
    assert client.post(f"/api/v1/delivery-orders/{do_id}/lunas-ongkir").status_code == 200

    expected_cash = 75_000_000 - 50_000_000 - 4_440_000

    summary = client.get("/api/v1/accounting/summary").json()
    assert summary["cash_balance"] == expected_cash

    cashflow = client.get("/api/v1/accounting/cashflow").json()
    assert cashflow["net_cashflow"] == expected_cash
    assert cashflow["closing_balance"] - cashflow["opening_balance"] == expected_cash

    trial = client.get("/api/v1/accounting/trial-balance").json()
    assert round(trial["total_debit"], 2) == round(trial["total_credit"], 2)
