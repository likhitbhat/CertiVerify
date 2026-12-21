# CertiVerify: AI-Powered Fake Certificate Detection and Verification System

> **A Production-Style Major Project in Computer Science and Engineering (CSE)**  
> *Integrating Computer Vision Forensics, Optical Character Recognition (OCR), Cryptographic Digest Matching, and University Consortium Registries.*

---

## 1. Project Overview

CertiVerify is an automated multi-factor verification and digital forensics platform designed to detect counterfeit, altered, and forged academic certificates (degrees, diplomas, transcripts).

Unlike traditional verification systems that blindly trust arbitrary QR codes or static checksums, CertiVerify deploys a **6-point verification engine** executing independent cryptographic, computer vision, and database checks to produce strictly one of four documented decision statuses:
* **`VERIFIED`**: Authoritative university consortium record exists and all consistency/integrity checks pass.
* **`SUSPICIOUS`**: Material metadata conflicts (e.g., student name mismatch on valid ID) or image editing artifacts detected.
* **`UNVERIFIED`**: No trusted reference found in consortium directory. (A missing database record never automatically establishes fraud).
* **`INVALID`**: Issuing university has formally annulled or revoked the credential in the authoritative revocation registry.

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Lucide Icons |
| **Backend API** | Python 3.11, FastAPI, Pydantic v2, Uvicorn |
| **Database & ORM** | PostgreSQL / SQLite (Dual Support), SQLAlchemy 2.0, Alembic |
| **Document Ingestion** | PyMuPDF (fitz) for vector text stream extraction |
| **Computer Vision** | OpenCV (Error Level Analysis, Sobel gradient kurtosis, noise variance, splice detection) |
| **OCR Pipeline** | Tesseract OCR with adaptive Otsu thresholding & bilateral filtering |
| **QR Code Forensics** | OpenCV `QRCodeDetector` with payload parsing and reference correlation |
| **Cryptographic Integrity** | HMAC-SHA256 canonical certificate signing, SHA-256 file hashing, HttpOnly JWT auth, bcrypt |
| **Report & Issuance Engine** | ReportLab (Digital Certificate PDFs with verification QR + tamper-evident Audit Report PDFs) |
| **Automated Testing** | Pytest, HTTPX, Pytest-AsyncIO (20 automated test cases, 100% pass rate) |

---

## 3. Key Capabilities & 6 Independent Checks

```
┌────────────────────────────────────────────────────────────────────────┐
│                        UPLOADED CERTIFICATE                            │
│                      (PDF, PNG, JPG, or JPEG)                          │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
              ┌────────────────────┴────────────────────┐
              ▼                                         ▼
   [File Header Validation]                 [Cryptographic Hashing]
    - Magic Bytes (%PDF, PNG, JPG)           - SHA-256 Digest Computation
    - File Size & Corruption Guards          - Duplicate Upload Detection
              │                                         │
              ├─────────────────────────────────────────┤
              ▼                                         ▼
   [PyMuPDF / Tesseract OCR]                [OpenCV Computer Vision]
    - Direct Vector Text Stream              - Error Level Analysis (ELA)
    - Grayscale / CLAHE Enhancement          - Edge Gradient Kurtosis
    - Adaptive Otsu Thresholding             - Rectangular Splice Borders
    - Entity Regex Extraction                - Localized Noise Variance
              │                                         │
              └────────────────────┬────────────────────┘
                                   │
                                   ▼
                   [6-POINT VERIFICATION ENGINE]
    ├── Check 1: Authoritative Revocation Registry Lookup
    ├── Check 2: Trusted University Consortium Comparison
    ├── Check 3: Cryptographic SHA-256 Digest Integrity Check
    ├── Check 4: QR Code Validation & Forensic Correlation
    ├── Check 5: Digital Forensics & Editing Artifact Analysis
    └── Check 6: Duplicate Upload & Prior Claim Conflict Check
                                   │
                                   ▼
                       [DECISION ENGINE OUTPUT]
          ┌─────────────┬──────────────┬─────────────┬────────────┐
          ▼             ▼              ▼             ▼
      VERIFIED     SUSPICIOUS     UNVERIFIED      INVALID
          │             │              │             │
          └─────────────┴──────┬───────┴─────────────┘
                               ▼
               Downloadable Official ReportLab PDF
```

---

## 4. Functional Frontend Pages (13 Pages)

