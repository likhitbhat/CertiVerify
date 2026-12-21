import io
from xml.sax.saxutils import escape
import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.certificate import TrustedCertificate
from app.services.hmac_service import (
    build_verification_qr_url,
    compute_certificate_hmac_for_record,
)


def _safe(value: object, fallback: str = "") -> str:
    if value is None:
        return escape(fallback)
    return escape(str(value))


class CertificatePDFGenerator:
    """
    Generates official, downloadable Digital Certificate PDFs embedding
    a unique Certificate ID, HMAC-SHA256 seal, and verification QR code.
    """

    @staticmethod
    def generate_pdf(cert: TrustedCertificate) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(letter),
            rightMargin=44,
            leftMargin=44,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()

        inst_style = ParagraphStyle(
            "CertInstTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            alignment=1,
            textColor=colors.HexColor("#0F172A"),
        )
        cert_title = ParagraphStyle(
            "CertHeader",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            alignment=1,
            textColor=colors.HexColor("#1E3A8A"),
            spaceBefore=8,
            spaceAfter=14,
        )
        body_center = ParagraphStyle(
            "CertBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=18,
            alignment=1,
            textColor=colors.HexColor("#334155"),
        )
        student_style = ParagraphStyle(
            "CertStudentName",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            alignment=1,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=10,
            spaceAfter=10,
        )
        degree_style = ParagraphStyle(
            "CertDegreeStyle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            alignment=1,
            textColor=colors.HexColor("#1E40AF"),
            spaceBefore=6,
            spaceAfter=10,
        )
        meta_style = ParagraphStyle(
            "CertMetaStyle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#475569"),
        )

        institution_name = (
            cert.institution.name
            if cert.institution and cert.institution.name
            else "Accredited Consortium University"
        )
        hmac_sig = cert.hmac_signature or compute_certificate_hmac_for_record(cert)
        qr_url = cert.qr_payload or build_verification_qr_url(
            cert.certificate_id, hmac_sig
        )

        story = [
            Paragraph(_safe(institution_name.upper()), inst_style),
            Paragraph("OFFICIAL DIGITAL CERTIFICATE OF CONFERRAL", cert_title),
            Paragraph("This is to certify that", body_center),
            Paragraph(_safe(cert.student_name), student_style),
            Paragraph(
                "has successfully fulfilled all academic curriculum requirements for the Degree of",
                body_center,
            ),
            Paragraph(_safe(cert.course_name), degree_style),
            Paragraph(
                f"Graduated in the year <b>{_safe(cert.graduation_year)}</b>"
                + (
                    f" with academic standing: <b>{_safe(cert.grade_or_marks)}</b>."
                    if cert.grade_or_marks
                    else "."
                ),
                body_center,
            ),
            Spacer(1, 22),
        ]

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=4,
            border=1,
        )
        qr.add_data(qr_url)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")
        qr_buf = io.BytesIO()
        qr_img.save(qr_buf, format="PNG")
        qr_buf.seek(0)
        rl_qr = RLImage(qr_buf, width=1.25 * inch, height=1.25 * inch)

        footer_data = [
            [
                Paragraph(
                    f"<b>Certificate ID:</b> {_safe(cert.certificate_id)}<br/>"
                    f"<b>Date of Issue:</b> {_safe(cert.issue_date)}<br/>"
                    f"<b>Degree Level:</b> {_safe(cert.degree_level)}",
                    meta_style,
                ),
                rl_qr,
                Paragraph(
                    "<b>CRYPTOGRAPHIC HMAC-SHA256 SEAL</b><br/>"
                    f"<font face='Courier' size='7'>{_safe(hmac_sig[:32])}<br/>{_safe(hmac_sig[32:])}</font><br/>"
                    "Scan QR code to verify online",
                    meta_style,
                ),
            ]
        ]

        footer_table = Table(
            footer_data, colWidths=[3.2 * inch, 1.8 * inch, 3.4 * inch]
        )
        footer_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (1, 0), (1, 0), "CENTER"),
                    ("LINEABOVE", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        story.append(footer_table)

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
