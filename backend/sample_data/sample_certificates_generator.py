import io
import os
from pathlib import Path
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageFilter

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

try:
    import pypdfium2 as pdfium
except Exception:
    pdfium = None
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage
)
from reportlab.lib.units import inch

SAMPLE_DIR = Path(__file__).resolve().parent / "generated_samples"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

def create_certificate_pdf(
    filename: str,
    institution_name: str,
    certificate_id: str,
    student_name: str,
    course_name: str,
    graduation_year: int,
    issue_date: str,
    grade: str,
    qr_payload: str
) -> Path:
    out_path = SAMPLE_DIR / filename
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=landscape(letter),
        rightMargin=40,
        leftMargin=40,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()
    
    inst_style = ParagraphStyle(
        'InstTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        alignment=1,
        textColor=colors.HexColor("#0F172A")
    )
    cert_title = ParagraphStyle(
        'CertHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=1,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=10,
        spaceAfter=15
    )
    body_center = ParagraphStyle(
        'CertBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=13,
        leading=20,
        alignment=1,
        textColor=colors.HexColor("#334155")
    )
    student_style = ParagraphStyle(
        'StudentName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=10,
        spaceAfter=10
    )
    degree_style = ParagraphStyle(
        'DegreeStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        alignment=1,
        textColor=colors.HexColor("#1E40AF"),
        spaceBefore=5,
        spaceAfter=10
    )
    meta_style = ParagraphStyle(
        'MetaStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#64748B")
    )

    story = []

    # Institution
    story.append(Paragraph(institution_name.upper(), inst_style))
    story.append(Paragraph("OFFICIAL CERTIFICATE OF CONFERRAL", cert_title))
    story.append(Paragraph("This is to certify that", body_center))
    story.append(Paragraph(student_name, student_style))
    story.append(Paragraph("has successfully fulfilled all academic curriculum requirements for the Degree of", body_center))
    story.append(Paragraph(course_name, degree_style))
    story.append(Paragraph(f"Graduated in the year <b>{graduation_year}</b> with academic standing: <b>{grade}</b>.", body_center))
    story.append(Spacer(1, 25))

    # Generate QR Code
    qr = qrcode.QRCode(box_size=4, border=1)
    qr.add_data(qr_payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buf = io.BytesIO()
    qr_img.save(qr_buf, format="PNG")
    qr_buf.seek(0)
    rl_qr = RLImage(qr_buf, width=1.1 * inch, height=1.1 * inch)

    # Footer Table with Certificate Details, QR Code, and Official Seal Signature
    footer_data = [
        [
            Paragraph(
                f"<b>Certificate ID:</b> {certificate_id}<br/>"
                f"<b>Date of Issue:</b> {issue_date}<br/>"
                f"<b>Verification Portal:</b> https://certiverify.local/verify",
                meta_style
            ),
            rl_qr,
            Paragraph(
                "<b>OFFICIAL REGISTRAR SEAL</b><br/>"
                "Digitally Verified & Cataloged<br/>"
                "Consortium Academic Registry",
                meta_style
            )
        ]
    ]
    footer_table = Table(footer_data, colWidths=[3.2 * inch, 1.6 * inch, 3.2 * inch])
    footer_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('LINEABOVE', (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
        ('TOPPADDING', (0, 0), (-1, -1), 10)
    ]))
    story.append(footer_table)

    doc.build(story)
    return out_path

