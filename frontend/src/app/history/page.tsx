'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Search,
  Download,
  ExternalLink,
  RefreshCw,
  Lock,
  LogIn,
  AlertCircle,
} from 'lucide-react';
import { apiRequest, downloadVerificationPdf } from '@/lib/api';
import { useAuth } from '@/components/AuthProvider';
import { VerificationResponse } from '@/types';
import { StatusBadge } from '@/components/StatusBadge';

export default function HistoryPage() {
  const { user, loading: authLoading } = useAuth();
  const [history, setHistory] = useState<VerificationResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const pageSize = 25;

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(0);
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  const fetchHistory = useCallback(() => {
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    let url = `/verify/history?limit=${pageSize}&offset=${page * pageSize}`;
    if (selectedStatus !== 'ALL') {
      url += `&status=${selectedStatus}`;
    }
    if (debouncedSearch.trim()) {
      url += `&search=${encodeURIComponent(debouncedSearch.trim())}`;
    }

    apiRequest<VerificationResponse[]>(url)
      .then((data) => {
        setHistory(data);
        setLoading(false);
      })
      .catch((err: unknown) => {
        setError(
          err instanceof Error ? err.message : 'Failed to fetch verification history.'
        );
        setLoading(false);
      });
  }, [user, selectedStatus, debouncedSearch, page]);

  useEffect(() => {
    if (!authLoading) {
      fetchHistory();
    }
  }, [authLoading, fetchHistory]);

  const handleDownload = async (verificationId: string) => {
    setError(null);
    try {
      await downloadVerificationPdf(verificationId);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to download PDF report.'
      );
    }
  };

  if (authLoading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-20 text-center text-xs text-slate-500">
        Loading verification history...
      </div>
    );
  }

  if (!user) {
    return (
      <div className="max-w-lg mx-auto px-4 py-20 text-center space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center mx-auto">
          <Lock className="w-6 h-6" aria-hidden="true" />
        </div>
        <h1 className="text-xl font-bold text-slate-900">Sign In to View History</h1>
        <p className="text-xs text-slate-500 leading-relaxed">
          Verification audit trails contain confidential credential records and are restricted to authenticated users.
        </p>
        <Link
          href="/login"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-xs transition"
        >
          <LogIn className="w-4 h-4" aria-hidden="true" />
          <span>Sign In</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Verification History &amp; Audit Trail
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Review past credential evaluations, forensic reports, and status decisions
          </p>
        </div>
        <button
          type="button"
          onClick={fetchHistory}
          className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-700 transition flex items-center gap-1.5 shadow-sm"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex items-center gap-2 text-xs text-rose-700"
        >
          <AlertCircle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row gap-4 items-center justify-between">
        <div className="flex flex-wrap gap-1.5 w-full sm:w-auto" role="group" aria-label="Filter by verification status">
          {['ALL', 'VERIFIED', 'SUSPICIOUS', 'UNVERIFIED', 'INVALID'].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => {
                setSelectedStatus(st);
                setPage(0);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                selectedStatus === st
                  ? 'bg-brand-900 text-white shadow-sm'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        <form onSubmit={(e) => e.preventDefault()} className="relative w-full sm:w-72">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" aria-hidden="true" />
          <input
            type="text"
            aria-label="Search verification history"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by ID or name..."
            className="w-full pl-9 pr-4 py-2 rounded-xl border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </form>
      </div>

      {/* Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="px-6 py-4">Verification ID</th>
                <th className="px-6 py-4">Candidate / Student</th>
                <th className="px-6 py-4">Certificate ID</th>
                <th className="px-6 py-4">Decision Status</th>
                <th className="px-6 py-4">Confidence</th>
                <th className="px-6 py-4">Date &amp; Time</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                Array.from({ length: 4 }).map((_, idx) => (
                  <tr key={idx} className="animate-pulse">
                    <td className="px-6 py-4"><div className="h-4 bg-slate-200 rounded w-32" /></td>
                    <td className="px-6 py-4"><div className="h-4 bg-slate-200 rounded w-28" /></td>
                    <td className="px-6 py-4"><div className="h-4 bg-slate-200 rounded w-24" /></td>
                    <td className="px-6 py-4"><div className="h-5 bg-slate-200 rounded-full w-20" /></td>
                    <td className="px-6 py-4"><div className="h-4 bg-slate-200 rounded w-10" /></td>
                    <td className="px-6 py-4"><div className="h-4 bg-slate-200 rounded w-28" /></td>
                    <td className="px-6 py-4"><div className="h-4 bg-slate-200 rounded w-16 ml-auto" /></td>
                  </tr>
                ))
              ) : history.length > 0 ? (
                history.map((row) => (
                  <tr key={row.verification_id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-6 py-4 font-mono font-medium text-slate-700">
                      {row.verification_id}
                    </td>
                    <td className="px-6 py-4 font-semibold text-slate-900">
                      {row.extracted_fields.student_name ||
                        row.trusted_fields?.student_name ||
                        'Unspecified'}
                    </td>
                    <td className="px-6 py-4 font-mono text-brand-800">
                      {row.extracted_fields.certificate_id ||
                        row.trusted_fields?.certificate_id ||
                        'N/A'}
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={row.final_status} size="sm" />
                    </td>
                    <td className="px-6 py-4 font-semibold text-slate-700">
                      {Math.round(row.confidence_score * 100)}%
                    </td>
                    <td className="px-6 py-4 text-slate-500 whitespace-nowrap">
                      {new Date(row.verification_timestamp).toLocaleDateString()}{' '}
                      {new Date(row.verification_timestamp).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </td>
                    <td className="px-6 py-4 text-right space-x-2 whitespace-nowrap">
                      <Link
                        href={`/verification/${row.verification_id}`}
                        className="inline-flex items-center gap-1 text-brand-700 hover:text-brand-900 font-semibold"
                      >
                        <span>Audit</span>
                        <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleDownload(row.verification_id)}
                        className="inline-flex items-center gap-1 text-slate-500 hover:text-slate-800 font-medium"
                        aria-label={`Download PDF report for ${row.verification_id}`}
                        title="Download PDF"
                      >
                        <Download className="w-3.5 h-3.5" aria-hidden="true" />
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={7} className="px-6 py-12 text-center text-slate-400">
                    No matching verification records found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="px-6 py-3 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
          <span>Page {page + 1}</span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page === 0 || loading}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 disabled:opacity-50"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={history.length < pageSize || loading}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
