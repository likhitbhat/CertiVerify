import React from 'react';
import Link from 'next/link';
import { ShieldCheck } from 'lucide-react';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-slate-900 text-slate-300 border-t border-slate-800 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand Info */}
          <div className="space-y-3 md:col-span-1">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-brand-800 flex items-center justify-center text-white">
                <ShieldCheck className="w-5 h-5 text-brand-400" aria-hidden="true" />
              </div>
              <span className="text-lg font-bold text-white">
                Certi<span className="text-brand-400">Verify</span>
              </span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              AI-Powered Fake Certificate Detection and Multi-Factor Authenticity Verification System for Higher Education &amp; Consortiums.
            </p>
          </div>

          {/* Quick Links */}
          <div>
            <h2 className="text-sm font-semibold text-white uppercase tracking-wider mb-3">
              Verification
            </h2>
            <ul className="space-y-2 text-xs">
              <li>
                <Link href="/upload" className="hover:text-white transition-colors">
                  Verify Certificate
                </Link>
              </li>
              <li>
                <Link href="/public-verify" className="hover:text-white transition-colors">
                  Public Student Registry
                </Link>
              </li>
              <li>
                <Link href="/search" className="hover:text-white transition-colors">
                  Certificate Search
                </Link>
              </li>
              <li>
                <Link href="/history" className="hover:text-white transition-colors">
                  Verification History
                </Link>
              </li>
            </ul>
          </div>

          {/* Administration */}
          <div>
            <h2 className="text-sm font-semibold text-white uppercase tracking-wider mb-3">
              Administration
            </h2>
            <ul className="space-y-2 text-xs">
              <li>
                <Link href="/admin/certificates" className="hover:text-white transition-colors">
                  Trusted Certificates
                </Link>
              </li>
              <li>
                <Link href="/admin/institutions" className="hover:text-white transition-colors">
                  Institution Registry
                </Link>
              </li>
              <li>
                <Link href="/admin/users" className="hover:text-white transition-colors">
                  Access &amp; Permissions
                </Link>
              </li>
              <li>
                <Link href="/admin" className="hover:text-white transition-colors">
                  Security Audit Logs
                </Link>
              </li>
            </ul>
          </div>

          {/* System Note */}
          <div>
            <h2 className="text-sm font-semibold text-white uppercase tracking-wider mb-3">
              Platform Assurance
            </h2>
            <p className="text-xs text-slate-400 leading-relaxed mb-3">
              Multi-factor verification combining computer vision forensics, SHA-256 cryptographic hashing, OCR parsing, and consortium registry checks.
            </p>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-800 text-[11px] text-emerald-400 border border-slate-700">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" aria-hidden="true" />
              <span>All Systems Operational</span>
            </div>
          </div>
        </div>

        <div className="border-t border-slate-800 mt-8 pt-6 flex flex-col sm:flex-row justify-between items-center text-xs text-slate-400">
          <p>© {new Date().getFullYear()} CertiVerify. Academic Credential Verification System.</p>
          <p className="flex items-center gap-1 mt-2 sm:mt-0">
            Precision Integrity Engineering
          </p>
        </div>
      </div>
    </footer>
  );
};
