'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Settings,
  Building2,
  FileCheck2,
  Users,
  Activity,
  RefreshCw,
  ArrowRight,
  AlertCircle,
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { useAuth } from '@/components/AuthProvider';
import { RouteGuard } from '@/components/RouteGuard';
import { AuditLog, DashboardStats } from '@/types';

function AdminDashboardContent() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const isAdmin = user?.role === 'ADMIN';

  const fetchAdminData = useCallback(() => {
    setLoading(true);
    setError(null);

    const statsPromise = apiRequest<DashboardStats>('/stats/dashboard');
    const logsPromise = isAdmin
      ? apiRequest<AuditLog[]>('/users/audit-logs?limit=50')
      : Promise.resolve<AuditLog[]>([]);

    Promise.all([statsPromise, logsPromise])
      .then(([statsData, logsData]) => {
        setStats(statsData);
        setAuditLogs(logsData);
        setLoading(false);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : 'Failed to load admin overview.');
        setLoading(false);
      });
  }, [isAdmin]);

  useEffect(() => {
    if (user) {
      fetchAdminData();
    }
  }, [user, fetchAdminData]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold text-brand-700 uppercase tracking-wider mb-1">
            <Settings className="w-4 h-4" aria-hidden="true" />
            <span>Administrative Command Center</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            System Overview &amp; Audit Trail
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage consortium nodes, trusted credentials, and security audit logs
          </p>
        </div>

        <button
          type="button"
          onClick={fetchAdminData}
          className="px-3.5 py-2 rounded-xl bg-slate-50 hover:bg-slate-100 text-xs font-semibold text-slate-700 border border-slate-200 transition flex items-center gap-1.5"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
          <span>Refresh Logs</span>
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex items-center gap-2 text-xs text-rose-700"
        >
          <AlertCircle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {/* Admin Modules Navigation Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Link
          href="/admin/certificates"
          className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm hover:border-brand-400 hover:shadow-md transition-all group space-y-3"
        >
          <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center group-hover:bg-brand-900 group-hover:text-white transition-colors">
            <FileCheck2 className="w-6 h-6" aria-hidden="true" />
          </div>
          <div className="flex justify-between items-center">
            <h2 className="text-base font-bold text-slate-900">Trusted Certificates</h2>
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-brand-700 transition" aria-hidden="true" />
          </div>
          <p className="text-xs text-slate-500 leading-relaxed">
            Manage authorized credential records, CSV bulk imports, and authoritative revocation notices.
          </p>
          <div className="text-xs font-bold text-brand-700 pt-1">
            {stats?.total_trusted_certificates ?? 0} Certificates Registered
          </div>
        </Link>

        <Link
          href="/admin/institutions"
          className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm hover:border-brand-400 hover:shadow-md transition-all group space-y-3"
        >
          <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center group-hover:bg-brand-900 group-hover:text-white transition-colors">
            <Building2 className="w-6 h-6" aria-hidden="true" />
          </div>
          <div className="flex justify-between items-center">
            <h2 className="text-base font-bold text-slate-900">Institution Registry</h2>
            <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-brand-700 transition" aria-hidden="true" />
          </div>
          <p className="text-xs text-slate-500 leading-relaxed">
            Configure universities, colleges, and authorized certificate issuer credentials.
          </p>
          <div className="text-xs font-bold text-brand-700 pt-1">
            {stats?.total_institutions ?? 0} Accredited Institutions
          </div>
        </Link>

        {isAdmin && (
          <Link
            href="/admin/users"
            className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm hover:border-brand-400 hover:shadow-md transition-all group space-y-3"
          >
            <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center group-hover:bg-brand-900 group-hover:text-white transition-colors">
              <Users className="w-6 h-6" aria-hidden="true" />
            </div>
            <div className="flex justify-between items-center">
              <h2 className="text-base font-bold text-slate-900">User Access Control</h2>
              <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-brand-700 transition" aria-hidden="true" />
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Manage user accounts, assign Verifier / Administrator privileges, and inspect active sessions.
            </p>
            <div className="text-xs font-bold text-brand-700 pt-1">
              RBAC Access Controls
            </div>
          </Link>
        )}
      </div>

      {/* Security Audit Trail Table (Admin Only) */}
      {isAdmin && (
        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="p-6 border-b border-slate-200 flex justify-between items-center">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Activity className="w-4 h-4 text-brand-700" aria-hidden="true" />
                <span>Administrative Security Audit Log</span>
              </h2>
              <p className="text-xs text-slate-500">
                Immutable ledger of administrative actions, logins, and revocations
              </p>
            </div>
            <span className="text-xs text-slate-400 font-mono">Last 50 Events</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3.5">Timestamp</th>
                  <th className="px-6 py-3.5">Action</th>
                  <th className="px-6 py-3.5">User</th>
                  <th className="px-6 py-3.5">Target</th>
                  <th className="px-6 py-3.5">Details</th>
                  <th className="px-6 py-3.5">IP Address</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-6 py-12 text-center text-slate-400">
                      <div className="w-6 h-6 border-2 border-brand-600/30 border-t-brand-600 rounded-full animate-spin mx-auto mb-2" />
                      <span>Loading audit records...</span>
                    </td>
                  </tr>
                ) : auditLogs.length > 0 ? (
                  auditLogs.map((log) => (
                    <tr key={log.id} className="hover:bg-slate-50/70 transition-colors">
                      <td className="px-6 py-3.5 text-slate-500 whitespace-nowrap font-mono">
                        {new Date(log.created_at).toLocaleDateString()}{' '}
                        {new Date(log.created_at).toLocaleTimeString()}
                      </td>
                      <td className="px-6 py-3.5">
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-800 font-mono font-bold text-[11px] border border-slate-200">
                          {log.action}
                        </span>
                      </td>
                      <td className="px-6 py-3.5 font-medium text-slate-700">
                        {log.user_email || 'System / Anonymous'}
                      </td>
                      <td className="px-6 py-3.5 font-mono text-slate-500">
                        {log.target_type
                          ? `${log.target_type} (${log.target_id || '-'})`
                          : '—'}
                      </td>
                      <td className="px-6 py-3.5 text-slate-700 max-w-sm truncate">
                        {log.details}
                      </td>
                      <td className="px-6 py-3.5 font-mono text-slate-400">
                        {log.ip_address || '127.0.0.1'}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={6} className="px-6 py-12 text-center text-slate-400">
                      No audit events logged yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AdminDashboardPage() {
  return (
    <RouteGuard allowedRoles={['ADMIN']}>
      <AdminDashboardContent />
    </RouteGuard>
  );
}
