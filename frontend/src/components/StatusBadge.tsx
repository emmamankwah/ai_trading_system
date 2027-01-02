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
    HEALTHY: { color: 'text-gov-positive', icon: <Circle className="h-2.5 w-2.5 fill-current" /> },
    DEGRADED: { color: 'text-gov-warning', icon: <AlertTriangle className="h-3 w-3" /> },
    DOWN: { color: 'text-gov-negative', icon: <X className="h-3 w-3" /> },
    UNKNOWN: { color: 'text-fg-muted', icon: <HelpCircle className="h-3 w-3" /> },
  };
  const cfg = map[level];
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-medium whitespace-nowrap ${cfg.color}`}>
      <span aria-hidden="true">{cfg.icon}</span>
      <span>{label}</span>
      {label !== level && <span className="sr-only"> ({level})</span>}
    </span>
  );
}

export function KillSwitchBadge({ state }: { state: KillSwitchState | 'UNKNOWN' }) {
  const map: Record<KillSwitchState | 'UNKNOWN', { label: string; cls: string; icon: React.ReactNode }> = {
    ARMED: {
      label: 'ARMED',
      cls: 'border-gov-positive/45 bg-gov-positive/12 text-gov-positive',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    HALT_NEW_ENTRIES: {
      label: 'HALT_NEW_ENTRIES',
      cls: 'border-gov-warning/55 bg-gov-warning/14 text-gov-warning',
      icon: <Pause className="h-3.5 w-3.5" />,
    },
    EMERGENCY_FLATTEN: {
      label: 'EMERGENCY_FLATTEN',
      cls: 'border-gov-negative/65 bg-kill-bg/25 text-kill-armed-fg',
      icon: <Square className="h-3.5 w-3.5 fill-current" />,
    },
    LOCKED_OUT: {
      label: 'LOCKED_OUT',
      cls: 'border-gov-negative/65 bg-kill-bg/25 text-kill-armed-fg',
      icon: <Lock className="h-3.5 w-3.5" />,
    },
    UNKNOWN: {
      label: 'UNKNOWN',
      cls: 'border-fg-muted/45 bg-fg-muted/12 text-fg-secondary',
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
      cls: 'text-accent-sky bg-accent-sky/12 border-accent-sky/35',
      icon: <Check className="h-3 w-3" />,
    },
    SUBMITTING: {
      label: 'Submitting',
      cls: 'text-accent-sky bg-accent-sky/12 border-accent-sky/35',
      icon: <RefreshCw className="h-3 w-3 animate-spin" />,
    },
    ACCEPTED_PENDING: {
      label: 'Accepted (pending)',
      cls: 'text-accent-sky bg-accent-sky/12 border-accent-sky/35',
      icon: <Clock className="h-3 w-3" />,
    },
    PARTIALLY_FILLED: {
      label: 'Partially filled',
      cls: 'text-gov-warning bg-gov-warning/12 border-gov-warning/35',
      icon: <AlertTriangle className="h-3 w-3" />,
    },
    FILLED: {
      label: 'Filled',
      cls: 'text-gov-positive bg-gov-positive/12 border-gov-positive/35',
      icon: <CheckCircle2 className="h-3 w-3" />,
    },
    GATEWAY_REJECTED: {
      label: 'Gateway rejected',
      cls: 'text-gov-negative bg-gov-negative/12 border-gov-negative/35',
      icon: <ShieldAlert className="h-3 w-3" />,
    },
    BROKER_REJECTED: {
      label: 'Broker rejected',
      cls: 'text-gov-negative bg-gov-negative/12 border-gov-negative/35',
      icon: <X className="h-3 w-3" />,
    },
    CANCELLED: {
      label: 'Cancelled',
      cls: 'text-fg-secondary bg-fg-muted/12 border-fg-muted/35',
      icon: <Ban className="h-3 w-3" />,
    },
    EXPIRED: {
      label: 'Expired',
      cls: 'text-fg-secondary bg-fg-muted/12 border-fg-muted/35',
      icon: <Hourglass className="h-3 w-3" />,
    },
    UNKNOWN_RECONCILING: {
      label: 'Reconciling — outcome unknown',
      cls: 'text-gov-warning bg-gov-warning/14 border-gov-warning/55 font-semibold',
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
    <span className="inline-flex items-center gap-1 rounded border border-fg-muted/45 bg-fg-muted/12 px-2 py-0.5 text-xs text-fg-secondary">
      <HelpCircle className="h-3 w-3" aria-hidden="true" />
      <span>Unrecognised status: {status}</span>
    </span>
  );
}
