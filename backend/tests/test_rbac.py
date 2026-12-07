from starlette.testclient import TestClient


def _admin_headers(ids: dict) -> dict[str, str]:
    return {
        "x-user-id": ids["user_id"],
        "x-user-name": "Ahmad Fauzi",
        "x-user-role": "admin",
    }


def _create_user_and_login(client: TestClient, name: str, email: str, role: str) -> dict:
    resp = client.post(
        "/api/v1/profiles",
        json={"name": name, "email": email, "password": "password123", "role": role},
    )
    assert resp.status_code == 201
    login_resp = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert login_resp.status_code == 200
    return login_resp.json()


def test_rbac_admin_endpoints_reject_unauthenticated_and_non_admin(client: TestClient, seeded_db):
    # Without headers -> 401
    assert client.get("/api/v1/rbac/matrix").status_code == 401
    assert client.get("/api/v1/rbac/catalog").status_code == 401
    assert client.put("/api/v1/rbac/roles/finance", json={"permissions": []}).status_code == 401

    # Non-admin (finance) -> 403
    fin = _create_user_and_login(client, "Fin User", "fin-rbac@mapetroleum.co.id", "finance")
    fin_headers = {"x-user-id": fin["id"], "x-user-role": "finance"}
    assert client.get("/api/v1/rbac/matrix", headers=fin_headers).status_code == 403
    assert client.get("/api/v1/rbac/catalog", headers=fin_headers).status_code == 403
    assert client.get("/api/v1/rbac/roles/finance", headers=fin_headers).status_code == 403
    assert client.put(
        "/api/v1/rbac/roles/finance",
        headers=fin_headers,
        json={"permissions": [{"feature_key": "finance.invoices", "action": "view", "allowed": True}]},
    ).status_code == 403
    assert client.post("/api/v1/rbac/roles/finance/reset", headers=fin_headers).status_code == 403
    assert client.put(
        f"/api/v1/rbac/users/{fin['id']}/role",
        headers=fin_headers,
        json={"role": "admin"},
    ).status_code == 403


def test_rbac_spoofed_admin_header_with_non_admin_user_id_rejected(client: TestClient, seeded_db):
    fin = _create_user_and_login(client, "Fin User", "fin-spoof@mapetroleum.co.id", "finance")
    spoof_headers = {"x-user-id": fin["id"], "x-user-role": "admin"}
    resp = client.get("/api/v1/rbac/matrix", headers=spoof_headers)
    assert resp.status_code == 403


