'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { 
  FileText, 
  ArrowLeft, 
  Zap, 
  CheckCircle2, 
  AlertTriangle, 
  QrCode, 
  Cpu, 
  Copy, 
  Check,
  Building,
  GraduationCap,
  Calendar,
  Award
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { OcrResponse, VerificationResponse } from '@/types';

export default function OcrPreviewPage() {
  const router = useRouter();
  const [ocrData, setOcrData] = useState<OcrResponse | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const raw = sessionStorage.getItem('current_ocr_preview');
    if (raw) {
      try {
        setOcrData(JSON.parse(raw));
      } catch (e) {
        console.error('Failed to parse OCR preview data', e);
      }
    }
  }, []);

  const handleCopyRaw = () => {
    if (ocrData?.raw_text) {
      navigator.clipboard.writeText(ocrData.raw_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleProceedVerification = async () => {
    if (!ocrData) return;
    setVerifying(true);
    setError(null);
    try {
      const res = await apiRequest<VerificationResponse>(`/verify/document/${ocrData.document_id}`, {
        method: 'POST',
      });
      router.push(`/verification/${res.verification_id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Verification failed');
      setVerifying(false);
    }
  };

  if (!ocrData) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-20 text-center space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-slate-100 flex items-center justify-center text-slate-400 mx-auto">
          <FileText className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-slate-800">No Document OCR Data Available</h2>
        <p className="text-xs text-slate-500">Please upload a certificate first to view the extraction preview.</p>
        <Link
          href="/upload"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-800 text-white font-medium text-xs"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Return to Upload</span>
        </Link>
      </div>
    );
  }

  const fields = ocrData.extracted_fields;
  const confs = ocrData.field_confidences;

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-slate-200 pb-6">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold text-brand-700 uppercase tracking-wider mb-1">
            <Cpu className="w-4 h-4" />
            <span>OCR Extraction & Layout Analysis Preview</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900">{ocrData.original_filename}</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Processed via <span className="font-semibold">{ocrData.engine_used}</span> in {ocrData.processing_time_ms} ms
          </p>
        </div>

        <button
          type="button"
          onClick={handleProceedVerification}
          disabled={verifying}
          className="px-5 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-sm shadow-sm transition flex items-center gap-2 disabled:opacity-50"
        >
          {verifying ? (
            <span className="inline-block w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
          ) : (
            <>
              <Zap className="w-4 h-4 text-amber-300" />
              <span>Verify Against Consortium Registry</span>
            </>
          )}
        </button>
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* Extracted Fields Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Student Name */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="flex justify-between items-center text-xs text-slate-500 font-semibold uppercase">
            <span>Student / Candidate Name</span>
            <span className="text-emerald-700 font-mono">
              {Math.round((confs.student_name || 0) * 100)}% conf
            </span>
          </div>
          <div className="text-lg font-bold text-slate-900">
            {fields.student_name || <span className="text-slate-400 italic">Not Legible</span>}
          </div>
        </div>

        {/* Certificate ID */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="flex justify-between items-center text-xs text-slate-500 font-semibold uppercase">
            <span>Certificate ID / Registration No.</span>
            <span className="text-emerald-700 font-mono">
              {Math.round((confs.certificate_id || 0) * 100)}% conf
            </span>
          </div>
          <div className="text-lg font-bold font-mono text-brand-800">
            {fields.certificate_id || <span className="text-slate-400 italic font-sans">Not Identified</span>}
          </div>
        </div>

        {/* Institution */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="flex justify-between items-center text-xs text-slate-500 font-semibold uppercase">
            <span>Institution / University</span>
            <span className="text-emerald-700 font-mono">
              {Math.round((confs.institution_name || 0) * 100)}% conf
            </span>
          </div>
          <div className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Building className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <span>{fields.institution_name || <span className="text-slate-400 italic">Unspecified</span>}</span>
          </div>
        </div>

        {/* Course / Degree */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="flex justify-between items-center text-xs text-slate-500 font-semibold uppercase">
            <span>Course / Degree Program</span>
            <span className="text-emerald-700 font-mono">
              {Math.round((confs.course || 0) * 100)}% conf
            </span>
          </div>
          <div className="text-base font-bold text-slate-900 flex items-center gap-2">
            <GraduationCap className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <span>{fields.course || <span className="text-slate-400 italic">Unspecified</span>}</span>
          </div>
        </div>

        {/* Graduation Year */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="flex justify-between items-center text-xs text-slate-500 font-semibold uppercase">
            <span>Graduation Year</span>
            <span className="text-emerald-700 font-mono">
              {Math.round((confs.graduation_year || 0) * 100)}% conf
            </span>
          </div>
          <div className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Calendar className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <span>{fields.graduation_year || <span className="text-slate-400 italic">N/A</span>}</span>
          </div>
        </div>

        {/* Grade / Standing */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="flex justify-between items-center text-xs text-slate-500 font-semibold uppercase">
            <span>Grade / Standing</span>
            <span className="text-emerald-700 font-mono">
              {Math.round((confs.grade || 0) * 100)}% conf
            </span>
          </div>
          <div className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Award className="w-4 h-4 text-slate-400 flex-shrink-0" />
            <span>{fields.grade || <span className="text-slate-400 italic">N/A</span>}</span>
          </div>
        </div>
      </div>

      {/* QR Code and Cryptographic Digest */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm md:col-span-2 space-y-2">
          <div className="text-xs font-semibold text-slate-500 uppercase">SHA-256 Document Digest</div>
          <div className="font-mono text-xs text-slate-800 break-all bg-slate-50 p-3 rounded-xl border border-slate-200">
            {ocrData.file_sha256}
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
          <div className="text-xs font-semibold text-slate-500 uppercase">QR Code Detected</div>
          <div className="flex items-center gap-2">
            <div className={`w-3 h-3 rounded-full ${ocrData.qr_detected ? 'bg-emerald-500' : 'bg-slate-300'}`} />
            <span className="text-sm font-bold text-slate-800">{ocrData.qr_detected ? 'Yes (Decoded)' : 'No QR Found'}</span>
          </div>
          {ocrData.qr_payload && (
            <p className="text-[11px] font-mono text-slate-600 truncate">{ocrData.qr_payload}</p>
          )}
        </div>
      </div>

      {/* Raw OCR Text Box */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 bg-slate-50 border-b border-slate-200 flex justify-between items-center">
          <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">Raw Ingested Text Stream</span>
          <button
            onClick={handleCopyRaw}
            className="px-2.5 py-1 rounded bg-white hover:bg-slate-100 border border-slate-200 text-xs font-medium text-slate-600 flex items-center gap-1 transition"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? 'Copied' : 'Copy Text'}</span>
          </button>
        </div>
        <pre className="p-6 text-xs font-mono text-slate-700 whitespace-pre-wrap max-h-72 overflow-y-auto leading-relaxed">
          {ocrData.raw_text || 'No text extracted.'}
        </pre>
      </div>
    </div>
  );
}

