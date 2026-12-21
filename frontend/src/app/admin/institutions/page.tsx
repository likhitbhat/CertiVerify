'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  Plus,
  Search,
  ShieldCheck,
  RefreshCw,
  X,
  Globe,
  Mail,
  MapPin,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';
import { apiRequest } from '@/lib/api';
import { useAuth } from '@/components/AuthProvider';
import { RouteGuard } from '@/components/RouteGuard';
import { Institution } from '@/types';

function InstitutionsManagementContent() {
  const { user } = useAuth();
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const isAdmin = user?.role === 'ADMIN';

  const [formData, setFormData] = useState({
    code: '',
    name: '',
    website: '',
    country: 'India',
    state: '',
    contact_email: '',
    is_verified: true,
  });

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const fetchInstitutions = useCallback(() => {
    setLoading(true);
    setError(null);
    apiRequest<Institution[]>(
      `/institutions?search=${encodeURIComponent(debouncedSearch)}`
    )
      .then((data) => {
        setInstitutions(data);
        setLoading(false);
      })
      .catch((err: unknown) => {
        setError(
          err instanceof Error ? err.message : 'Failed to load institutions.'
        );
        setLoading(false);
      });
  }, [debouncedSearch]);

  useEffect(() => {
    fetchInstitutions();
  }, [fetchInstitutions]);

  const handleAddInstitution = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await apiRequest('/institutions', {
        method: 'POST',
        body: JSON.stringify(formData),
      });
      setSuccess(`Institution ${formData.name} registered.`);
      setShowAddModal(false);
      setFormData({
        code: '',
        name: '',
        website: '',
        country: 'India',
        state: '',
        contact_email: '',
        is_verified: true,
      });
      fetchInstitutions();
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to register institution.'
      );
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Accredited Institution Management
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage participating universities, colleges, and authorized credential issuers
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2.5 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold text-xs shadow-sm transition flex items-center gap-2"
          >
            <Plus className="w-4 h-4" aria-hidden="true" />
            <span>Register New University</span>
          </button>
        )}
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

      {success && (
        <div
          role="status"
          className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center gap-2 text-xs text-emerald-800"
        >
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{success}</span>
        </div>
      )}

      {/* Search Bar */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
        <div className="relative w-full max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" aria-hidden="true" />
          <input
            type="text"
            aria-label="Search universities by name or code"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search universities by name or code..."
            className="w-full pl-9 pr-4 py-2 rounded-xl border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        <button
          type="button"
          onClick={fetchInstitutions}
          aria-label="Refresh institutions"
          className="p-2 text-slate-400 hover:text-slate-600"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
        </button>
      </div>

      {/* Institutions Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {loading ? (
          <div className="col-span-full py-16 text-center text-slate-400 text-xs">
            <div className="w-6 h-6 border-2 border-brand-600/30 border-t-brand-600 rounded-full animate-spin mx-auto mb-2" />
            <span>Loading registered universities...</span>
          </div>
        ) : institutions.length > 0 ? (
          institutions.map((inst) => (
            <div
              key={inst.id}
              className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4 hover:border-brand-300 transition-all flex flex-col justify-between"
            >
              <div className="space-y-3">
                <div className="flex justify-between items-start gap-2">
                  <span className="font-mono text-xs font-bold px-2.5 py-1 rounded bg-brand-50 text-brand-800 border border-brand-200">
                    {inst.code}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                    <ShieldCheck className="w-3 h-3" aria-hidden="true" /> Accredited Node
                  </span>
                </div>

                <h2 className="text-base font-bold text-slate-900 leading-snug">
                  {inst.name}
                </h2>

                <div className="space-y-1.5 text-xs text-slate-500">
                  <div className="flex items-center gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" aria-hidden="true" />
                    <span>
                      {inst.state ? `${inst.state}, ` : ''}
                      {inst.country}
                    </span>
                  </div>
                  {inst.website &&
                    (inst.website.startsWith('https://') ||
                      inst.website.startsWith('http://')) && (
                      <div className="flex items-center gap-1.5 truncate">
                        <Globe className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" aria-hidden="true" />
                        <a
                          href={inst.website}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-brand-700 hover:underline truncate"
                        >
                          {inst.website}
                        </a>
                      </div>
                    )}
                  {inst.contact_email && (
                    <div className="flex items-center gap-1.5">
                      <Mail className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" aria-hidden="true" />
                      <span>{inst.contact_email}</span>
                    </div>
                  )}
                </div>
              </div>

              <div className="pt-4 border-t border-slate-100 flex justify-between items-center text-[11px] text-slate-400">
                <span>Node ID #{inst.id}</span>
                <span>Active Issuer</span>
              </div>
            </div>
          ))
        ) : (
          <div className="col-span-full py-16 text-center text-slate-400 text-xs">
            No institutions match your query.
          </div>
        )}
      </div>

      {/* Add Institution Modal */}
      {showAddModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="add-inst-title"
          className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <h2 id="add-inst-title" className="text-base font-bold text-slate-900">
                Register Consortium University
              </h2>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                aria-label="Close modal"
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAddInstitution} className="space-y-3.5 text-xs">
              <div className="grid grid-cols-3 gap-3">
                <div className="col-span-1">
                  <label htmlFor="inst-code" className="block font-semibold text-slate-700 mb-1">
                    Inst Code *
                  </label>
                  <input
                    id="inst-code"
                    type="text"
                    required
                    value={formData.code}
                    onChange={(e) => setFormData({ ...formData, code: e.target.value })}
                    placeholder="MIT-USA"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono uppercase"
                  />
                </div>
                <div className="col-span-2">
                  <label htmlFor="inst-name" className="block font-semibold text-slate-700 mb-1">
                    Institution Full Name *
                  </label>
                  <input
                    id="inst-name"
                    type="text"
                    required
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="Massachusetts Institute of Technology"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="inst-country" className="block font-semibold text-slate-700 mb-1">
                    Country *
                  </label>
                  <input
                    id="inst-country"
                    type="text"
                    required
                    value={formData.country}
                    onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                </div>
                <div>
                  <label htmlFor="inst-state" className="block font-semibold text-slate-700 mb-1">
                    State / Province
                  </label>
                  <input
                    id="inst-state"
                    type="text"
                    value={formData.state}
                    onChange={(e) => setFormData({ ...formData, state: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="inst-website" className="block font-semibold text-slate-700 mb-1">
                    Official Website
                  </label>
                  <input
                    id="inst-website"
                    type="url"
                    value={formData.website}
                    onChange={(e) => setFormData({ ...formData, website: e.target.value })}
                    placeholder="https://mit.edu"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                </div>
                <div>
                  <label htmlFor="inst-email" className="block font-semibold text-slate-700 mb-1">
                    Registrar Contact Email
                  </label>
                  <input
                    id="inst-email"
                    type="email"
                    value={formData.contact_email}
                    onChange={(e) =>
                      setFormData({ ...formData, contact_email: e.target.value })
                    }
                    placeholder="registrar@mit.edu"
                    className="w-full px-3 py-2 rounded-xl border border-slate-200"
                  />
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-brand-800 hover:bg-brand-900 text-white font-semibold shadow-sm"
                >
                  Save Institution
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default function InstitutionsManagementPage() {
  return (
    <RouteGuard allowedRoles={['ADMIN']}>
      <InstitutionsManagementContent />
    </RouteGuard>
  );
}
