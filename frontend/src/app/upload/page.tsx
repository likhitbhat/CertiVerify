'use client';

import React, { useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { 
  UploadCloud, 
  FileText, 
  AlertCircle, 
  CheckCircle2, 
  Cpu, 
  ShieldCheck, 
  Eye, 
  Zap, 
  X,
  FileCheck2
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { VerificationResponse, OcrResponse } from '@/types';

export default function UploadPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [processingStage, setProcessingStage] = useState('');
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const validateAndSetFile = (selectedFile: File) => {
    setError(null);
    const validExtensions = ['pdf', 'png', 'jpg', 'jpeg'];
    const ext = selectedFile.name.split('.').pop()?.toLowerCase();

    if (!ext || !validExtensions.includes(ext)) {
      setError(`Unsupported file format '.${ext}'. Please upload a PDF, PNG, JPG, or JPEG file.`);
      return;
    }

    if (selectedFile.size > 15 * 1024 * 1024) {
      setError(`File size (${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB) exceeds 15 MB limit.`);
      return;
    }

    setFile(selectedFile);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  // Direct Complete Verification Pipeline
  const handleDirectVerification = async () => {
    if (!file) return;
    setProcessing(true);
    setError(null);

    const stages = [
      'Ingesting file and validating magic byte headers...',
      'Computing cryptographic SHA-256 digest...',
      'Executing OpenCV contrast enhancement and deskew...',
      'Running PyMuPDF and Tesseract OCR extraction...',
      'Analyzing Error Level Analysis & edge gradients...',
      'Evaluating consortium database & revocation registry...'
    ];

    let stageIdx = 0;
    const interval = setInterval(() => {
      stageIdx = (stageIdx + 1) % stages.length;
      setProcessingStage(stages[stageIdx]);
    }, 1200);

    const formData = new FormData();
    formData.append('file', file);

    try {
      setProcessingStage(stages[0]);
      const res = await apiRequest<VerificationResponse>('/verify/direct', {
        method: 'POST',
        body: formData,
      });

      clearInterval(interval);
      router.push(`/verification/${res.verification_id}`);
    } catch (err: any) {
      clearInterval(interval);
      setError(err.message || 'Verification process encountered an unexpected error.');
      setProcessing(false);
    }
  };

  // Upload and preview OCR only
  const handleOcrPreview = async () => {
    if (!file) return;
    setProcessing(true);
    setError(null);
    setProcessingStage('Extracting OCR text and parsing metadata...');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const ocrRes = await apiRequest<OcrResponse>('/documents/upload', {
        method: 'POST',
        body: formData,
      });

      // Save OCR preview in sessionStorage and navigate
      sessionStorage.setItem('current_ocr_preview', JSON.stringify(ocrRes));
      router.push('/ocr-preview');
    } catch (err: any) {
      setError(err.message || 'OCR processing failed.');
      setProcessing(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="text-center space-y-2">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-50 border border-brand-200 text-brand-800 text-xs font-semibold uppercase">
          <ShieldCheck className="w-4 h-4 text-brand-600" />
          <span>Credential Ingestion Pipeline</span>
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Upload Certificate for Verification</h1>
        <p className="text-sm text-slate-500 max-w-lg mx-auto">
          Upload PDF degree certificates or scanned high-resolution images for multi-factor integrity and forgery analysis.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 flex items-start gap-3 text-sm text-rose-800">
          <AlertCircle className="w-5 h-5 mt-0.5 text-rose-600 flex-shrink-0" />
          <div className="flex-1">
            <p className="font-semibold">Upload Validation Error</p>
            <p className="text-xs text-rose-700 mt-0.5">{error}</p>
          </div>
          <button onClick={() => setError(null)} className="text-rose-500 hover:text-rose-700">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Upload Drag & Drop Area */}
      <div className="bg-white p-8 rounded-3xl border border-slate-200 shadow-sm space-y-6">
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all ${
            dragActive
              ? 'border-brand-500 bg-brand-50/50'
              : file
              ? 'border-emerald-400 bg-emerald-50/20'
              : 'border-slate-200 hover:border-brand-400 hover:bg-slate-50/50'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.png,.jpg,.jpeg"
            onChange={handleFileChange}
            className="hidden"
          />

          {file ? (
            <div className="space-y-3">
              <div className="w-14 h-14 rounded-2xl bg-emerald-100 text-emerald-700 mx-auto flex items-center justify-center shadow-sm">
                <FileCheck2 className="w-7 h-7" />
              </div>
              <div>
                <p className="text-base font-bold text-slate-900">{file.name}</p>
                <p className="text-xs text-slate-500 mt-0.5">
                  {(file.size / (1024 * 1024)).toFixed(2)} MB • {file.type || 'Document'}
                </p>
              </div>
              <p className="text-xs text-brand-600 font-medium">Click or drop another file to change</p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-brand-50 text-brand-700 mx-auto flex items-center justify-center shadow-sm">
                <UploadCloud className="w-7 h-7" />
              </div>
              <div className="space-y-1">
                <p className="text-base font-bold text-slate-900">Drag and drop your certificate here</p>
                <p className="text-xs text-slate-500">Supports PDF, PNG, JPG, or JPEG (Max 15MB)</p>
              </div>
              <button
                type="button"
                className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition"
              >
                Browse Files
              </button>
            </div>
          )}
        </div>

        {/* Action Buttons */}
        {file && !processing && (
          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              onClick={handleDirectVerification}
              className="flex-1 py-3.5 px-6 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-sm shadow-md shadow-brand-900/20 transition flex items-center justify-center gap-2"
            >
              <Zap className="w-4 h-4 text-amber-300" />
              <span>Run Complete Verification</span>
            </button>

            <button
              onClick={handleOcrPreview}
              className="py-3.5 px-6 rounded-xl bg-slate-50 hover:bg-slate-100 text-slate-700 font-semibold text-sm border border-slate-200 transition flex items-center justify-center gap-2"
            >
              <Eye className="w-4 h-4 text-slate-500" />
              <span>OCR Preview Only</span>
            </button>
          </div>
        )}

        {/* Processing State with Live Progress */}
        {processing && (
          <div className="p-8 rounded-2xl bg-brand-50/70 border border-brand-200 text-center space-y-4">
            <div className="w-12 h-12 border-3 border-brand-600/30 border-t-brand-700 rounded-full animate-spin mx-auto" />
            <div className="space-y-1">
              <h3 className="text-base font-bold text-slate-900">Processing Certificate</h3>
              <p className="text-xs font-medium text-brand-700 animate-pulse">{processingStage}</p>
            </div>
            <p className="text-[11px] text-slate-500 max-w-sm mx-auto">
              Please wait while our computer vision engine performs image forensics and compares metadata with consortium archives.
            </p>
          </div>
        )}
      </div>

      {/* Guidelines Box */}
      <div className="bg-slate-100/70 p-6 rounded-2xl border border-slate-200 space-y-3">
        <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">Verification Guidelines:</h4>
        <ul className="text-xs text-slate-600 space-y-1.5 list-disc list-inside">
          <li>Ensure the Certificate ID and Student Name are clearly legible.</li>
          <li>For scanned copies, 300+ DPI provides optimum OCR extraction accuracy.</li>
          <li>Encrypted or password-protected PDF files cannot be processed and will be rejected.</li>
          <li>All uploaded documents are stored in secure isolated storage and hashed via SHA-256.</li>
        </ul>
      </div>
    </div>
  );
}

