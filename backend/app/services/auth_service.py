from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.entities import AuditEvent, StudentProfile, User, UserPreference


def register_student(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
    ip_address: str | None = None,
) -> User:
    existing = db.scalar(select(User).where(User.email == email.lower().strip()))
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = User(
        email=email.lower().strip(),
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        role="student",
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = StudentProfile(
        user_id=user.id,
        country="India",
        interests=[],
        onboarding_completed=False,
    )
    prefs = UserPreference(
        user_id=user.id,
        preferred_categories=["hackathon"],
        preferred_modes=["online", "hybrid", "in_person"],
        preferred_locations=[],
        notification_categories=["deadline", "match", "task", "sync"],
        notification_frequency="daily",
        digest_enabled=True,
        email_notifications_enabled=False,
        timezone="Asia/Kolkata",
    )
    db.add(profile)
    db.add(prefs)
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            event_type="auth.register",
            entity_type="user",
            entity_id=str(user.id),
            details={"role": "student"},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(
    db: Session,
    *,
    email: str,
    password: str,
    ip_address: str | None = None,
) -> User:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    user.last_login_at = datetime.now(UTC)
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            event_type="auth.login",
            entity_type="user",
            entity_id=str(user.id),
            details={"role": user.role},
            ip_address=ip_address,
        )
    )
    db.commit()
    db.refresh(user)
    return user
