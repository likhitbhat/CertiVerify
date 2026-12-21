from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.core.dependencies import get_current_user, get_current_user_optional
from app.core.rate_limiter import (
    get_client_identifier,
    rate_limit_dependency,
    rate_limiter,
)
from app.core.security import create_access_token, get_password_hash, verify_password
from app.database import get_db
from app.models.institution import Institution
from app.models.user import User, UserRole
from app.schemas.auth import Token, UserLogin, UserRegister, UserResponse
from app.services.audit_service import AuditService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_dependency("auth_register", "AUTH_RATE_LIMIT_PER_MINUTE"))],
)
def register(user_in: UserRegister, request: Request, db: Session = Depends(get_db)):
    normalized_email = user_in.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists.",
        )

    # Strictly allow only USER (Student) or VERIFIER (pending Admin approval);
    # ADMIN registration via public endpoint is never permitted.
    requested_verifier = user_in.role == UserRole.VERIFIER
    client_ip = get_client_identifier(request)

    if requested_verifier:
        org_name = user_in.organization.strip() if user_in.organization else None
        inst = None
        if user_in.institution_id is not None:
            inst = (
                db.query(Institution)
                .filter(Institution.id == user_in.institution_id)
                .first()
            )
            if not inst:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected institution does not exist.",
                )
            if not org_name:
                org_name = inst.name

        if not inst and (not org_name or len(org_name) < 2):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verifier registration requires selecting an institution or providing an organization name.",
            )

        new_user = User(
            email=normalized_email,
            full_name=user_in.full_name.strip(),
            hashed_password=get_password_hash(user_in.password),
            role=UserRole.VERIFIER,
            organization=org_name,
            institution_id=inst.id if inst else None,
            approval_status="PENDING",
            designation=user_in.designation.strip() if user_in.designation else None,
            verification_notes=user_in.verification_notes.strip()
            if user_in.verification_notes
            else None,
            is_active=False,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        AuditService.log_event(
            db,
            action="VERIFIER_REGISTRATION_PENDING",
            details=f"Verifier registration submitted for {new_user.email} ({org_name}); awaiting admin approval.",
            user_id=new_user.id,
            target_type="User",
            target_id=str(new_user.id),
            ip_address=client_ip,
        )
        return new_user

    # Standard Student / User registration (active immediately)
    new_user = User(
        email=normalized_email,
        full_name=user_in.full_name.strip(),
        hashed_password=get_password_hash(user_in.password),
        role=UserRole.USER,
        organization=user_in.organization.strip() if user_in.organization else None,
        approval_status="APPROVED",
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    AuditService.log_event(
        db,
        action="USER_REGISTER",
        details=f"User registered: {new_user.email} with role {new_user.role.value}",
        user_id=new_user.id,
        target_type="User",
        target_id=str(new_user.id),
        ip_address=client_ip,
    )

    return new_user


@router.post(
    "/login",
    response_model=Token,
    dependencies=[Depends(rate_limit_dependency("auth_login", "AUTH_RATE_LIMIT_PER_MINUTE"))],
)
def login(
    login_data: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    normalized_email = login_data.email.strip().lower()
    client_ip = get_client_identifier(request)

    rate_limiter.check_login_lockout(normalized_email)

    user = (
        db.query(User)
        .options(joinedload(User.institution))
        .filter(User.email == normalized_email)
        .first()
    )

    if not user or not verify_password(login_data.password, user.hashed_password):
        rate_limiter.record_login_failure(normalized_email)
        AuditService.log_event(
            db,
            action="LOGIN_FAILED",
            details=f"Failed login attempt for email: {normalized_email}",
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.approval_status == "PENDING":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your verifier profile is pending administrator verification and approval.",
        )

    if user.approval_status == "REJECTED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your verifier registration request was rejected by an administrator.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    rate_limiter.clear_login_failures(normalized_email)

    access_token = create_access_token(subject=user.id, role=user.role.value)

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure_flag,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    AuditService.log_event(
        db,
        action="LOGIN_SUCCESS",
        details=f"User {user.email} logged in successfully.",
        user_id=user.id,
        ip_address=client_ip,
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    request: Request,
    response: Response,
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    response.delete_cookie(
        key=settings.COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.cookie_secure_flag,
        samesite=settings.COOKIE_SAMESITE,
    )
    if current_user:
        client_ip = get_client_identifier(request)
        AuditService.log_event(
            db,
            action="USER_LOGOUT",
            details=f"User {current_user.email} logged out.",
            user_id=current_user.id,
            ip_address=client_ip,
        )
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
