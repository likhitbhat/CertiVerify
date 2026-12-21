'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  UploadCloud,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  XCircle,
  ArrowUpRight,
  Building2,
  Database,
  Search,
  ExternalLink,
  Award,
  Globe,
  UserCheck,
  Settings,
  BadgeCheck,
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { useAuth } from '@/components/AuthProvider';
import { RouteGuard } from '@/components/RouteGuard';
import { DashboardStats } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';

function DashboardContent() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const role = user?.role ?? 'USER';
  const isAdmin = role === 'ADMIN';
  const isVerifier = role === 'VERIFIER';
  const isStudent = role === 'USER';

  useEffect(() => {
    let active = true;
    apiRequest<DashboardStats>('/stats/dashboard')
      .then((data) => {
        if (active) {
          setStats(data);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : 'Failed to load dashboard stats.');
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const verifiedNumbers = stats?.verified_certificate_numbers ?? [];
  const issuedCount =
    stats?.issued_certificates_count ?? stats?.total_trusted_certificates ?? 0;
  const verifiedByMeCount =
    stats?.verified_by_me_count ?? stats?.verified_count ?? 0;
  const pendingVerifiersCount = stats?.pending_verifiers_count ?? 0;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            {isStudent
              ? 'Student Verification Dashboard'
              : isVerifier
              ? 'Verifier & College Issuance Dashboard'
              : 'Consortium Verification Dashboard'}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {isStudent
              ? 'Track your certificate verifications and view your verified certificate numbers'
              : isVerifier
              ? `Issued and verified credentials scoped to ${user?.institution?.name || user?.organization || 'your institution'}`
              : 'Real-time academic credential integrity monitoring & consortium statistics'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          {(isVerifier || isAdmin) && (
            <Link
              href="/issuer"
              className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm shadow-sm transition flex items-center gap-2"
            >
              <Award className="w-4 h-4" aria-hidden="true" />
              <span>Issue Certificates</span>
            </Link>
          )}
          <Link
            href="/upload"
            className="px-4 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-sm shadow-sm transition flex items-center gap-2"
          >
            <UploadCloud className="w-4 h-4" aria-hidden="true" />
            <span>Verify Document</span>
          </Link>
          {isVerifier || isAdmin ? (
            <Link
              href="/search"
              className="px-4 py-2.5 rounded-xl bg-slate-50 hover:bg-slate-100 text-slate-700 font-semibold text-sm border border-slate-200 transition flex items-center gap-2"
            >
              <Search className="w-4 h-4 text-slate-400" aria-hidden="true" />
              <span>Registry Search</span>
            </Link>
          ) : (
            <Link
              href="/public-verify"
              className="px-4 py-2.5 rounded-xl bg-slate-50 hover:bg-slate-100 text-slate-700 font-semibold text-sm border border-slate-200 transition flex items-center gap-2"
            >
              <Globe className="w-4 h-4 text-slate-400" aria-hidden="true" />
              <span>Public Portal</span>
            </Link>
          )}
          {isAdmin && (
            <Link
              href="/admin"
              className="px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-semibold text-sm transition flex items-center gap-2"
            >
              <Settings className="w-4 h-4" aria-hidden="true" />
              <span>Admin Panel</span>
            </Link>
          )}
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium"
        >
          {error}
        </div>
      )}

      {/* Admin Pending Verifier Approval Banner */}
      {isAdmin && pendingVerifiersCount > 0 && (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3 text-amber-900">
            <UserCheck className="w-5 h-5 text-amber-700 flex-shrink-0" aria-hidden="true" />
            <div>
              <div className="text-sm font-bold">
                {pendingVerifiersCount} Pending Verifier Registration
                {pendingVerifiersCount === 1 ? '' : 's'}
              </div>
              <div className="text-xs text-amber-800">
                Inspect institutional credentials and assign colleges before approving issuance access.
              </div>
            </div>
          </div>
          <Link
            href="/admin/users"
            className="px-4 py-2 rounded-xl bg-amber-700 hover:bg-amber-800 text-white text-xs font-semibold inline-flex items-center gap-1.5 self-start sm:self-auto"
          >
            <span>Review Approvals</span>
            <ArrowUpRight className="w-3.5 h-3.5" aria-hidden="true" />
          </Link>
        </div>
      )}

      {/* Role Highlight Row */}
      {isVerifier && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="bg-white p-5 rounded-2xl border border-emerald-200 shadow-sm flex items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-emerald-50 flex items-center justify-center text-emerald-700">
                <Award className="w-6 h-6" aria-hidden="true" />
              </div>
              <div>
                <div className="text-2xl font-bold text-slate-900">{issuedCount}</div>
                <div className="text-xs text-slate-500">Certificates Issued (My College)</div>
              </div>
            </div>
            <Link
              href="/issuer"
              className="text-xs font-semibold text-emerald-700 hover:underline whitespace-nowrap"
            >
              Manage
            </Link>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-brand-200 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <CheckCircle2 className="w-6 h-6" aria-hidden="true" />
            </div>
            <div>
              <div className="text-2xl font-bold text-slate-900">{verifiedByMeCount}</div>
              <div className="text-xs text-slate-500">Certificates Verified by Me</div>
            </div>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-rose-200 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-rose-50 flex items-center justify-center text-rose-700">
              <XCircle className="w-6 h-6" aria-hidden="true" />
            </div>
            <div>
              <div className="text-2xl font-bold text-slate-900">{stats?.total_revocations ?? 0}</div>
              <div className="text-xs text-slate-500">Active College Revocations</div>
            </div>
          </div>
        </div>
      )}

      {/* 4 Main Verification Status Counters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="bg-white p-6 rounded-2xl border border-emerald-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-emerald-800 uppercase tracking-wider">VERIFIED</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-100 flex items-center justify-center text-emerald-700">
              <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
            </div>
          </div>
          <div className="text-3xl font-extrabold text-slate-900 mt-3">{stats?.verified_count ?? 0}</div>
          <p className="text-xs text-slate-500 mt-1">
            {isStudent ? 'Your authentic verified credentials' : '100% Authoritative consortium match'}
          </p>
          <div className="h-1.5 w-full bg-emerald-100 rounded-full mt-4 overflow-hidden">
            <div
              className="h-full bg-emerald-500 rounded-full"
              style={{ width: `${stats?.total_verifications ? ((stats.verified_count / stats.total_verifications) * 100) : 0}%` }}
            />
          </div>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-amber-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-amber-800 uppercase tracking-wider">SUSPICIOUS</span>
            <div className="w-8 h-8 rounded-lg bg-amber-100 flex items-center justify-center text-amber-700">
              <AlertTriangle className="w-4 h-4" aria-hidden="true" />
            </div>
          </div>
          <div className="text-3xl font-extrabold text-slate-900 mt-3">{stats?.suspicious_count ?? 0}</div>
          <p className="text-xs text-slate-500 mt-1">Material conflict or editing artifacts</p>
          <div className="h-1.5 w-full bg-amber-100 rounded-full mt-4 overflow-hidden">
            <div
              className="h-full bg-amber-500 rounded-full"
              style={{ width: `${stats?.total_verifications ? ((stats.suspicious_count / stats.total_verifications) * 100) : 0}%` }}
            />
          </div>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">UNVERIFIED</span>
            <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center text-slate-700">
              <HelpCircle className="w-4 h-4" aria-hidden="true" />
            </div>
          </div>
          <div className="text-3xl font-extrabold text-slate-900 mt-3">{stats?.unverified_count ?? 0}</div>
          <p className="text-xs text-slate-500 mt-1">Unregistered or illegible scan</p>
          <div className="h-1.5 w-full bg-slate-100 rounded-full mt-4 overflow-hidden">
            <div
              className="h-full bg-slate-400 rounded-full"
              style={{ width: `${stats?.total_verifications ? ((stats.unverified_count / stats.total_verifications) * 100) : 0}%` }}
            />
          </div>
        </div>

        <div className="bg-white p-6 rounded-2xl border border-rose-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-rose-800 uppercase tracking-wider">INVALID</span>
            <div className="w-8 h-8 rounded-lg bg-rose-100 flex items-center justify-center text-rose-700">
              <XCircle className="w-4 h-4" aria-hidden="true" />
            </div>
          </div>
          <div className="text-3xl font-extrabold text-slate-900 mt-3">{stats?.invalid_count ?? 0}</div>
          <p className="text-xs text-slate-500 mt-1">Formally revoked credentials</p>
          <div className="h-1.5 w-full bg-rose-100 rounded-full mt-4 overflow-hidden">
            <div
              className="h-full bg-rose-500 rounded-full"
              style={{ width: `${stats?.total_verifications ? ((stats.invalid_count / stats.total_verifications) * 100) : 0}%` }}
            />
          </div>
        </div>
      </div>

      {/* Student Verified Certificate Numbers Panel */}
      {isStudent && (
        <section className="bg-white p-6 rounded-3xl border border-emerald-200 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
                <BadgeCheck className="w-5 h-5" aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  My Verified Certificate Numbers ({verifiedNumbers.length})
                </h2>
                <p className="text-xs text-slate-500">
                  Distinct certificate IDs that passed verification under your student account
                </p>
              </div>
            </div>
            <Link
              href="/upload"
              className="text-xs font-semibold text-brand-700 hover:text-brand-900 inline-flex items-center gap-1"
            >
              <span>Verify another certificate</span>
              <ArrowUpRight className="w-3.5 h-3.5" aria-hidden="true" />
            </Link>
          </div>

          {loading ? (
            <div className="text-xs text-slate-400">Loading your verified certificate IDs...</div>
          ) : verifiedNumbers.length > 0 ? (
            <div className="flex flex-wrap gap-2.5">
              {verifiedNumbers.map((certNum) => (
                <Link
                  key={certNum}
                  href={`/public-verify?cert_id=${encodeURIComponent(certNum)}`}
                  className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-900 font-mono text-xs font-bold transition"
                >
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" aria-hidden="true" />
                  <span>{certNum}</span>
                </Link>
              ))}
            </div>
          ) : (
            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 text-xs text-slate-500">
              You do not have any verified certificate numbers yet. Upload a certificate on the{' '}
              <Link href="/upload" className="text-brand-700 font-semibold hover:underline">
                Verify Certificate
              </Link>{' '}
              page to verify it and record its certificate number here.
            </div>
          )}
        </section>
      )}

      {/* Admin Consortium Metrics Row */}
      {isAdmin && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-blue-50 flex items-center justify-center text-brand-700">
              <Database className="w-6 h-6" aria-hidden="true" />
            </div>
            <div>
              <div className="text-2xl font-bold text-slate-900">{stats?.total_trusted_certificates ?? 0}</div>
              <div className="text-xs text-slate-500">Trusted Reference Certificates</div>
            </div>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-indigo-50 flex items-center justify-center text-indigo-700">
              <Building2 className="w-6 h-6" aria-hidden="true" />
            </div>
            <div>
              <div className="text-2xl font-bold text-slate-900">{stats?.total_institutions ?? 0}</div>
              <div className="text-xs text-slate-500">Accredited Consortium Universities</div>
            </div>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-rose-50 flex items-center justify-center text-rose-700">
              <XCircle className="w-6 h-6" aria-hidden="true" />
            </div>
            <div>
              <div className="text-2xl font-bold text-slate-900">{stats?.total_revocations ?? 0}</div>
              <div className="text-xs text-slate-500">Active Revocation Notices</div>
            </div>
          </div>
        </div>
      )}

      {/* Recent Verifications Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-6 border-b border-slate-200 flex justify-between items-center">
          <div>
            <h2 className="text-lg font-bold text-slate-900">
              {isStudent
                ? 'My Recent Verification History'
                : isVerifier
                ? 'My Recent Verification Activity'
                : 'Recent Verification Activity'}
            </h2>
            <p className="text-xs text-slate-500">
              {isAdmin
                ? 'Live feed of consortium document verification decisions'
                : 'Your personal document verification decisions'}
            </p>
          </div>
          <Link
            href="/history"
            className="text-xs font-semibold text-brand-700 hover:text-brand-800 flex items-center gap-1"
          >
            <span>View Full History</span>
            <ArrowUpRight className="w-3.5 h-3.5" aria-hidden="true" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="px-6 py-3.5">Verification ID</th>
                <th className="px-6 py-3.5">Document File</th>
                <th className="px-6 py-3.5">Student / Candidate</th>
                <th className="px-6 py-3.5">Certificate ID</th>
                <th className="px-6 py-3.5">Decision Status</th>
                <th className="px-6 py-3.5">Confidence</th>
                <th className="px-6 py-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-6 py-10 text-center text-slate-400">
                    Loading dashboard metrics...
                  </td>
                </tr>
              ) : stats?.recent_verifications && stats.recent_verifications.length > 0 ? (
                stats.recent_verifications.map((item) => (
                  <tr key={item.verification_id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-6 py-4 font-mono font-medium text-slate-700">{item.verification_id}</td>
                    <td className="px-6 py-4 text-slate-800 font-medium">{item.filename}</td>
                    <td className="px-6 py-4 text-slate-900 font-semibold">{item.student_name}</td>
                    <td className="px-6 py-4 font-mono text-slate-600">{item.certificate_id}</td>
                    <td className="px-6 py-4">
                      <StatusBadge status={item.status} size="sm" />
                    </td>
                    <td className="px-6 py-4 font-semibold text-slate-700">{Math.round(item.confidence * 100)}%</td>
                    <td className="px-6 py-4 text-right">
                      <Link
                        href={`/verification/${item.verification_id}`}
                        className="inline-flex items-center gap-1 text-brand-700 hover:text-brand-900 font-semibold text-xs"
                      >
                        <span>Audit Report</span>
                        <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={7} className="px-6 py-10 text-center text-slate-400">
                    No recent verification records. Upload a certificate to begin!
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <RouteGuard>
      <DashboardContent />
    </RouteGuard>
  );
}
