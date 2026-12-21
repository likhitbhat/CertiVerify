import hashlib
import io
import re
from pathlib import Path
from typing import Optional, Tuple
import uuid
from fastapi import UploadFile
from PIL import Image
from app.config import settings

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None

# Magic signatures
MAGIC_BYTES = {
    "pdf": [b"%PDF-"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
}


class FileValidationError(Exception):
    pass


def sanitize_filename(filename: Optional[str]) -> str:
    """Sanitizes user-supplied filename to prevent path traversal and log injection."""
    if not filename:
        return "uploaded_document"
    # Normalize slashes and strip path components
    base = filename.replace("\\", "/").split("/")[-1]
    cleaned = re.sub(r"[\x00-\x1f\x7f<>:\"|?*]", "_", base).strip()
    if not cleaned or cleaned in (".", ".."):
        return "uploaded_document"
    return cleaned[:200]


async def read_upload_bounded(upload_file: UploadFile, max_size_mb: Optional[int] = None) -> bytes:
    """Reads an uploaded file in chunks and rejects payloads exceeding max_size_mb early."""
    limit_mb = max_size_mb or settings.MAX_UPLOAD_SIZE_MB
    max_bytes = limit_mb * 1024 * 1024
    chunks = []
    total = 0
    chunk_size = 1024 * 256  # 256 KB
    while True:
        chunk = await upload_file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise FileValidationError(
                f"File size exceeds maximum allowed limit of {limit_mb} MB."
            )
        chunks.append(chunk)
    return b"".join(chunks)


def save_validated_upload(file_bytes: bytes, detected_ext: str) -> Tuple[str, Path]:
    """Saves uploaded bytes under UPLOAD_DIR using a safe random UUID filename."""
    safe_ext = re.sub(r"[^a-z0-9]", "", detected_ext.lower())
    if safe_ext not in settings.ALLOWED_EXTENSIONS:
        raise FileValidationError("Unsupported extension for storage.")
    unique_filename = f"{uuid.uuid4().hex}.{safe_ext}"
    upload_root = settings.UPLOAD_DIR.resolve()
    upload_root.mkdir(parents=True, exist_ok=True)
    storage_path = (upload_root / unique_filename).resolve()
    if not storage_path.is_relative_to(upload_root):
        raise FileValidationError("Invalid storage path resolution.")
    with open(storage_path, "wb") as f:
        f.write(file_bytes)
    return unique_filename, storage_path


def validate_uploaded_file(file_bytes: bytes, filename: Optional[str]) -> Tuple[str, str, int]:
    """
    Validates file extension, magic signature, file size, and file integrity.
    Returns: (detected_extension, mime_type, file_size)
    """
    if not file_bytes or len(file_bytes) == 0:
        raise FileValidationError("Uploaded file is empty.")

    file_size = len(file_bytes)
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise FileValidationError(
            f"File size ({file_size / (1024*1024):.2f} MB) exceeds maximum allowed limit of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    safe_name = sanitize_filename(filename)

    # Check extension
    parts = safe_name.rsplit(".", 1)
    if len(parts) < 2:
        raise FileValidationError("File missing extension. Allowed: PDF, PNG, JPG, JPEG.")
    ext = parts[1].lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"File extension '.{ext}' is unsupported. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS).upper()}."
        )

    # Check magic bytes
    matched_format = None
    for fmt, signatures in MAGIC_BYTES.items():
        for sig in signatures:
            if file_bytes.startswith(sig):
                matched_format = fmt
                break
        if matched_format:
            break

    if not matched_format:
        raise FileValidationError(
            "File signature verification failed. The file header does not match a valid PDF, PNG, or JPEG format."
        )

    # Extension vs signature sanity
    if ext in ["jpg", "jpeg"] and matched_format not in ["jpg", "jpeg"]:
        raise FileValidationError("Mismatched file format: JPEG extension does not match file signature.")
    if ext == "png" and matched_format != "png":
        raise FileValidationError("Mismatched file format: PNG extension does not match file signature.")
    if ext == "pdf" and matched_format != "pdf":
        raise FileValidationError("Mismatched file format: PDF extension does not match file signature.")

    # Integrity & corruption check
    if matched_format == "pdf":
        try:
            if fitz is not None:
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                if doc.is_encrypted:
                    doc.close()
                    raise FileValidationError(
                        "PDF document is encrypted or password-protected. Please provide an unencrypted certificate."
                    )
                if doc.page_count < 1:
                    doc.close()
                    raise FileValidationError("PDF document contains no pages.")
                doc.close()
            elif PdfReader is not None:
                reader = PdfReader(io.BytesIO(file_bytes))
                if reader.is_encrypted:
                    raise FileValidationError(
                        "PDF document is encrypted or password-protected. Please provide an unencrypted certificate."
                    )
                if len(reader.pages) < 1:
                    raise FileValidationError("PDF document contains no pages.")
            else:
                raise FileValidationError("No PDF parsing backend is available on this system.")
            mime_type = "application/pdf"
        except FileValidationError:
            raise
        except Exception as e:
            raise FileValidationError(f"Corrupt or unreadable PDF document: {str(e)}")
    else:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            img.verify()
            mime_type = f"image/{'png' if matched_format == 'png' else 'jpeg'}"
        except Exception as e:
            raise FileValidationError(f"Corrupt or unreadable image file: {str(e)}")

    return matched_format, mime_type, file_size


def calculate_sha256(file_bytes: bytes) -> str:
    """Calculates SHA-256 cryptographic digest."""
    return hashlib.sha256(file_bytes).hexdigest()
