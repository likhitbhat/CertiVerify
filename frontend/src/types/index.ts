export type UserRole = 'ADMIN' | 'VERIFIER' | 'USER';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  organization?: string;
  institution_id?: number | null;
  approval_status?: 'PENDING' | 'APPROVED' | 'REJECTED';
  designation?: string | null;
  verification_notes?: string | null;
  institution?: Institution | null;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export type VerificationStatus = 'VERIFIED' | 'SUSPICIOUS' | 'UNVERIFIED' | 'INVALID';
export type CheckStatus = 'PASS' | 'FAIL' | 'WARNING' | 'INCONCLUSIVE';

export interface ExtractedFields {
  student_name?: string | null;
  institution_name?: string | null;
  certificate_id?: string | null;
  course?: string | null;
  graduation_year?: number | null;
  issue_date?: string | null;
  grade?: string | null;
}

export interface CheckDetail {
  check_type: string;
  check_name: string;
  status: CheckStatus;
  details: string;
  score: number;
}

export interface VerificationFieldMatch {
  field_name: string;
  extracted_value?: string | null;
  trusted_value?: string | null;
  is_match: boolean;
  similarity_score: number;
}

export interface VerificationResponse {
  verification_id: string;
  document_id: number;
  final_status: VerificationStatus;
  confidence_score: number;
  verification_timestamp: string;
  extracted_fields: ExtractedFields;
  trusted_fields?: Record<string, any> | null;
  matching_fields: VerificationFieldMatch[];
  mismatching_fields: VerificationFieldMatch[];
  individual_checks: CheckDetail[];
  anomaly_analysis: Record<string, any>;
  summary: string;
  recommendation: string;
  missing_evidence?: string | null;
  limitations: string;
}

export interface OcrResponse {
  document_id: number;
  original_filename: string;
  file_sha256: string;
  raw_text: string;
  extracted_fields: ExtractedFields;
  field_confidences: Record<string, number>;
  overall_confidence: number;
  qr_detected: boolean;
  qr_payload?: string | null;
  processing_time_ms: number;
  engine_used: string;
  anomaly_preview?: Record<string, any> | null;
}

export interface Institution {
  id: number;
  code: string;
  name: string;
  website?: string | null;
  country: string;
  state?: string | null;
  is_verified: boolean;
  contact_email?: string | null;
  created_at: string;
}

export interface TrustedCertificate {
  id: number;
  certificate_id: string;
  student_name: string;
  student_email?: string | null;
  institution_id: number;
  course_name: string;
  degree_level: string;
  graduation_year: number;
  issue_date: string;
  grade_or_marks?: string | null;
  file_sha256?: string | null;
  hmac_signature?: string | null;
  qr_payload?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  institution?: Institution | null;
}

export interface DashboardStats {
  viewer_role?: 'PUBLIC' | UserRole;
  total_verifications: number;
  verified_count: number;
  suspicious_count: number;
  unverified_count: number;
  invalid_count: number;
  total_trusted_certificates: number;
  total_institutions: number;
  total_revocations: number;
  issued_certificates_count?: number;
  verified_by_me_count?: number;
  pending_verifiers_count?: number;
  verified_certificate_numbers?: string[];
  recent_verifications: Array<{
    verification_id: string;
    filename: string;
    student_name: string;
    certificate_id: string;
    status: VerificationStatus;
    confidence: number;
    created_at: string;
  }>;
  status_distribution: Array<{
    status: VerificationStatus;
    count: number;
  }>;
}

export interface AuditLog {
  id: number;
  user_id?: number | null;
  user_email?: string | null;
  action: string;
  target_type?: string | null;
  target_id?: string | null;
  details: string;
  ip_address?: string | null;
  created_at: string;
}

