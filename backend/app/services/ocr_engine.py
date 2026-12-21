import io
import re
import time
import os
import cv2
import numpy as np
from PIL import Image
from typing import Dict, Any, Tuple, Optional
import pytesseract

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None

try:
    import pypdfium2 as pdfium
except Exception:
    pdfium = None

from app.config import settings
from app.services.qr_service import QRVerificationService
from app.services.anomaly_detector import DocumentAnomalyDetector

# Set Tesseract cmd if exists
if os.path.exists(settings.TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

class OCREngineService:
    """
    Complete Document Ingestion, OpenCV Preprocessing, PyMuPDF, and OCR Extraction Pipeline.
    Extracts raw text, detects QR codes, identifies anomalies, and extracts certificate metadata.
    """

    @staticmethod
    def process_document(file_bytes: bytes, file_ext: str) -> Dict[str, Any]:
        start_time = time.time()
        file_ext = file_ext.lower().replace(".", "")

        raw_text = ""
        img_bgr = None
        engine_used = "PyMuPDF"

        # 1. Extraction from PDF
        if file_ext == "pdf":
            try:
                if fitz is not None:
                    doc = fitz.open(stream=file_bytes, filetype="pdf")
                    first_page = doc[0]
                    raw_text = first_page.get_text("text").strip()

                    # Render page to image at 250 DPI for QR and anomaly scanning
                    pix = first_page.get_pixmap(dpi=250)
                    img_data = pix.tobytes("png")
                    nparr = np.frombuffer(img_data, np.uint8)
                    img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    doc.close()
                else:
                    engine_used = "pypdf+pypdfium2"
                    if PdfReader is not None:
                        reader = PdfReader(io.BytesIO(file_bytes))
                        if reader.pages:
                            raw_text = (reader.pages[0].extract_text() or "").strip()
                    if pdfium is not None:
                        pdf_doc = pdfium.PdfDocument(file_bytes)
                        if len(pdf_doc) > 0:
                            page = pdf_doc[0]
                            bitmap = page.render(scale=250 / 72.0)
                            pil_image = bitmap.to_pil().convert("RGB")
                            img_bgr = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
                        pdf_doc.close()

                # If PDF text is sparse/scanned, run OCR on rendered image
                if len(raw_text) < 40 and img_bgr is not None:
                    ocr_text = OCREngineService._run_tesseract(img_bgr)
                    if ocr_text and len(ocr_text) > len(raw_text):
                        raw_text = ocr_text
                        engine_used = f"{engine_used}+Tesseract"
            except Exception as e:
                raw_text = f"PDF text stream error: {str(e)}"
        else:
            # 2. Extraction from Image (PNG, JPG, JPEG)
            nparr = np.frombuffer(file_bytes, np.uint8)
            img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img_bgr is not None:
                preprocessed = OCREngineService._preprocess_image(img_bgr)
                raw_text = OCREngineService._run_tesseract(preprocessed)
                engine_used = "OpenCV+Tesseract"
            else:
                raw_text = ""

        # 3. QR Code Extraction
        qr_detected = False
        qr_payload = None
        parsed_qr = {}
        if img_bgr is not None:
            qr_detected, qr_payload, parsed_qr = QRVerificationService.decode_qr(img_bgr)

        # 4. OpenCV Document Anomaly Analysis
        anomaly_result = {}
        if img_bgr is not None:
            anomaly_result = DocumentAnomalyDetector.analyze_cv2_image(img_bgr, file_bytes)

        # 5. Semantic Field Extraction from Raw Text & QR hints
        fields, confidences = OCREngineService._extract_fields(raw_text, parsed_qr)

        # Calculate overall confidence
        valid_confs = [c for c in confidences.values() if c > 0]
        overall_confidence = float(np.mean(valid_confs)) if valid_confs else 0.2

        processing_time_ms = int((time.time() - start_time) * 1000)

        return {
            "raw_text": raw_text,
            "extracted_fields": fields,
            "field_confidences": confidences,
            "overall_confidence": round(overall_confidence, 2),
            "qr_detected": qr_detected,
            "qr_payload": qr_payload,
            "parsed_qr": parsed_qr,
            "anomaly_analysis": anomaly_result,
            "processing_time_ms": processing_time_ms,
            "engine_used": engine_used
        }

    @staticmethod
    def _preprocess_image(img_bgr: np.ndarray) -> np.ndarray:
        """Applies OpenCV deskew, denoising, and adaptive thresholding."""
        try:
            gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
            # Bilateral filter preserves sharp edges while smoothing texture
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)
            # Contrast Limited Adaptive Histogram Equalization (CLAHE)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(denoised)
            # Adaptive threshold
            thresh = cv2.adaptiveThreshold(
                enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2
            )
            return thresh
        except Exception:
            return img_bgr

    @staticmethod
    def _run_tesseract(image: np.ndarray) -> str:
        """Executes Tesseract OCR with safe fallback."""
        try:
            text = pytesseract.image_to_string(image, config="--psm 6")
            return text.strip()
        except Exception:
            # If tesseract binary not installed on machine, fallback gracefully
            try:
                # Try default mode without psm
                text = pytesseract.image_to_string(image)
                return text.strip()
            except Exception:
                return ""

    @staticmethod
    def _extract_fields(raw_text: str, parsed_qr: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, float]]:
        """
        Parses certificate fields using robust regular expressions and pattern recognition.
        Never hardcodes names or fabricate results.
        """
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        clean_text = " ".join(lines)

        fields = {
            "student_name": None,
            "institution_name": None,
            "certificate_id": None,
            "course": None,
            "graduation_year": None,
            "issue_date": None,
            "grade": None
        }
        confidences = {
            "student_name": 0.0,
            "institution_name": 0.0,
            "certificate_id": 0.0,
            "course": 0.0,
            "graduation_year": 0.0,
            "issue_date": 0.0,
            "grade": 0.0
        }

        # 1. Certificate ID
        cert_id_patterns = [
            r"(?:Certificate\s*(?:ID|No\.?|Number)|Registration\s*(?:No\.?|Number)|Roll\s*(?:No\.?|Number)|Cert\s*ID)[:\s\-#]+([A-Z0-9\-_]{4,25})",
            r"\b(CERT-\d{4}-[A-Z0-9]{3,10})\b",
            r"\b(ID:\s*([A-Z0-9\-]{4,20}))\b",
            r"\b([A-Z]{2,4}/\d{4}/\d{3,7})\b"
        ]
        for pat in cert_id_patterns:
            m = re.search(pat, raw_text, re.IGNORECASE)
            if m:
                fields["certificate_id"] = m.group(1).strip()
                confidences["certificate_id"] = 0.95
                break

        # Fallback to QR parsed ID if missing from OCR
        if not fields["certificate_id"] and parsed_qr.get("parsed_cert_id"):
            fields["certificate_id"] = parsed_qr["parsed_cert_id"]
            confidences["certificate_id"] = 0.90

        # 2. Student Name
        name_patterns = [
            r"(?:certify that|awarded to|conferred upon|certifies that|presented to)\s+(?:Mr\.?|Ms\.?|Mrs\.?|Dr\.?)?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})",
            r"Student\s*Name[:\s\-]+([A-Za-z\s\.]{3,35})(?:\n|\r|,|;)",
            r"Name\s*of\s*Candidate[:\s\-]+([A-Za-z\s\.]{3,35})(?:\n|\r|,|;)",
            r"(?:certify that|awarded to)\s+([A-Z\s]{4,35})(?:\s+has|\s+having|\s+son|\s+daughter)",
        ]
        for pat in name_patterns:
            m = re.search(pat, clean_text, re.IGNORECASE)
            if m:
                candidate = m.group(1).strip()
                # Clean stop words
                candidate = re.split(r"\b(?:has|having|son|daughter|fulfilled|who)\b", candidate, flags=re.IGNORECASE)[0].strip()
                # filter out false positives
                if len(candidate) > 2 and not any(w in candidate.lower() for w in ["university", "institute", "degree", "bachelor", "master"]):
                    fields["student_name"] = candidate
                    confidences["student_name"] = 0.88
                    break

        if not fields["student_name"] and parsed_qr.get("parsed_student_name"):
            fields["student_name"] = parsed_qr["parsed_student_name"]
            confidences["student_name"] = 0.85

        # 3. Institution / University Name
        inst_patterns = [
            r"([A-Z][A-Za-z\s&,\.\-]{3,60}(?:University|Institute of Technology|College of Engineering|Polytechnic|Academy))",
            r"(?:Institution|University|College)[:\s\-]+([A-Za-z\s&,\.\-]{4,50})"
        ]
        for pat in inst_patterns:
            m = re.search(pat, raw_text, re.IGNORECASE)
            if m:
                fields["institution_name"] = m.group(1).strip()
                confidences["institution_name"] = 0.85
                break

        # Check top 3 lines of document for university title
        if not fields["institution_name"] and lines:
            for l in lines[:3]:
                if any(w in l.lower() for w in ["university", "institute", "college", "school"]):
                    fields["institution_name"] = l
                    confidences["institution_name"] = 0.75
                    break

        # 4. Course / Degree
        course_patterns = [
            r"(?:Degree of|Bachelor of|Master of|Doctor of|Diploma in)\s+([A-Za-z\s&,\.]{3,40})(?:\s+with|\s+in|\s+examination|\n|\r|,)",
            r"(?:Course|Program|Discipline)[:\s\-]+([A-Za-z\s&,\.]{3,40})(?:\n|\r|,|;)",
            r"\b(Bachelor of Technology|Bachelor of Science|Master of Computer Applications|Master of Science|Bachelor of Engineering|Computer Science and Engineering)\b"
        ]
        for pat in course_patterns:
            m = re.search(pat, clean_text, re.IGNORECASE)
            if m:
                fields["course"] = m.group(0 if "Bachelor" in pat and "b" in pat else 1).strip()
                confidences["course"] = 0.85
                break

        # 5. Graduation Year
        year_matches = re.findall(r"\b(20[12]\d)\b", clean_text)
        if year_matches:
            # Prefer year associated with graduation or year of passing
            grad_match = re.search(r"(?:graduated in|passed in|year\s*of\s*passing|held in|examination of|class of)[:\s\-]*([12]\d{3})", clean_text, re.IGNORECASE)
            if grad_match:
                fields["graduation_year"] = int(grad_match.group(1))
                confidences["graduation_year"] = 0.90
            else:
                fields["graduation_year"] = int(year_matches[0])
                confidences["graduation_year"] = 0.70

        # 6. Issue Date
        date_patterns = [
            r"(?:Date\s*of\s*Issue|Issued\s*on|Date)[:\s\-]+(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
            r"(?:Date\s*of\s*Issue|Issued\s*on|Date)[:\s\-]+(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+\d{4})",
            r"\b(\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December),?\s+\d{4})\b"
        ]
        for pat in date_patterns:
            m = re.search(pat, clean_text, re.IGNORECASE)
            if m:
                fields["issue_date"] = m.group(1).strip()
                confidences["issue_date"] = 0.85
                break

        # 7. Marks or Grade
        grade_patterns = [
            r"(?:Grade|CGPA|GPA|Marks|Class)[:\s\-]+([A-O\+\-]+|\d{1,2}(?:\.\d{1,2})?(?:\s*\/\s*10)?|First Class with Distinction|First Class|Second Class)",
            r"\b(First Class with Distinction|First Class|Second Class|Pass Class)\b"
        ]
        for pat in grade_patterns:
            m = re.search(pat, clean_text, re.IGNORECASE)
            if m:
                fields["grade"] = m.group(1).strip()
                confidences["grade"] = 0.80
                break

        return fields, confidences
