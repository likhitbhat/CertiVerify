'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { 
  ShieldCheck, 
  UploadCloud, 
  FileCheck2, 
  Search, 
  AlertTriangle, 
  CheckCircle2, 
  XCircle, 
  HelpCircle, 
  Cpu, 
  QrCode, 
  Lock, 
  Building, 
  ArrowRight,
  Database
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { DashboardStats } from '@/types';

export default function LandingPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);

  useEffect(() => {
    apiRequest<DashboardStats>('/stats/dashboard')
      .then(setStats)
      .catch(() => {
        // Fallback default numbers if backend not yet hit
        setStats({
          total_verifications: 5,
          verified_count: 2,
          suspicious_count: 1,
          unverified_count: 1,
          invalid_count: 1,
          total_trusted_certificates: 5,
          total_institutions: 5,
          total_revocations: 1,
          recent_verifications: [],
          status_distribution: []
        });
      });
  }, []);

  return (
    <div className="space-y-16 py-8">
      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center space-y-6 pt-10">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-50 border border-brand-200 text-brand-800 text-xs font-semibold uppercase tracking-wider">
          <ShieldCheck className="w-4 h-4 text-brand-600" />
          <span>CSE Major Project | Computer Vision & Cryptographic Integrity</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold text-slate-900 tracking-tight max-w-4xl mx-auto leading-tight">
          AI-Powered Academic Credential <span className="text-brand-700">Verification & Forgery Detection</span>
        </h1>

        <p className="text-lg text-slate-600 max-w-2xl mx-auto leading-relaxed">
          Combat fake degree certificates with multi-point automated analysis: PyMuPDF extraction, OpenCV image forensics, QR verification, SHA-256 integrity, and university consortium records.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-4 pt-4">
          <Link
            href="/upload"
            className="px-6 py-3.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold shadow-lg shadow-brand-900/25 transition-all flex items-center gap-2"
          >
            <UploadCloud className="w-5 h-5" />
            <span>Upload Certificate</span>
          </Link>

          <Link
            href="/public-verify"
            className="px-6 py-3.5 rounded-xl bg-white hover:bg-slate-50 text-slate-800 font-semibold border border-slate-300 shadow-sm transition-all flex items-center gap-2"
          >
            <Search className="w-5 h-5 text-slate-500" />
            <span>Public Certificate Lookup</span>
          </Link>
        </div>

        {/* Live Counters */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 max-w-4xl mx-auto pt-8">
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="text-3xl font-extrabold text-slate-900">{stats?.total_verifications ?? 0}</div>
            <div className="text-xs font-medium text-slate-500 mt-1">Total Verifications Processed</div>
          </div>
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="text-3xl font-extrabold text-emerald-600">{stats?.verified_count ?? 0}</div>
            <div className="text-xs font-medium text-slate-500 mt-1">Confirmed Authentic</div>
          </div>
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="text-3xl font-extrabold text-amber-600">{stats?.suspicious_count ?? 0}</div>
            <div className="text-xs font-medium text-slate-500 mt-1">Suspicious / Tampered</div>
          </div>
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
            <div className="text-3xl font-extrabold text-rose-600">{stats?.invalid_count ?? 0}</div>
            <div className="text-xs font-medium text-slate-500 mt-1">Revoked / Invalid Records</div>
          </div>
        </div>
      </section>

      {/* 4 Decision Statuses Explanation */}
      <section className="bg-white border-y border-slate-200 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="text-center space-y-2">
            <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">Documented Decision Matrix</h2>
            <p className="text-sm text-slate-500 max-w-xl mx-auto">
              CertiVerify categorizes every certificate into strictly one of four definitive states with transparent technical explanations.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            {/* VERIFIED */}
            <div className="p-6 rounded-2xl border border-emerald-200 bg-emerald-50/50 space-y-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-100 flex items-center justify-center text-emerald-700">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-emerald-950">VERIFIED</h3>
              <p className="text-xs text-emerald-900 leading-relaxed">
                Trusted reference record exists in university consortium and student name, course, graduation year, and integrity checks pass cleanly.
              </p>
            </div>

            {/* SUSPICIOUS */}
            <div className="p-6 rounded-2xl border border-amber-200 bg-amber-50/50 space-y-3">
              <div className="w-10 h-10 rounded-xl bg-amber-100 flex items-center justify-center text-amber-700">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-amber-950">SUSPICIOUS</h3>
              <p className="text-xs text-amber-900 leading-relaxed">
                Material inconsistency (e.g. name conflict on valid ID) or digital image editing artifacts (splicing, font overlays) require forensic audit.
              </p>
            </div>

            {/* UNVERIFIED */}
            <div className="p-6 rounded-2xl border border-slate-200 bg-slate-50/70 space-y-3">
              <div className="w-10 h-10 rounded-xl bg-slate-200 flex items-center justify-center text-slate-700">
                <HelpCircle className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900">UNVERIFIED</h3>
              <p className="text-xs text-slate-600 leading-relaxed">
                No trusted record exists in registry or scan is unreadable. A missing database record never automatically means a certificate is forged.
              </p>
            </div>

            {/* INVALID */}
            <div className="p-6 rounded-2xl border border-rose-200 bg-rose-50/50 space-y-3">
              <div className="w-10 h-10 rounded-xl bg-rose-100 flex items-center justify-center text-rose-700">
                <XCircle className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-rose-950">INVALID</h3>
              <p className="text-xs text-rose-900 leading-relaxed">
                Issuing authority has officially flagged the certificate in the revocation registry due to disciplinary annulment or confirmed fraud.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 6 Verification Checks Pipeline */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
        <div className="text-center space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">6 Independent Verification Checks</h2>
          <p className="text-sm text-slate-500 max-w-xl mx-auto">
            Each document undergoes independent algorithmic evaluation across cryptographic, biometric, and database channels.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <XCircle className="w-5 h-5 text-rose-600" />
            </div>
            <h4 className="text-base font-bold text-slate-900">1. Revocation Registry Check</h4>
            <p className="text-xs text-slate-500 leading-relaxed">
              Real-time query against official university revocation logs for disciplinary annulments and invalidated credentials.
            </p>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <Database className="w-5 h-5 text-brand-600" />
            </div>
            <h4 className="text-base font-bold text-slate-900">2. Authoritative Database Match</h4>
            <p className="text-xs text-slate-500 leading-relaxed">
              Cross-references extracted student name, course, year, and registration ID against trusted consortium archives.
            </p>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <Lock className="w-5 h-5 text-indigo-600" />
            </div>
            <h4 className="text-base font-bold text-slate-900">3. SHA-256 Digest Verification</h4>
            <p className="text-xs text-slate-500 leading-relaxed">
              Computes cryptographic SHA-256 hash to prove byte-level document identity against registered original master files.
            </p>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <QrCode className="w-5 h-5 text-amber-600" />
            </div>
            <h4 className="text-base font-bold text-slate-900">4. QR Code Forensic Parsing</h4>
            <p className="text-xs text-slate-500 leading-relaxed">
              OpenCV QRCodeDetector decodes payloads, validates reference links, and ensures QR content matches document text.
            </p>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <Cpu className="w-5 h-5 text-emerald-600" />
            </div>
            <h4 className="text-base font-bold text-slate-900">5. OpenCV Anomaly Analysis</h4>
            <p className="text-xs text-slate-500 leading-relaxed">
              Error Level Analysis (ELA), edge gradient kurtosis, and rectangular splice border detection uncover digital alterations.
            </p>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div className="w-10 h-10 rounded-xl bg-brand-50 flex items-center justify-center text-brand-700">
              <FileCheck2 className="w-5 h-5 text-cyan-600" />
            </div>
            <h4 className="text-base font-bold text-slate-900">6. Duplicate & Conflict Detection</h4>
            <p className="text-xs text-slate-500 leading-relaxed">
              Identifies conflicting claims for identical certificate numbers and tracks prior submission logs across consortium nodes.
            </p>
          </div>
        </div>
      </section>

      {/* Call to Action Banner */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-10">
        <div className="bg-gradient-to-r from-brand-900 to-slate-900 rounded-3xl p-8 sm:p-12 text-white flex flex-col md:flex-row items-center justify-between gap-8 shadow-xl">
          <div className="space-y-3 max-w-xl">
            <h3 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Ready to verify an academic credential?</h3>
            <p className="text-sm text-slate-300 leading-relaxed">
              Upload any PDF, PNG, or JPG certificate for instant OCR extraction, OpenCV forensics, and downloadable verification reports.
            </p>
          </div>
          <Link
            href="/upload"
            className="px-6 py-3.5 rounded-xl bg-white text-slate-900 font-bold hover:bg-slate-100 transition-colors shadow-lg flex items-center gap-2 whitespace-nowrap"
          >
            <span>Start Verification Now</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </section>
    </div>
  );
}

