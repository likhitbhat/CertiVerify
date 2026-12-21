'use client';

import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  Search,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  HelpCircle,
  Building,
  GraduationCap,
  Calendar,
  Globe,
  ShieldCheck,
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { StatusBadge } from '@/components/StatusBadge';
import { VerificationStatus } from '@/types';

interface PublicLookupData {
  certificate_id: string;
  student_name: string;
  institution_name: string;
  course_name: string;
  degree_level: string;
  graduation_year: number;
  issue_date: string;
  is_active: boolean;
  is_revoked: boolean;
  revocation_reason?: string | null;
  signature_valid?: boolean | null;
  signature_status?: 'VALID' | 'INVALID' | 'NOT_PROVIDED';
  verification_status: VerificationStatus;
  status_summary: string;
}

function PublicVerifyContent() {
  const searchParams = useSearchParams();
  const certIdParam = searchParams.get('cert_id') || '';
  const sigParam = searchParams.get('sig') || '';

  const [certId, setCertId] = useState(certIdParam);
  const [result, setResult] = useState<PublicLookupData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const performLookup = async (idToLookup: string, signature?: string) => {
    if (!idToLookup.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      let url = `/public/lookup?certificate_id=${encodeURIComponent(idToLookup.trim())}`;
      if (signature && signature.trim()) {
        url += `&sig=${encodeURIComponent(signature.trim())}`;
      }
      const data = await apiRequest<PublicLookupData>(url);
      setResult(data);
    } catch (err: unknown) {
      setError(
        err instanceof Error
          ? err.message
          : `No registered record found for Certificate ID '${idToLookup}'.`
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (certIdParam) {
      setCertId(certIdParam);
      performLookup(certIdParam, sigParam);
    }
  }, [certIdParam, sigParam]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    performLookup(certId);
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      {/* Header */}
      <div className="text-center space-y-3">
        <div className="inline-flex w-12 h-12 rounded-2xl bg-brand-900 items-center justify-center text-white shadow-md mb-1">
          <Globe className="w-6 h-6 text-brand-400" aria-hidden="true" />
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
          Public Credential Verification Portal
        </h1>
        <p className="text-xs text-slate-500 max-w-lg mx-auto">
          Instant public authenticity verification via Certificate ID or scanned QR link with HMAC-SHA256 signature verification.
        </p>

        {/* Input Form */}
        <form onSubmit={handleSubmit} className="relative max-w-lg mx-auto pt-4">
          <Search className="w-5 h-5 absolute left-4 top-7 text-slate-400" aria-hidden="true" />
          <input
            type="text"
            required
            aria-label="Certificate ID"
            value={certId}
            onChange={(e) => setCertId(e.target.value)}
            placeholder="Enter Certificate ID (e.g. CERT-2024-8841)"
            className="w-full pl-12 pr-28 py-3.5 rounded-2xl border border-slate-200 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-brand-500 bg-white uppercase font-mono"
          />
          <button
            type="submit"
            disabled={loading}
            className="absolute right-2 top-5.5 px-5 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-xs shadow-sm transition disabled:opacity-50"
          >
            {loading ? 'Verifying...' : 'Verify'}
          </button>
        </form>
      </div>

      {/* Error / Not Found Message */}
      {error && (
        <div
          role="alert"
          className="p-6 rounded-3xl bg-white border border-slate-200 shadow-sm text-center space-y-3"
        >
          <div className="w-10 h-10 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center mx-auto">
            <HelpCircle className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-base font-bold text-slate-800">
            Unverified / Unregistered Credential
          </h2>
          <p className="text-xs text-slate-500 max-w-md mx-auto leading-relaxed">
            {error}
          </p>
          <div className="text-[11px] text-slate-400 max-w-sm mx-auto">
            Important Note: A missing database record does not imply fraudulent intent. It indicates that the certificate has not yet been registered in our consortium repository.
          </div>
        </div>
      )}

      {/* Verification Result Card */}
      {result && (
        <div className="bg-white rounded-3xl border border-slate-200 shadow-xl overflow-hidden space-y-6">
          {/* Header Banner */}
          <div
            className={`p-6 border-b ${
              result.is_revoked || result.signature_status === 'INVALID'
                ? 'bg-rose-50 border-rose-200'
                : result.verification_status === 'VERIFIED'
                ? 'bg-emerald-50 border-emerald-200'
                : 'bg-slate-50 border-slate-200'
            } flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4`}
          >
            <div>
              <div className="flex flex-wrap items-center gap-2 mb-1">
                <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-800">
                  {result.certificate_id}
                </span>
                <StatusBadge status={result.verification_status} size="sm" />
                {result.signature_status === 'VALID' && (
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-300">
                    <ShieldCheck className="w-3 h-3" aria-hidden="true" />
                    HMAC-SHA256 Verified
                  </span>
                )}
                {result.signature_status === 'INVALID' && (
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 border border-rose-300">
                    <AlertTriangle className="w-3 h-3" aria-hidden="true" />
                    HMAC Signature Invalid
                  </span>
                )}
              </div>
              <h2 className="text-xl font-bold text-slate-900">
                {result.student_name}
              </h2>
            </div>
            <div className="text-xs text-slate-500 font-medium">
              Authoritative Registry Query
            </div>
          </div>

          {/* Details Body */}
          <div className="px-8 pb-8 space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
              <div className="space-y-1">
                <span className="font-semibold text-slate-500 uppercase">
                  Issuing Institution
                </span>
                <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Building className="w-4 h-4 text-slate-400" aria-hidden="true" />
                  <span>{result.institution_name}</span>
                </div>
              </div>

              <div className="space-y-1">
                <span className="font-semibold text-slate-500 uppercase">
                  Degree Program
                </span>
                <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <GraduationCap className="w-4 h-4 text-slate-400" aria-hidden="true" />
                  <span>
                    {result.course_name} ({result.degree_level})
                  </span>
                </div>
              </div>

              <div className="space-y-1">
                <span className="font-semibold text-slate-500 uppercase">
                  Graduation Year
                </span>
                <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-slate-400" aria-hidden="true" />
                  <span>Class of {result.graduation_year}</span>
                </div>
              </div>

              <div className="space-y-1">
                <span className="font-semibold text-slate-500 uppercase">
                  Official Conferral Date
                </span>
                <div className="text-sm font-bold text-slate-900">
                  {result.issue_date}
                </div>
              </div>
            </div>

            {result.is_revoked ? (
              <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs text-rose-800 space-y-1">
                <div className="font-bold flex items-center gap-1.5 text-rose-900">
                  <XCircle className="w-4 h-4 text-rose-600" aria-hidden="true" />
                  <span>Official Revocation Notice</span>
                </div>
                <p>{result.status_summary}</p>
                {result.revocation_reason && (
                  <p className="font-semibold">Reason: {result.revocation_reason}</p>
                )}
              </div>
            ) : result.signature_status === 'INVALID' ? (
              <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-start gap-2.5">
                <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" aria-hidden="true" />
                <div>
                  <span className="font-bold">Cryptographic Tampering Warning: </span>
                  <span>{result.status_summary}</span>
                </div>
              </div>
            ) : (
              <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2.5">
                <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" aria-hidden="true" />
                <div>
                  <span className="font-bold">Credential Authenticity Confirmed: </span>
                  <span>{result.status_summary}</span>
                </div>
              </div>
            )}

            <div className="text-[11px] text-slate-400 border-t border-slate-100 pt-4">
              Cryptographically verified against the CertiVerify University Consortium Registry. Every verification attempt is recorded in the audit log.
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function PublicVerifyPage() {
  return (
    <React.Suspense
      fallback={
        <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
          <div className="text-slate-500 font-medium">
            Loading verification portal...
          </div>
        </div>
      }
    >
      <PublicVerifyContent />
    </React.Suspense>
  );
}
