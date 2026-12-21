import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Public Credential Verification Portal',
  description:
    'Verify academic certificate authenticity instantly by Certificate ID against the CertiVerify university consortium registry.',
  alternates: { canonical: '/public-verify' },
};

export default function PublicVerifyLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
