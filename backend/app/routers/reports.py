from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.dependencies import get_current_user_optional
from app.database import get_db
from app.models.document import UploadedDocument
from app.models.user import User
from app.models.verification import VerificationResult
from app.routers.verify import _check_verification_access
from app.services.report_generator import VerificationReportGenerator

router = APIRouter(prefix="/reports", tags=["PDF Verification Reports"])


@router.get("/verification/{verification_id}/pdf")
def download_verification_report(
    verification_id: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    verification = (
        db.query(VerificationResult)
        .options(
            joinedload(VerificationResult.document).joinedload(UploadedDocument.ocr_result),
            joinedload(VerificationResult.trusted_certificate),
            selectinload(VerificationResult.checks),
        )
        .filter(VerificationResult.verification_id == verification_id)
        .first()
    )
    if not verification:
        raise HTTPException(status_code=404, detail="Verification record not found.")

    _check_verification_access(verification, current_user)

    pdf_bytes = VerificationReportGenerator.generate_pdf(verification)
    filename = f"CertiVerify_Report_{verification.verification_id}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