CertiVerify implements 13 production-style pages:
1. **Landing Page (`/`)**: Hero section, live verification counters, 4 decision statuses, 6 checks breakdown.
2. **User Authentication (`/login`, `/register`)**: JWT login & registration with quick-fill demo buttons.
3. **Analytics Dashboard (`/dashboard`)**: Metric cards, status distribution graphs, recent audit table.
4. **Certificate Upload (`/upload`)**: Drag-and-drop file upload with live stage processing stepper.
5. **OCR Extraction Preview (`/ocr-preview`)**: Side-by-side view of extracted fields, confidences, and raw text stream.
6. **Verification Audit Result (`/verification/[id]`)**: Full report with status banner, comparison table, 6 check results, and anomaly signals.
7. **Verification History (`/history`)**: Filterable table with search by ID or name, status tabs, and direct PDF downloads.
8. **Consortium Search (`/search`)**: Query registered certificates by student name, ID, university, or year.
9. **Public Verification Portal (`/public-verify`)**: Public portal requiring no login for employers to verify credential legitimacy via Certificate ID or scanned QR link (`?cert_id=...&sig=...`) with HMAC-SHA256 verification and audit logging.
10. **Admin Dashboard (`/admin`)**: System management, node health, and 50-event security audit log table.
11. **Trusted Certificate Management (`/admin/certificates`)**: Issue signed certificates (custom or auto-generated unique IDs), view/download verification QR PNGs & official certificate PDFs, CSV bulk cohort import, and revocation modal.
12. **Institution Management (`/admin/institutions`)**: Register and manage participating university nodes.
13. **User Access Control (`/admin/users`)**: RBAC administration for upgrading/downgrading operator roles.

---

## 5. Quick-Start Guide for Windows

### Prerequisites
* Python 3.11+
* Node.js & npm
* (Optional) PostgreSQL (SQLite is enabled out-of-the-box for instant zero-setup development)

### Step 1: Clone and Configure Environment
```powershell
cd c:\Users\pruth\Desktop\CertiVerify
cp .env.example .env
```

### Step 2: Backend Setup & Database Seeding
```powershell
# Install backend dependencies
python -m pip install -r backend/requirements.txt

# Run initial database seed (Seeds Admin, Verifier, 5 Universities, 5 Certificates, and Revocation)
python backend/sample_data/seed_db.py

# Generate realistic test certificate samples (PDFs & PNGs with authentic QR codes)
python backend/sample_data/sample_certificates_generator.py

# Start FastAPI backend server
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```
API Documentation will be available at: `http://127.0.0.1:8000/docs`

### Step 3: Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Frontend web application will run at: `http://localhost:3000`

---

## 6. Pre-Configured Demo Credentials

| Role | Email | Password | Access Privileges |
| :--- | :--- | :--- | :--- |
| **System Admin** | `admin@certiverify.com` | `Admin@123` | Full access: Institutions, RBAC, Audit logs, Revocations |
| **Verifier** | `verifier@certiverify.com` | `Verifier@123` | Institutional registrar: Add certs, CSV import, Revocations |
| **Student / User** | `student@certiverify.com` | `Student@123` | Public access: Upload, Verify, History |

---

## 7. Automated Test Suite

CertiVerify includes a 20-test automated Pytest suite covering all required security and verification scenarios:

```powershell
python -m pytest backend/tests -v
```

### Actual Test Suite Execution Results (100% Pass Rate):
* `test_admin_crud_certificate` — **PASSED**
* `test_csv_bulk_import` — **PASSED**
* `test_pdf_report_download` — **PASSED**
* `test_dashboard_stats` — **PASSED**
* `test_user_registration` — **PASSED**
* `test_duplicate_registration_fails` — **PASSED**
* `test_login_success` — **PASSED**
* `test_login_invalid_password` — **PASSED**
* `test_rbac_admin_endpoint_protection` — **PASSED**
* `test_upload_valid_pdf` — **PASSED**
* `test_upload_empty_file_rejected` — **PASSED**
* `test_upload_unsupported_extension_rejected` — **PASSED**
* `test_upload_spoofed_signature_rejected` — **PASSED**
* `test_scenario_authentic_certificate_verified` — **PASSED**
* `test_scenario_tampered_name_suspicious` — **PASSED**
* `test_scenario_revoked_certificate_invalid` — **PASSED**
* `test_scenario_unregistered_certificate_unverified` — **PASSED**
* `test_scenario_tampered_image_suspicious` — **PASSED**
* `test_duplicate_upload_detection` — **PASSED**
* `test_public_lookup_endpoint` — **PASSED**

---

## 8. Academic Project Disclaimer

> **Notice:** All university names (`MIT-USA`, `VTU-IND`, `STANFORD`, `IIT-DELHI`, `OXFORD-UK`) and student records used in the sample dataset and automated tests are **purely fictional and created solely for academic demonstration, algorithmic testing, and project defense purposes**. No real university records or private student data are contained in this application.

