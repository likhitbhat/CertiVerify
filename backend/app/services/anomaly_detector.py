import cv2
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
import io
from typing import Dict, Any, List

class DocumentAnomalyDetector:
    """
    OpenCV & Image processing engine to identify possible editing artifacts,
    inconsistent compression noise, gradient discrepancies, and splice borders.
    Note: These are treated as warning signals and anomaly indicators rather than proof of forgery.
    """

    @staticmethod
    def analyze_image_bytes(image_bytes: bytes) -> Dict[str, Any]:
        try:
            nparr = np.frombuffer(image_bytes, np.uint8)
            img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img_bgr is None:
                return {
                    "anomaly_detected": False,
                    "anomaly_score": 0.0,
                    "warning_signals": ["Image decode skipped for vector/non-raster source."],
                    "checks": {}
                }
            return DocumentAnomalyDetector.analyze_cv2_image(img_bgr, image_bytes)
        except Exception as e:
            return {
                "anomaly_detected": False,
                "anomaly_score": 0.0,
                "warning_signals": [f"Anomaly detection encountered analysis exception: {str(e)}"],
                "checks": {}
            }

    @staticmethod
    def analyze_cv2_image(img_bgr: np.ndarray, original_bytes: bytes = None) -> Dict[str, Any]:
        warning_signals: List[str] = []
        checks_detail: Dict[str, Any] = {}
        total_risk_score = 0.0

        h, w = img_bgr.shape[:2]
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

        # 1. Error Level Analysis (ELA)
        ela_score, ela_warning = DocumentAnomalyDetector._perform_ela(img_bgr, original_bytes)
        checks_detail["error_level_analysis"] = {
            "score": round(ela_score, 3),
            "flagged": ela_score > 0.45,
            "description": "Measures compression variance across document regions"
        }
        if ela_score > 0.45:
            warning_signals.append(f"Inconsistent compression levels detected across text regions (ELA variance score: {ela_score:.2f}).")
            total_risk_score += 0.35 * ela_score

        # 2. Localized Noise Variance Analysis
        noise_variance, noise_warning = DocumentAnomalyDetector._check_noise_consistency(gray)
        checks_detail["noise_variance"] = {
            "variance": round(noise_variance, 3),
            "flagged": noise_warning is not None,
            "description": "Detects foreign blocks pasted from different scanning resolutions"
        }
        if noise_warning:
            warning_signals.append(noise_warning)
            total_risk_score += 0.30

        # 3. High-Contrast Rectangular Splice / Bounding Box Detection
        splice_detected, box_count = DocumentAnomalyDetector._detect_patch_borders(gray)
        checks_detail["patch_detection"] = {
            "suspicious_bounding_boxes": box_count,
            "flagged": splice_detected,
            "description": "Checks for rectangular color patches or whiteout boxes"
        }
        if splice_detected:
            warning_signals.append(f"Detected {box_count} suspicious rectangular luminance boundaries (possible whiteout/overlay patch).")
            total_risk_score += min(0.35, 0.15 * box_count)

        # 4. Edge Gradient Discrepancy (Sobel)
        sobel_score = DocumentAnomalyDetector._check_gradient_edges(gray)
        checks_detail["gradient_uniformity"] = {
            "gradient_kurtosis": round(sobel_score, 3),
            "flagged": sobel_score > 12.0,
            "description": "Evaluates edge softness vs synthetic digital text overlay"
        }
        if sobel_score > 30.0:
            warning_signals.append("Abnormally sharp artificial text edges detected against natural scanned background.")
            total_risk_score += 0.45
        elif sobel_score > 12.0:
            warning_signals.append("Minor edge sharpness variance detected.")
            total_risk_score += 0.15

        normalized_score = min(1.0, max(0.0, total_risk_score))
        is_anomalous = normalized_score >= 0.40

        return {
            "anomaly_detected": is_anomalous,
            "anomaly_score": round(normalized_score, 2),
            "warning_signals": warning_signals,
            "checks": checks_detail,
            "analysis_metadata": {
                "resolution": f"{w}x{h}",
                "aspect_ratio": round(w / max(1, h), 2),
                "color_channels": img_bgr.shape[2] if len(img_bgr.shape) > 2 else 1
            }
        }

    @staticmethod
    def _perform_ela(img_bgr: np.ndarray, original_bytes: bytes = None) -> tuple:
        try:
            # Resave at 90% quality
            pil_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
            buf = io.BytesIO()
            pil_img.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            resaved_img = Image.open(buf)

            # Compute difference
            diff = ImageChops.difference(pil_img, resaved_img)
            extrema = diff.getextrema()
            max_diff = max([ex[1] for ex in extrema]) if isinstance(extrema[0], tuple) else extrema[1]
            if max_diff == 0:
                return 0.0, None

            scale = 255.0 / max_diff
            diff_enhanced = ImageEnhance.Brightness(diff).enhance(scale)
            diff_np = np.array(diff_enhanced)

            # Standard deviation of error level
            ela_std = float(np.std(diff_np))
            score = min(1.0, ela_std / 50.0)
            return score, "ELA variance high" if score > 0.45 else None
        except Exception:
            return 0.0, None

    @staticmethod
    def _check_noise_consistency(gray: np.ndarray) -> tuple:
        try:
            # Split into 4 quadrants and measure local variance
            h, w = gray.shape
            mid_h, mid_w = h // 2, w // 2
            q1 = gray[0:mid_h, 0:mid_w]
            q2 = gray[0:mid_h, mid_w:w]
            q3 = gray[mid_h:h, 0:mid_w]
            q4 = gray[mid_h:h, mid_w:w]

            vars_ = [np.var(q) for q in [q1, q2, q3, q4] if q.size > 0]
            if not vars_:
                return 0.0, None
            ratio = max(vars_) / (min(vars_) + 1e-5)
            if ratio > 6.0:
                return ratio, f"Non-uniform noise distribution across document sectors (ratio: {ratio:.1f})."
            return ratio, None
        except Exception:
            return 0.0, None

    @staticmethod
    def _detect_patch_borders(gray: np.ndarray) -> tuple:
        try:
            # Threshold to highlight near-pure white rectangular patches often used to erase names
            _, thresh = cv2.threshold(gray, 248, 255, cv2.THRESH_BINARY)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            suspicious_count = 0
            doc_area = gray.shape[0] * gray.shape[1]
            for cnt in contours:
                area = cv2.contourArea(cnt)
                # Text box size patch up to 25% of doc area
                if 1200 < area < (doc_area * 0.25):
                    x, y, w, h = cv2.boundingRect(cnt)
                    aspect = w / float(max(1, h))
                    # Rectangular horizontal strips
                    if 1.8 < aspect < 15.0 and h < 250:
                        suspicious_count += 1

            return suspicious_count > 0, suspicious_count
        except Exception:
            return False, 0

    @staticmethod
    def _check_gradient_edges(gray: np.ndarray) -> float:
        try:
            # Check if entire document is a clean digital render (e.g. vector PDF)
            white_pixels = int(np.sum(gray > 250))
            total_pixels = int(gray.size)
            if (white_pixels / max(1, total_pixels)) > 0.80:
                # Natural for clean digital documents to have sharp font boundaries
                return 4.0

            sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            mag = np.sqrt(sobelx**2 + sobely**2)
            # Statistical kurtosis of gradient distribution
            mean_ = np.mean(mag)
            std_ = np.std(mag) + 1e-5
            kurt = np.mean(((mag - mean_) / std_) ** 4)
            return float(kurt)
        except Exception:
            return 0.0
