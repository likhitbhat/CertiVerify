# CertiVerify: System Architecture & Verification Algorithm Documentation

## 1. System Architecture Overview
CertiVerify is architected as an enterprise-grade multi-tier credential verification platform designed to combat academic certificate fraud through computer vision, digital forensics, cryptographic integrity hashing, and authoritative consortium database cross-referencing.

```mermaid
graph TD
    Client["Next.js 14 Frontend Client<br/>(React / TypeScript / Tailwind CSS)"] -->|REST API Requests<br/>JWT Bearer Auth| Gateway["FastAPI API Gateway<br/>(CORS, Middleware, Rate Limits)"]
    
    subgraph Backend Services
        Gateway --> Auth["Authentication & RBAC<br/>(Admin, Verifier, Public)"]
        Gateway --> Ingestion["Document Ingestion & File Validator<br/>(Magic Bytes, MIME, SHA-256)"]
        Gateway --> OCR["OCR & Document Engine<br/>(PyMuPDF & Tesseract)"]
        Gateway --> CV["OpenCV Computer Vision Forensics<br/>(ELA, Noise, Edge Kurtosis)"]
        Gateway --> QR["QR Code Forensic Parser<br/>(OpenCV QRCodeDetector)"]
        Gateway --> Engine["Multi-Factor Verification Engine<br/>(6 Independent Subroutines)"]
        Gateway --> Report["PDF Report Generator<br/>(ReportLab PDF Engine)"]
    end
    
    subgraph Data Tier
        Engine --> Registry[("Trusted University Registry<br/>(PostgreSQL / SQLAlchemy)")]
        Engine --> Revocation[("Certificate Revocation Registry")]
        Engine --> Audit[("Administrative Security Audit Trail")]
        Ingestion --> Storage[("Secure Document Storage<br/>(SHA-256 Hashed Path)")]
    end
    
    Engine --> Decision{"Multi-Factor Decision Matrix"}
    Decision -->|Revoked / Cancelled| Invalid["INVALID"]
    Decision -->|Consortium Match + Clean Forensics| Verified["VERIFIED"]
    Decision -->|Material Mismatch / Forgery Signals| Suspicious["SUSPICIOUS"]
    Decision -->|Unregistered / Insufficient Evidence| Unverified["UNVERIFIED"]
    
    Decision --> Output["Downloadable Official Verification PDF Report"]
```

---

## 2. Document Ingestion & Verification Pipeline Flowchart

```mermaid
flowchart TD
    Start([User Uploads Certificate]) --> CheckType{Validate File Signature}
    CheckType -->|Invalid Magic Bytes| RejectFile[Reject: Unsupported / Corrupted File]
    CheckType -->|Valid PDF / PNG / JPG| CalcSHA[Calculate File SHA-256 Digest]
    
    CalcSHA --> ExtractText[Extract Text Stream: PyMuPDF Direct]
    ExtractText --> TextCheck{Text Character Count > 40?}
    TextCheck -->|Yes: Vector PDF| ParseFields[Regex & Semantic Entity Extraction]
    TextCheck -->|No: Scanned / Image| CVPreprocess[OpenCV Preprocessing: Grayscale, CLAHE, Bilateral Filter, Otsu]
    CVPreprocess --> Tesseract[Tesseract OCR Pass]
    Tesseract --> ParseFields
    
    CalcSHA --> DetectQR[OpenCV QRCodeDetector Pass]
    DetectQR --> QRCheck{QR Found?}
    QRCheck -->|Yes| ParseQR[Extract Embedded ID & Verification Payload]
    QRCheck -->|No| FlagNoQR[Note: No Machine-Readable QR Present]
    
    CalcSHA --> AnomalyScan[Forensic Anomaly Scanner: ELA, Kurtosis, Noise Variance]
    
    ParseFields --> MergeData[Merge Extracted Metadata & QR Hints]
    ParseQR --> MergeData
    
    MergeData --> Engine[Verification Engine Executes 6 Independent Checks]
    AnomalyScan --> Engine
    
    subgraph Checks [6 Independent Verification Subroutines]
        C1[1. Revocation Registry Lookup]
        C2[2. Trusted Consortium DB Cross-Reference]
        C3[3. SHA-256 Master Hash Comparison]
        C4[4. QR Code Authenticity & Payload Matching]
        C5[5. Digital Forensics & Editing Artifacts]
        C6[6. Duplicate Upload & Claim Conflict Check]
    end
    
    Engine --> C1 & C2 & C3 & C4 & C5 & C6
    
    C1 & C2 & C3 & C4 & C5 & C6 --> Matrix{Decision Matrix Rules}
    
    Matrix -->|Active Revocation Hit| ResInvalid[STATUS: INVALID]
    Matrix -->|Discrepancy in Student/Year OR Tampering Detected| ResSuspicious[STATUS: SUSPICIOUS]
    Matrix -->|Reference Exists AND Clean Metadata Match| ResVerified[STATUS: VERIFIED]
    Matrix -->|No Reference Found in Consortium DB| ResUnverified[STATUS: UNVERIFIED]
    
    ResInvalid & ResSuspicious & ResVerified & ResUnverified --> AuditLog[Write Audit Log & Generate Downloadable ReportLab PDF]
    AuditLog --> End([Display Results to Verifier])
```

---

## 3. Computer Vision Forensics Algorithms

### 3.1 Error Level Analysis (ELA)
* **Principle**: JPEG compression is lossy and operates on 8x8 pixel discrete cosine transform (DCT) grids. When an original certificate is saved, the error level across the entire page reaches an equilibrium.
* **Tampering Detection**: If a fraudster modifies student name or marks by editing the image and re-saving, the edited region experiences a different compression cycle than the surrounding document background.
* **Algorithm**:
  1. The image is resaved to a memory buffer at exactly 90% quality.
  2. An absolute difference image is computed: $D(x, y) = |I_{orig}(x, y) - I_{resave}(x, y)|$.
  3. The difference is scaled by a dynamic amplification factor: $S = \frac{255}{\max(D)}$.
  4. The standard deviation across regional quadrants is calculated. High ELA variance ($\sigma > 0.45$) indicates differential compression and triggers a forgery alert.

### 3.2 Edge Gradient Kurtosis (Sobel Derivative Analysis)
* **Principle**: Scanned documents have natural paper fiber dispersion, sensor blur, and subtle optical defocusing. Artificially rendered digital text pasted onto a scanned background exhibits razor-sharp transition borders without natural optical blur.
* **Algorithm**:
  1. Gradient magnitude is calculated using Sobel operators:
     $$G_x = \frac{\partial I}{\partial x}, \quad G_y = \frac{\partial I}{\partial y}, \quad M(x, y) = \sqrt{G_x^2 + G_y^2}$$
  2. For clean digital PDFs (where >80% of pixels are pristine white), font sharpness is expected and normalized.
  3. For scanned images, the statistical fourth standardized moment (kurtosis) of the gradient distribution is computed:
     $$\text{Kurtosis} = \frac{E[(M - \mu)^4]}{\sigma^4}$$
  4. Elevated kurtosis indicates an unnatural peak of razor-sharp synthetic text boundaries over scanned backgrounds.

### 3.3 Rectangular Splice Border Detection
* Detects localized rectangular luminance boundaries where whiteout or cutout rectangles were drawn over existing names to insert forged credentials.

