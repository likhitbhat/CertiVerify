import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Issue Certificates | CertiVerify',
  robots: { index: false, follow: false },
};

export default function IssuerLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
