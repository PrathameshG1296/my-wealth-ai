"""Security settings, device session management, audit logs, and notifications."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DeviceSession, NotificationItem, OwnerAccount, RecoveryCode, SecurityLog
from app.security import get_unlocked_owner, log_security_event

router = APIRouter(prefix="/api", tags=["Security & Notifications"])


class SecurityPreferencesUpdate(BaseModel):
    preferred_language: Optional[str] = Field(default=None, pattern="^(hi|mr|en)$")
    inactivity_lock_minutes: Optional[int] = Field(default=None, ge=1, le=120)
    lock_on_background: Optional[bool] = None
    onboarding_completed: Optional[bool] = None


@router.get("/security/settings")
def get_security_settings(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    remaining_codes = db.query(RecoveryCode).filter(RecoveryCode.owner_id == owner.id, RecoveryCode.used.is_(False)).count()
    return {
        "preferred_language": owner.preferred_language,
        "inactivity_lock_minutes": owner.inactivity_lock_minutes,
        "lock_on_background": owner.lock_on_background,
        "biometric_enabled": owner.biometric_enabled,
        "onboarding_completed": owner.onboarding_completed,
        "remaining_recovery_codes": remaining_codes,
        "current_session_id": session.id,
    }


@router.put("/security/settings")
def update_security_settings(
    payload: SecurityPreferencesUpdate,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, session = ctx
    if payload.preferred_language is not None:
        owner.preferred_language = payload.preferred_language
    if payload.inactivity_lock_minutes is not None:
        owner.inactivity_lock_minutes = payload.inactivity_lock_minutes
    if payload.lock_on_background is not None:
        owner.lock_on_background = payload.lock_on_background
    if payload.onboarding_completed is not None:
        owner.onboarding_completed = payload.onboarding_completed
    db.commit()
    log_security_event(db, "SECURITY_SETTINGS_UPDATED", "Updated security or language preferences.", "INFO", request, session.device_name)
    return {
        "preferred_language": owner.preferred_language,
        "inactivity_lock_minutes": owner.inactivity_lock_minutes,
        "lock_on_background": owner.lock_on_background,
        "onboarding_completed": owner.onboarding_completed,
    }


@router.get("/security/devices")
def list_devices(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, current = ctx
    sessions = (
        db.query(DeviceSession)
        .filter(DeviceSession.owner_id == owner.id)
        .order_by(DeviceSession.last_active_at.desc())
        .all()
    )
    return {
        "devices": [
            {
                "id": s.id,
                "device_name": s.device_name,
                "ip_address": s.ip_address,
                "user_agent": s.user_agent,
                "is_current": s.id == current.id,
                "is_revoked": s.is_revoked,
                "is_pin_unlocked": s.is_pin_unlocked,
                "created_at": s.created_at.isoformat(),
                "last_active_at": s.last_active_at.isoformat(),
            }
            for s in sessions
        ]
    }


@router.post("/security/devices/{session_id}/revoke")
def revoke_device(
    session_id: str,
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, current = ctx
    target = (
        db.query(DeviceSession)
        .filter(DeviceSession.id == session_id, DeviceSession.owner_id == owner.id)
        .first()
    )
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device session not found.")
    target.is_revoked = True
    db.commit()
    log_security_event(db, "DEVICE_REVOKED", f"Revoked session {target.device_name} ({target.id}).", "WARNING", request, current.device_name)
    return {"revoked": True, "session_id": session_id}


@router.post("/security/logout-others")
def logout_other_devices(
    request: Request,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, current = ctx
    updated = (
        db.query(DeviceSession)
        .filter(DeviceSession.owner_id == owner.id, DeviceSession.id != current.id, DeviceSession.is_revoked.is_(False))
        .update({"is_revoked": True})
    )
    db.commit()
    log_security_event(db, "LOGOUT_OTHER_DEVICES", f"Revoked {updated} other device session(s).", "WARNING", request, current.device_name)
    return {"revoked_count": updated}


@router.get("/security/logs")
def get_security_logs(
    limit: int = 50,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    logs = db.query(SecurityLog).order_by(SecurityLog.created_at.desc()).limit(min(limit, 200)).all()
    return {
        "logs": [
            {
                "id": l.id,
                "event_type": l.event_type,
                "severity": l.severity,
                "detail": l.detail,
                "ip_address": l.ip_address,
                "device_name": l.device_name,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


@router.get("/notifications")
def list_notifications(
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    items = (
        db.query(NotificationItem)
        .filter(NotificationItem.owner_id == owner.id)
        .order_by(NotificationItem.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "notifications": [
            {
                "id": n.id,
                "category": n.category,
                "severity": n.severity,
                "title_en": n.title_en,
                "title_hi": n.title_hi,
                "title_mr": n.title_mr,
                "message_en": n.message_en,
                "message_hi": n.message_hi,
                "message_mr": n.message_mr,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ]
    }


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    ctx: tuple[OwnerAccount, DeviceSession] = Depends(get_unlocked_owner),
    db: Session = Depends(get_db),
):
    owner, _ = ctx
    item = (
        db.query(NotificationItem)
        .filter(NotificationItem.id == notification_id, NotificationItem.owner_id == owner.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    item.is_read = True
    db.commit()
    return {"is_read": True}
