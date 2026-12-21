import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'OCR Extraction Preview',
  robots: { index: false, follow: false },
};

export default function OcrPreviewLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
