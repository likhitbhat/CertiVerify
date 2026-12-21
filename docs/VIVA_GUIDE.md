# CertiVerify: University Viva Voce & Project Defense Guide

## 1. Project Overview & Motivation

### Q1: What is the core problem statement of CertiVerify?
**Answer:**
Academic credential fraud is a multi-billion dollar global challenge. Diploma mills and malicious actors forge degrees, alter marks/grades, and splice authentic university credentials using digital image editors. Existing university portals often rely solely on arbitrary QR codes or static checksums. If a scammer prints their own QR code pointing to a fake spoofed verification website, or alters a name on a genuine scanned certificate, static checks fail. 

**CertiVerify** addresses this through a **multi-factor verification architecture** combining:
1. **Computer Vision Forensics (OpenCV)**: Error Level Analysis (ELA), edge gradient kurtosis, and rectangular splice detection.
2. **Text Ingestion & OCR**: Dual-stream extraction via PyMuPDF (digital vectors) and OpenCV-preprocessed Tesseract OCR (scanned copies).
3. **Cryptographic Integrity**: SHA-256 file digest comparison against pre-registered master files plus **HMAC-SHA256** canonical payload signatures (`hmac_signature`) embedded into certificate QR verification URLs.
4. **QR Code Forensic Correlation & Issuance**: Generating per-certificate verification QR codes (`/public-verify?cert_id=...&sig=...`) and validating that uploaded QR payloads and HMAC signatures match authoritative registry metadata rather than trusting external URLs blindly.
5. **Consortium Cross-Referencing**: Authoritative database comparison against registered university records and real-time revocation registries.

---

## 2. Technical Deep-Dive: Computer Vision & Forensics

### Q2: How does Error Level Analysis (ELA) detect image tampering?
**Answer:**
Digital certificates saved as JPEG images are compressed on an $8 \times 8$ grid of discrete cosine transform (DCT) coefficients. Each progressive save brings the entire image toward an error equilibrium. 
When an attacker opens an authentic certificate and pastes a new student name or changes a 'C' grade to an 'A+', the pasted region has not undergone the same compression history as the surrounding paper background. 
When CertiVerify re-compresses the image at a known 90% quality level and takes the absolute difference:
$$D(x, y) = |I_{\text{original}}(x, y) - I_{\text{recompressed}}(x, y)|$$
Forged regions display significantly higher or lower error levels. Our system calculates the standard deviation across regional quadrants; high variance ($\sigma > 0.45$) flags a potential tampering signal.

### Q3: Why does edge gradient kurtosis distinguish forged text from scanned documents?
**Answer:**
When physical certificates are scanned, physical optical dispersion, paper grain, and CCD sensor blur soften the transitions between ink and paper. When an attacker digitally inserts text into a scanned image using a software font, the letter boundaries exhibit unnaturally high sharpness with near-zero transition pixels. 
CertiVerify applies Sobel gradient filters ($G_x, G_y$) to calculate gradient magnitude $M = \sqrt{G_x^2 + G_y^2}$ and computes the fourth statistical moment (**kurtosis**). An abnormally high kurtosis spike against a non-white scanned background exposes synthetic digital text overlays.

---

## 3. OCR, Text Parsing, and NLP

### Q4: Why combine PyMuPDF and Tesseract instead of relying on a single engine?
**Answer:**
Academic certificates arrive in two fundamentally distinct modalities:
1. **Vector Digital PDFs**: Modern universities issue digital PDFs where text exists as structured character streams. PyMuPDF extracts this with 100% precision, zero OCR noise, and sub-millisecond execution time.
2. **Scanned Hard Copies (Images & Rasterized PDFs)**: Historical certificates or scanned photocopies require optical character recognition. For these, PyMuPDF renders the page at 250+ DPI, and OpenCV applies bilateral filtering (noise reduction while preserving text edges) and adaptive Otsu thresholding before feeding the image into Tesseract OCR.

### Q5: How do you extract structured entities without hardcoding or hallucinations?
**Answer:**
We use structured regular expressions and semantic boundary patterns for key academic entities:
- **Certificate ID**: Patterns matching `CERT-\d{4}-\w+`, `Registration No:`, `Roll No:`.
- **Student Name**: Contextual look-behinds such as `certify that`, `conferred upon`, `awarded to` followed by capitalized word sequences, with stop-word cleaning (`has`, `fulfilled`, `son/daughter`).
- **Graduation Year**: 4-digit temporal bounds (`2010–2030`) linked to `graduated in` or `class of`.
- **Fuzzy Name Matching**: Minor OCR typos (e.g. `O` vs `0` or dropped middle initials) are handled using `SequenceMatcher` fuzzy similarity. A similarity score $\ge 0.80$ is accepted with a warning, while material mismatches ($< 0.60$) trigger `SUSPICIOUS`.

---

## 4. Decision Matrix & System Logic

### Q6: Explain the 4 decisive verification statuses. Why is an unlisted certificate not marked "FAKE"?
**Answer:**
1. **`VERIFIED`**: An authoritative reference record exists in the consortium database, student name/course/year match, and forensic checks show no tampering.
2. **`SUSPICIOUS`**: A material conflict is detected (e.g. Certificate ID exists in the database, but belongs to *Alice*, while the uploaded document claims *Bob*), or computer vision identifies heavy editing artifacts.
3. **`UNVERIFIED`**: No matching reference record exists in the database, or the uploaded scan is too blurry to extract a Certificate ID. **Crucial project rule**: A missing database record must *never* automatically declare a document fake, because the issuing university may simply not yet belong to the verification consortium.
4. **`INVALID`**: An authorized university registrar has explicitly submitted a revocation record into the registry due to disciplinary annulment, degree cancellation, or fraudulent issuance.

---

## 5. Security, Database, and RBAC

### Q7: How are administrative endpoints protected?
**Answer:**
We implement **Role-Based Access Control (RBAC)** using JSON Web Tokens (JWT) signed with HMAC-SHA256. Three distinct roles exist:
- **`ADMIN`**: Can register accredited institutions, assign roles, inspect immutable security audit logs, and cancel revocations.
- **`VERIFIER`**: Authorized university registrars who can create trusted records, upload CSV cohorts, and submit certificate revocations.
- **`USER`**: Public students and employers who can upload certificates for verification and access public lookup portals.
All passwords are encrypted using `bcrypt` with automatic salting and 72-byte truncation protections.

### Q8: What database architecture did you implement?
**Answer:**
We designed a normalized relational database schema in SQLAlchemy with support for both PostgreSQL (production) and SQLite (zero-config testing):
- Relational integrity with foreign key constraints (`ON DELETE CASCADE` on revocations, `RESTRICT` on institutions).
- Unique constraints on `certificate_id`, `email`, and `institution_code`.
- Indexed columns on `file_sha256`, `graduation_year`, and `verification_id` for $O(1)$ lookup performance.

---

## 6. Limitations & Future Scope

### Q9: What are the current limitations and future enhancements?
**Answer:**
1. **Consortium Coverage**: Verification accuracy depends on accredited university participation in the registry.
2. **Blockchain Decentralized Anchoring**: In future iterations, certificate hashes and university public keys will be anchored onto a permissioned Ethereum / Hyperledger Fabric blockchain, eliminating the need for any centralized registry server.
3. **Self-Sovereign Identity (SSI) & W3C Verifiable Credentials**: Integrating W3C DID (Decentralized Identifiers) to allow students to hold their credentials in cryptographic digital student wallets.

