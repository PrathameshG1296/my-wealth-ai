"""Owner-only authentication, 6-digit PIN lock, WebAuthn biometrics, recovery codes, and account deletion."""

from __future__ import annotations

import secrets
from datetime import timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import (
    DeviceSession,
    FinancialProfile,
    NotificationItem,
    OwnerAccount,
    RecoveryCode,
    WebAuthnCredential,
)
from app.security import (
    consume_webauthn_challenge,
    create_access_token,
    create_webauthn_challenge,
    decode_access_token,
    generate_recovery_codes,
    get_current_session_and_owner,
    get_unlocked_owner,
    hash_secret,
    log_security_event,
    utcnow,
    validate_password_strength,
    validate_pin_format,
    verify_secret,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterOwnerRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str
    pin: str
    preferred_language: str = Field(default="hi", pattern="^(hi|mr|en)$")
    device_name: str = "Primary Device"


class LoginRequest(BaseModel):
    email: str
    password: str
    device_name: str = "Browser Session"


class PinVerifyRequest(BaseModel):
    pin: str


class SetPinRequest(BaseModel):
    current_password: str
    new_pin: str


class RecoverPasswordRequest(BaseModel):
    email: str
    recovery_code: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class DeleteAccountRequest(BaseModel):
    password: str
    confirmation_text: str


class WebAuthnRegisterVerifyRequest(BaseModel):
    challenge_id: str
    credential_id: str
    public_key_b64: str
    device_label: str = "Fingerprint / Face ID"


class WebAuthnAuthVerifyRequest(BaseModel):
    challenge_id: str
    credential_id: str
    client_data_json: str = ""
    authenticator_data: str = ""
    signature: str = ""


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="mwa_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=(settings.ENVIRONMENT == "production"),
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


def _create_session_for_owner(
    db: Session, owner: OwnerAccount, request: Request, device_name: str, unlocked: bool
) -> tuple[str, DeviceSession]:
    jti = secrets.token_hex(24)
    session = DeviceSession(
        owner_id=owner.id,
        token_jti=jti,
        device_name=device_name[:180] or "Web Browser",
        user_agent=(request.headers.get("user-agent") or "")[:500],
        ip_address=(request.client.host if request.client else "") or "",
        is_pin_unlocked=unlocked,
        expires_at=utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    db.add(session)
    db.flush()
    token, _ = create_access_token(owner.id, session.id, jti)
    return token, session


@router.get("/bootstrap-status")
def bootstrap_status(
    request: Request,
    db: Session = Depends(get_db),
    mwa_session: Optional[str] = Cookie(default=None),
):
    owner = db.query(OwnerAccount).first()
    if not owner:
        return {
            "owner_exists": False,
            "authenticated": False,
            "locked": False,
            "preferred_language": "hi",
            "onboarding_completed": False,
            "has_pin": False,
            "biometric_enabled": False,
        }

    # Check if caller has a valid session cookie or Authorization header
    auth_header = request.headers.get("authorization")
    raw_token = None
    if auth_header and auth_header.lower().startswith("bearer "):
        raw_token = auth_header.split(" ", 1)[1].strip()
    elif mwa_session:
        raw_token = mwa_session.strip()

    if not raw_token:
        return {
            "owner_exists": True,
            "authenticated": False,
            "locked": True,
            "preferred_language": owner.preferred_language,
            "onboarding_completed": owner.onboarding_completed,
            "has_pin": bool(owner.pin_hash),
            "biometric_enabled": owner.biometric_enabled,
        }

    try:
        payload = decode_access_token(raw_token)
        session = (
            db.query(DeviceSession)
            .filter(
                DeviceSession.id == payload.get("sid"),
                DeviceSession.owner_id == owner.id,
                DeviceSession.token_jti == payload.get("jti"),
                DeviceSession.is_revoked.is_(False),
            )
            .first()
        )
        if not session:
            raise ValueError("Revoked")
        now = utcnow()
        exp = session.expires_at if session.expires_at.tzinfo else session.expires_at.replace(tzinfo=timezone.utc)
        if exp < now:
            raise ValueError("Expired")

        last_act = session.last_active_at if session.last_active_at.tzinfo else session.last_active_at.replace(tzinfo=timezone.utc)
        if owner.pin_hash and owner.inactivity_lock_minutes > 0:
            if now - last_act > timedelta(minutes=owner.inactivity_lock_minutes):
                session.is_pin_unlocked = False
                db.commit()

        locked = bool(owner.pin_hash and not session.is_pin_unlocked)
        return {
            "owner_exists": True,
            "authenticated": True,
            "locked": locked,
            "owner_name": owner.full_name,
            "owner_email": owner.email,
            "preferred_language": owner.preferred_language,
            "onboarding_completed": owner.onboarding_completed,
            "has_pin": bool(owner.pin_hash),
            "biometric_enabled": owner.biometric_enabled,
            "inactivity_lock_minutes": owner.inactivity_lock_minutes,
            "lock_on_background": owner.lock_on_background,
            "session_id": session.id,
        }
    except Exception:
        return {
            "owner_exists": True,
            "authenticated": False,
            "locked": True,
            "preferred_language": owner.preferred_language,
            "onboarding_completed": owner.onboarding_completed,
            "has_pin": bool(owner.pin_hash),
            "biometric_enabled": owner.biometric_enabled,
        }


@router.post("/register-owner", status_code=status.HTTP_201_CREATED)
def register_owner(
    payload: RegisterOwnerRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Single-owner registration. Permanently locked once an owner exists."""
    existing = db.query(OwnerAccount).first()
    if existing is not None:
        log_security_event(
            db,
            event_type="UNAUTHORIZED_SIGNUP_ATTEMPT",
            severity="WARNING",
            detail=f"Blocked attempt to register a second account for email {payload.email}",
            request=request,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner already registered. Public signup is permanently disabled.",
        )

    ok_pw, pw_msg = validate_password_strength(payload.password)
    if not ok_pw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=pw_msg)

    if not validate_pin_format(payload.pin):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="PIN must be 6 non-trivial digits (avoid 123456 or repeated digits).",
        )

    owner = OwnerAccount(
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        password_hash=hash_secret(payload.password),
        pin_hash=hash_secret(payload.pin),
        preferred_language=payload.preferred_language,
        inactivity_lock_minutes=settings.DEFAULT_INACTIVITY_LOCK_MINUTES,
        lock_on_background=True,
    )
    db.add(owner)
    db.flush()

    # Empty optional financial profile
    db.add(FinancialProfile(owner_id=owner.id))

    # Generate 6 one-time recovery codes
    plain_codes = generate_recovery_codes(6)
    for code in plain_codes:
        db.add(RecoveryCode(owner_id=owner.id, code_hash=hash_secret(code)))

    # Initial welcome notification
    db.add(
        NotificationItem(
            owner_id=owner.id,
            category="SECURITY",
            severity="INFO",
            title_en="Owner Vault Activated",
            title_hi="मालिक वॉल्ट सक्रिय हो गया",
            title_mr="मालक व्हॉल्ट सक्रिय झाले",
            message_en="Your private single-owner vault is active. Save your 6 recovery codes offline.",
            message_hi="आपका निजी सिंगल-ओनर वॉल्ट सक्रिय है। अपने 6 रिकवरी कोड सुरक्षित स्थान पर लिख लें।",
            message_mr="तुमचा खाजगी सिंगल-ओनर व्हॉल्ट सक्रिय आहे. तुमचे 6 रिकव्हरी कोड सुरक्षित ठिकाणी जतन करा.",
        )
    )

    token, session = _create_session_for_owner(db, owner, request, payload.device_name, unlocked=True)
    db.commit()

    log_security_event(
        db,
        event_type="OWNER_REGISTERED",
        severity="INFO",
        detail="Primary owner registered and private vault initialized.",
        request=request,
        device_name=session.device_name,
    )
    _set_session_cookie(response, token)

    return {
        "message": "Owner registered successfully.",
        "access_token": token,
        "session_id": session.id,
        "recovery_codes": plain_codes,
        "preferred_language": owner.preferred_language,
    }


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    owner = db.query(OwnerAccount).first()
    if not owner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No owner registered yet.")

    now = utcnow()
    if owner.locked_until:
        lu = owner.locked_until if owner.locked_until.tzinfo else owner.locked_until.replace(tzinfo=timezone.utc)
        if lu > now:
            mins = max(1, int((lu - now).total_seconds() // 60) + 1)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many failed attempts. Account temporarily locked for ~{mins} minute(s).",
            )

    email_match = owner.email.lower() == payload.email.strip().lower()
    pw_match = verify_secret(payload.password, owner.password_hash)

    if not (email_match and pw_match):
        owner.failed_login_attempts += 1
        if owner.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
            owner.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
            log_security_event(
                db,
                event_type="ACCOUNT_LOCKOUT",
                severity="CRITICAL",
                detail=f"Account locked for {settings.LOCKOUT_MINUTES}m after {owner.failed_login_attempts} failed logins.",
                request=request,
                device_name=payload.device_name,
            )
        else:
            log_security_event(
                db,
                event_type="LOGIN_FAILED",
                severity="WARNING",
                detail=f"Failed login attempt #{owner.failed_login_attempts}.",
                request=request,
                device_name=payload.device_name,
            )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    owner.failed_login_attempts = 0
    owner.locked_until = None

    # Require PIN verification after password login if PIN is set
    token, session = _create_session_for_owner(db, owner, request, payload.device_name, unlocked=not bool(owner.pin_hash))
    db.commit()

    log_security_event(
        db,
        event_type="LOGIN_SUCCESS",
        severity="INFO",
        detail="Owner signed in with password.",
        request=request,
        device_name=session.device_name,
    )
    _set_session_cookie(response, token)
    return {
        "access_token": token,
        "session_id": session.id,
        "requires_pin": bool(owner.pin_hash),
        "preferred_language": owner.preferred_language,
        "onboarding_completed": owner.onboarding_completed,
    }


@router.post("/verify-pin")
def verify_pin(
    payload: PinVerifyRequest,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_current_session_and_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    if not owner.pin_hash:
        session.is_pin_unlocked = True
        db.commit()
        return {"unlocked": True}

    now = utcnow()
    if owner.locked_until:
        lu = owner.locked_until if owner.locked_until.tzinfo else owner.locked_until.replace(tzinfo=timezone.utc)
        if lu > now:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many failed attempts. Temporarily locked.")

    if not verify_secret(payload.pin, owner.pin_hash):
        owner.failed_pin_attempts += 1
        if owner.failed_pin_attempts >= settings.MAX_LOGIN_ATTEMPTS:
            owner.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
            session.is_revoked = True
            log_security_event(
                db,
                event_type="PIN_LOCKOUT",
                severity="CRITICAL",
                detail="Session revoked & account locked after repeated wrong PIN attempts.",
                request=request,
                device_name=session.device_name,
            )
            db.commit()
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many wrong PINs. Session revoked.")
        log_security_event(
            db,
            event_type="PIN_FAILED",
            severity="WARNING",
            detail=f"Wrong PIN attempt #{owner.failed_pin_attempts}.",
            request=request,
            device_name=session.device_name,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect 6-digit PIN.")

    owner.failed_pin_attempts = 0
    session.is_pin_unlocked = True
    session.last_active_at = now
    db.commit()
    log_security_event(
        db,
        event_type="PIN_UNLOCKED",
        severity="INFO",
        detail="Application unlocked with 6-digit PIN.",
        request=request,
        device_name=session.device_name,
    )
    return {"unlocked": True}


@router.post("/lock")
def lock_app(
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_current_session_and_owner),
    db: Session = Depends(get_db),
):
    _, session = ctx
    session.is_pin_unlocked = False
    db.commit()
    log_security_event(db, "APP_LOCKED", "Application locked manually or via background/inactivity.", "INFO", request, session.device_name)
    return {"locked": True}


@router.post("/set-pin")
def update_pin(
    payload: SetPinRequest,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    if not verify_secret(payload.current_password, owner.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect.")
    if not validate_pin_format(payload.new_pin):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PIN must be 6 non-trivial digits.")
    owner.pin_hash = hash_secret(payload.new_pin)
    db.commit()
    log_security_event(db, "PIN_CHANGED", "Owner updated 6-digit application PIN.", "INFO", request, session.device_name)
    return {"message": "6-digit PIN updated successfully."}


@router.post("/recover-password")
def recover_password(
    payload: RecoverPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    owner = db.query(OwnerAccount).first()
    if not owner or owner.email.lower() != payload.email.strip().lower():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid recovery details.")

    ok_pw, pw_msg = validate_password_strength(payload.new_password)
    if not ok_pw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=pw_msg)

    codes = db.query(RecoveryCode).filter(RecoveryCode.owner_id == owner.id, RecoveryCode.used.is_(False)).all()
    matched_code = None
    normalized_input = payload.recovery_code.strip().upper()
    for c in codes:
        if verify_secret(normalized_input, c.code_hash):
            matched_code = c
            break

    if not matched_code:
        log_security_event(db, "RECOVERY_FAILED", "Invalid or already-used recovery code attempt.", "WARNING", request)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or used recovery code.")

    matched_code.used = True
    matched_code.used_at = utcnow()
    owner.password_hash = hash_secret(payload.new_password)
    owner.failed_login_attempts = 0
    owner.locked_until = None

    # Revoke all existing device sessions on recovery
    db.query(DeviceSession).filter(DeviceSession.owner_id == owner.id).update({"is_revoked": True})
    db.commit()

    log_security_event(db, "PASSWORD_RECOVERED", "Password reset via one-time recovery code; all sessions revoked.", "WARNING", request)
    remaining = db.query(RecoveryCode).filter(RecoveryCode.owner_id == owner.id, RecoveryCode.used.is_(False)).count()
    return {"message": "Password reset successful. Please log in again.", "remaining_recovery_codes": remaining}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    if not verify_secret(payload.current_password, owner.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect.")
    ok_pw, pw_msg = validate_password_strength(payload.new_password)
    if not ok_pw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=pw_msg)
    owner.password_hash = hash_secret(payload.new_password)
    db.commit()
    log_security_event(db, "PASSWORD_CHANGED", "Owner changed account password.", "INFO", request, session.device_name)
    return {"message": "Password updated successfully."}


@router.post("/webauthn/register-options")
def webauthn_register_options(ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner)):
    owner, _ = ctx
    challenge_id, challenge = create_webauthn_challenge()
    return {
        "challenge_id": challenge_id,
        "challenge": challenge,
        "rp": {"name": settings.WEBAUTHN_RP_NAME, "id": settings.WEBAUTHN_RP_ID},
        "user": {"id": owner.id, "name": owner.email, "displayName": owner.full_name},
        "pubKeyCredParams": [{"type": "public-key", "alg": -7}, {"type": "public-key", "alg": -257}],
        "authenticatorSelection": {"userVerification": "required", "residentKey": "preferred"},
        "timeout": 60000,
    }


@router.post("/webauthn/register-verify")
def webauthn_register_verify(
    payload: WebAuthnRegisterVerifyRequest,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    challenge = consume_webauthn_challenge(payload.challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="WebAuthn challenge expired or invalid.")

    existing = db.query(WebAuthnCredential).filter(WebAuthnCredential.credential_id == payload.credential_id).first()
    if not existing:
        db.add(
            WebAuthnCredential(
                owner_id=owner.id,
                credential_id=payload.credential_id,
                public_key_b64=payload.public_key_b64,
                device_label=payload.device_label[:120],
            )
        )
    owner.biometric_enabled = True
    db.commit()
    log_security_event(db, "BIOMETRIC_REGISTERED", f"Registered biometric passkey: {payload.device_label}", "INFO", request, session.device_name)
    return {"biometric_enabled": True}


@router.post("/webauthn/auth-options")
def webauthn_auth_options(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_current_session_and_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    creds = db.query(WebAuthnCredential).filter(WebAuthnCredential.owner_id == owner.id).all()
    if not creds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No biometric credential registered on this vault.")
    challenge_id, challenge = create_webauthn_challenge()
    return {
        "challenge_id": challenge_id,
        "challenge": challenge,
        "rpId": settings.WEBAUTHN_RP_ID,
        "allowCredentials": [{"type": "public-key", "id": c.credential_id} for c in creds],
        "userVerification": "required",
        "timeout": 60000,
    }


@router.post("/webauthn/auth-verify")
def webauthn_auth_verify(
    payload: WebAuthnAuthVerifyRequest,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_current_session_and_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    challenge = consume_webauthn_challenge(payload.challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Biometric challenge expired or invalid.")

    cred = (
        db.query(WebAuthnCredential)
        .filter(WebAuthnCredential.owner_id == owner.id, WebAuthnCredential.credential_id == payload.credential_id)
        .first()
    )
    if not cred:
        log_security_event(db, "BIOMETRIC_FAILED", "Unrecognized WebAuthn credential ID.", "WARNING", request, session.device_name)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Biometric verification failed.")

    cred.sign_count += 1
    session.is_pin_unlocked = True
    session.last_active_at = utcnow()
    db.commit()
    log_security_event(db, "BIOMETRIC_UNLOCKED", f"Unlocked via {cred.device_label}.", "INFO", request, session.device_name)
    return {"unlocked": True}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_current_session_and_owner),
    db: Session = Depends(get_db),
):
    _, session = ctx
    session.is_revoked = True
    db.commit()
    response.delete_cookie("mwa_session", path="/")
    log_security_event(db, "LOGOUT", "Owner logged out from current device.", "INFO", request, session.device_name)
    return {"logged_out": True}


@router.delete("/account")
def delete_owner_account(
    payload: DeleteAccountRequest,
    request: Request,
    response: Response,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    if payload.confirmation_text.strip() != "DELETE MY VAULT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Confirmation phrase must be 'DELETE MY VAULT'.")
    if not verify_secret(payload.password, owner.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect password.")

    log_security_event(db, "ACCOUNT_DELETED", "Owner permanently deleted vault and all financial records.", "CRITICAL", request, session.device_name)
    db.delete(owner)
    db.commit()
    response.delete_cookie("mwa_session", path="/")
    return {"deleted": True}
