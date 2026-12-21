from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "sample_data" / "generated_samples"

def test_scenario_authentic_certificate_verified(client, seed_test_data):
    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/v1/verify/direct",
            files={"file": ("authentic_certificate.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["final_status"] == "VERIFIED"
    assert data["confidence_score"] >= 0.90
    assert len(data["mismatching_fields"]) == 0
    assert any(m["field_name"] == "Student Name" and m["is_match"] for m in data["matching_fields"])
    assert any(c["check_name"] == "Authoritative Revocation Registry" and c["status"] == "PASS" for c in data["individual_checks"])

def test_scenario_tampered_name_suspicious(client, seed_test_data):
    pdf_path = SAMPLES_DIR / "tampered_name_certificate.pdf"
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/v1/verify/direct",
            files={"file": ("tampered_name_certificate.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["final_status"] == "SUSPICIOUS"
    assert len(data["mismatching_fields"]) > 0
    # Expected Alice Johnson, got Malicious Actor
    mismatch = data["mismatching_fields"][0]
    assert mismatch["field_name"] == "Student Name"
    assert not mismatch["is_match"]

def test_scenario_revoked_certificate_invalid(client, seed_test_data):
    pdf_path = SAMPLES_DIR / "revoked_certificate.pdf"
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/v1/verify/direct",
            files={"file": ("revoked_certificate.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["final_status"] == "INVALID"
    assert any(c["check_name"] == "Authoritative Revocation Registry" and c["status"] == "FAIL" for c in data["individual_checks"])
    assert "revoked" in data["summary"].lower()

def test_scenario_unregistered_certificate_unverified(client, seed_test_data):
    pdf_path = SAMPLES_DIR / "unregistered_certificate.pdf"
    with open(pdf_path, "rb") as f:
        response = client.post(
            "/api/v1/verify/direct",
            files={"file": ("unregistered_certificate.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200
    data = response.json()
    # Missing database record must NEVER mean fake -> UNVERIFIED
    assert data["final_status"] == "UNVERIFIED"
    assert "not currently registered" in data["missing_evidence"].lower() or "consortium" in data["summary"].lower()

def test_scenario_tampered_image_suspicious(client, seed_test_data):
    img_path = SAMPLES_DIR / "tampered_image_certificate.png"
    with open(img_path, "rb") as f:
        response = client.post(
            "/api/v1/verify/direct",
            files={"file": ("tampered_image_certificate.png", f, "image/png")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["final_status"] in ["SUSPICIOUS", "UNVERIFIED"]
    # Check that anomaly detector reported findings
    assert "anomaly_analysis" in data
    assert data["anomaly_analysis"].get("anomaly_detected") is True or len(data["anomaly_analysis"].get("warning_signals", [])) > 0

def test_duplicate_upload_detection(client, seed_test_data):
    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    with open(pdf_path, "rb") as f:
        r1 = client.post("/api/v1/verify/direct", files={"file": ("cert_run1.pdf", f, "application/pdf")})
    assert r1.status_code == 200

    # Second upload of the exact same file
    with open(pdf_path, "rb") as f:
        r2 = client.post("/api/v1/verify/direct", files={"file": ("cert_run2.pdf", f, "application/pdf")})
    assert r2.status_code == 200
    data2 = r2.json()
    # Duplicate check should flag warning
    dup_chk = [c for c in data2["individual_checks"] if c["check_type"] == "DUPLICATE_CHECK"]
    assert len(dup_chk) > 0
    assert dup_chk[0]["status"] == "WARNING"

def test_public_lookup_endpoint(client, seed_test_data):
    # Lookup registered valid cert
    resp_valid = client.get("/api/v1/public/lookup?certificate_id=CERT-2024-8841")
    assert resp_valid.status_code == 200
    data_v = resp_valid.json()
    assert data_v["verification_status"] == "VERIFIED"
    assert data_v["student_name"] == "Alice Johnson"
    assert data_v["is_revoked"] is False

    # Lookup revoked cert
    resp_rev = client.get("/api/v1/public/lookup?certificate_id=CERT-2022-7719")
    assert resp_rev.status_code == 200
    data_r = resp_rev.json()
    assert data_r["verification_status"] == "INVALID"
    assert data_r["is_revoked"] is True
    assert "disciplinary" in data_r["revocation_reason"].lower()

    # Lookup non-existent cert
    resp_none = client.get("/api/v1/public/lookup?certificate_id=NON-EXISTENT-999")
    assert resp_none.status_code == 404

