'use client';

import React from 'react';
import { RouteGuard } from '@/components/RouteGuard';
import { CertificateRegistryManager } from '@/components/CertificateRegistryManager';

export default function IssuerPage() {
  return (
    <RouteGuard allowedRoles={['VERIFIER', 'ADMIN']}>
      <CertificateRegistryManager mode="issuer" />
    </RouteGuard>
  );
}
