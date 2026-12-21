import React from 'react';
import { CheckStatus } from '@/types';
import { Check, AlertCircle, AlertTriangle, MinusCircle } from 'lucide-react';

interface CheckStatusBadgeProps {
  status: CheckStatus;
}

export const CheckStatusBadge: React.FC<CheckStatusBadgeProps> = ({ status }) => {
  const configs = {
    PASS: {
      bg: 'bg-emerald-100 text-emerald-800 border-emerald-300',
      icon: Check,
      text: 'PASS',
    },
    FAIL: {
      bg: 'bg-rose-100 text-rose-800 border-rose-300',
      icon: AlertCircle,
      text: 'FAIL',
    },
    WARNING: {
      bg: 'bg-amber-100 text-amber-800 border-amber-300',
      icon: AlertTriangle,
      text: 'WARNING',
    },
    INCONCLUSIVE: {
      bg: 'bg-slate-100 text-slate-700 border-slate-300',
      icon: MinusCircle,
      text: 'INCONCLUSIVE',
    },
  };

  const config = configs[status] || configs.INCONCLUSIVE;
  const Icon = config.icon;

  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded text-xs font-semibold border ${config.bg}`}>
      <Icon className="w-3 h-3" />
      <span>{config.text}</span>
    </span>
  );
};

