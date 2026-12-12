"""Cryptographic authentication, PIN hashing, field encryption, JWT, and audit logging."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import FERNET_KEY, JWT_SECRET, settings
from app.database import get_db
from app.models import DeviceSession, OwnerAccount, SecurityLog

PBKDF2_ITERATIONS = 310_000
_fernet = Fernet(FERNET_KEY.encode("utf-8"))

# Ephemeral in-memory WebAuthn challenge store {challenge_id: (challenge_b64, expires_at)}
_WEBAUTHN_CHALLENGES: dict[str, tuple[str, datetime]] = {}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Enforce strong password rules for the sole owner."""
    if len(password) < 10:
        return False, "Password must be at least 10 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password must contain at least one special character."
    return True, "OK"


def validate_pin_format(pin: str) -> bool:
    """PIN must be exactly 6 numeric digits and not trivial sequences."""
    if not re.fullmatch(r"\d{6}", pin):
        return False
    if len(set(pin)) == 1 or pin in {"123456", "654321", "012345", "543210"}:
        return False
    return True


def hash_secret(secret: str) -> str:
    """Hash a password, PIN, or recovery code using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_secret(secret: str, stored_hash: str) -> bool:
    """Constant-time verification of PBKDF2-HMAC-SHA256 hash."""
    try:
        algo, iters_str, salt_b64, dk_b64 = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iters = int(iters_str)
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = base64.b64decode(dk_b64.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, iters)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def encrypt_text(plaintext: Optional[str]) -> Optional[str]:
    """Encrypt sensitive owner text using Fernet (AES-128-CBC + HMAC-SHA256)."""
    if plaintext is None or plaintext == "":
        return plaintext
    return _fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_text(ciphertext: Optional[str]) -> Optional[str]:
    """Decrypt sensitive owner text."""
    if ciphertext is None or ciphertext == "":
        return ciphertext
    try:
        return _fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def generate_recovery_codes(count: int = 6) -> list[str]:
    """Generate human-readable one-time cryptographic recovery codes."""
    codes: list[str] = []
    for _ in range(count):
        raw = secrets.token_hex(4).upper()
        codes.append(f"MWA-{raw[:4]}-{raw[4:]}")
    return codes


def create_access_token(owner_id: str, session_id: str, jti: str, expires_delta: Optional[timedelta] = None) -> tuple[str, datetime]:
    """Create signed JWT bound to a specific DeviceSession."""
    now = utcnow()
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": owner_id,
        "sid": session_id,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return token, expire


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")


def create_webauthn_challenge() -> tuple[str, str]:
    """Issue a short-lived WebAuthn challenge."""
    now = utcnow()
    # Prune expired challenges
    expired = [k for k, (_, exp) in _WEBAUTHN_CHALLENGES.items() if exp < now]
    for k in expired:
        _WEBAUTHN_CHALLENGES.pop(k, None)
    challenge_id = secrets.token_urlsafe(16)
    challenge_bytes = secrets.token_bytes(32)
    challenge_b64 = base64.urlsafe_b64encode(challenge_bytes).rstrip(b"=").decode("ascii")
    _WEBAUTHN_CHALLENGES[challenge_id] = (challenge_b64, now + timedelta(minutes=5))
    return challenge_id, challenge_b64


def consume_webauthn_challenge(challenge_id: str) -> Optional[str]:
    item = _WEBAUTHN_CHALLENGES.pop(challenge_id, None)
    if not item:
        return None
    challenge_b64, exp = item
    if exp < utcnow():
        return None
    return challenge_b64


def log_security_event(
    db: Session,
    event_type: str,
    detail: str,
    severity: str = "INFO",
    request: Optional[Request] = None,
    device_name: str = "",
) -> None:
    ip = ""
    if request and request.client:
        ip = request.client.host or ""
    entry = SecurityLog(
        event_type=event_type,
        severity=severity,
        detail=detail,
        ip_address=ip,
        device_name=device_name,
    )
    db.add(entry)
    db.commit()


def _extract_token(
    authorization: Optional[str] = Header(default=None),
    session_cookie: Optional[str] = Cookie(default=None, alias="mwa_session"),
) -> str:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    if session_cookie:
        return session_cookie.strip()
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")


def get_current_session_and_owner(
    db: Session = Depends(get_db),
    token: str = Depends(_extract_token),
) -> tuple[OwnerAccount, DeviceSession]:
    """Validate JWT, active non-revoked DeviceSession, and inactivity lock state."""
    payload = decode_access_token(token)
    owner_id = payload.get("sub")
    session_id = payload.get("sid")
    jti = payload.get("jti")
    if not owner_id or not session_id or not jti:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed session token.")

    owner = db.query(OwnerAccount).filter(OwnerAccount.id == owner_id).first()
    if not owner:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Owner account not found.")

    session = (
        db.query(DeviceSession)
        .filter(
            DeviceSession.id == session_id,
            DeviceSession.owner_id == owner_id,
            DeviceSession.token_jti == jti,
        )
        .first()
    )
    if not session or session.is_revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been revoked.")

    now = utcnow()
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")

    # Auto-lock check if inactivity limit exceeded and PIN is configured
    last_active = session.last_active_at
    if last_active.tzinfo is None:
        last_active = last_active.replace(tzinfo=timezone.utc)
    if owner.pin_hash and owner.inactivity_lock_minutes > 0:
        if now - last_active > timedelta(minutes=owner.inactivity_lock_minutes):
            if session.is_pin_unlocked:
                session.is_pin_unlocked = False
                db.commit()

    return owner, session


def get_unlocked_owner(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_current_session_and_owner),
    db: Session = Depends(get_db),
) -> tuple[OwnerAccount, DeviceSession]:
    """Require an active AND unlocked (PIN-verified if PIN is set) session for all private financial APIs."""
    owner, session = ctx
    if owner.pin_hash and not session.is_pin_unlocked:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Application is locked. Enter your 6-digit PIN or biometric unlock to continue.",
        )
    session.last_active_at = utcnow()
    db.commit()
    return owner, session
