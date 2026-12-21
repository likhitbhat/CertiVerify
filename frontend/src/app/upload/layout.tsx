import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Upload Certificate for Verification',
  description:
    'Upload academic degree PDFs or high-resolution images for OCR, QR correlation, SHA-256, and computer vision forgery detection.',
  alternates: { canonical: '/upload' },
};

export default function UploadLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
