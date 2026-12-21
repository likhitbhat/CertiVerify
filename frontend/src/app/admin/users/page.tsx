'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Check, AlertCircle, UserCheck, XCircle, Clock } from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { RouteGuard } from '@/components/RouteGuard';
import { Institution, User, UserRole } from '@/types';

function UsersManagementContent() {
  const [users, setUsers] = useState<User[]>([]);
  const [pendingVerifiers, setPendingVerifiers] = useState<User[]>([]);
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [selectedInstitutions, setSelectedInstitutions] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [userList, pendingList, instList] = await Promise.all([
        apiRequest<User[]>('/users?limit=100'),
        apiRequest<User[]>('/users/pending-verifiers'),
        apiRequest<Institution[]>('/institutions'),
      ]);
      setUsers(userList);
      setPendingVerifiers(pendingList);
      setInstitutions(instList);
      setSelectedInstitutions((prev) => {
        const next = { ...prev };
        for (const p of pendingList) {
          if (next[p.id] === undefined) {
            next[p.id] = p.institution_id ? String(p.institution_id) : '';
          }
        }
        return next;
      });
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load user management data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleRoleChange = async (userId: number, newRole: UserRole) => {
    setUpdatingId(userId);
    setError(null);
    setSuccessMsg(null);
    try {
      const updated = await apiRequest<User>(`/users/${userId}/role`, {
        method: 'PATCH',
        body: JSON.stringify({ role: newRole }),
      });
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
      setSuccessMsg(`Updated role for ${updated.email} to ${updated.role}.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to update role.');
    } finally {
      setUpdatingId(null);
    }
  };

  const handleApproval = async (applicant: User, approve: boolean) => {
    const instValue = selectedInstitutions[applicant.id];
    if (approve && !instValue) {
      setError(`Please assign a college/institution before approving ${applicant.email}.`);
      return;
    }

    setUpdatingId(applicant.id);
    setError(null);
    setSuccessMsg(null);
    try {
      const updated = await apiRequest<User>(`/users/${applicant.id}/approve`, {
        method: 'POST',
        body: JSON.stringify({
          approve,
          institution_id: instValue ? Number(instValue) : null,
        }),
      });
      setPendingVerifiers((prev) => prev.filter((u) => u.id !== applicant.id));
      setUsers((prev) => prev.map((u) => (u.id === applicant.id ? updated : u)));
      setSuccessMsg(
        approve
          ? `Approved verifier ${updated.email} for ${updated.institution?.name || 'assigned institution'}.`
          : `Rejected verifier request from ${updated.email}.`
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to process verifier approval.');
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            User &amp; Role-Based Access Control
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Verify institutional issuer profiles, assign colleges, and audit user roles
          </p>
        </div>

        <button
          type="button"
          onClick={fetchData}
          className="px-3.5 py-2 rounded-xl bg-slate-50 hover:bg-slate-100 text-xs font-semibold text-slate-700 border border-slate-200 transition flex items-center gap-1.5"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
          <span>Refresh Users</span>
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

      {successMsg && (
        <div
          role="status"
          className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center gap-2 text-xs text-emerald-700"
        >
          <Check className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Pending Verifier Approvals */}
      <section className="bg-white rounded-3xl border border-amber-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 bg-amber-50/70 border-b border-amber-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-amber-700" aria-hidden="true" />
            <h2 className="text-sm font-bold text-slate-900">
              Pending Verifier Approvals ({pendingVerifiers.length})
            </h2>
          </div>
          <span className="text-[11px] text-amber-800 font-medium">
            Review institutional details and bind an institution before approving
          </span>
        </div>

        {pendingVerifiers.length === 0 ? (
          <div className="px-6 py-6 text-xs text-slate-500">
            No verifier registrations are awaiting review.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {pendingVerifiers.map((applicant) => (
              <div
                key={applicant.id}
                className="p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm text-slate-900">
                      {applicant.full_name}
                    </span>
                    <span className="text-xs text-slate-500">({applicant.email})</span>
                    <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-[10px] font-bold">
                      PENDING
                    </span>
                  </div>
                  <div className="text-xs text-slate-600">
                    <strong>Organization:</strong> {applicant.organization || '—'}{' '}
                    {applicant.designation ? `• ${applicant.designation}` : ''}
                  </div>
                  {applicant.verification_notes && (
                    <div className="text-xs text-slate-500">
                      <strong>Verification Profile:</strong> {applicant.verification_notes}
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2.5">
                  <label htmlFor={`approve-inst-${applicant.id}`} className="sr-only">
                    Institution for {applicant.email}
                  </label>
                  <select
                    id={`approve-inst-${applicant.id}`}
                    aria-label={`Assign institution for ${applicant.email}`}
                    value={selectedInstitutions[applicant.id] ?? ''}
                    onChange={(e) =>
                      setSelectedInstitutions((prev) => ({
                        ...prev,
                        [applicant.id]: e.target.value,
                      }))
                    }
                    className="px-3 py-2 rounded-xl border border-slate-200 text-xs bg-white min-w-[210px] focus:outline-none focus:ring-2 focus:ring-brand-500"
                  >
                    <option value="">Select institution...</option>
                    {institutions.map((inst) => (
                      <option key={inst.id} value={inst.id}>
                        {inst.name} ({inst.code})
                      </option>
                    ))}
                  </select>

                  <button
                    type="button"
                    disabled={updatingId === applicant.id}
                    onClick={() => handleApproval(applicant, true)}
                    className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
                  >
                    <UserCheck className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Approve</span>
                  </button>

                  <button
                    type="button"
                    disabled={updatingId === applicant.id}
                    onClick={() => handleApproval(applicant, false)}
                    className="px-3.5 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
                  >
                    <XCircle className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Reject</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Users Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="px-6 py-4">User</th>
                <th className="px-6 py-4">Email Address</th>
                <th className="px-6 py-4">Institution / Organization</th>
                <th className="px-6 py-4">Current Role</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4 text-right">Change Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-slate-400">
                    <div className="w-6 h-6 border-2 border-brand-600/30 border-t-brand-600 rounded-full animate-spin mx-auto mb-2" />
                    <span>Loading user accounts...</span>
                  </td>
                </tr>
              ) : users.length > 0 ? (
                users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-6 py-4">
                      <div className="font-bold text-slate-900">{u.full_name}</div>
                      <div className="text-[10px] text-slate-400 font-mono">ID #{u.id}</div>
                    </td>
                    <td className="px-6 py-4 text-slate-600 font-medium">{u.email}</td>
                    <td className="px-6 py-4 text-slate-500">
                      <div>{u.institution?.name || u.organization || '—'}</div>
                      {u.designation && (
                        <div className="text-[10px] text-slate-400">{u.designation}</div>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={`px-2.5 py-1 rounded-full font-bold text-[11px] border ${
                          u.role === 'ADMIN'
                            ? 'bg-purple-50 text-purple-700 border-purple-200'
                            : u.role === 'VERIFIER'
                            ? 'bg-brand-50 text-brand-700 border-brand-200'
                            : 'bg-slate-100 text-slate-700 border-slate-200'
                        }`}
                      >
                        {u.role}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      {u.approval_status === 'PENDING' ? (
                        <span className="text-amber-700 font-semibold">Pending Approval</span>
                      ) : u.approval_status === 'REJECTED' ? (
                        <span className="text-rose-600 font-semibold">Rejected</span>
                      ) : u.is_active ? (
                        <span className="text-emerald-700 font-semibold flex items-center gap-1">
                          <Check className="w-3.5 h-3.5" aria-hidden="true" /> Active
                        </span>
                      ) : (
                        <span className="text-rose-600 font-semibold">Disabled</span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <select
                        aria-label={`Role for ${u.email}`}
                        value={u.role}
                        disabled={updatingId === u.id}
                        onChange={(e) =>
                          handleRoleChange(u.id, e.target.value as UserRole)
                        }
                        className="px-2.5 py-1 rounded-lg border border-slate-200 text-xs bg-white font-medium focus:outline-none focus:ring-1 focus:ring-brand-500 cursor-pointer"
                      >
                        <option value="USER">USER (Student / Public)</option>
                        <option value="VERIFIER">VERIFIER (Institutional)</option>
                        <option value="ADMIN">ADMIN (Full Privileges)</option>
                      </select>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-slate-400">
                    No registered user accounts found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default function UsersManagementPage() {
  return (
    <RouteGuard allowedRoles={['ADMIN']}>
      <UsersManagementContent />
    </RouteGuard>
  );
}
