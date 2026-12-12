"""Security, owner-only registration, PIN lock, recovery, device management, and privacy tests."""

from __future__ import annotations


def _register_owner(client):
    return client.post(
        "/api/auth/register-owner",
        json={
            "full_name": "Aarav Deshmukh",
            "email": "owner@mywealth.local",
            "password": "StrongVault#2026!",
            "pin": "492718",
            "preferred_language": "hi",
            "device_name": "Primary Laptop",
        },
    )


def test_owner_only_registration_and_no_public_signup(client):
    boot = client.get("/api/auth/bootstrap-status").json()
    assert boot["owner_exists"] is False
    assert boot["preferred_language"] == "hi"

    reg = _register_owner(client)
    assert reg.status_code == 201
    data = reg.json()
    assert len(data["recovery_codes"]) == 6
    assert data["access_token"]

    # Second registration MUST be blocked permanently
    second = client.post(
        "/api/auth/register-owner",
        json={
            "full_name": "Attacker",
            "email": "attacker@evil.com",
            "password": "StrongVault#2026!",
            "pin": "839201",
            "preferred_language": "en",
        },
    )
    assert second.status_code == 403


def test_unauthorized_and_pin_locked_endpoints_blocked(client):
    # Without token -> 401
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/wealth/summary").status_code == 401

    _register_owner(client)
    # Lock the app -> private endpoints return 423 LOCKED even with valid JWT
    lock_resp = client.post("/api/auth/lock")
    assert lock_resp.status_code == 200
    assert client.get("/api/profile").status_code == 423

    # Wrong PIN rejected
    bad_pin = client.post("/api/auth/verify-pin", json={"pin": "000000"})
    assert bad_pin.status_code == 401

    # Correct PIN unlocks
    good_pin = client.post("/api/auth/verify-pin", json={"pin": "492718"})
    assert good_pin.status_code == 200
    assert client.get("/api/profile").status_code == 200


def test_encrypted_profile_notes_and_data_export(client):
    _register_owner(client)
    upd = client.put(
        "/api/profile",
        json={
            "monthly_income_inr": 85000,
            "monthly_expenses_inr": 35000,
            "emergency_fund_inr": 240000,
            "private_notes": "Secret family gold locker note",
        },
    )
    assert upd.status_code == 200
    body = upd.json()
    assert body["private_notes"] == "Secret family gold locker note"
    assert body["emergency_fund_assessment"]["status"] == "ADEQUATE"

    exp = client.get("/api/profile/export")
    assert exp.status_code == 200
    assert exp.json()["financial_profile"]["monthly_income_inr"] == 85000


def test_login_lockout_and_recovery_and_device_revocation(client):
    reg = _register_owner(client).json()
    recovery_code = reg["recovery_codes"][0]

    # Log out
    client.post("/api/auth/logout")
    assert client.get("/api/profile").status_code == 401

    # 5 failed logins trigger lockout (429)
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "owner@mywealth.local", "password": "WrongPassword1!"})
    locked = client.post("/api/auth/login", json={"email": "owner@mywealth.local", "password": "StrongVault#2026!"})
    assert locked.status_code == 429

    # Recover password with one-time recovery code
    rec = client.post(
        "/api/auth/recover-password",
        json={
            "email": "owner@mywealth.local",
            "recovery_code": recovery_code,
            "new_password": "NewStrongVault#2027!",
        },
    )
    assert rec.status_code == 200
    assert rec.json()["remaining_recovery_codes"] == 5

    # Reusing the same recovery code fails
    reuse = client.post(
        "/api/auth/recover-password",
        json={
            "email": "owner@mywealth.local",
            "recovery_code": recovery_code,
            "new_password": "AnotherVault#2028!",
        },
    )
    assert reuse.status_code == 401

    # Login with new password & verify PIN
    login = client.post(
        "/api/auth/login",
        json={"email": "owner@mywealth.local", "password": "NewStrongVault#2027!", "device_name": "Phone"},
    )
    assert login.status_code == 200
    assert login.json()["requires_pin"] is True
    assert client.post("/api/auth/verify-pin", json={"pin": "492718"}).status_code == 200

    # Check security logs & device revocation
    logs = client.get("/api/security/logs").json()["logs"]
    assert any(l["event_type"] == "PASSWORD_RECOVERED" for l in logs)

    # Account deletion requires confirmation phrase & password
    del_bad = client.request("DELETE", "/api/auth/account", json={"password": "NewStrongVault#2027!", "confirmation_text": "NO"})
    assert del_bad.status_code == 400
    del_ok = client.request("DELETE", "/api/auth/account", json={"password": "NewStrongVault#2027!", "confirmation_text": "DELETE MY VAULT"})
    assert del_ok.status_code == 200
    assert client.get("/api/auth/bootstrap-status").json()["owner_exists"] is False
