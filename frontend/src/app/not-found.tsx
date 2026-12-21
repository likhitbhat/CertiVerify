import React from 'react';
import Link from 'next/link';
import { ShieldAlert, Home, Search } from 'lucide-react';

export default function NotFound() {
  return (
    <div className="max-w-xl mx-auto px-4 py-24 text-center space-y-5">
      <div className="w-14 h-14 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center mx-auto">
        <ShieldAlert className="w-7 h-7" aria-hidden="true" />
      </div>
      <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
        404 — Page Not Found
      </h1>
      <p className="text-sm text-slate-500 leading-relaxed">
        The requested CertiVerify page or verification endpoint does not exist or has moved.
      </p>
      <div className="flex flex-wrap justify-center gap-3 pt-2">
        <Link
          href="/"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-xs transition"
        >
          <Home className="w-4 h-4" aria-hidden="true" />
          <span>Back to Home</span>
        </Link>
        <Link
          href="/public-verify"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 font-semibold text-xs transition"
        >
          <Search className="w-4 h-4" aria-hidden="true" />
          <span>Public Verification Portal</span>
        </Link>
      </div>
    </div>
  );
}
