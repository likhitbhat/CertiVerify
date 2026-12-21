import json
import re
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse
import cv2
import numpy as np


class QRVerificationService:
    """
    Decodes QR codes using OpenCV QRCodeDetector with image preprocessing fallbacks.
    Parses and validates certificate reference IDs, HMAC signatures, and payloads.
    """

    @staticmethod
    def decode_qr(img_bgr: np.ndarray) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        detector = cv2.QRCodeDetector()

        # Pass 1: Direct detection on original BGR
        data, _, _ = detector.detectAndDecode(img_bgr)
        if data and len(data.strip()) > 0:
            parsed = QRVerificationService.parse_payload(data.strip())
            return True, data.strip(), parsed

        # Pass 2: Grayscale + Otsu thresholding
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        data, _, _ = detector.detectAndDecode(thresh)
        if data and len(data.strip()) > 0:
            parsed = QRVerificationService.parse_payload(data.strip())
            return True, data.strip(), parsed

        # Pass 3: Morphological sharpening
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
        sharpened = cv2.filter2D(gray, -1, kernel)
        data, _, _ = detector.detectAndDecode(sharpened)
        if data and len(data.strip()) > 0:
            parsed = QRVerificationService.parse_payload(data.strip())
            return True, data.strip(), parsed

        # Pass 4: Resize 2x upscale if QR was small
        h, w = img_bgr.shape[:2]
        if max(h, w) < 3000:
            resized = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
            data, _, _ = detector.detectAndDecode(resized)
            if data and len(data.strip()) > 0:
                parsed = QRVerificationService.parse_payload(data.strip())
                return True, data.strip(), parsed

        return False, None, {}

    @staticmethod
    def parse_payload(payload_str: str) -> Dict[str, Any]:
        """
        Parses JSON, URL parameters, or formatted strings inside a QR code,
        extracting certificate ID, student name, file hash, and HMAC signature.
        """
        result: Dict[str, Any] = {
            "raw_payload": payload_str,
            "parsed_cert_id": None,
            "parsed_student_name": None,
            "parsed_hash": None,
            "parsed_sig": None,
            "format": "raw_text",
        }

        # Try JSON parsing
        try:
            data = json.loads(payload_str)
            if isinstance(data, dict):
                result["format"] = "json"
                result["parsed_cert_id"] = (
                    data.get("cert_id") or data.get("certificate_id") or data.get("id")
                )
                result["parsed_student_name"] = (
                    data.get("student") or data.get("student_name") or data.get("name")
                )
                result["parsed_hash"] = data.get("hash") or data.get("sha256")
                result["parsed_sig"] = (
                    data.get("sig") or data.get("hmac") or data.get("signature")
                )
                return result
        except Exception:
            pass

        # Try URL parsing
        if (
            payload_str.startswith("http://")
            or payload_str.startswith("https://")
            or "://" in payload_str
        ):
            try:
                parsed_url = urlparse(payload_str)
                qs = parse_qs(parsed_url.query)
                result["format"] = "url"
                if "cert_id" in qs:
                    result["parsed_cert_id"] = qs["cert_id"][0]
                elif "id" in qs:
                    result["parsed_cert_id"] = qs["id"][0]
                elif "c" in qs:
                    result["parsed_cert_id"] = qs["c"][0]

                if "sig" in qs:
                    result["parsed_sig"] = qs["sig"][0]
                elif "hmac" in qs:
                    result["parsed_sig"] = qs["hmac"][0]
                elif "signature" in qs:
                    result["parsed_sig"] = qs["signature"][0]

                if not result["parsed_cert_id"] and parsed_url.path:
                    segments = [s for s in parsed_url.path.split("/") if s]
                    if segments:
                        last_seg = segments[-1]
                        if re.search(r"CERT|REG|\d{4}", last_seg, re.IGNORECASE):
                            result["parsed_cert_id"] = last_seg
                return result
            except Exception:
                pass

        # Plain regex match for Certificate ID
        cert_match = re.search(
            r"(?:CERT|ID|REG|REF)[\s:_\-#]*([A-Z0-9\-]{4,30})",
            payload_str,
            re.IGNORECASE,
        )
        if cert_match:
            result["parsed_cert_id"] = cert_match.group(1).strip()
        elif len(payload_str.strip()) <= 40 and re.match(
            r"^[A-Za-z0-9\-_]+$", payload_str.strip()
        ):
            result["parsed_cert_id"] = payload_str.strip()

        return result
