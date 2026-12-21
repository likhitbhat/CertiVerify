import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { StatusBadge } from '@/components/StatusBadge';
import { CheckStatusBadge } from '@/components/CheckStatusBadge';
import { Navbar } from '@/components/Navbar';
import { RouteGuard } from '@/components/RouteGuard';
import NotFound from '@/app/not-found';

const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  usePathname: () => '/',
  useRouter: () => ({ push: mockPush }),
}));

const mockUseAuth = vi.fn();
vi.mock('@/components/AuthProvider', () => ({
  useAuth: () => mockUseAuth(),
}));

describe('UI Badges & NotFound', () => {
  it('renders all 4 StatusBadge variants', () => {
    const { rerender } = render(<StatusBadge status="VERIFIED" />);
    expect(screen.getByText('VERIFIED')).toBeInTheDocument();

    rerender(<StatusBadge status="SUSPICIOUS" />);
    expect(screen.getByText('SUSPICIOUS')).toBeInTheDocument();

    rerender(<StatusBadge status="UNVERIFIED" />);
    expect(screen.getByText('UNVERIFIED')).toBeInTheDocument();

    rerender(<StatusBadge status="INVALID" />);
    expect(screen.getByText('INVALID')).toBeInTheDocument();
  });

  it('renders all CheckStatusBadge variants', () => {
    const { rerender } = render(<CheckStatusBadge status="PASS" />);
    expect(screen.getByText('PASS')).toBeInTheDocument();
    rerender(<CheckStatusBadge status="FAIL" />);
    expect(screen.getByText('FAIL')).toBeInTheDocument();
    rerender(<CheckStatusBadge status="WARNING" />);
    expect(screen.getByText('WARNING')).toBeInTheDocument();
    rerender(<CheckStatusBadge status="INCONCLUSIVE" />);
    expect(screen.getByText('INCONCLUSIVE')).toBeInTheDocument();
  });

  it('renders custom 404 page with recovery links', () => {
    render(<NotFound />);
    expect(screen.getByText(/404 — Page Not Found/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Back to Home/i })).toHaveAttribute('href', '/');
    expect(screen.getByRole('link', { name: /Public Verification Portal/i })).toHaveAttribute('href', '/public-verify');
  });
});

describe('Navbar & Mobile Menu', () => {
  it('hides Dashboard, History, and Admin when logged out and toggles mobile drawer', () => {
    mockUseAuth.mockReturnValue({
      user: null,
      loading: false,
      logout: vi.fn(),
    });
    render(<Navbar />);
    expect(screen.getByRole('link', { name: /Sign In/i })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Dashboard$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^History$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Admin$/i })).not.toBeInTheDocument();

    const menuBtn = screen.getByRole('button', { name: /Open navigation menu/i });
    fireEvent.click(menuBtn);
    expect(screen.getByRole('navigation', { name: /Mobile navigation/i })).toBeInTheDocument();
  });

  it('shows Dashboard and History after login for regular USER, without Admin, Search, or Issue links', () => {
    mockUseAuth.mockReturnValue({
      user: { id: 2, full_name: 'Student User', email: 's@certiverify.com', role: 'USER', is_active: true },
      loading: false,
      logout: vi.fn(),
    });
    render(<Navbar />);
    expect(screen.getByRole('link', { name: /^Dashboard$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^History$/i })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Search$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Issue Certificates$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Admin$/i })).not.toBeInTheDocument();
  });

  it('shows Issue Certificates and Search for VERIFIER, while hiding Admin link', () => {
    mockUseAuth.mockReturnValue({
      user: {
        id: 3,
        full_name: 'Registrar Verifier',
        email: 'v@certiverify.com',
        role: 'VERIFIER',
        institution_id: 1,
        is_active: true,
      },
      loading: false,
      logout: vi.fn(),
    });
    render(<Navbar />);
    expect(screen.getByRole('link', { name: /^Dashboard$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^Issue Certificates$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^Search$/i })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /^Admin$/i })).not.toBeInTheDocument();
  });

  it('shows Admin link only for ADMIN users', () => {
    mockUseAuth.mockReturnValue({
      user: { id: 1, full_name: 'Admin User', email: 'a@certiverify.com', role: 'ADMIN', is_active: true },
      loading: false,
      logout: vi.fn(),
    });
    render(<Navbar />);
    expect(screen.getByRole('link', { name: /^Dashboard$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^Issue Certificates$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^Search$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^Admin$/i })).toBeInTheDocument();
    expect(screen.getByText('Admin User')).toBeInTheDocument();
  });
});

describe('RouteGuard', () => {
  it('blocks unauthenticated users from protected routes', () => {
    mockUseAuth.mockReturnValue({ user: null, loading: false });
    render(
      <RouteGuard allowedRoles={['ADMIN']}>
        <div>Secret Admin Panel</div>
      </RouteGuard>
    );
    expect(screen.getByText(/Authentication Required/i)).toBeInTheDocument();
    expect(screen.queryByText('Secret Admin Panel')).not.toBeInTheDocument();
  });

  it('blocks USER role from ADMIN route', () => {
    mockUseAuth.mockReturnValue({
      user: { id: 2, full_name: 'Student', email: 's@certiverify.com', role: 'USER', is_active: true },
      loading: false,
    });
    render(
      <RouteGuard allowedRoles={['ADMIN']}>
        <div>Secret Admin Panel</div>
      </RouteGuard>
    );
    expect(screen.getByText(/Access Denied/i)).toBeInTheDocument();
    expect(screen.queryByText('Secret Admin Panel')).not.toBeInTheDocument();
  });

  it('renders protected content for authorized ADMIN role', () => {
    mockUseAuth.mockReturnValue({
      user: { id: 1, full_name: 'Admin', email: 'a@certiverify.com', role: 'ADMIN', is_active: true },
      loading: false,
    });
    render(
      <RouteGuard allowedRoles={['ADMIN']}>
        <div>Secret Admin Panel</div>
      </RouteGuard>
    );
    expect(screen.getByText('Secret Admin Panel')).toBeInTheDocument();
  });
});
