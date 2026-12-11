from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import verify_session_token
from app.models.entities import User


def _resolve_user_from_request(request: Request, db: Session) -> User | None:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        return None
    claims = verify_session_token(token)
    if not claims or "sub" not in claims:
        return None
    try:
        uid = UUID(str(claims["sub"]))
    except ValueError:
        return None
    user = db.get(User, uid)
    if not user or not user.is_active:
        return None
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    return _resolve_user_from_request(request, db)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = _resolve_user_from_request(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user
