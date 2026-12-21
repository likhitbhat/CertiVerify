'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import {
  ShieldCheck,
  UserPlus,
  AlertCircle,
  KeyRound,
  Mail,
  User,
  Building,
  GraduationCap,
  Award,
  CheckCircle2,
  Briefcase,
  FileText,
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { Institution, User as UserType } from '@/types';

type RegisterRoleOption = 'USER' | 'VERIFIER';

export default function RegisterPage() {
  const router = useRouter();
  const [role, setRole] = useState<RegisterRoleOption>('USER');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [organization, setOrganization] = useState('');
  const [institutionId, setInstitutionId] = useState<string>('');
  const [designation, setDesignation] = useState('');
  const [verificationNotes, setVerificationNotes] = useState('');
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [loadingInstitutions, setLoadingInstitutions] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pendingNotice, setPendingNotice] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const loadInstitutions = async () => {
      setLoadingInstitutions(true);
      try {
        const list = await apiRequest<Institution[]>('/institutions');
        if (mounted) {
          setInstitutions(list);
        }
      } catch {
        // Institutions dropdown can fall back to manual organization text if unavailable
      } finally {
        if (mounted) {
          setLoadingInstitutions(false);
        }
      }
    };
    loadInstitutions();
    return () => {
      mounted = false;
    };
  }, []);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setPendingNotice(null);

    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError(
        'Password must be at least 8 characters long and contain both letters and numbers.'
      );
      setLoading(false);
      return;
    }

    if (role === 'VERIFIER' && !institutionId && !organization.trim()) {
      setError(
        'Please select your college/institution or enter your organization name for verifier review.'
      );
      setLoading(false);
      return;
    }

    try {
      const selectedInstitution = institutions.find(
        (inst) => String(inst.id) === institutionId
      );

      const created = await apiRequest<UserType>('/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          full_name: fullName,
          email,
          password,
          role,
          organization:
            organization.trim() || selectedInstitution?.name || null,
          institution_id:
            role === 'VERIFIER' && institutionId
              ? Number(institutionId)
              : null,
          designation: role === 'VERIFIER' ? designation.trim() || null : null,
          verification_notes:
            role === 'VERIFIER' ? verificationNotes.trim() || null : null,
        }),
      });

      if (role === 'VERIFIER' || created.approval_status === 'PENDING') {
        setPendingNotice(
          `Your institutional verifier account (${created.email}) has been registered and is pending administrator profile verification. You will be able to sign in once approved.`
        );
        return;
      }

      router.push('/login?registered=true');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Registration failed.';
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  if (pendingNotice) {
    return (
      <div className="min-h-[85vh] flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-md w-full space-y-6 bg-white p-8 rounded-3xl border border-emerald-200 shadow-xl shadow-slate-100 text-center">
          <div className="inline-flex w-14 h-14 rounded-2xl bg-emerald-50 border border-emerald-200 items-center justify-center text-emerald-600 mx-auto">
            <CheckCircle2 className="w-8 h-8" aria-hidden="true" />
          </div>
          <div className="space-y-2">
            <h1 className="text-2xl font-bold text-slate-900">
              Pending Admin Verification
            </h1>
            <p className="text-sm text-slate-600 leading-relaxed">
              {pendingNotice}
            </p>
          </div>
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-800 text-left">
            An administrator will verify your institutional affiliation and assign
            your college certificate-issuance permissions before activating login.
          </div>
          <div className="flex items-center justify-center gap-3 pt-2">
            <Link
              href="/login"
              className="px-5 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white text-sm font-semibold transition"
            >
              Go to Sign In
            </Link>
            <Link
              href="/"
              className="px-5 py-2.5 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 text-sm font-semibold transition"
            >
              Return Home
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-[85vh] flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-lg w-full space-y-6 bg-white p-8 rounded-3xl border border-slate-200 shadow-xl shadow-slate-100">
        <div className="text-center space-y-2">
          <div className="inline-flex w-12 h-12 rounded-2xl bg-brand-900 items-center justify-center text-white mb-2 shadow-md">
            <ShieldCheck className="w-7 h-7 text-brand-400" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Create an Account</h1>
          <p className="text-xs text-slate-500">
            Choose your account type to register as a Student or College Verifier/Issuer
          </p>
        </div>

        <div>
          <span className="block text-xs font-semibold text-slate-700 mb-2">
            Account Type
          </span>
          <div className="grid grid-cols-2 gap-3" role="radiogroup" aria-label="Account role">
            <button
              type="button"
              role="radio"
              aria-checked={role === 'USER'}
              onClick={() => {
                setRole('USER');
                setError(null);
              }}
              className={`p-3.5 rounded-2xl border text-left transition ${
                role === 'USER'
                  ? 'border-brand-600 bg-brand-50/70 ring-2 ring-brand-500/20'
                  : 'border-slate-200 hover:border-slate-300 bg-white'
              }`}
            >
              <div className="flex items-center gap-2 font-semibold text-sm text-slate-900">
                <GraduationCap
                  className={`w-4 h-4 ${
                    role === 'USER' ? 'text-brand-700' : 'text-slate-400'
                  }`}
                  aria-hidden="true"
                />
                <span>Student</span>
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Verify certificates & track your verified certificate IDs
              </p>
            </button>

            <button
              type="button"
              role="radio"
              aria-checked={role === 'VERIFIER'}
              onClick={() => {
                setRole('VERIFIER');
                setError(null);
              }}
              className={`p-3.5 rounded-2xl border text-left transition ${
                role === 'VERIFIER'
                  ? 'border-brand-600 bg-brand-50/70 ring-2 ring-brand-500/20'
                  : 'border-slate-200 hover:border-slate-300 bg-white'
              }`}
            >
              <div className="flex items-center gap-2 font-semibold text-sm text-slate-900">
                <Award
                  className={`w-4 h-4 ${
                    role === 'VERIFIER' ? 'text-brand-700' : 'text-slate-400'
                  }`}
                  aria-hidden="true"
                />
                <span>Verifier / Issuer</span>
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                College registrar or issuer (requires admin verification)
              </p>
            </button>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex items-start gap-2.5 text-xs text-rose-700"
          >
            <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleRegister} className="space-y-4">
          <div>
            <label htmlFor="reg-fullname" className="block text-xs font-semibold text-slate-700 mb-1">
              Full Name
            </label>
            <div className="relative">
              <User className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" aria-hidden="true" />
              <input
                id="reg-fullname"
                type="text"
                required
                minLength={2}
                autoComplete="name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Alice Doe"
                className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-email" className="block text-xs font-semibold text-slate-700 mb-1">
              Email Address
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" aria-hidden="true" />
              <input
                id="reg-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="john.smith@university.edu"
                className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition"
              />
            </div>
          </div>

          {role === 'VERIFIER' ? (
            <div className="space-y-4 p-4 rounded-2xl bg-slate-50 border border-slate-200">
              <div>
                <label
                  htmlFor="reg-institution"
                  className="block text-xs font-semibold text-slate-700 mb-1"
                >
                  College / Accredited Institution
                </label>
                <select
                  id="reg-institution"
                  value={institutionId}
                  onChange={(e) => setInstitutionId(e.target.value)}
                  disabled={loadingInstitutions}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                >
                  <option value="">
                    {loadingInstitutions
                      ? 'Loading registered institutions...'
                      : 'Select your college / institution'}
                  </option>
                  {institutions.map((inst) => (
                    <option key={inst.id} value={inst.id}>
                      {inst.name} ({inst.code})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="reg-org" className="block text-xs font-semibold text-slate-700 mb-1">
                  Institution / Department Name (if unlisted)
                </label>
                <div className="relative">
                  <Building className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" aria-hidden="true" />
                  <input
                    id="reg-org"
                    type="text"
                    autoComplete="organization"
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                    placeholder="e.g. Office of the Registrar, MIT"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="reg-designation"
                  className="block text-xs font-semibold text-slate-700 mb-1"
                >
                  Official Designation / Title
                </label>
                <div className="relative">
                  <Briefcase className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" aria-hidden="true" />
                  <input
                    id="reg-designation"
                    type="text"
                    value={designation}
                    onChange={(e) => setDesignation(e.target.value)}
                    placeholder="e.g. Controller of Examinations / Registrar"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="reg-notes"
                  className="block text-xs font-semibold text-slate-700 mb-1"
                >
                  Profile Verification Details
                </label>
                <div className="relative">
                  <FileText className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" aria-hidden="true" />
                  <textarea
                    id="reg-notes"
                    rows={2}
                    value={verificationNotes}
                    onChange={(e) => setVerificationNotes(e.target.value)}
                    placeholder="Employee ID, institutional webpage, or verification phone extension"
                    className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>
            </div>
          ) : (
            <div>
              <label htmlFor="reg-org" className="block text-xs font-semibold text-slate-700 mb-1">
                College or Organization (Optional)
              </label>
              <div className="relative">
                <Building className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" aria-hidden="true" />
                <input
                  id="reg-org"
                  type="text"
                  autoComplete="organization"
                  value={organization}
                  onChange={(e) => setOrganization(e.target.value)}
                  placeholder="e.g. Stanford University"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition"
                />
              </div>
            </div>
          )}

          <div>
            <label htmlFor="reg-password" className="block text-xs font-semibold text-slate-700 mb-1">
              Password
            </label>
            <div className="relative">
              <KeyRound className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-400" aria-hidden="true" />
              <input
                id="reg-password"
                type="password"
                required
                minLength={8}
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 8 characters (letters + numbers)"
                className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition"
              />
            </div>
            <p className="text-[11px] text-slate-500 mt-1">
              {role === 'VERIFIER'
                ? 'Verifier registrations stay pending until an administrator reviews your profile and assigns your institution.'
                : 'Student accounts activate immediately upon registration.'}
            </p>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-sm shadow-md shadow-brand-900/20 transition flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {loading ? (
              <span className="inline-block w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
            ) : (
              <>
                <UserPlus className="w-4 h-4" aria-hidden="true" />
                <span>
                  {role === 'VERIFIER' ? 'Submit Verifier Application' : 'Create Student Account'}
                </span>
              </>
            )}
          </button>
        </form>

        <div className="text-center text-xs text-slate-500">
          Already have an account?{' '}
          <Link href="/login" className="font-semibold text-brand-700 hover:underline">
            Sign In
          </Link>
        </div>
      </div>
    </div>
  );
}
