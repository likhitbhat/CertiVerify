import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Authorized Certificate Registry Search',
  description:
    'Institutional registry search restricted to approved verifiers and administrators.',
  robots: { index: false, follow: false },
};

export default function SearchLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
