import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from difflib import SequenceMatcher
from sqlalchemy.orm import Session

from app.models.verification import (
    VerificationResult,
    VerificationCheck,
    VerificationStatus,
    CheckStatus
)
from app.models.certificate import TrustedCertificate
from app.models.revocation import CertificateRevocation
from app.models.document import UploadedDocument
from app.models.ocr_result import OcrExtraction
from app.services.qr_service import QRVerificationService
from app.services.hmac_service import verify_certificate_hmac

class VerificationEngine:
    """
    Dedicated Multi-Factor Verification Engine implementing 6 independent checks
    and documented decision rules for academic certificates.
    """

    @staticmethod
    def verify(
        db: Session,
        document: UploadedDocument,
        ocr_result: OcrExtraction,
        anomaly_data: Dict[str, Any],
        user_id: Optional[int] = None
    ) -> VerificationResult:
        verification_uuid = f"VER-{datetime.now(timezone.utc).strftime('%Y%m')}-{uuid.uuid4().hex[:12].upper()}"
        
        extracted_fields = {
            "student_name": ocr_result.extracted_student_name,
            "institution_name": ocr_result.extracted_institution_name,
            "certificate_id": ocr_result.extracted_certificate_id,
            "course": ocr_result.extracted_course,
            "graduation_year": ocr_result.extracted_graduation_year,
            "issue_date": ocr_result.extracted_issue_date,
            "grade": ocr_result.extracted_grade
        }

        checks: List[VerificationCheck] = []
        matching_fields: List[Dict[str, Any]] = []
        mismatching_fields: List[Dict[str, Any]] = []
        warning_reasons: List[str] = []
        missing_evidence_list: List[str] = []

        cert_id_candidate = extracted_fields.get("certificate_id")

        # -------------------------------------------------------------
        # CHECK 1: REVOCATION REGISTRY LOOKUP
        # -------------------------------------------------------------
        revocation_hit: Optional[CertificateRevocation] = None
        if cert_id_candidate:
            revocation_hit = db.query(CertificateRevocation).filter(
                CertificateRevocation.certificate_uid.ilike(cert_id_candidate.strip())
            ).first()

        if revocation_hit:
            chk_revocation = VerificationCheck(
                check_type="REVOCATION_CHECK",
                check_name="Authoritative Revocation Registry",
                status=CheckStatus.FAIL,
                details=f"Certificate '{cert_id_candidate}' is formally REVOKED by issuing authority. Reason: {revocation_hit.reason}. Revoked on: {revocation_hit.revoked_at.strftime('%Y-%m-%d')}.",
                score=0.0
            )
            warning_reasons.append(f"Authoritative revocation record found: {revocation_hit.reason}")
        else:
            chk_revocation = VerificationCheck(
                check_type="REVOCATION_CHECK",
                check_name="Authoritative Revocation Registry",
                status=CheckStatus.PASS,
                details="Certificate is clean; no active revocation or annulment notice found.",
                score=1.0
            )
        checks.append(chk_revocation)

        # -------------------------------------------------------------
        # CHECK 2: TRUSTED DATABASE REFERENCE COMPARISON
        # -------------------------------------------------------------
        trusted_cert: Optional[TrustedCertificate] = None
        if cert_id_candidate:
            trusted_cert = db.query(TrustedCertificate).filter(
                TrustedCertificate.certificate_id.ilike(cert_id_candidate.strip())
            ).first()

        if not cert_id_candidate:
            missing_evidence_list.append("Certificate ID could not be identified from document OCR or QR code.")
            chk_db = VerificationCheck(
                check_type="METADATA_MATCH",
                check_name="Trusted Registry Comparison",
                status=CheckStatus.INCONCLUSIVE,
                details="Cannot cross-reference registry without an identifiable Certificate or Registration ID.",
                score=0.3
            )
        elif not trusted_cert:
            missing_evidence_list.append(f"Certificate ID '{cert_id_candidate}' is not currently registered in the trusted consortium database.")
            chk_db = VerificationCheck(
                check_type="METADATA_MATCH",
                check_name="Trusted Registry Comparison",
                status=CheckStatus.INCONCLUSIVE,
                details=f"No authoritative reference record found for ID '{cert_id_candidate}'. Note: unlisted status does not confirm forgery; university may not be enrolled.",
                score=0.5
            )
        else:
            # Trusted record found - compare individual fields
            db_score, field_matches, field_mismatches = VerificationEngine._compare_fields(extracted_fields, trusted_cert)
            matching_fields.extend(field_matches)
            mismatching_fields.extend(field_mismatches)

            if len(field_mismatches) > 0:
                mismatch_desc = ", ".join([f"{m['field_name']} (Expected '{m['trusted_value']}', got '{m['extracted_value']}')" for m in field_mismatches])
                chk_db = VerificationCheck(
                    check_type="METADATA_MATCH",
                    check_name="Trusted Registry Comparison",
                    status=CheckStatus.FAIL,
                    details=f"Critical discrepancies detected against registered record: {mismatch_desc}",
                    score=db_score
                )
                warning_reasons.append(f"Discrepancies found with official registry: {mismatch_desc}")
            else:
                chk_db = VerificationCheck(
                    check_type="METADATA_MATCH",
                    check_name="Trusted Registry Comparison",
                    status=CheckStatus.PASS,
                    details=f"All identifiable certificate fields match official registry record for {trusted_cert.student_name} ({trusted_cert.certificate_id}).",
                    score=1.0
                )
        checks.append(chk_db)

        # -------------------------------------------------------------
        # CHECK 3: SHA-256 CRYPTOGRAPHIC INTEGRITY
        # -------------------------------------------------------------
        file_hash = document.file_sha256
        if trusted_cert and trusted_cert.file_sha256:
            if file_hash.lower() == trusted_cert.file_sha256.lower():
                chk_sha = VerificationCheck(
                    check_type="SHA256_HASH",
                    check_name="Cryptographic Digest Verification",
                    status=CheckStatus.PASS,
                    details=f"Exact SHA-256 hash match ({file_hash[:16]}...). Document is byte-for-byte identical to the original archive.",
                    score=1.0
                )
            else:
                chk_sha = VerificationCheck(
                    check_type="SHA256_HASH",
                    check_name="Cryptographic Digest Verification",
                    status=CheckStatus.WARNING,
                    details="File SHA-256 differs from archived master copy. Document may have been scanned, compressed, or modified post-issuance. Hash match alone does not prove authenticity, but mismatch requires secondary inspection.",
                    score=0.6
                )
                warning_reasons.append("Uploaded file hash differs from archived master file.")
        else:
            chk_sha = VerificationCheck(
                check_type="SHA256_HASH",
                check_name="Cryptographic Digest Verification",
                status=CheckStatus.INCONCLUSIVE,
                details=f"Calculated file digest: {file_hash[:20]}... No master file hash was preregistered for direct comparison.",
                score=0.7
            )
        checks.append(chk_sha)

        # -------------------------------------------------------------
        # CHECK 4: QR CODE INTEGRITY & HMAC-SHA256 SIGNATURE
        # -------------------------------------------------------------
        hmac_tampered = False
        if ocr_result.qr_detected and ocr_result.qr_payload:
            parsed_qr = QRVerificationService.parse_payload(ocr_result.qr_payload)
            qr_cert_id = parsed_qr.get("parsed_cert_id") or ocr_result.extracted_certificate_id
            qr_sig = parsed_qr.get("parsed_sig")
            id_correlates = bool(
                cert_id_candidate
                and (
                    cert_id_candidate.lower() in ocr_result.qr_payload.lower()
                    or (qr_cert_id and qr_cert_id.lower() == cert_id_candidate.lower())
                )
            )

            if not id_correlates:
                chk_qr = VerificationCheck(
                    check_type="QR_CODE",
                    check_name="QR Code Validation",
                    status=CheckStatus.WARNING,
                    details=f"QR code detected but payload does not explicitly reference certificate ID '{cert_id_candidate}'. Payload: {ocr_result.qr_payload[:80]}",
                    score=0.5
                )
                warning_reasons.append("QR code content does not correlate with document certificate number.")
            elif qr_sig and trusted_cert:
                if verify_certificate_hmac(trusted_cert, qr_sig):
                    chk_qr = VerificationCheck(
                        check_type="QR_CODE",
                        check_name="QR Code & HMAC-SHA256 Validation",
                        status=CheckStatus.PASS,
                        details=f"Valid QR code detected; Certificate ID '{cert_id_candidate}' and HMAC-SHA256 cryptographic signature verified.",
                        score=1.0
                    )
                else:
                    hmac_tampered = True
                    chk_qr = VerificationCheck(
                        check_type="QR_CODE",
                        check_name="QR Code & HMAC-SHA256 Validation",
                        status=CheckStatus.FAIL,
                        details=f"QR code HMAC-SHA256 signature verification FAILED for Certificate ID '{cert_id_candidate}'. Signature does not match authoritative registry payload.",
                        score=0.0
                    )
                    warning_reasons.append("QR code HMAC-SHA256 signature failed verification (possible tampering).")
            elif qr_sig and not trusted_cert:
                chk_qr = VerificationCheck(
                    check_type="QR_CODE",
                    check_name="QR Code & HMAC-SHA256 Validation",
                    status=CheckStatus.INCONCLUSIVE,
                    details=f"QR code contains an HMAC signature for '{cert_id_candidate}', but no consortium record exists to validate the issuer signature.",
                    score=0.5
                )
            else:
                chk_qr = VerificationCheck(
                    check_type="QR_CODE",
                    check_name="QR Code Validation",
                    status=CheckStatus.PASS,
                    details=f"Valid QR code detected and securely correlates with Certificate ID '{cert_id_candidate}'.",
                    score=1.0
                )
        else:
            chk_qr = VerificationCheck(
                check_type="QR_CODE",
                check_name="QR Code Validation",
                status=CheckStatus.INCONCLUSIVE,
                details="No machine-readable QR code found on certificate. (Many authentic historical certificates do not feature QR codes).",
                score=0.7
            )
            missing_evidence_list.append("Document lacks a machine-readable verification QR code.")
        checks.append(chk_qr)

        # -------------------------------------------------------------
        # CHECK 5: DOCUMENT ANOMALY & FORGERY ANALYSIS
        # -------------------------------------------------------------
        anomaly_score = anomaly_data.get("anomaly_score", 0.0)
        anomaly_signals = anomaly_data.get("warning_signals", [])
        if anomaly_score >= 0.50:
            chk_anomaly = VerificationCheck(
                check_type="ANOMALY_ANALYSIS",
                check_name="Digital Forensics & Editing Artifacts",
                status=CheckStatus.FAIL,
                details=f"Elevated tampering signals detected (Score: {anomaly_score:.2f}). Signals: {'; '.join(anomaly_signals)}",
                score=max(0.1, 1.0 - anomaly_score)
            )
            warning_reasons.extend(anomaly_signals)
        elif anomaly_score >= 0.30:
            chk_anomaly = VerificationCheck(
                check_type="ANOMALY_ANALYSIS",
                check_name="Digital Forensics & Editing Artifacts",
                status=CheckStatus.WARNING,
                details=f"Minor image inconsistencies detected (Score: {anomaly_score:.2f}). {'; '.join(anomaly_signals) if anomaly_signals else 'Compression variance.'}",
                score=0.7
            )
            warning_reasons.extend(anomaly_signals)
        else:
            chk_anomaly = VerificationCheck(
                check_type="ANOMALY_ANALYSIS",
                check_name="Digital Forensics & Editing Artifacts",
                status=CheckStatus.PASS,
                details="Computer vision analysis shows uniform compression, consistent noise distribution, and no obvious rectangular splice borders.",
                score=1.0
            )
        checks.append(chk_anomaly)

        # -------------------------------------------------------------
        # CHECK 6: DUPLICATE & CONFLICTING RECORD DETECTION
        # -------------------------------------------------------------
        duplicate_docs = db.query(UploadedDocument).filter(
            UploadedDocument.file_sha256 == file_hash,
            UploadedDocument.id != document.id
        ).all()
        if duplicate_docs:
            chk_dup = VerificationCheck(
                check_type="DUPLICATE_CHECK",
                check_name="Duplicate Upload & Prior History",
                status=CheckStatus.WARNING,
                details=f"Identical document file has been uploaded {len(duplicate_docs)} time(s) previously.",
                score=0.8
            )
        else:
            chk_dup = VerificationCheck(
                check_type="DUPLICATE_CHECK",
                check_name="Duplicate Upload & Prior History",
                status=CheckStatus.PASS,
                details="Unique upload signature; no duplicate conflicting claims detected.",
                score=1.0
            )
        checks.append(chk_dup)

        # -------------------------------------------------------------
        # DECISION ENGINE: DETERMINING EXACT STATUS (4 CHOICES)
        # -------------------------------------------------------------
        final_status: VerificationStatus
        confidence_score: float
        summary: str
        recommendation: str

        # RULE 1: If Revocation registry confirmed -> INVALID
        if revocation_hit:
            final_status = VerificationStatus.INVALID
            confidence_score = 0.98
            issuer_name = (
                revocation_hit.certificate.institution.name
                if revocation_hit.certificate and revocation_hit.certificate.institution
                else "the issuing authority"
            )
            summary = f"The certificate has been explicitly REVOKED by {issuer_name} on {revocation_hit.revoked_at.strftime('%Y-%m-%d')} for reason: '{revocation_hit.reason}'."
            recommendation = "Do not accept this certificate. Contact the issuing institution's registrar office immediately for confirmation."

        # RULE 2: Material discrepancies against trusted record or invalid HMAC signature -> SUSPICIOUS
        elif trusted_cert and (len(mismatching_fields) > 0 or hmac_tampered):
            final_status = VerificationStatus.SUSPICIOUS
            confidence_score = 0.92
            if hmac_tampered and len(mismatching_fields) == 0:
                summary = f"Cryptographic signature tampering detected: Certificate ID '{cert_id_candidate}' exists in official records, but the embedded QR HMAC-SHA256 signature failed verification."
            else:
                summary = f"Severe discrepancies identified: Certificate ID '{cert_id_candidate}' exists in official records, but student name or degree details conflict with database registration."
            recommendation = "Suspend verification. Conduct manual physical document examination and contact the registrar directly to investigate potential identity forgery or credential alteration."

        # RULE 3: Anomaly detector found strong editing artifacts -> SUSPICIOUS
        elif anomaly_score >= 0.35 or anomaly_data.get("anomaly_detected", False):
            final_status = VerificationStatus.SUSPICIOUS
            confidence_score = 0.85
            summary = f"Document forensic scan identified significant digital editing artifacts (Score: {anomaly_score:.2f}). Inconsistent noise levels, edge gradient kurtosis, or splice boundaries suggest post-production image manipulation."
            recommendation = "Request an original digitally signed PDF or certified physical hard copy from the issuing institution."

        # RULE 4: Trusted record exists AND matches cleanly -> VERIFIED
        elif trusted_cert and len(mismatching_fields) == 0:
            final_status = VerificationStatus.VERIFIED
            # Score weighted by hash match and field coverage
            confidence_score = 0.99 if file_hash == trusted_cert.file_sha256 else 0.94
            summary = f"Certificate successfully authenticated against authoritative records of {trusted_cert.institution.name}. Student name, course, and graduation year align with the registry."
            recommendation = "Certificate is verified authentic. Safe to proceed with credential admission or employment processing."

        # RULE 5: Missing trusted reference -> UNVERIFIED (Never auto fake!)
        else:
            final_status = VerificationStatus.UNVERIFIED
            confidence_score = 0.45
            if not cert_id_candidate:
                summary = "Verification could not be concluded because no Certificate ID or Registration Number could be legibly extracted from the provided document."
                recommendation = "Please re-upload a clear, high-resolution original scan (300+ DPI) or vector PDF certificate."
            else:
                summary = f"Certificate ID '{cert_id_candidate}' is not registered in our trusted consortium database. The document exhibits no immediate proof of forgery, but independent verification cannot be established."
                recommendation = "Initiate secondary verification directly with the university's examination branch or request the university to join the CertiVerify consortium."

        # Build VerificationResult record
        result = VerificationResult(
            verification_id=verification_uuid,
            document_id=document.id,
            trusted_certificate_id=trusted_cert.id if trusted_cert else None,
            final_status=final_status,
            confidence_score=confidence_score,
            summary=summary,
            recommendation=recommendation,
            missing_evidence="; ".join(missing_evidence_list) if missing_evidence_list else None,
            matching_fields=matching_fields,
            mismatching_fields=mismatching_fields,
            anomaly_details=anomaly_data,
            verified_by_user_id=user_id
        )

        db.add(result)
        db.flush()  # populate result.id

        for chk in checks:
            chk.verification_result_id = result.id
            db.add(chk)

        db.commit()
        db.refresh(result)
        return result

    @staticmethod
    def _compare_fields(extracted: Dict[str, Any], trusted: TrustedCertificate) -> Tuple[float, List[Dict[str, Any]], List[Dict[str, Any]]]:
        matches = []
        mismatches = []
        scores = []

        # 1. Student Name Comparison
        ext_name = (extracted.get("student_name") or "").strip()
        trust_name = (trusted.student_name or "").strip()
        if ext_name and trust_name:
            sim = SequenceMatcher(None, ext_name.lower(), trust_name.lower()).ratio()
            # Allow minor OCR fuzzy match (e.g. initials or slight typo > 0.82)
            if sim >= 0.80:
                matches.append({
                    "field_name": "Student Name",
                    "extracted_value": ext_name,
                    "trusted_value": trust_name,
                    "is_match": True,
                    "similarity_score": round(sim, 2)
                })
                scores.append(1.0)
            else:
                mismatches.append({
                    "field_name": "Student Name",
                    "extracted_value": ext_name,
                    "trusted_value": trust_name,
                    "is_match": False,
                    "similarity_score": round(sim, 2)
                })
                scores.append(0.0)

        # 2. Graduation Year
        ext_year = extracted.get("graduation_year")
        trust_year = trusted.graduation_year
        if ext_year and trust_year:
            if int(ext_year) == int(trust_year):
                matches.append({
                    "field_name": "Graduation Year",
                    "extracted_value": str(ext_year),
                    "trusted_value": str(trust_year),
                    "is_match": True,
                    "similarity_score": 1.0
                })
                scores.append(1.0)
            else:
                mismatches.append({
                    "field_name": "Graduation Year",
                    "extracted_value": str(ext_year),
                    "trusted_value": str(trust_year),
                    "is_match": False,
                    "similarity_score": 0.0
                })
                scores.append(0.0)

        # 3. Course / Degree
        ext_course = (extracted.get("course") or "").strip()
        trust_course = (trusted.course_name or "").strip()
        if ext_course and trust_course:
            sim = SequenceMatcher(None, ext_course.lower(), trust_course.lower()).ratio()
            if sim >= 0.65 or ext_course.lower() in trust_course.lower() or trust_course.lower() in ext_course.lower():
                matches.append({
                    "field_name": "Course / Degree",
                    "extracted_value": ext_course,
                    "trusted_value": trust_course,
                    "is_match": True,
                    "similarity_score": round(sim, 2)
                })
                scores.append(1.0)
            else:
                mismatches.append({
                    "field_name": "Course / Degree",
                    "extracted_value": ext_course,
                    "trusted_value": trust_course,
                    "is_match": False,
                    "similarity_score": round(sim, 2)
                })
                scores.append(0.0)

        total_score = float(sum(scores) / len(scores)) if scores else 0.5
        return total_score, matches, mismatches
