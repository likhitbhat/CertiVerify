'use client';

import React from 'react';
import { RouteGuard } from '@/components/RouteGuard';
import { CertificateRegistryManager } from '@/components/CertificateRegistryManager';

export default function CertificatesManagementPage() {
  return (
    <RouteGuard allowedRoles={['ADMIN']}>
      <CertificateRegistryManager mode="admin" />
    </RouteGuard>
  );
}
