import {
  AlertTriangle,
  Ban,
  Check,
  CheckCircle2,
  Circle,
  Clock,
  HelpCircle,
  Hourglass,
  Lock,
  Pause,
  RefreshCw,
  ShieldAlert,
  Square,
  X,
} from 'lucide-react';
import type { HealthLevel, KillSwitchState, OrderStatus } from '@/types/domain';

export function HealthBadge({ level, label }: { level: HealthLevel; label: string }) {
  const map: Record<HealthLevel, { color: string; icon: React.ReactNode }> = {
    HEALTHY: { color: 'text-[#3FB950]', icon: <Circle className="h-2.5 w-2.5 fill-current" /> },
    DEGRADED: { color: 'text-[#D29922]', icon: <AlertTriangle className="h-3 w-3" /> },
    DOWN: { color: 'text-[#F85149]', icon: <X className="h-3 w-3" /> },
    UNKNOWN: { color: 'text-[#7D8A99]', icon: <HelpCircle className="h-3 w-3" /> },
  };
  const cfg = map[level];
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-medium ${cfg.color}`}>
      <span aria-hidden="true">{cfg.icon}</span>
      <span>{label}</span>
    </span>
  );
}

export function KillSwitchBadge({ state }: { state: KillSwitchState | 'UNKNOWN' }) {
  const map: Record<KillSwitchState | 'UNKNOWN', { label: string; cls: string; icon: React.ReactNode }> = {
    ARMED: {
      label: 'ARMED',
      cls: 'border-[#3FB950]/40 bg-[#3FB950]/10 text-[#3FB950]',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    HALT_NEW_ENTRIES: {
      label: 'HALT_NEW_ENTRIES',
      cls: 'border-[#D29922]/50 bg-[#D29922]/15 text-[#D29922]',
      icon: <Pause className="h-3.5 w-3.5" />,
    },
    EMERGENCY_FLATTEN: {
      label: 'EMERGENCY_FLATTEN',
      cls: 'border-[#F85149]/60 bg-[#B62324]/25 text-[#F85149]',
      icon: <Square className="h-3.5 w-3.5 fill-current" />,
    },
    LOCKED_OUT: {
      label: 'LOCKED_OUT',
      cls: 'border-[#F85149]/60 bg-[#B62324]/25 text-[#F85149]',
      icon: <Lock className="h-3.5 w-3.5" />,
    },
    UNKNOWN: {
      label: 'UNKNOWN',
      cls: 'border-[#7D8A99]/50 bg-[#7D8A99]/15 text-[#9AA7B4]',
      icon: <HelpCircle className="h-3.5 w-3.5" />,
    },
  };
  const cfg = map[state];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-semibold ${cfg.cls}`}
    >
      <span aria-hidden="true">{cfg.icon}</span>
      <span>{cfg.label}</span>
    </span>
  );
}

export function OrderStatusBadge({ status }: { status: OrderStatus | string }) {
  const map: Record<OrderStatus, { label: string; cls: string; icon: React.ReactNode }> = {
    RISK_APPROVED: {
      label: 'Risk approved',
      cls: 'text-[#58A6FF] bg-[#58A6FF]/10 border-[#58A6FF]/30',
      icon: <Check className="h-3 w-3" />,
    },
    SUBMITTING: {
      label: 'Submitting',
      cls: 'text-[#58A6FF] bg-[#58A6FF]/10 border-[#58A6FF]/30',
      icon: <RefreshCw className="h-3 w-3 animate-spin" />,
    },
    ACCEPTED_PENDING: {
      label: 'Accepted (pending)',
      cls: 'text-[#58A6FF] bg-[#58A6FF]/10 border-[#58A6FF]/30',
      icon: <Clock className="h-3 w-3" />,
    },
    PARTIALLY_FILLED: {
      label: 'Partially filled',
      cls: 'text-[#D29922] bg-[#D29922]/10 border-[#D29922]/30',
      icon: <AlertTriangle className="h-3 w-3" />,
    },
    FILLED: {
      label: 'Filled',
      cls: 'text-[#3FB950] bg-[#3FB950]/10 border-[#3FB950]/30',
      icon: <CheckCircle2 className="h-3 w-3" />,
    },
    GATEWAY_REJECTED: {
      label: 'Gateway rejected',
      cls: 'text-[#F85149] bg-[#F85149]/10 border-[#F85149]/30',
      icon: <ShieldAlert className="h-3 w-3" />,
    },
    BROKER_REJECTED: {
      label: 'Broker rejected',
      cls: 'text-[#F85149] bg-[#F85149]/10 border-[#F85149]/30',
      icon: <X className="h-3 w-3" />,
    },
    CANCELLED: {
      label: 'Cancelled',
      cls: 'text-[#9AA7B4] bg-[#7D8A99]/10 border-[#7D8A99]/30',
      icon: <Ban className="h-3 w-3" />,
    },
    EXPIRED: {
      label: 'Expired',
      cls: 'text-[#9AA7B4] bg-[#7D8A99]/10 border-[#7D8A99]/30',
      icon: <Hourglass className="h-3 w-3" />,
    },
    UNKNOWN_RECONCILING: {
      label: 'Reconciling — outcome unknown',
      cls: 'text-[#D29922] bg-[#D29922]/15 border-[#D29922]/50 font-semibold',
      icon: <RefreshCw className="h-3 w-3" />,
    },
  };

  if (status in map) {
    const cfg = map[status as OrderStatus];
    return (
      <span
        className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs ${cfg.cls}`}
      >
        <span aria-hidden="true">{cfg.icon}</span>
        <span>{cfg.label}</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded border border-[#7D8A99]/40 bg-[#7D8A99]/10 px-2 py-0.5 text-xs text-[#9AA7B4]">
      <HelpCircle className="h-3 w-3" aria-hidden="true" />
      <span>Unrecognised status: {status}</span>
    </span>
  );
}
