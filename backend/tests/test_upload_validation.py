import io
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "sample_data" / "generated_samples"

def test_upload_valid_pdf(client):
    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    assert pdf_path.exists(), "Sample authentic_certificate.pdf must exist"

    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": ("authentic_certificate.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["document_id"] > 0
    assert "extracted_fields" in data
    assert data["extracted_fields"]["certificate_id"] == "CERT-2024-8841"
    assert "Alice Johnson" in data["extracted_fields"]["student_name"]
    assert len(data["file_sha256"]) == 64

def test_upload_empty_file_rejected(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")}
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()

def test_upload_unsupported_extension_rejected(client):
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("malicious_script.exe", b"MZDummyPayloadBinary", "application/octet-stream")}
    )
    assert response.status_code == 400
    assert "unsupported" in response.json()["detail"].lower()

def test_upload_spoofed_signature_rejected(client):
    # .pdf extension but random text bytes without %PDF- magic signature
    fake_pdf = b"This is just a plain text file pretending to be a PDF"
    response = client.post(
        "/api/v1/documents/upload",
        files={"file": ("fake_header.pdf", fake_pdf, "application/pdf")}
    )
    assert response.status_code == 400
    assert "signature" in response.json()["detail"].lower()

