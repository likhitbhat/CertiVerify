import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import LoginPage from '@/app/login/page';
import RegisterPage from '@/app/register/page';
import PublicVerifyPage from '@/app/public-verify/page';
import CertificatesManagementPage from '@/app/admin/certificates/page';
import IssuerPage from '@/app/issuer/page';
import SearchPage from '@/app/search/page';
import DashboardPage from '@/app/dashboard/page';
import UsersManagementPage from '@/app/admin/users/page';

const mockPush = vi.fn();
let mockCertIdParam = '';
let mockSigParam = '';

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: mockPush }),
  useSearchParams: () => ({
    get: (key: string) => {
      if (key === 'cert_id') return mockCertIdParam;
      if (key === 'sig') return mockSigParam;
      return null;
    },
  }),
}));

const mockSetUser = vi.fn();
const mockRefreshUser = vi.fn();
let mockAuthUser: {
  id: number;
  email: string;
  full_name: string;
  role: string;
  institution_id?: number | null;
  institution?: { id: number; name: string; code: string } | null;
  is_active: boolean;
} | null = null;

vi.mock('@/components/AuthProvider', () => ({
  useAuth: () => ({
    user: mockAuthUser,
    loading: false,
    setUser: mockSetUser,
    refreshUser: mockRefreshUser,
    logout: vi.fn(),
  }),
}));

