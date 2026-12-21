# CertiVerify: Database Entity-Relationship (ER) Documentation

## 1. Database Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ UPLOADED_DOCUMENTS : "uploads"
    USERS ||--o{ AUDIT_LOGS : "triggers"
    USERS ||--o{ CERTIFICATE_REVOCATIONS : "authorizes"
    USERS ||--o{ VERIFICATION_RESULTS : "conducts"
    
    INSTITUTIONS ||--o{ TRUSTED_CERTIFICATES : "issues"
    
    TRUSTED_CERTIFICATES ||--o| CERTIFICATE_REVOCATIONS : "may have"
    TRUSTED_CERTIFICATES ||--o{ VERIFICATION_RESULTS : "references"
    
    UPLOADED_DOCUMENTS ||--|| OCR_EXTRACTIONS : "yields"
    UPLOADED_DOCUMENTS ||--o{ VERIFICATION_RESULTS : "evaluated in"
    
    VERIFICATION_RESULTS ||--|{ VERIFICATION_CHECKS : "composed of"

    USERS {
        int id PK
        string email UK
        string full_name
        string hashed_password
        enum role "ADMIN, VERIFIER, USER"
        boolean is_active
        string organization
        datetime created_at
        datetime updated_at
    }

    INSTITUTIONS {
        int id PK
        string code UK
        string name
        string website
        string country
        string state
        boolean is_verified
        text public_key_pem
        string contact_email
        datetime created_at
    }

    TRUSTED_CERTIFICATES {
        int id PK
        string certificate_id UK
        string student_name
        string student_email
        int institution_id FK
        string course_name
        string degree_level
        int graduation_year
        string issue_date
        string grade_or_marks
        string file_sha256
        text qr_payload
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    CERTIFICATE_REVOCATIONS {
        int id PK
        int certificate_id FK
        string certificate_uid
        string reason
        text authority_remarks
        int revoked_by_user_id FK
        datetime revoked_at
    }

    UPLOADED_DOCUMENTS {
        int id PK
        string original_filename
        string stored_filename UK
        string file_sha256
        int file_size_bytes
        string mime_type
        string storage_path
        int uploaded_by_user_id FK
        datetime created_at
    }

    OCR_EXTRACTIONS {
        int id PK
        int document_id FK
        text raw_text
        string extracted_student_name
        string extracted_institution_name
        string extracted_certificate_id
        string extracted_course
        int extracted_graduation_year
        string extracted_issue_date
        string extracted_grade
        boolean qr_detected
        text qr_payload
        float confidence_score
        int processing_time_ms
        string engine_used
        datetime created_at
    }

    VERIFICATION_RESULTS {
        int id PK
        string verification_id UK
        int document_id FK
        int trusted_certificate_id FK
        enum final_status "VERIFIED, SUSPICIOUS, UNVERIFIED, INVALID"
        float confidence_score
        text summary
        text recommendation
        text missing_evidence
        json matching_fields
        json mismatching_fields
        json anomaly_details
        int verified_by_user_id FK
        datetime created_at
    }

    VERIFICATION_CHECKS {
        int id PK
        int verification_result_id FK
        string check_type
        string check_name
        enum status "PASS, FAIL, WARNING, INCONCLUSIVE"
        text details
        float score
    }

    AUDIT_LOGS {
        int id PK
        int user_id FK
        string action
        string target_type
        string target_id
        text details
        string ip_address
        datetime created_at
    }
```

---

## 2. Table Specifications & Indexes

1. **`users`**:
   - Unique Index on `email`.
   - Indexed on `id`.
   - Password hashed via standard bcrypt with automatic salting.
2. **`institutions`**:
   - Unique Index on `code` (e.g. `MIT-USA`, `VTU-IND`, `STANFORD`).
   - Stores optional public key PEM for future cryptographic verification of digitally signed PDFs.
3. **`trusted_certificates`**:
   - Unique Index on `certificate_id`.
   - Indexed on `graduation_year` and `institution_id`.
   - Index on `file_sha256` for instant $O(1)$ master digest matching.
4. **`certificate_revocations`**:
   - Indexed on `certificate_uid`.
   - Unique Foreign Key to `trusted_certificates.id` with `CASCADE` delete protection.
5. **`uploaded_documents`**:
   - Indexed on `file_sha256` to detect duplicate re-uploads and conflicting claims.
6. **`ocr_extractions`**:
   - One-to-one relationship with `uploaded_documents`.
   - Stores raw OCR text for full-text search and audit retrieval.
7. **`verification_results`**:
   - Unique Index on `verification_id` (format: `VER-YYYYMM-XXXXXXXX`).
   - Indexed on `created_at` for chronological queries and dashboard metrics.
8. **`audit_logs`**:
   - Immutable security trail recording administrative actions, logins, and revocations.

