import io
from xml.sax.saxutils import escape
import qrcode
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
    KeepTogether,
    HRFlowable,
)
from reportlab.lib.units import inch

from app.models.verification import VerificationResult, VerificationStatus

STATUS_COLORS = {
    VerificationStatus.VERIFIED: colors.HexColor("#059669"),
    VerificationStatus.SUSPICIOUS: colors.HexColor("#D97706"),
    VerificationStatus.UNVERIFIED: colors.HexColor("#4B5563"),
    VerificationStatus.INVALID: colors.HexColor("#DC2626"),
}


def _safe(value: object, fallback: str = "") -> str:
    if value is None:
        return escape(fallback)
    return escape(str(value))


class VerificationReportGenerator:
    """
    Generates official, downloadable, tamper-evident PDF verification reports
    using ReportLab.
    """

    @staticmethod
    def generate_pdf(verification: VerificationResult) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0F172A"),
        )
        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748B"),
        )
        section_style = ParagraphStyle(
            "SectionTitle",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=12,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
        )
        body_bold = ParagraphStyle(
            "ReportBodyBold",
            parent=body_style,
            fontName="Helvetica-Bold",
        )
        disclaimer_style = ParagraphStyle(
            "ReportDisclaimer",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#94A3B8"),
        )

        story = []

        # 1. Header: CertiVerify Brand + Verification ID
        header_data = [
            [
                Paragraph("<b>CertiVerify</b> | Academic Credential Security", title_style),
                Paragraph(
                    f"<b>REPORT ID:</b> {_safe(verification.verification_id)}<br/>"
                    f"<b>DATE:</b> {_safe(verification.created_at.strftime('%Y-%m-%d %H:%M UTC'))}",
                    subtitle_style,
                ),
            ]
        ]
        header_table = Table(header_data, colWidths=[3.8 * inch, 3.4 * inch])
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ]
            )
        )
        story.append(header_table)
        story.append(Spacer(1, 10))
        story.append(
            HRFlowable(
                width="100%",
                thickness=1.5,
                color=colors.HexColor("#CBD5E1"),
                spaceAfter=14,
            )
        )

        # 2. Status Banner
        status_color = STATUS_COLORS.get(
            verification.final_status, colors.HexColor("#1E293B")
        )
        banner_text = (
            f"<b>OFFICIAL VERIFICATION STATUS: {_safe(verification.final_status.value)}</b> "
            f"(Confidence: {int(verification.confidence_score * 100)}%)"
        )
        banner_style = ParagraphStyle(
            "StatusBanner",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.white,
            alignment=1,
        )
        banner_table = Table(
            [[Paragraph(banner_text, banner_style)]], colWidths=[7.2 * inch]
        )
        banner_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), status_color),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("CORNERPAD", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(banner_table)
        story.append(Spacer(1, 12))

        # 3. Executive Summary
        story.append(Paragraph("<b>Executive Summary:</b>", body_bold))
        story.append(Paragraph(_safe(verification.summary), body_style))
        story.append(Spacer(1, 6))
        story.append(
            Paragraph(
                f"<b>Recommended Action:</b> {_safe(verification.recommendation)}",
                body_style,
            )
        )
        story.append(Spacer(1, 10))

        # 4. Extracted Document vs Trusted Database Comparison Table
        story.append(Paragraph("Certificate Field Comparison &amp; Audit", section_style))

        ocr = verification.document.ocr_result if verification.document else None
        trusted = verification.trusted_certificate
        matching_fields = verification.matching_fields or []
        mismatching_fields = verification.mismatching_fields or []

        table_rows = [
            [
                Paragraph("<b>Field Name</b>", body_bold),
                Paragraph("<b>Extracted (OCR / Doc)</b>", body_bold),
                Paragraph("<b>Trusted Registry Record</b>", body_bold),
                Paragraph("<b>Alignment</b>", body_bold),
            ],
            [
                Paragraph("Certificate ID", body_style),
                Paragraph(
                    _safe(ocr.extracted_certificate_id if ocr else None, "Not Detected"),
                    body_style,
                ),
                Paragraph(
                    _safe(trusted.certificate_id if trusted else None, "Not in Registry"),
                    body_style,
                ),
                Paragraph(
                    "MATCH"
                    if trusted
                    and ocr
                    and ocr.extracted_certificate_id
                    and ocr.extracted_certificate_id.lower()
                    == trusted.certificate_id.lower()
                    else ("NO RECORD" if not trusted else "MISMATCH"),
                    body_bold,
                ),
            ],
            [
                Paragraph("Student Name", body_style),
                Paragraph(
                    _safe(ocr.extracted_student_name if ocr else None, "Not Detected"),
                    body_style,
                ),
                Paragraph(_safe(trusted.student_name if trusted else None, "-"), body_style),
                Paragraph(
                    "MATCH"
                    if any(
                        m.get("field_name") == "Student Name" and m.get("is_match")
                        for m in matching_fields
                    )
                    else (
                        "MISMATCH"
                        if any(
                            m.get("field_name") == "Student Name"
                            for m in mismatching_fields
                        )
                        else "-"
                    ),
                    body_bold,
                ),
            ],
            [
                Paragraph("Course / Degree", body_style),
                Paragraph(
                    _safe(ocr.extracted_course if ocr else None, "Not Detected"),
                    body_style,
                ),
                Paragraph(_safe(trusted.course_name if trusted else None, "-"), body_style),
                Paragraph(
                    "MATCH"
                    if any(
                        m.get("field_name") == "Course / Degree" and m.get("is_match")
                        for m in matching_fields
                    )
                    else (
                        "MISMATCH"
                        if any(
                            m.get("field_name") == "Course / Degree"
                            for m in mismatching_fields
                        )
                        else "-"
                    ),
                    body_bold,
                ),
            ],
            [
                Paragraph("Graduation Year", body_style),
                Paragraph(
                    _safe(
                        str(ocr.extracted_graduation_year)
                        if ocr and ocr.extracted_graduation_year
                        else None,
                        "Not Detected",
                    ),
                    body_style,
                ),
                Paragraph(
                    _safe(str(trusted.graduation_year) if trusted else None, "-"),
                    body_style,
                ),
                Paragraph(
                    "MATCH"
                    if any(
                        m.get("field_name") == "Graduation Year" and m.get("is_match")
                        for m in matching_fields
                    )
                    else (
                        "MISMATCH"
                        if any(
                            m.get("field_name") == "Graduation Year"
                            for m in mismatching_fields
                        )
                        else "-"
                    ),
                    body_bold,
                ),
            ],
        ]

        comp_table = Table(
            table_rows, colWidths=[1.5 * inch, 2.2 * inch, 2.2 * inch, 1.3 * inch]
        )
        comp_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(comp_table)
        story.append(Spacer(1, 12))

        # 5. Multi-Point Verification Checks Breakdown
        story.append(Paragraph("Independent Verification Checks Breakdown", section_style))
        check_rows = [
            [
                Paragraph("<b>Check Category</b>", body_bold),
                Paragraph("<b>Result</b>", body_bold),
                Paragraph("<b>Technical Findings &amp; Evidence</b>", body_bold),
            ]
        ]
        for chk in verification.checks:
            res_color = (
                "#059669"
                if chk.status.value == "PASS"
                else ("#DC2626" if chk.status.value == "FAIL" else "#D97706")
            )
            res_cell = Paragraph(
                f"<font color='{res_color}'><b>{_safe(chk.status.value)}</b></font>",
                body_style,
            )
            check_rows.append(
                [
                    Paragraph(_safe(chk.check_name), body_style),
                    res_cell,
                    Paragraph(_safe(chk.details), body_style),
                ]
            )

        checks_table = Table(
            check_rows, colWidths=[2.0 * inch, 1.0 * inch, 4.2 * inch]
        )
        checks_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(checks_table)
        story.append(Spacer(1, 14))

        # 6. Cryptographic Seal QR & Disclaimer Footer
        qr = qrcode.QRCode(box_size=3, border=1)
        qr.add_data(
            f"https://certiverify.local/verification/{verification.verification_id}"
        )
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")

        qr_buffer = io.BytesIO()
        qr_img.save(qr_buffer, format="PNG")
        qr_buffer.seek(0)
        report_qr = RLImage(qr_buffer, width=1.1 * inch, height=1.1 * inch)

        limitations_text = _safe(
            getattr(verification, "limitations", None),
            "Automated verification matches against authorized registered consortium databases.",
        )
        footer_data = [
            [
                report_qr,
                Paragraph(
                    f"<b>Document SHA-256 Digest:</b><br/>"
                    f"<font face='Courier' size=7>{_safe(verification.document.file_sha256 if verification.document else None, 'N/A')}</font><br/><br/>"
                    f"<b>Notice &amp; Verification Limitations:</b><br/>"
                    f"{limitations_text} This verification report was generated algorithmically based on computer vision, cryptographic matching, and registered consortium databases. Results reflect data available at generation time.",
                    disclaimer_style,
                ),
            ]
        ]
        footer_table = Table(footer_data, colWidths=[1.3 * inch, 5.9 * inch])
        footer_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )

        story.append(KeepTogether([footer_table]))

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