def test_rbac_matrix_and_me_for_admin_and_roles(client: TestClient, seeded_db):
    headers = _admin_headers(seeded_db)
    resp = client.get("/api/v1/rbac/matrix", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "catalog" in data
    assert "matrix" in data
    assert set(data["matrix"].keys()) == {"finance", "accounting", "marketing", "operations", "admin"}
    assert data["matrix"]["admin"]["admin.rbac"]["view"] is True
    assert data["matrix"]["finance"]["admin.rbac"]["view"] is False
    assert data["matrix"]["finance"]["finance.invoices"]["create"] is True

    me_resp = client.get("/api/v1/rbac/me", headers=headers)
    assert me_resp.status_code == 200
    assert "admin.rbac" in me_resp.json()["permissions"]


def test_rbac_update_enforces_per_feature_and_cross_role_access(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    fin = _create_user_and_login(client, "Finance User", "fin-enforce@mapetroleum.co.id", "finance")
    fin_h = {"x-user-id": fin["id"], "x-user-name": fin["name"], "x-user-role": "finance"}

    # Initially finance cannot delete customers or create offering letters, but can create invoices
    assert client.post(
        "/api/v1/offering-letters",
        headers=fin_h,
        json={
            "offering_letter_number": "999/OL/VI/2026",
            "customer_id": seeded_db["cust_id"],
            "fuel_total_price": 1000,
            "transport_price": 100,
        },
    ).status_code == 403

    # Admin revokes finance.invoices.create AND grants finance marketing.offering_letters.create + view
    upd = client.put(
        "/api/v1/rbac/roles/finance",
        headers=admin_h,
        json={
            "permissions": [
                {"feature_key": "finance.invoices", "action": "create", "allowed": False},
                {"feature_key": "marketing.offering_letters", "action": "view", "allowed": True},
                {"feature_key": "marketing.offering_letters", "action": "create", "allowed": True},
            ]
        },
    )
    assert upd.status_code == 200
    assert upd.json()["permissions"]["finance.invoices"]["create"] is False
    assert upd.json()["permissions"]["marketing.offering_letters"]["create"] is True

    # Now finance CANNOT create invoice -> 403
    inv_resp = client.post(
        "/api/v1/invoices",
        headers=fin_h,
        json={
            "invoice_number": "INV/2026/VI/999",
            "customer_id": seeded_db["cust_id"],
            "terms_day": 30,
            "grand_total": 10000,
        },
    )
    assert inv_resp.status_code == 403

    # Now finance CAN create offering letter -> 201
    ol_resp = client.post(
        "/api/v1/offering-letters",
        headers=fin_h,
        json={
            "offering_letter_number": "999/OL/VI/2026",
            "customer_id": seeded_db["cust_id"],
            "fuel_total_price": 1000,
            "transport_price": 100,
        },
    )
    assert ol_resp.status_code == 201


def test_rbac_blocks_granting_admin_rbac_to_other_roles(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    resp = client.put(
        "/api/v1/rbac/roles/marketing",
        headers=admin_h,
        json={"permissions": [{"feature_key": "admin.rbac", "action": "view", "allowed": True}]},
    )
    assert resp.status_code == 400

    # Admin role itself is locked
    admin_upd = client.put(
        "/api/v1/rbac/roles/admin",
        headers=admin_h,
        json={"permissions": [{"feature_key": "admin.rbac", "action": "view", "allowed": False}]},
    )
    assert admin_upd.status_code == 400


def test_rbac_reset_and_copy_and_assign_user_role(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    acc = _create_user_and_login(client, "Acc User", "acc-copy@mapetroleum.co.id", "accounting")

    # Modify finance first
    client.put(
        "/api/v1/rbac/roles/finance",
        headers=admin_h,
        json={"permissions": [{"feature_key": "accounting.journals", "action": "view", "allowed": True}]},
    )

    # Copy accounting -> finance
    copy_resp = client.post(
        "/api/v1/rbac/roles/finance/copy",
        headers=admin_h,
        json={"source_role": "accounting"},
    )
    assert copy_resp.status_code == 200
    assert copy_resp.json()["permissions"]["accounting.journals"]["view"] is True
    assert copy_resp.json()["permissions"]["finance.invoices"]["create"] is False

    # Reset finance back to defaults
    reset_resp = client.post("/api/v1/rbac/roles/finance/reset", headers=admin_h)
    assert reset_resp.status_code == 200
    assert reset_resp.json()["permissions"]["finance.invoices"]["create"] is True
    assert reset_resp.json()["permissions"]["accounting.journals"]["view"] is False

    # Assign user role
    role_resp = client.put(
        f"/api/v1/rbac/users/{acc['id']}/role",
        headers=admin_h,
        json={"role": "finance"},
    )
    assert role_resp.status_code == 200
    assert role_resp.json()["role"] == "finance"

    # Cannot demote self/last admin
    self_demote = client.put(
        f"/api/v1/rbac/users/{seeded_db['user_id']}/role",
        headers=admin_h,
        json={"role": "finance"},
    )
    assert self_demote.status_code == 400


def test_self_profile_update_allowed_without_admin_users_perm(client: TestClient, seeded_db):
    mkt = _create_user_and_login(client, "Mkt User", "mkt-self@mapetroleum.co.id", "marketing")
    mkt_h = {"x-user-id": mkt["id"], "x-user-role": "marketing"}

    # Can update own name/caption
    ok = client.put(f"/api/v1/profiles/{mkt['id']}", headers=mkt_h, json={"name": "Mkt Updated"})
    assert ok.status_code == 200
    assert ok.json()["name"] == "Mkt Updated"

    # Cannot escalate own role
    escalate = client.put(f"/api/v1/profiles/{mkt['id']}", headers=mkt_h, json={"role": "admin"})
    assert escalate.status_code == 403


def test_per_user_rbac_isolation_and_allowed_roles_sync(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    fin1 = _create_user_and_login(client, "Finance Satu", "fin1@mapetroleum.co.id", "finance")
    fin2 = _create_user_and_login(client, "Finance Dua", "fin2@mapetroleum.co.id", "finance")
    fin1_h = {"x-user-id": fin1["id"], "x-user-name": fin1["name"], "x-user-role": "finance"}
    fin2_h = {"x-user-id": fin2["id"], "x-user-name": fin2["name"], "x-user-role": "finance"}

    # Grant marketing to fin1 only (omit primary role in request -> backend keeps "finance")
    upd_roles = client.put(
        f"/api/v1/rbac/users/{fin1['id']}/allowed-roles",
        headers=admin_h,
        json={"allowed_roles": ["marketing"]},
    )
    assert upd_roles.status_code == 200
    body = upd_roles.json()
    assert body["allowed_roles"] == ["finance", "marketing"]
    assert body["permissions"]["marketing.offering_letters"]["create"] is True

    # fin1 can create offering letter, fin2 (same primary role!) still gets 403
    ol_payload_1 = {
        "offering_letter_number": "101/OL/VI/2026",
        "customer_id": seeded_db["cust_id"],
        "fuel_total_price": 1000,
        "transport_price": 100,
    }
    ol_payload_2 = {
        "offering_letter_number": "102/OL/VI/2026",
        "customer_id": seeded_db["cust_id"],
        "fuel_total_price": 1000,
        "transport_price": 100,
    }
    assert client.post("/api/v1/offering-letters", headers=fin1_h, json=ol_payload_1).status_code == 201
    assert client.post("/api/v1/offering-letters", headers=fin2_h, json=ol_payload_2).status_code == 403

    # Revoke finance.invoices.create on fin2 only; fin1 keeps invoice create
    upd_fin2 = client.put(
        f"/api/v1/rbac/users/{fin2['id']}/permissions",
        headers=admin_h,
        json={
            "permissions": [
                {"feature_key": "finance.invoices", "action": "create", "allowed": False},
            ]
        },
    )
    assert upd_fin2.status_code == 200
    assert upd_fin2.json()["permissions"]["finance.invoices"]["create"] is False

    inv_payload = {
        "invoice_number": "INV/2026/VI/101",
        "customer_id": seeded_db["cust_id"],
        "terms_day": 30,
        "grand_total": 10000,
    }
    assert client.post("/api/v1/invoices", headers=fin2_h, json=inv_payload).status_code == 403
    assert client.post("/api/v1/invoices", headers=fin1_h, json=inv_payload).status_code == 201

    # Remove marketing from fin1 -> marketing permissions disabled cleanly
    rm_roles = client.put(
        f"/api/v1/rbac/users/{fin1['id']}/allowed-roles",
        headers=admin_h,
        json={"allowed_roles": ["finance"]},
    )
    assert rm_roles.status_code == 200
    assert rm_roles.json()["allowed_roles"] == ["finance"]
    assert rm_roles.json()["permissions"]["marketing.offering_letters"]["create"] is False
    assert client.post("/api/v1/offering-letters", headers=fin1_h, json=ol_payload_2).status_code == 403


def test_rbac_users_list_filters_and_role_counts(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    fin = _create_user_and_login(client, "Budi Santoso", "budi.fin@mapetroleum.co.id", "finance")
    _create_user_and_login(client, "Siti Rahma", "siti.acc@mapetroleum.co.id", "accounting")

    all_resp = client.get("/api/v1/rbac/users", headers=admin_h)
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert "catalog" in all_data
    assert all_data["role_counts"]["all"] == 4
    assert all_data["role_counts"]["admin"] == 1
    assert all_data["role_counts"]["marketing"] == 1
    assert all_data["role_counts"]["finance"] == 1
    assert all_data["role_counts"]["accounting"] == 1
    assert all_data["role_counts"]["operations"] == 0

    fin_resp = client.get("/api/v1/rbac/users?role=finance", headers=admin_h)
    assert fin_resp.status_code == 200
    fin_data = fin_resp.json()
    assert len(fin_data["items"]) == 1
    assert fin_data["items"][0]["id"] == fin["id"]
    assert fin_data["role_counts"]["all"] == 4

    search_resp = client.get("/api/v1/rbac/users?search=SITI.ACC", headers=admin_h)
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert len(search_data["items"]) == 1
    assert search_data["items"][0]["email"] == "siti.acc@mapetroleum.co.id"


def test_rbac_user_detail_reset_copy_and_primary_role_sync(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    fin = _create_user_and_login(client, "Fin Copy", "fin-copy@mapetroleum.co.id", "finance")
    ops = _create_user_and_login(client, "Ops Target", "ops-target@mapetroleum.co.id", "operations")

    # GET /rbac/users/{id}
    detail = client.get(f"/api/v1/rbac/users/{fin['id']}", headers=admin_h)
    assert detail.status_code == 200
    assert detail.json()["user"]["email"] == "fin-copy@mapetroleum.co.id"
    assert detail.json()["allowed_roles"] == ["finance"]
    assert detail.json()["locked"] is False

    # Update allowed_roles + granular permissions atomically
    upd = client.put(
        f"/api/v1/rbac/users/{fin['id']}/permissions",
        headers=admin_h,
        json={
            "allowed_roles": ["finance", "accounting"],
            "permissions": [
                {"feature_key": "accounting.journals", "action": "delete", "allowed": False},
                {"feature_key": "marketing.prices", "action": "view", "allowed": True},
            ],
        },
    )
    assert upd.status_code == 200
    assert upd.json()["allowed_roles"] == ["finance", "accounting"]
    assert upd.json()["permissions"]["accounting.journals"]["view"] is True
    assert upd.json()["permissions"]["accounting.journals"]["delete"] is False
    assert upd.json()["permissions"]["marketing.prices"]["view"] is True

    # Copy fin -> ops (ops retains primary role "operations" plus copied roles & perms)
    copied = client.post(
        f"/api/v1/rbac/users/{ops['id']}/copy",
        headers=admin_h,
        json={"source_user_id": fin["id"]},
    )
    assert copied.status_code == 200
    assert copied.json()["allowed_roles"] == ["operations", "finance", "accounting"]
    assert copied.json()["permissions"]["accounting.journals"]["view"] is True
    assert copied.json()["permissions"]["accounting.journals"]["delete"] is False
    assert copied.json()["permissions"]["marketing.prices"]["view"] is True
    assert copied.json()["permissions"]["admin.rbac"]["view"] is False

    # Copy from admin -> ops: admin.rbac MUST stay False
    copied_admin = client.post(
        f"/api/v1/rbac/users/{ops['id']}/copy",
        headers=admin_h,
        json={"source_user_id": seeded_db["user_id"]},
    )
    assert copied_admin.status_code == 200
    assert copied_admin.json()["permissions"]["admin.rbac"]["view"] is False
    assert copied_admin.json()["permissions"]["admin.rbac"]["update"] is False
    assert copied_admin.json()["permissions"]["master.customers"]["view"] is True

    # Reset ops back to default operations
    reset_resp = client.post(f"/api/v1/rbac/users/{ops['id']}/reset", headers=admin_h)
    assert reset_resp.status_code == 200
    assert reset_resp.json()["allowed_roles"] == ["operations"]
    assert reset_resp.json()["permissions"]["operations.delivery_orders"]["create"] is True
    assert reset_resp.json()["permissions"]["finance.invoices"]["view"] is False
    assert reset_resp.json()["permissions"]["master.customers"]["view"] is False

    # Changing primary role via PUT /rbac/users/{id}/role ensures new role is allowed & enabled
    role_upd = client.put(
        f"/api/v1/rbac/users/{ops['id']}/role",
        headers=admin_h,
        json={"role": "marketing"},
    )
    assert role_upd.status_code == 200
    ops_detail = client.get(f"/api/v1/rbac/users/{ops['id']}", headers=admin_h).json()
    assert "marketing" in ops_detail["allowed_roles"]
    assert ops_detail["allowed_roles"][0] == "marketing"
    assert ops_detail["permissions"]["marketing.offering_letters"]["create"] is True


def test_rbac_per_user_admin_lock_and_admin_only_protection(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    fin = _create_user_and_login(client, "Fin Adminish", "fin-adm@mapetroleum.co.id", "finance")
    fin_h = {"x-user-id": fin["id"], "x-user-name": fin["name"], "x-user-role": "finance"}

    # Primary admin user is locked from per-user edits
    assert client.put(
        f"/api/v1/rbac/users/{seeded_db['user_id']}/allowed-roles",
        headers=admin_h,
        json={"allowed_roles": ["finance"]},
    ).status_code == 400
    assert client.put(
        f"/api/v1/rbac/users/{seeded_db['user_id']}/permissions",
        headers=admin_h,
        json={"permissions": [{"feature_key": "finance.invoices", "action": "view", "allowed": False}]},
    ).status_code == 400
    assert client.post(f"/api/v1/rbac/users/{seeded_db['user_id']}/reset", headers=admin_h).status_code == 400
    assert client.post(
        f"/api/v1/rbac/users/{seeded_db['user_id']}/copy",
        headers=admin_h,
        json={"source_user_id": fin["id"]},
    ).status_code == 400

    # Unknown role in allowed-roles -> 400; admin.rbac=True in permissions -> 400
    assert client.put(
        f"/api/v1/rbac/users/{fin['id']}/allowed-roles",
        headers=admin_h,
        json={"allowed_roles": ["finance", "superadmin"]},
    ).status_code == 400
    assert client.put(
        f"/api/v1/rbac/users/{fin['id']}/permissions",
        headers=admin_h,
        json={"permissions": [{"feature_key": "admin.rbac", "action": "view", "allowed": True}]},
    ).status_code == 400

    # Grant "admin" in allowed_roles to non-admin user
    grant_adm = client.put(
        f"/api/v1/rbac/users/{fin['id']}/allowed-roles",
        headers=admin_h,
        json={"allowed_roles": ["finance", "admin"]},
    )
    assert grant_adm.status_code == 200
    assert grant_adm.json()["allowed_roles"] == ["finance", "admin"]
    assert grant_adm.json()["permissions"]["admin.rbac"]["view"] is False
    assert grant_adm.json()["permissions"]["master.customers"]["view"] is True
    assert grant_adm.json()["permissions"]["admin.activities"]["view"] is True

    # Non-admin with "admin" in allowed_roles STILL cannot access /rbac/*
    assert client.get("/api/v1/rbac/users", headers=fin_h).status_code == 403
    assert client.get("/api/v1/rbac/matrix", headers=fin_h).status_code == 403

    # Non-admin with "admin" in allowed_roles CAN access non-rbac admin/master endpoints
    assert client.get("/api/v1/customers", headers=fin_h).status_code == 200
    assert client.get("/api/v1/companies", headers=fin_h).status_code == 200
    assert client.get("/api/v1/profiles", headers=fin_h).status_code == 200
    assert client.get("/api/v1/activities", headers=fin_h).status_code == 200
    assert client.get("/api/v1/admin/database/export", headers=fin_h).status_code == 200


def test_login_and_rbac_me_and_profiles_filter(client: TestClient, seeded_db):
    admin_h = _admin_headers(seeded_db)
    fin = _create_user_and_login(client, "Dewi Lestari", "dewi.fin@mapetroleum.co.id", "finance")
    client.put(
        f"/api/v1/rbac/users/{fin['id']}/allowed-roles",
        headers=admin_h,
        json={"allowed_roles": ["finance", "operations"]},
    )

    # POST /auth/login reflects per-user allowed_roles and permissions
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "dewi.fin@mapetroleum.co.id", "password": "password123"},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert login_data["allowed_roles"] == ["finance", "operations"]
    assert "operations.delivery_orders" in login_data["permissions"]
    assert "admin.rbac" not in login_data["permissions"]

    # GET /rbac/me with x-user-id returns user_id + per-user allowed_roles & permissions
    fin_h = {"x-user-id": fin["id"], "x-user-role": "finance"}
    me_resp = client.get("/api/v1/rbac/me", headers=fin_h)
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data["user_id"] == fin["id"]
    assert me_data["allowed_roles"] == ["finance", "operations"]
    assert "operations.delivery_orders" in me_data["permissions"]

    # GET /rbac/me header-only fallback (no x-user-id) still works
    hdr_only = client.get("/api/v1/rbac/me", headers={"x-user-role": "finance"})
    assert hdr_only.status_code == 200
    assert hdr_only.json()["user_id"] is None
    assert hdr_only.json()["allowed_roles"] == ["finance"]

    # GET /profiles?role=...&search=...
    prof_role = client.get("/api/v1/profiles?role=finance", headers=admin_h)
    assert prof_role.status_code == 200
    assert [p["email"] for p in prof_role.json()] == ["dewi.fin@mapetroleum.co.id"]

    prof_search = client.get("/api/v1/profiles?search=LESTARI", headers=admin_h)
    assert prof_search.status_code == 200
    assert [p["email"] for p in prof_search.json()] == ["dewi.fin@mapetroleum.co.id"]
