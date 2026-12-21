'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Search,
  Building,
  GraduationCap,
  Calendar,
  ExternalLink,
  ShieldCheck,
  XCircle,
  AlertCircle,
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { RouteGuard } from '@/components/RouteGuard';
import { TrustedCertificate } from '@/types';

function SearchContent() {
  const [query, setQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const [results, setResults] = useState<TrustedCertificate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(query);
    }, 300);
    return () => clearTimeout(timer);
  }, [query]);

  const performSearch = useCallback(async (searchText: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<TrustedCertificate[]>(
        `/certificates?search=${encodeURIComponent(searchText)}&limit=50`
      );
      setResults(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Search failed.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    performSearch(debouncedQuery);
  }, [debouncedQuery, performSearch]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    performSearch(query);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Search Header */}
      <div className="max-w-3xl mx-auto text-center space-y-3">
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
          Consortium Certificate Registry Search
        </h1>
        <p className="text-xs text-slate-500">
          Query registered credentials across authorized university nodes by Certificate ID, Student Name, or Degree.
        </p>

        <form onSubmit={handleSubmit} className="relative pt-2">
          <Search className="w-5 h-5 absolute left-4 top-5 text-slate-400" aria-hidden="true" />
          <input
            type="text"
            aria-label="Search consortium certificate registry"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by ID (e.g. CERT-2024-8841), student name, or course..."
            className="w-full pl-12 pr-28 py-3.5 rounded-2xl border border-slate-200 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-brand-500 bg-white"
          />
          <button
            type="submit"
            className="absolute right-2 top-3.5 px-5 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-xs shadow-sm transition"
          >
            Search
          </button>
        </form>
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

      {/* Results Grid */}
      <div className="space-y-4">
        <div className="flex justify-between items-center text-xs text-slate-500">
          <span>
            {loading
              ? 'Searching registry...'
              : `Found ${results.length} registered certificates`}
          </span>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div
                key={idx}
                className="bg-white p-6 rounded-2xl border border-slate-200 space-y-4 animate-pulse"
              >
                <div className="flex justify-between">
                  <div className="h-6 w-28 bg-slate-200 rounded" />
                  <div className="h-5 w-16 bg-slate-200 rounded-full" />
                </div>
                <div className="h-5 w-40 bg-slate-200 rounded" />
                <div className="h-4 w-56 bg-slate-200 rounded" />
              </div>
            ))}
          </div>
        ) : results.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {results.map((cert) => (
              <div
                key={cert.id}
                className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4 hover:border-brand-300 transition-all"
              >
                <div className="flex justify-between items-start gap-2">
                  <span className="font-mono text-xs font-bold px-2.5 py-1 rounded bg-brand-50 text-brand-800 border border-brand-200">
                    {cert.certificate_id}
                  </span>
                  {cert.is_active ? (
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                      <ShieldCheck className="w-3 h-3" aria-hidden="true" /> Active
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-700 bg-rose-50 px-2 py-0.5 rounded-full border border-rose-200">
                      <XCircle className="w-3 h-3" aria-hidden="true" /> Revoked
                    </span>
                  )}
                </div>

                <div className="space-y-1">
                  <h2 className="text-base font-bold text-slate-900">{cert.student_name}</h2>
                  <p className="text-xs text-slate-600 flex items-center gap-1.5">
                    <GraduationCap className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
                    <span>{cert.course_name}</span>
                  </p>
                  <p className="text-xs text-slate-500 flex items-center gap-1.5">
                    <Building className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
                    <span>{cert.institution?.name || 'Accredited Institution'}</span>
                  </p>
                </div>

                <div className="pt-3 border-t border-slate-100 flex justify-between items-center text-xs text-slate-500">
                  <span className="flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
                    <span>Class of {cert.graduation_year}</span>
                  </span>
                  <Link
                    href={`/public-verify?cert_id=${encodeURIComponent(cert.certificate_id)}`}
                    className="text-brand-700 hover:text-brand-900 font-semibold flex items-center gap-1"
                  >
                    <span>Public Verify</span>
                    <ExternalLink className="w-3 h-3" aria-hidden="true" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="bg-white p-12 rounded-3xl border border-slate-200 text-center space-y-2">
            <Search className="w-8 h-8 text-slate-300 mx-auto" aria-hidden="true" />
            <h2 className="text-base font-bold text-slate-800">
              No matching certificates found
            </h2>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              We couldn&apos;t find any reference records matching &quot;{query}&quot;. Note that unlisted credentials may simply belong to universities not yet participating in the consortium.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default function SearchPage() {
  return (
    <RouteGuard allowedRoles={['VERIFIER', 'ADMIN']}>
      <SearchContent />
    </RouteGuard>
  );
}
