'use client';

import React, { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import {
  Download,
  ArrowLeft,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  HelpCircle,
  ChevronRight,
} from 'lucide-react';
import { apiRequest, downloadVerificationPdf } from '@/lib/api';
import { VerificationResponse } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';
import { CheckStatusBadge } from '@/components/CheckStatusBadge';

export default function VerificationResultPage() {
  const params = useParams();
  const verificationId = params.id as string;

  const [data, setData] = useState<VerificationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    if (verificationId) {
      apiRequest<VerificationResponse>(`/verify/result/${encodeURIComponent(verificationId)}`)
        .then((res) => {
          setData(res);
          setLoading(false);
        })
        .catch((err: unknown) => {
          setError(
            err instanceof Error
              ? err.message
              : 'Failed to retrieve verification details.'
          );
          setLoading(false);
        });
    }
  }, [verificationId]);

  const handleDownloadPdf = async () => {
    setDownloadError(null);
    try {
      await downloadVerificationPdf(verificationId);
    } catch (err: unknown) {
      setDownloadError(
        err instanceof Error ? err.message : 'Unable to download PDF report.'
      );
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-24 text-center space-y-4" role="status">
        <div className="w-12 h-12 border-2 border-brand-600/30 border-t-brand-700 rounded-full animate-spin mx-auto" />
        <p className="text-sm text-slate-500 font-medium">
          Retrieving verification audit record...
        </p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-20 text-center space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
          <AlertTriangle className="w-6 h-6" aria-hidden="true" />
        </div>
        <h1 className="text-xl font-bold text-slate-900">Verification Record Unavailable</h1>
        <p className="text-xs text-slate-500">
          {error || 'Unable to locate verification audit trail.'}
        </p>
        <Link
          href="/history"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-800 text-white font-medium text-xs"
        >
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          <span>Back to Verification History</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Top Breadcrumb & Action Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-xs text-slate-500 font-medium">
            <Link href="/dashboard" className="hover:text-slate-800">
              Dashboard
            </Link>
            <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
            <Link href="/history" className="hover:text-slate-800">
              Verifications
            </Link>
            <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
            <span className="font-mono text-slate-700">{data.verification_id}</span>
          </div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">
            Credential Verification Audit
          </h1>
        </div>

        <button
          type="button"
          onClick={handleDownloadPdf}
          className="px-5 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-xs shadow-md shadow-brand-900/15 transition flex items-center gap-2"
        >
          <Download className="w-4 h-4" aria-hidden="true" />
          <span>Download Official PDF Report</span>
        </button>
      </div>

      {downloadError && (
        <div
          role="alert"
          className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700"
        >
          {downloadError}
        </div>
      )}

      {/* Main Status Hero Card */}
      <div
        className={`p-8 rounded-3xl border ${
          data.final_status === 'VERIFIED'
            ? 'bg-emerald-50/60 border-emerald-200'
            : data.final_status === 'SUSPICIOUS'
            ? 'bg-amber-50/60 border-amber-200'
            : data.final_status === 'INVALID'
            ? 'bg-rose-50/60 border-rose-200'
            : 'bg-slate-100/70 border-slate-300'
        } space-y-4`}
      >
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div className="flex items-center gap-3">
            <StatusBadge status={data.final_status} size="lg" />
            <div className="text-sm font-bold text-slate-800">
              Confidence Score:{' '}
              <span className="font-mono text-base">
                {Math.round(data.confidence_score * 100)}%
              </span>
            </div>
          </div>
          <div className="text-xs text-slate-500 font-mono">
            Verified on: {new Date(data.verification_timestamp).toUTCString()}
          </div>
        </div>

        <div className="space-y-1">
          <h2 className="text-base font-bold text-slate-900">Executive Summary</h2>
          <p className="text-xs text-slate-700 leading-relaxed">{data.summary}</p>
        </div>

        <div className="pt-2 border-t border-slate-200/60 space-y-1">
          <span className="text-xs font-bold text-slate-900 uppercase tracking-wider">
            Recommended Next Steps:
          </span>
          <p className="text-xs text-slate-700 leading-relaxed">{data.recommendation}</p>
        </div>

        {data.missing_evidence && (
          <div className="p-3 rounded-xl bg-white/80 border border-slate-200/80 text-xs text-slate-600">
            <span className="font-semibold text-slate-800">Missing Evidence:</span>{' '}
            {data.missing_evidence}
          </div>
        )}
      </div>

      {/* Extracted vs Trusted Database Comparison Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-6 border-b border-slate-200">
          <h2 className="text-base font-bold text-slate-900">
            Certificate Metadata Alignment
          </h2>
          <p className="text-xs text-slate-500">
            Side-by-side comparison of document OCR against official registry records
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="px-6 py-3.5">Metadata Field</th>
                <th className="px-6 py-3.5">Extracted from Document</th>
                <th className="px-6 py-3.5">Authoritative Registry Record</th>
                <th className="px-6 py-3.5">Consortium Alignment</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="px-6 py-4 font-semibold text-slate-700">Certificate ID</td>
                <td className="px-6 py-4 font-mono font-medium text-slate-900">
                  {data.extracted_fields.certificate_id || (
                    <span className="text-slate-400 italic font-sans">Not Identified</span>
                  )}
                </td>
                <td className="px-6 py-4 font-mono text-brand-800 font-medium">
                  {data.trusted_fields?.certificate_id || (
                    <span className="text-slate-400 italic font-sans">No Reference Record</span>
                  )}
                </td>
                <td className="px-6 py-4">
                  {data.trusted_fields ? (
                    <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" /> Registry Match
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-slate-500 font-medium">
                      <HelpCircle className="w-3.5 h-3.5" aria-hidden="true" /> Unlisted
                    </span>
                  )}
                </td>
              </tr>

              <tr>
                <td className="px-6 py-4 font-semibold text-slate-700">Student Name</td>
                <td className="px-6 py-4 font-semibold text-slate-900">
                  {data.extracted_fields.student_name || (
                    <span className="text-slate-400 italic font-normal">Not Detected</span>
                  )}
                </td>
                <td className="px-6 py-4 font-semibold text-slate-900">
                  {data.trusted_fields?.student_name || '—'}
                </td>
                <td className="px-6 py-4">
                  {data.matching_fields.some((m) => m.field_name === 'Student Name') ? (
                    <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" /> Exact Match
                    </span>
                  ) : data.mismatching_fields.some(
                      (m) => m.field_name === 'Student Name'
                    ) ? (
                    <span className="inline-flex items-center gap-1 text-rose-700 font-bold">
                      <XCircle className="w-3.5 h-3.5" aria-hidden="true" /> Conflict / Discrepancy
                    </span>
                  ) : (
                    <span className="text-slate-400">—</span>
                  )}
                </td>
              </tr>

              <tr>
                <td className="px-6 py-4 font-semibold text-slate-700">Course / Degree</td>
                <td className="px-6 py-4 text-slate-900">
                  {data.extracted_fields.course || (
                    <span className="text-slate-400 italic">Not Detected</span>
                  )}
                </td>
                <td className="px-6 py-4 text-slate-900">
                  {data.trusted_fields?.course_name || '—'}
                </td>
                <td className="px-6 py-4">
                  {data.matching_fields.some((m) => m.field_name === 'Course / Degree') ? (
                    <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" /> Verified Match
                    </span>
                  ) : data.mismatching_fields.some(
                      (m) => m.field_name === 'Course / Degree'
                    ) ? (
                    <span className="inline-flex items-center gap-1 text-rose-700 font-bold">
                      <XCircle className="w-3.5 h-3.5" aria-hidden="true" /> Discrepancy
                    </span>
                  ) : (
                    <span className="text-slate-400">—</span>
                  )}
                </td>
              </tr>

              <tr>
                <td className="px-6 py-4 font-semibold text-slate-700">Graduation Year</td>
                <td className="px-6 py-4 text-slate-900">
                  {data.extracted_fields.graduation_year || (
                    <span className="text-slate-400 italic">Not Detected</span>
                  )}
                </td>
                <td className="px-6 py-4 text-slate-900">
                  {data.trusted_fields?.graduation_year || '—'}
                </td>
                <td className="px-6 py-4">
                  {data.matching_fields.some((m) => m.field_name === 'Graduation Year') ? (
                    <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" /> Year Match
                    </span>
                  ) : data.mismatching_fields.some(
                      (m) => m.field_name === 'Graduation Year'
                    ) ? (
                    <span className="inline-flex items-center gap-1 text-rose-700 font-bold">
                      <XCircle className="w-3.5 h-3.5" aria-hidden="true" /> Discrepancy
                    </span>
                  ) : (
                    <span className="text-slate-400">—</span>
                  )}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* 6 Independent Checks Detailed Breakdown */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-6 space-y-6">
        <div>
          <h2 className="text-base font-bold text-slate-900">
            6 Independent Verification Checks Breakdown
          </h2>
          <p className="text-xs text-slate-500">
            Forensic outcome of individual security and authenticity subroutines
          </p>
        </div>

        <div className="space-y-4">
          {data.individual_checks.map((chk, idx) => (
            <div
              key={idx}
              className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2"
            >
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="w-6 h-6 rounded-full bg-brand-100 text-brand-800 text-xs font-bold flex items-center justify-center">
                    {idx + 1}
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">{chk.check_name}</h3>
                </div>
                <CheckStatusBadge status={chk.status} />
              </div>
              <p className="text-xs text-slate-600 leading-relaxed pl-8">{chk.details}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Forensic Warnings & Anomaly Section */}
      {data.anomaly_analysis && Object.keys(data.anomaly_analysis).length > 0 && (
        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Computer Vision Forensics &amp; Anomaly Signals
              </h2>
              <p className="text-xs text-slate-500">
                OpenCV Error Level Analysis, noise variance, and edge kurtosis
              </p>
            </div>
            <div className="text-xs font-bold text-slate-700">
              Risk Score:{' '}
              <span className="font-mono text-brand-700">
                {data.anomaly_analysis.anomaly_score ?? 0}
              </span>
            </div>
          </div>

          {data.anomaly_analysis.warning_signals &&
          data.anomaly_analysis.warning_signals.length > 0 ? (
            <div className="space-y-2">
              {data.anomaly_analysis.warning_signals.map((sig: string, i: number) => (
                <div
                  key={i}
                  className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-start gap-2"
                >
                  <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" aria-hidden="true" />
                  <span>{sig}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" aria-hidden="true" />
              <span>
                No digital tampering artifacts, splice borders, or foreign noise levels detected.
              </span>
            </div>
          )}
        </div>
      )}

      {/* Disclaimer Box */}
      <div className="p-5 rounded-2xl bg-slate-100/60 border border-slate-200 text-xs text-slate-500 leading-relaxed">
        <p className="font-semibold text-slate-700 mb-1">
          Consortium Verification Advisory:
        </p>
        <p>{data.limitations}</p>
      </div>
    </div>
  );
}
