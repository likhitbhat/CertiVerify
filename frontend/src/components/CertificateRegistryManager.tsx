'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Image from 'next/image';
import {
  Plus,
  Upload,
  AlertTriangle,
  ShieldCheck,
  XCircle,
  Search,
  RefreshCw,
  X,
  AlertCircle,
  CheckCircle2,
  QrCode,
  Download,
  FileDown,
  Building2,
} from 'lucide-react';
import {
  apiRequest,
  downloadCertificatePdf,
  getCertificateQrUrl,
} from '@/lib/api';
import { useAuth } from '@/components/AuthProvider';
import { TrustedCertificate, Institution } from '@/types';

interface CertificateRegistryManagerProps {
  mode?: 'admin' | 'issuer';
}

export const CertificateRegistryManager: React.FC<
  CertificateRegistryManagerProps
> = ({ mode = 'admin' }) => {
  const { user } = useAuth();
  const isVerifier = user?.role === 'VERIFIER';
  const verifierInstId = user?.institution_id ?? null;

  const [certs, setCerts] = useState<TrustedCertificate[]>([]);
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerSuccess, setBannerSuccess] = useState<string | null>(null);

  const [showAddModal, setShowAddModal] = useState(false);
  const [showCsvModal, setShowCsvModal] = useState(false);
  const [showRevokeModal, setShowRevokeModal] = useState(false);
  const [selectedCertToRevoke, setSelectedCertToRevoke] =
    useState<TrustedCertificate | null>(null);
  const [selectedQrCert, setSelectedQrCert] =
    useState<TrustedCertificate | null>(null);

  const [formData, setFormData] = useState({
    certificate_id: '',
    student_name: '',
    student_email: '',
    institution_id: verifierInstId || 1,
    course_name: '',
    degree_level: 'Undergraduate',
    graduation_year: 2024,
    issue_date: '2024-06-15',
    grade_or_marks: 'First Class with Distinction',
  });

  const [revokeReason, setRevokeReason] = useState('');
  const [authorityRemarks, setAuthorityRemarks] = useState('');

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvResult, setCsvResult] = useState<{
    imported_count: number;
    skipped_duplicates: number;
    errors?: string[];
  } | null>(null);
  const [csvLoading, setCsvLoading] = useState(false);

  useEffect(() => {
    if (isVerifier && verifierInstId) {
      setFormData((prev) => ({ ...prev, institution_id: verifierInstId }));
    }
  }, [isVerifier, verifierInstId]);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const fetchData = useCallback(() => {
    setLoading(true);
    Promise.all([
      apiRequest<TrustedCertificate[]>(
        `/certificates?limit=100&search=${encodeURIComponent(debouncedSearch)}`
      ),
      apiRequest<Institution[]>('/institutions'),
    ])
      .then(([certsData, instData]) => {
        setCerts(certsData);
        setInstitutions(instData);
        if (isVerifier && verifierInstId) {
          setFormData((prev) => ({ ...prev, institution_id: verifierInstId }));
        } else if (instData.length > 0) {
          setFormData((prev) =>
            instData.some((i) => i.id === prev.institution_id)
              ? prev
              : { ...prev, institution_id: instData[0].id }
          );
        }
        setLoading(false);
      })
      .catch((err: unknown) => {
        setBannerError(
          err instanceof Error ? err.message : 'Failed to load certificates.'
        );
        setLoading(false);
      });
  }, [debouncedSearch, isVerifier, verifierInstId]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleAddCertificate = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setBannerSuccess(null);
    try {
      const payload = {
        ...formData,
        institution_id:
          isVerifier && verifierInstId ? verifierInstId : formData.institution_id,
        certificate_id: formData.certificate_id.trim() || null,
      };
      const created = await apiRequest<TrustedCertificate>('/certificates', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setShowAddModal(false);
      setBannerSuccess(
        `Certificate ${created.certificate_id} registered and signed with HMAC-SHA256.`
      );
      setFormData((prev) => ({
        ...prev,
        certificate_id: '',
        student_name: '',
        student_email: '',
        course_name: '',
      }));
      fetchData();
    } catch (err: unknown) {
      setBannerError(
        err instanceof Error ? err.message : 'Failed to create certificate.'
      );
    }
  };

  const handleDownloadCertificatePdf = async (cert: TrustedCertificate) => {
    setBannerError(null);
    try {
      await downloadCertificatePdf(cert.id, cert.certificate_id);
    } catch (err: unknown) {
      setBannerError(
        err instanceof Error ? err.message : 'Failed to download certificate PDF.'
      );
    }
  };

  const handleRevokeCertificate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCertToRevoke) return;
    setBannerError(null);
    setBannerSuccess(null);

    try {
      await apiRequest('/revocations', {
        method: 'POST',
        body: JSON.stringify({
          certificate_uid: selectedCertToRevoke.certificate_id,
          reason: revokeReason,
          authority_remarks: authorityRemarks,
        }),
      });
      setBannerSuccess(
        `Certificate ${selectedCertToRevoke.certificate_id} has been revoked.`
      );
      setShowRevokeModal(false);
      setRevokeReason('');
      setAuthorityRemarks('');
      setSelectedCertToRevoke(null);
      fetchData();
    } catch (err: unknown) {
      setBannerError(
        err instanceof Error ? err.message : 'Failed to revoke certificate.'
      );
    }
  };

  const handleCsvImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvFile) return;
    setCsvLoading(true);
    setCsvResult(null);
    setBannerError(null);

    const data = new FormData();
    data.append('file', csvFile);

    try {
      const res = await apiRequest<{
        imported_count: number;
        skipped_duplicates: number;
        errors?: string[];
      }>('/certificates/import-csv', {
        method: 'POST',
        body: data,
      });
      setCsvResult(res);
      setCsvLoading(false);
      fetchData();
    } catch (err: unknown) {
      setBannerError(err instanceof Error ? err.message : 'CSV Import failed.');
      setCsvLoading(false);
    }
  };

  const scopedInstName =
    user?.institution?.name ||
    institutions.find((i) => i.id === verifierInstId)?.name ||
    user?.organization ||
    'Assigned Institution';

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
              {mode === 'issuer'
                ? 'Certificate Issuance & College Registry'
                : 'Trusted Certificate Management'}
            </h1>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            {isVerifier
              ? `Showing certificates issued by you or belonging to ${scopedInstName}`
              : 'Issue digitally signed credentials, generate verification QR codes, and manage revocations'}
          </p>
          {isVerifier && (
            <div className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-brand-50 border border-brand-200 text-brand-800 text-[11px] font-semibold">
              <Building2 className="w-3.5 h-3.5" aria-hidden="true" />
              <span>College Scope: {scopedInstName}</span>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setShowCsvModal(true)}
            className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition flex items-center gap-1.5"
          >
            <Upload className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Import CSV</span>
          </button>
          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="px-3.5 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white text-xs font-semibold shadow-sm transition flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Issue Certificate</span>
          </button>
        </div>
      </div>

      {isVerifier && !verifierInstId && (
        <div
          role="alert"
          className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 flex items-center gap-2 text-xs text-amber-800"
        >
          <AlertTriangle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>
            Your verifier account does not have an assigned institution yet. Please contact an administrator to bind your college before issuing certificates.
          </span>
        </div>
      )}

      {bannerError && (
        <div
          role="alert"
          className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex items-center justify-between gap-2 text-xs text-rose-700"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
            <span>{bannerError}</span>
          </div>
          <button type="button" onClick={() => setBannerError(null)} aria-label="Dismiss error">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {bannerSuccess && (
        <div
          role="status"
          className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-between gap-2 text-xs text-emerald-800"
        >
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
            <span>{bannerSuccess}</span>
          </div>
          <button type="button" onClick={() => setBannerSuccess(null)} aria-label="Dismiss message">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Search Input */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
        <div className="relative w-full max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" aria-hidden="true" />
          <input
            type="text"
            aria-label="Filter certificates by ID or student name"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by Certificate ID or Student Name..."
            className="w-full pl-9 pr-4 py-2 rounded-xl border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <button
          type="button"
          onClick={fetchData}
          aria-label="Refresh certificate records"
          className="p-2 text-slate-400 hover:text-slate-600"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
        </button>
      </div>

      {/* Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="px-6 py-4">Certificate ID</th>
                <th className="px-6 py-4">Student Name</th>
                <th className="px-6 py-4">Institution</th>
                <th className="px-6 py-4">Course / Program</th>
                <th className="px-6 py-4">Graduation</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-6 py-12 text-center text-slate-400">
                    <div className="w-6 h-6 border-2 border-brand-600/30 border-t-brand-600 rounded-full animate-spin mx-auto mb-2" />
                    <span>Loading certificate records...</span>
                  </td>
                </tr>
              ) : certs.length > 0 ? (
                certs.map((cert) => (
                  <tr key={cert.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-6 py-4 font-mono font-bold text-brand-800">
                      {cert.certificate_id}
                    </td>
                    <td className="px-6 py-4 font-semibold text-slate-900">
                      {cert.student_name}
                    </td>
                    <td className="px-6 py-4 text-slate-600">
                      {cert.institution?.name || 'Consortium'}
                    </td>
                    <td className="px-6 py-4 text-slate-700">{cert.course_name}</td>
                    <td className="px-6 py-4 text-slate-500">
                      Class of {cert.graduation_year}
                    </td>
                    <td className="px-6 py-4">
                      {cert.is_active ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200">
                          <ShieldCheck className="w-3 h-3" aria-hidden="true" /> Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-700 bg-rose-50 px-2.5 py-0.5 rounded-full border border-rose-200">
                          <XCircle className="w-3 h-3" aria-hidden="true" /> Revoked
                        </span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setSelectedQrCert(cert)}
                          aria-label={`View QR code for ${cert.certificate_id}`}
                          className="px-2 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 text-[11px] font-semibold transition inline-flex items-center gap-1"
                        >
                          <QrCode className="w-3 h-3" aria-hidden="true" />
                          <span>QR</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDownloadCertificatePdf(cert)}
                          aria-label={`Download PDF for ${cert.certificate_id}`}
                          className="px-2 py-1 rounded bg-brand-50 hover:bg-brand-100 text-brand-800 text-[11px] font-semibold transition inline-flex items-center gap-1"
                        >
                          <FileDown className="w-3 h-3" aria-hidden="true" />
                          <span>PDF</span>
                        </button>
                        {cert.is_active ? (
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedCertToRevoke(cert);
                              setShowRevokeModal(true);
                            }}
                            className="px-2.5 py-1 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 text-[11px] font-semibold transition"
                          >
                            Revoke
                          </button>
                        ) : (
                          <span className="text-[11px] text-slate-400 font-medium px-1">
                            Inactive
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={7} className="px-6 py-12 text-center text-slate-400">
                    No registered certificates found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add / Issue Certificate Modal */}
      {showAddModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="add-cert-title"
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-3xl max-w-xl w-full p-6 shadow-2xl border border-slate-200 space-y-5">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <h2 id="add-cert-title" className="text-base font-bold text-slate-900">
                Issue New Signed Certificate
              </h2>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                aria-label="Close modal"
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAddCertificate} className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="cert-id" className="block font-semibold text-slate-700 mb-1">
                    Certificate ID (optional)
                  </label>
                  <input
                    id="cert-id"
                    type="text"
                    value={formData.certificate_id}
                    onChange={(e) =>
                      setFormData({ ...formData, certificate_id: e.target.value })
                    }
                    placeholder="Leave blank to auto-generate"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono uppercase"
                  />
                </div>
                <div>
                  <label htmlFor="student-name" className="block font-semibold text-slate-700 mb-1">
                    Student Full Name *
                  </label>
                  <input
                    id="student-name"
                    type="text"
                    required
                    value={formData.student_name}
                    onChange={(e) =>
                      setFormData({ ...formData, student_name: e.target.value })
                    }
                    placeholder="Alice Johnson"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="inst-select" className="block font-semibold text-slate-700 mb-1">
                    Issuing Institution *
                  </label>
                  <select
                    id="inst-select"
                    value={formData.institution_id}
                    disabled={Boolean(isVerifier && verifierInstId)}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        institution_id: parseInt(e.target.value, 10),
                      })
                    }
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs bg-white disabled:bg-slate-100 disabled:text-slate-600"
                  >
                    {institutions.map((i) => (
                      <option key={i.id} value={i.id}>
                        {i.name} ({i.code})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="course-name" className="block font-semibold text-slate-700 mb-1">
                    Degree Program / Course *
                  </label>
                  <input
                    id="course-name"
                    type="text"
                    required
                    value={formData.course_name}
                    onChange={(e) =>
                      setFormData({ ...formData, course_name: e.target.value })
                    }
                    placeholder="Bachelor of Technology in CS"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label htmlFor="grad-year" className="block font-semibold text-slate-700 mb-1">
                    Graduation Year *
                  </label>
                  <input
                    id="grad-year"
                    type="number"
                    required
                    min={1900}
                    max={2100}
                    value={formData.graduation_year}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        graduation_year: parseInt(e.target.value, 10) || 2024,
                      })
                    }
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono"
                  />
                </div>
                <div>
                  <label htmlFor="issue-date" className="block font-semibold text-slate-700 mb-1">
                    Date of Issue *
                  </label>
                  <input
                    id="issue-date"
                    type="text"
                    required
                    value={formData.issue_date}
                    onChange={(e) =>
                      setFormData({ ...formData, issue_date: e.target.value })
                    }
                    placeholder="YYYY-MM-DD"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono"
                  />
                </div>
                <div>
                  <label htmlFor="grade-marks" className="block font-semibold text-slate-700 mb-1">
                    Grade / Honors
                  </label>
                  <input
                    id="grade-marks"
                    type="text"
                    value={formData.grade_or_marks}
                    onChange={(e) =>
                      setFormData({ ...formData, grade_or_marks: e.target.value })
                    }
                    placeholder="First Class"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
                  />
                </div>
              </div>

              <p className="text-[11px] text-slate-500">
                An HMAC-SHA256 cryptographic signature and verification QR URL are generated automatically upon issuance.
              </p>

              <div className="pt-3 border-t border-slate-100 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold shadow-sm"
                >
                  Issue &amp; Sign Record
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* QR Code Preview Modal */}
      {selectedQrCert && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="qr-modal-title"
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-slate-200 space-y-4 text-center">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <h2 id="qr-modal-title" className="text-base font-bold text-slate-900 flex items-center gap-2">
                <QrCode className="w-5 h-5 text-brand-700" aria-hidden="true" />
                <span>Certificate Verification QR</span>
              </h2>
              <button
                type="button"
                onClick={() => setSelectedQrCert(null)}
                aria-label="Close QR modal"
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-1">
              <div className="font-mono text-xs font-bold text-brand-800">
                {selectedQrCert.certificate_id}
              </div>
              <div className="text-sm font-semibold text-slate-900">
                {selectedQrCert.student_name}
              </div>
            </div>

            <div className="flex justify-center p-4 bg-slate-50 rounded-2xl border border-slate-200">
              <Image
                src={getCertificateQrUrl(selectedQrCert.id)}
                alt={`Verification QR code for ${selectedQrCert.certificate_id}`}
                width={192}
                height={192}
                unoptimized
                className="w-48 h-48 object-contain"
              />
            </div>

            {selectedQrCert.hmac_signature && (
              <div className="text-[11px] text-slate-500 bg-slate-50 p-2.5 rounded-xl border border-slate-200 text-left break-all">
                <span className="font-semibold text-slate-700 block mb-0.5">
                  HMAC-SHA256 Seal:
                </span>
                <span className="font-mono">{selectedQrCert.hmac_signature}</span>
              </div>
            )}

            <div className="flex justify-center gap-2 pt-2">
              <a
                href={getCertificateQrUrl(selectedQrCert.id)}
                download={`QR_${selectedQrCert.certificate_id}.png`}
                className="px-4 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Download QR PNG</span>
              </a>
              <button
                type="button"
                onClick={() => handleDownloadCertificatePdf(selectedQrCert)}
                className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <FileDown className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Download PDF</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Revoke Certificate Confirmation Modal */}
      {showRevokeModal && selectedCertToRevoke && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="revoke-cert-title"
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-slate-200 space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <h2 id="revoke-cert-title" className="text-base font-bold text-rose-900 flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-rose-600" aria-hidden="true" />
                <span>Revoke Certificate</span>
              </h2>
              <button
                type="button"
                onClick={() => setShowRevokeModal(false)}
                aria-label="Close modal"
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed">
              You are flagging{' '}
              <span className="font-mono font-bold">
                {selectedCertToRevoke.certificate_id}
              </span>{' '}
              issued to{' '}
              <span className="font-bold">{selectedCertToRevoke.student_name}</span>.
              This will set its verification status to{' '}
              <span className="text-rose-700 font-bold">INVALID</span> across all verifications.
            </p>

            <form onSubmit={handleRevokeCertificate} className="space-y-3 text-xs">
              <div>
                <label htmlFor="revoke-reason" className="block font-semibold text-slate-700 mb-1">
                  Reason for Revocation *
                </label>
                <input
                  id="revoke-reason"
                  type="text"
                  required
                  minLength={3}
                  value={revokeReason}
                  onChange={(e) => setRevokeReason(e.target.value)}
                  placeholder="e.g. Disciplinary annulment / Plagiarism / Issuance error"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
                />
              </div>

              <div>
                <label htmlFor="revoke-remarks" className="block font-semibold text-slate-700 mb-1">
                  Authoritative Remarks
                </label>
                <textarea
                  id="revoke-remarks"
                  rows={3}
                  value={authorityRemarks}
                  onChange={(e) => setAuthorityRemarks(e.target.value)}
                  placeholder="Official Senate council order or case reference number..."
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
                />
              </div>

              <div className="pt-2 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowRevokeModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-semibold shadow-sm"
                >
                  Confirm Revocation
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CSV Bulk Import Modal */}
      {showCsvModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="csv-import-title"
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <h2 id="csv-import-title" className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Upload className="w-5 h-5 text-brand-700" aria-hidden="true" />
                <span>Bulk Import Authorized Credentials (CSV)</span>
              </h2>
              <button
                type="button"
                onClick={() => {
                  setShowCsvModal(false);
                  setCsvResult(null);
                }}
                aria-label="Close modal"
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <p className="text-xs text-slate-500 leading-relaxed">
              Upload a UTF-8 encoded CSV file with required columns: <br />
              <code className="text-brand-800 font-mono text-[11px] bg-slate-100 px-1 py-0.5 rounded">
                certificate_id, student_name, institution_code, course_name, graduation_year
              </code>
            </p>

            <form onSubmit={handleCsvImport} className="space-y-4">
              <input
                type="file"
                aria-label="Select CSV file"
                accept=".csv"
                required
                onChange={(e) => e.target.files && setCsvFile(e.target.files[0])}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs file:mr-3 file:py-1 file:px-3 file:rounded-lg file:border-0 file:bg-brand-50 file:text-brand-700 file:font-semibold"
              />

              {csvResult && (
                <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1">
                  <div className="font-bold text-slate-800">CSV Import Summary:</div>
                  <p className="text-emerald-700 font-semibold">
                    • Successfully imported: {csvResult.imported_count}
                  </p>
                  <p className="text-amber-700">
                    • Skipped duplicates: {csvResult.skipped_duplicates}
                  </p>
                  {csvResult.errors && csvResult.errors.length > 0 && (
                    <div className="text-rose-700 text-[11px] space-y-0.5 pt-1">
                      {csvResult.errors.map((err: string, i: number) => (
                        <p key={i}>{err}</p>
                      ))}
                    </div>
                  )}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setShowCsvModal(false);
                    setCsvResult(null);
                  }}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 text-xs font-medium"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={csvLoading || !csvFile}
                  className="px-4 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white text-xs font-semibold shadow-sm transition disabled:opacity-50"
                >
                  {csvLoading ? 'Importing...' : 'Upload & Process'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
