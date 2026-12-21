from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "sample_data" / "generated_samples"

def test_admin_crud_certificate(client, admin_headers, seed_test_data):
    inst_id = seed_test_data["institution_id"]
    # Create
    new_cert_payload = {
        "certificate_id": "CERT-2025-9999",
        "student_name": "Marcus Aurelius",
        "student_email": "marcus@mit.edu",
        "institution_id": inst_id,
        "course_name": "Master of Philosophy and Computing",
        "degree_level": "Postgraduate",
        "graduation_year": 2025,
        "issue_date": "2025-05-20",
        "grade_or_marks": "First Class",
        "is_active": True
    }
    create_res = client.post("/api/v1/certificates", json=new_cert_payload, headers=admin_headers)
    assert create_res.status_code == 201
    cert_data = create_res.json()
    cert_id = cert_data["id"]

    # Read
    get_res = client.get(f"/api/v1/certificates/{cert_id}", headers=admin_headers)
    assert get_res.status_code == 200
    assert get_res.json()["student_name"] == "Marcus Aurelius"

    # Update
    update_res = client.put(f"/api/v1/certificates/{cert_id}", json={"grade_or_marks": "Distinction"}, headers=admin_headers)
    assert update_res.status_code == 200
    assert update_res.json()["grade_or_marks"] == "Distinction"

    # Delete
    del_res = client.delete(f"/api/v1/certificates/{cert_id}", headers=admin_headers)
    assert del_res.status_code == 204

def test_csv_bulk_import(client, admin_headers, seed_test_data):
    csv_content = (
        "certificate_id,student_name,institution_code,course_name,graduation_year,issue_date,grade_or_marks\n"
        "CERT-CSV-001,John Watson,MIT-TEST,Bachelor of Computer Science,2024,2024-06-15,A+\n"
        "CERT-CSV-002,Sherlock Holmes,MIT-TEST,Master of Forensics,2023,2023-05-12,Distinction\n"
    )
    response = client.post(
        "/api/v1/certificates/import-csv",
        files={"file": ("test_import.csv", csv_content.encode("utf-8"), "text/csv")},
        headers=admin_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["imported_count"] == 2
    assert data["skipped_duplicates"] == 0

def test_pdf_report_download(client, seed_test_data):
    # First verify a certificate
    pdf_path = SAMPLES_DIR / "authentic_certificate.pdf"
    with open(pdf_path, "rb") as f:
        v_res = client.post("/api/v1/verify/direct", files={"file": ("authentic_certificate.pdf", f, "application/pdf")})
    assert v_res.status_code == 200
    ver_id = v_res.json()["verification_id"]

    # Now download PDF report
    report_res = client.get(f"/api/v1/reports/verification/{ver_id}/pdf")
    assert report_res.status_code == 200
    assert report_res.headers["content-type"] == "application/pdf"
    assert report_res.content.startswith(b"%PDF-"), "Generated report must be a valid PDF document"

def test_dashboard_stats(client, seed_test_data):
    stats_res = client.get("/api/v1/stats/dashboard")
    assert stats_res.status_code == 200
    data = stats_res.json()
    assert "total_verifications" in data
    assert "verified_count" in data
    assert "suspicious_count" in data
    assert "status_distribution" in data
    assert len(data["status_distribution"]) == 4
