from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.core.rate_limiter import get_client_identifier
from app.database import get_db
from app.models.institution import Institution
from app.models.user import User
from app.schemas.institution import (
    InstitutionCreate,
    InstitutionResponse,
    InstitutionUpdate,
)
from app.services.audit_service import AuditService

router = APIRouter(prefix="/institutions", tags=["Institutions Management"])


@router.get("", response_model=List[InstitutionResponse])
def list_institutions(
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(Institution)
    if search:
        query = query.filter(
            (Institution.name.ilike(f"%{search}%"))
            | (Institution.code.ilike(f"%{search}%"))
        )
    return query.order_by(Institution.name).offset(offset).limit(min(limit, 200)).all()


@router.post("", response_model=InstitutionResponse, status_code=status.HTTP_201_CREATED)
def create_institution(
    inst_in: InstitutionCreate,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Institution)
        .filter(Institution.code.ilike(inst_in.code.strip()))
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Institution code '{inst_in.code}' already exists.",
        )

    inst = Institution(
        code=inst_in.code.strip().upper(),
        name=inst_in.name.strip(),
        website=inst_in.website.strip() if inst_in.website else None,
        country=inst_in.country,
        state=inst_in.state,
        is_verified=inst_in.is_verified,
        public_key_pem=inst_in.public_key_pem,
        contact_email=inst_in.contact_email,
    )
    db.add(inst)
    db.commit()
    db.refresh(inst)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="INSTITUTION_CREATED",
        details=f"Registered institution: {inst.name} ({inst.code})",
        user_id=current_user.id,
        target_type="Institution",
        target_id=str(inst.id),
        ip_address=client_ip,
    )

    return inst


@router.get("/{id}", response_model=InstitutionResponse)
def get_institution(id: int, db: Session = Depends(get_db)):
    inst = db.query(Institution).filter(Institution.id == id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found.")
    return inst


@router.put("/{id}", response_model=InstitutionResponse)
def update_institution(
    id: int,
    inst_in: InstitutionUpdate,
    request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    inst = db.query(Institution).filter(Institution.id == id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found.")

    for field, value in inst_in.model_dump(exclude_unset=True).items():
        setattr(inst, field, value)

    db.commit()
    db.refresh(inst)

    client_ip = get_client_identifier(request)
    AuditService.log_event(
        db,
        action="INSTITUTION_UPDATED",
        details=f"Updated institution: {inst.name} ({inst.code})",
        user_id=current_user.id,
        target_type="Institution",
        target_id=str(inst.id),
        ip_address=client_ip,
    )

    return inst