describe('Auth & Public Verification Flows', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    mockPush.mockReset();
    mockSetUser.mockReset();
    mockRefreshUser.mockReset();
    mockCertIdParam = '';
    mockSigParam = '';
    mockAuthUser = null;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('displays API error message when login fails', async () => {
    vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: false,
      status: 401,
      statusText: 'Unauthorized',
      json: async () => ({ detail: 'Invalid email or password' }),
    } as Response);

    render(<LoginPage />);
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'wrong@certiverify.com' },
    });
    fireEvent.change(screen.getByLabelText(/^Password$/i), {
      target: { value: 'WrongPass1' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Invalid email or password');
    });
  });

  it('logs in via credentials: include and redirects to /dashboard', async () => {
    const fakeUser = { id: 1, email: 'admin@certiverify.com', full_name: 'Admin', role: 'ADMIN', is_active: true };
    mockRefreshUser.mockResolvedValueOnce(fakeUser);
    const fetchSpy = vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({ access_token: 'tok', token_type: 'bearer', user: fakeUser }),
    } as Response);

    render(<LoginPage />);
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'admin@certiverify.com' },
    });
    fireEvent.change(screen.getByLabelText(/^Password$/i), {
      target: { value: 'Admin@123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledWith(
        '/api/v1/auth/login',
        expect.objectContaining({ credentials: 'include', method: 'POST' })
      );
      expect(mockPush).toHaveBeenCalledWith('/dashboard');
    });
  });

  it('toggles password visibility on LoginPage', () => {
    render(<LoginPage />);
    const passwordInput = screen.getByLabelText(/^Password$/i) as HTMLInputElement;
    expect(passwordInput.type).toBe('password');

    const toggleBtn = screen.getByRole('button', { name: /Show password/i });
    fireEvent.click(toggleBtn);
    expect(passwordInput.type).toBe('text');

    const hideBtn = screen.getByRole('button', { name: /Hide password/i });
    fireEvent.click(hideBtn);
    expect(passwordInput.type).toBe('password');
  });

  it('validates weak password on RegisterPage and offers only Student and Verifier options', async () => {
    vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => [],
    } as Response);

    render(<RegisterPage />);
    expect(screen.getAllByRole('radio')).toHaveLength(2);
    expect(screen.getByRole('radio', { name: /Student/i })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /Verifier \/ Issuer/i })).toBeInTheDocument();
    expect(screen.queryByRole('radio', { name: /^Admin$/i })).not.toBeInTheDocument();

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith('/api/v1/institutions', expect.anything());
    });

    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'Test Student' } });
    fireEvent.change(screen.getByLabelText(/Email Address/i), { target: { value: 'student@uni.edu' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'weak' } });
    fireEvent.submit(screen.getByRole('button', { name: /Create Student Account/i }).closest('form')!);

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/at least 8 characters/i);
    });
  });

  it('submits Verifier registration with institution and displays Pending Admin Verification notice', async () => {
    const fetchSpy = vi
      .spyOn(global, 'fetch')
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [
          { id: 1, code: 'MIT', name: 'MIT', country: 'US', is_verified: true, created_at: '2025-01-01T00:00:00Z' },
        ],
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        json: async () => ({
          id: 99,
          email: 'registrar@mit.edu',
          full_name: 'MIT Registrar',
          role: 'VERIFIER',
          institution_id: 1,
          approval_status: 'PENDING',
          is_active: false,
          created_at: '2025-01-01T00:00:00Z',
        }),
      } as Response);

    render(<RegisterPage />);
    fireEvent.click(screen.getByRole('radio', { name: /Verifier \/ Issuer/i }));

    await waitFor(() => {
      expect(screen.getByLabelText(/College \/ Accredited Institution/i)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: 'MIT Registrar' } });
    fireEvent.change(screen.getByLabelText(/Email Address/i), { target: { value: 'registrar@mit.edu' } });
    fireEvent.change(screen.getByLabelText(/College \/ Accredited Institution/i), { target: { value: '1' } });
    fireEvent.change(screen.getByLabelText(/Official Designation/i), { target: { value: 'Registrar' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'ValidPass123!' } });
    fireEvent.click(screen.getByRole('button', { name: /Submit Verifier Application/i }));

    await waitFor(() => {
      expect(screen.getByText(/Pending Admin Verification/i)).toBeInTheDocument();
      expect(fetchSpy).toHaveBeenCalledWith(
        '/api/v1/auth/register',
        expect.objectContaining({ method: 'POST' })
      );
      expect(mockPush).not.toHaveBeenCalled();
    });
  });

  it('renders verified credential result on PublicVerifyPage', async () => {
    vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        certificate_id: 'CERT-2024-8841',
        student_name: 'Alice Johnson',
        institution_name: 'Massachusetts Institute of Technology',
        course_name: 'B.Tech CS',
        degree_level: 'Undergraduate',
        graduation_year: 2024,
        issue_date: '2024-06-15',
        is_active: true,
        is_revoked: false,
        verification_status: 'VERIFIED',
        status_summary: 'Official active credential record confirmed.',
      }),
    } as Response);

    render(<PublicVerifyPage />);
    fireEvent.change(screen.getByPlaceholderText(/Enter Certificate ID/i), {
      target: { value: 'CERT-2024-8841' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Verify/i }));

    await waitFor(() => {
      expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
      expect(screen.getByText('Massachusetts Institute of Technology')).toBeInTheDocument();
      expect(screen.getByText('VERIFIED')).toBeInTheDocument();
    });
  });

  it('validates HMAC signature query param on PublicVerifyPage', async () => {
    mockCertIdParam = 'CERT-2024-8841';
    mockSigParam = 'bad_sig_value';
    const fetchSpy = vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        certificate_id: 'CERT-2024-8841',
        student_name: 'Alice Johnson',
        institution_name: 'Massachusetts Institute of Technology',
        course_name: 'B.Tech CS',
        degree_level: 'Undergraduate',
        graduation_year: 2024,
        issue_date: '2024-06-15',
        is_active: true,
        is_revoked: false,
        signature_valid: false,
        signature_status: 'INVALID',
        verification_status: 'SUSPICIOUS',
        status_summary: 'HMAC-SHA256 cryptographic signature check FAILED.',
      }),
    } as Response);

    render(<PublicVerifyPage />);

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledWith(
        '/api/v1/public/lookup?certificate_id=CERT-2024-8841&sig=bad_sig_value',
        expect.anything()
      );
      expect(screen.getByText(/HMAC Signature Invalid/i)).toBeInTheDocument();
      expect(screen.getByText('SUSPICIOUS')).toBeInTheDocument();
    });
  });

  it('renders QR and PDF actions on CertificatesManagementPage for ADMIN', async () => {
    mockAuthUser = {
      id: 1,
      email: 'admin@certiverify.com',
      full_name: 'Admin',
      role: 'ADMIN',
      is_active: true,
    };
    vi.spyOn(global, 'fetch')
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [
          {
            id: 1,
            certificate_id: 'CERT-2025-AABBCCDD',
            student_name: 'Ada Lovelace',
            institution_id: 1,
            course_name: 'B.Tech CS',
            degree_level: 'Undergraduate',
            graduation_year: 2025,
            issue_date: '2025-06-15',
            hmac_signature: 'a'.repeat(64),
            is_active: true,
            created_at: '2025-06-15T00:00:00Z',
            updated_at: '2025-06-15T00:00:00Z',
            institution: { id: 1, code: 'MIT', name: 'MIT', country: 'US', is_verified: true, created_at: '2025-01-01T00:00:00Z' },
          },
        ],
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [
          { id: 1, code: 'MIT', name: 'MIT', country: 'US', is_verified: true, created_at: '2025-01-01T00:00:00Z' },
        ],
      } as Response);

    render(<CertificatesManagementPage />);

    await waitFor(() => {
      expect(screen.getByText('CERT-2025-AABBCCDD')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /View QR code for CERT-2025-AABBCCDD/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Download PDF for CERT-2025-AABBCCDD/i })).toBeInTheDocument();
    });
  });

  it('blocks VERIFIER from admin certificates page and allows scoped access on /issuer', async () => {
    mockAuthUser = {
      id: 3,
      email: 'verifier@mit.edu',
      full_name: 'MIT Verifier',
      role: 'VERIFIER',
      institution_id: 1,
      institution: { id: 1, code: 'MIT', name: 'MIT' },
      is_active: true,
    };

    render(<CertificatesManagementPage />);
    expect(screen.getByText(/Access Denied/i)).toBeInTheDocument();

    vi.spyOn(global, 'fetch')
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [],
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [
          { id: 1, code: 'MIT', name: 'MIT', country: 'US', is_verified: true, created_at: '2025-01-01T00:00:00Z' },
        ],
      } as Response);

    render(<IssuerPage />);
    await waitFor(() => {
      expect(screen.getByText(/Certificate Issuance & College Registry/i)).toBeInTheDocument();
      expect(screen.getByText(/College Scope: MIT/i)).toBeInTheDocument();
    });
  });

  it('blocks STUDENT from /search and renders student verified certificate numbers on /dashboard', async () => {
    mockAuthUser = {
      id: 2,
      email: 'student@mit.edu',
      full_name: 'Student',
      role: 'USER',
      is_active: true,
    };

    render(<SearchPage />);
    expect(screen.getByText(/Access Denied/i)).toBeInTheDocument();

    vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        viewer_role: 'USER',
        total_verifications: 1,
        verified_count: 1,
        suspicious_count: 0,
        unverified_count: 0,
        invalid_count: 0,
        total_trusted_certificates: 0,
        total_institutions: 0,
        total_revocations: 0,
        verified_certificate_numbers: ['CERT-2024-8841'],
        recent_verifications: [],
        status_distribution: [],
      }),
    } as Response);

    render(<DashboardPage />);
    await waitFor(() => {
      expect(screen.getByText(/My Verified Certificate Numbers \(1\)/i)).toBeInTheDocument();
      expect(screen.getByText('CERT-2024-8841')).toBeInTheDocument();
    });
  });

  it('renders verifier dashboard issued & verified counts and admin pending verifier approvals', async () => {
    mockAuthUser = {
      id: 3,
      email: 'verifier@mit.edu',
      full_name: 'Verifier',
      role: 'VERIFIER',
      institution_id: 1,
      institution: { id: 1, code: 'MIT', name: 'MIT' },
      is_active: true,
    };

    vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        viewer_role: 'VERIFIER',
        total_verifications: 4,
        verified_count: 3,
        suspicious_count: 1,
        unverified_count: 0,
        invalid_count: 0,
        total_trusted_certificates: 12,
        total_institutions: 1,
        total_revocations: 0,
        issued_certificates_count: 12,
        verified_by_me_count: 3,
        verified_certificate_numbers: [],
        recent_verifications: [],
        status_distribution: [],
      }),
    } as Response);

    const { unmount } = render(<DashboardPage />);
    await waitFor(() => {
      expect(screen.getByText(/Certificates Issued \(My College\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Certificates Verified by Me/i)).toBeInTheDocument();
    });
    unmount();

    mockAuthUser = {
      id: 1,
      email: 'admin@certiverify.com',
      full_name: 'Admin',
      role: 'ADMIN',
      is_active: true,
    };

    vi.spyOn(global, 'fetch')
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => [] } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [
          {
            id: 10,
            email: 'pending@vtu.edu',
            full_name: 'VTU Dean',
            role: 'VERIFIER',
            organization: 'VTU',
            designation: 'Dean',
            approval_status: 'PENDING',
            is_active: false,
            created_at: '2025-01-01T00:00:00Z',
          },
        ],
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => [
          { id: 2, code: 'VTU', name: 'VTU', country: 'IN', is_verified: true, created_at: '2025-01-01T00:00:00Z' },
        ],
      } as Response);

    render(<UsersManagementPage />);
    await waitFor(() => {
      expect(screen.getByText(/Pending Verifier Approvals \(1\)/i)).toBeInTheDocument();
      expect(screen.getByText('VTU Dean')).toBeInTheDocument();
    });
  });
});
