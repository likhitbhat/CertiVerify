from typing import Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session, joinedload
from app.config import settings
from app.database import get_db
from app.core.security import decode_access_token
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def _extract_token(request: Request, bearer_token: Optional[str]) -> tuple[Optional[str], bool]:
    """Returns (token, used_cookie). Prefers explicit Bearer header when provided."""
    if bearer_token:
        return bearer_token, False
    if request is not None:
        cookie_token = request.cookies.get(settings.COOKIE_NAME)
        if cookie_token:
            return cookie_token, True
    return None, False


def _enforce_csrf_for_cookie_mutation(request: Request, used_cookie: bool) -> None:
    """Validate Origin/Referer on state-changing requests authenticated solely via cookie."""
    if not used_cookie or request is None:
        return
    if request.method.upper() in ("GET", "HEAD", "OPTIONS"):
        return
    origin = request.headers.get("origin")
    referer = request.headers.get("referer")
    allowed = set(settings.CORS_ORIGINS)
    if origin:
        if origin not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-site request blocked by CSRF protection.",
            )
    elif referer:
        if not any(referer.startswith(o) for o in allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-site request blocked by CSRF protection.",
            )


def get_current_user_optional(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    raw_token, used_cookie = _extract_token(request, token)
    if not raw_token:
        return None
    payload = decode_access_token(raw_token)
    if not payload or not payload.get("sub"):
        return None
    _enforce_csrf_for_cookie_mutation(request, used_cookie)
    user_id = payload.get("sub")
    try:
        user = (
            db.query(User)
            .options(joinedload(User.institution))
            .filter(User.id == int(user_id))
            .first()
        )
        if not user or not user.is_active or user.approval_status != "APPROVED":
            return None
        return user
    except Exception:
        return None


def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    raw_token, used_cookie = _extract_token(request, token)
    if not raw_token:
        raise credentials_exception
    payload = decode_access_token(raw_token)
    if not payload or not payload.get("sub"):
        raise credentials_exception
    _enforce_csrf_for_cookie_mutation(request, used_cookie)
    user_id = payload.get("sub")
    try:
        user = (
            db.query(User)
            .options(joinedload(User.institution))
            .filter(User.id == int(user_id))
            .first()
        )
    except Exception:
        raise credentials_exception

    if not user:
        raise credentials_exception
    if user.approval_status != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is pending administrator approval.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required",
        )
    return current_user


def require_verifier_or_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in [UserRole.ADMIN, UserRole.VERIFIER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verifier or Administrative privileges required",
        )
    return current_user
