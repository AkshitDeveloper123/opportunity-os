from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.core.security import create_session_token
from app.models.entities import StudentProfile, User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    SessionResponse,
    UserResponse,
)
from app.services.auth_service import authenticate_user, register_student

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, user: User) -> None:
    settings = get_settings()
    token = create_session_token(str(user.id), user.role)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        path="/",
    )


def _to_user_response(db: Session, user: User) -> UserResponse:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        onboarding_completed=profile.onboarding_completed if profile else False,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


@router.post("/register", response_model=UserResponse, status_code=201)
@limiter.limit("15/minute")
def register(
    request: Request,
    response: Response,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else None
    user = register_student(
        db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        ip_address=ip,
    )
    _set_session_cookie(response, user)
    return _to_user_response(db, user)


@router.post("/login", response_model=UserResponse)
@limiter.limit("20/minute")
def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else None
    user = authenticate_user(
        db, email=payload.email, password=payload.password, ip_address=ip
    )
    _set_session_cookie(response, user)
    return _to_user_response(db, user)


@router.post("/logout", status_code=200)
def logout(response: Response):
    settings = get_settings()
    response.delete_cookie(key=settings.session_cookie_name, path="/")
    return {"status": "logged_out"}


@router.get("/me", response_model=SessionResponse)
def me(
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    if not current_user:
        return SessionResponse(authenticated=False, user=None)
    return SessionResponse(authenticated=True, user=_to_user_response(db, current_user))


@router.get("/session-required", response_model=UserResponse)
def session_required(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _to_user_response(db, current_user)