def create_tampered_image(base_pdf_path: Path, output_filename: str) -> Path:
    """Renders PDF to simulated scan and applies editing artifacts (whiteout patch over paper tint)."""
    if fitz is not None:
        doc = fitz.open(str(base_pdf_path))
        page = doc[0]
        pix = page.get_pixmap(dpi=200)
        img_data = pix.tobytes("png")
        doc.close()
        pil_img = Image.open(io.BytesIO(img_data)).convert("RGB")
    elif pdfium is not None:
        pdf_doc = pdfium.PdfDocument(str(base_pdf_path))
        page = pdf_doc[0]
        pil_img = page.render(scale=200 / 72.0).to_pil().convert("RGB")
        pdf_doc.close()
    else:
        raise RuntimeError("Neither PyMuPDF nor pypdfium2 is available to render PDF to image.")
    np_img = np.array(pil_img, dtype=np.int16)
    
    # Simulate realistic scanned paper grain
    mask_white = np.all(np_img > 240, axis=2)
    np_img[mask_white] = [236, 233, 224] # parchment background
    noise = np.random.normal(0, 5, np_img.shape).astype(np.int16)
    np_img = np.clip(np_img + noise, 0, 255).astype(np.uint8)
    
    pil_img = Image.fromarray(np_img)
    draw = ImageDraw.Draw(pil_img)

    # Draw suspicious rectangular white patch over student name region
    w, h = pil_img.size
    box_x0 = int(w * 0.25)
    box_y0 = int(h * 0.38)
    box_x1 = int(w * 0.75)
    box_y1 = int(h * 0.46)
    
    # Overwrite with pure white patch (simulating whiteout / cutout overlay)
    draw.rectangle([box_x0, box_y0, box_x1, box_y1], fill=(255, 255, 255), outline=(210, 210, 210))
    draw.text((box_x0 + 40, box_y0 + 10), "TAMPERED STUDENT NAME (FORGERY)", fill=(0, 0, 0))

    out_path = SAMPLE_DIR / output_filename
    pil_img.save(out_path, format="PNG")
    return out_path

def generate_all_samples():
    print("Generating authentic sample certificate (VERIFIED)...")
    p1 = create_certificate_pdf(
        filename="authentic_certificate.pdf",
        institution_name="Massachusetts Institute of Technology",
        certificate_id="CERT-2024-8841",
        student_name="Alice Johnson",
        course_name="Bachelor of Technology in Computer Science",
        graduation_year=2024,
        issue_date="2024-06-15",
        grade="First Class with Distinction",
        qr_payload="certiverify://verify?cert_id=CERT-2024-8841"
    )

    print("Generating tampered metadata certificate (SUSPICIOUS)...")
    p2 = create_certificate_pdf(
        filename="tampered_name_certificate.pdf",
        institution_name="Massachusetts Institute of Technology",
        certificate_id="CERT-2024-8841",
        student_name="Malicious Actor",  # Tampered name on valid ID
        course_name="Bachelor of Technology in Computer Science",
        graduation_year=2024,
        issue_date="2024-06-15",
        grade="First Class with Distinction",
        qr_payload="certiverify://verify?cert_id=CERT-2024-8841"
    )

    print("Generating revoked certificate (INVALID)...")
    p3 = create_certificate_pdf(
        filename="revoked_certificate.pdf",
        institution_name="Visvesvaraya Technological University",
        certificate_id="CERT-2022-7719",
        student_name="Rajesh Kumar",
        course_name="Bachelor of Engineering in Information Science",
        graduation_year=2022,
        issue_date="2022-08-10",
        grade="First Class",
        qr_payload="certiverify://verify?cert_id=CERT-2022-7719"
    )

    print("Generating unlisted certificate (UNVERIFIED)...")
    p4 = create_certificate_pdf(
        filename="unregistered_certificate.pdf",
        institution_name="Global Tech University",
        certificate_id="CERT-2026-UNKNOWN",
        student_name="David Brown",
        course_name="Diploma in Artificial Intelligence",
        graduation_year=2025,
        issue_date="2025-01-10",
        grade="First Class",
        qr_payload="certiverify://verify?cert_id=CERT-2026-UNKNOWN"
    )

    print("Generating tampered image certificate (SUSPICIOUS)...")
    p5 = create_tampered_image(p1, "tampered_image_certificate.png")

    print(f"All 5 sample certificates generated successfully in: {SAMPLE_DIR}")

if __name__ == "__main__":
    generate_all_samples()
