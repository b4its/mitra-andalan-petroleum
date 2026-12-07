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
