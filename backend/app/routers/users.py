from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import require_admin
from app.core.rate_limiter import get_client_identifier
from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.institution import Institution
from app.models.user import User, UserRole
from app.schemas.audit import AuditLogResponse
from app.schemas.auth import UserResponse
from app.services.audit_service import AuditService

router = APIRouter(prefix="/users", tags=["User Administration & Audit Logs"])


class RoleChangeRequest(BaseModel):
    role: UserRole
    institution_id: Optional[int] = None


class VerifierApprovalRequest(BaseModel):
    approve: bool
    institution_id: Optional[int] = None
    verification_notes: Optional[str] = Field(None, max_length=500)


@router.get("", response_model=List[UserResponse])
def list_users(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return (
        db.query(User)
        .options(joinedload(User.institution))
        .order_by(desc(User.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get("/pending-verifiers", response_model=List[UserResponse])
def list_pending_verifiers(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return (
        db.query(User)
        .options(joinedload(User.institution))
        .filter(User.role == UserRole.VERIFIER, User.approval_status == "PENDING")
        .order_by(User.created_at.asc())
        .all()
    )


@router.post("/{id}/approve", response_model=UserResponse)
def approve_or_reject_verifier(
    id: int,
    req: VerifierApprovalRequest,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.institution))
        .filter(User.id == id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.role != UserRole.VERIFIER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only VERIFIER accounts require institutional approval.",
        )

    client_ip = get_client_identifier(request)

    if req.approve:
        target_inst_id = req.institution_id or user.institution_id
        if not target_inst_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An accredited institution must be assigned to approve a verifier.",
            )
        inst = db.query(Institution).filter(Institution.id == target_inst_id).first()
        if not inst:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Institution ID {target_inst_id} does not exist.",
            )
        user.institution_id = inst.id
        user.organization = inst.name
        user.approval_status = "APPROVED"
        user.is_active = True
        if req.verification_notes is not None:
            user.verification_notes = req.verification_notes.strip() or None
        db.commit()
        db.refresh(user)

        AuditService.log_event(
            db,
            action="VERIFIER_APPROVED",
            details=f"Verifier {user.email} approved and assigned to {inst.name} ({inst.code}).",
            user_id=current_user.id,
            target_type="User",
            target_id=str(user.id),
            ip_address=client_ip,
        )
    else:
        user.approval_status = "REJECTED"
        user.is_active = False
        if req.verification_notes is not None:
            user.verification_notes = req.verification_notes.strip() or None
        db.commit()
        db.refresh(user)

        AuditService.log_event(
            db,
            action="VERIFIER_REJECTED",
            details=f"Verifier registration rejected for {user.email}.",
            user_id=current_user.id,
            target_type="User",
            target_id=str(user.id),
            ip_address=client_ip,
        )

    return user


@router.patch("/{id}/role", response_model=UserResponse)
def update_user_role(
    id: int,
    req: RoleChangeRequest,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.institution))
        .filter(User.id == id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if user.role == UserRole.ADMIN and req.role != UserRole.ADMIN:
        admin_count = (
            db.query(func.count(User.id))
            .filter(User.role == UserRole.ADMIN, User.is_active.is_(True))
            .scalar()
            or 0
        )
        if admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote the last active system administrator.",
            )

    if req.institution_id is not None:
        inst = db.query(Institution).filter(Institution.id == req.institution_id).first()
        if not inst:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Institution ID {req.institution_id} does not exist.",
            )
        user.institution_id = inst.id

    old_role = user.role.value
    user.role = req.role
    if req.role == UserRole.VERIFIER and user.approval_status != "APPROVED":
        user.approval_status = "APPROVED"
        user.is_active = True
    db.commit()
    db.refresh(user)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="USER_ROLE_CHANGED",
        details=f"User {user.email} role changed from {old_role} to {req.role.value}",
        user_id=current_user.id,
        target_type="User",
        target_id=str(user.id),
        ip_address=client_ip,
    )

    return user


@router.get("/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    action: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog).options(joinedload(AuditLog.user))
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))

    logs = (
        query.order_by(desc(AuditLog.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )
    results = []
    for log in logs:
        results.append(
            AuditLogResponse(
                id=log.id,
                user_id=log.user_id,
                user_email=log.user.email if log.user else None,
                action=log.action,
                target_type=log.target_type,
                target_id=log.target_id,
                details=log.details,
                ip_address=log.ip_address,
                created_at=log.created_at,
            )
        )
    return results
