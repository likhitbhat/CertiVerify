import type { Metadata } from 'next';
import './globals.css';
import { AuthProvider } from '@/components/AuthProvider';
import { Navbar } from '@/components/Navbar';
import { Footer } from '@/components/Footer';

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000';

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: 'CertiVerify | AI-Powered Academic Credential Verification',
    template: '%s | CertiVerify',
  },
  description:
    'Enterprise academic credential verification platform combining PyMuPDF extraction, OpenCV image forensics, QR correlation, SHA-256 integrity, and university consortium registries.',
  alternates: {
    canonical: '/',
  },
  openGraph: {
    type: 'website',
    siteName: 'CertiVerify',
    title: 'CertiVerify | AI-Powered Academic Credential Verification',
    description:
      'Detect forged or altered academic certificates using multi-factor cryptographic, OCR, and computer vision verification.',
    url: siteUrl,
    images: [{ url: '/og-image.png', width: 1200, height: 630, alt: 'CertiVerify Credential Verification' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'CertiVerify | Academic Credential Verification',
    description:
      'Multi-factor academic certificate authenticity and digital forensics verification.',
    images: ['/og-image.png'],
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="flex flex-col min-h-screen bg-slate-50 text-slate-900 antialiased font-sans">
        <AuthProvider>
          <a
            href="#main-content"
            className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[100] focus:px-4 focus:py-2 focus:rounded-lg focus:bg-brand-900 focus:text-white focus:text-xs focus:font-semibold"
          >
            Skip to main content
          </a>
          <Navbar />
          <main id="main-content" className="flex-1">
            {children}
          </main>
          <Footer />
        </AuthProvider>
      </body>
    </html>
  );
}
