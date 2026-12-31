import { CheckCircle2, Lock, ShieldAlert, ShieldCheck } from 'lucide-react';
import { useSystemHealth } from '@/hooks/useDashboardData';

const CONTROL_GATES = [
  { gate: 'EXEC_CEILING', status: 'HARD-LOCKED DEMO', tone: 'text-[#3FB950]' },
  { gate: 'LIVE_TRADING_FLAG', status: 'false (IMMUTABLE)', tone: 'text-[#3FB950]' },
  { gate: 'RISK_ENGINE', status: 'DETERMINISTIC GATE', tone: 'text-[#58A6FF]' },
  { gate: 'KILL_SWITCH_BOOT', status: 'LOCKED_OUT DEFAULT', tone: 'text-[#D29922]' },
  { gate: 'AGENT_BROKER_CREDS', status: 'ZERO ACCESS', tone: 'text-[#3FB950]' },
  { gate: 'AUDIT_CHAIN', status: 'SHA-256 LINKED', tone: 'text-[#58A6FF]' },
];

export function HeroTerminalPreview() {
  const health = useSystemHealth();
  const isOnline = Boolean(health.data);

  return (
    <div className="rounded-xl border border-[#2A3444] bg-[#121821] shadow-2xl">
      <div className="flex items-center justify-between border-b border-[#2A3444] bg-[#1A2230] px-4 py-2.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-[#E6EDF3]">
          <ShieldCheck className="h-4 w-4 text-[#3FB950]" aria-hidden="true" />
          Control-Plane Safety Snapshot
        </div>
        {isOnline && health.data ? (
          <span className="rounded border border-[#3FB950]/50 bg-[#3FB950]/15 px-2 py-0.5 text-[10px] font-bold text-[#3FB950]">
            CONTROL PLANE ONLINE · {health.data.execution_mode.toUpperCase()}
          </span>
        ) : (
          <span className="rounded border border-[#F2C94C]/50 bg-[#F2C94C]/15 px-2 py-0.5 text-[10px] font-bold text-[#F2C94C]">
            ARCHITECTURE SPEC
          </span>
        )}
      </div>

      <div className="space-y-4 p-5">
        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-md border border-[#2A3444] bg-[#0B0F14] p-3">
            <p className="text-[11px] text-[#7D8A99]">Broker Boundary</p>
            <p className="mt-1 flex items-center gap-1.5 text-sm font-bold text-[#3FB950]">
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              6-Point DemoGuard
            </p>
          </div>
          <div className="rounded-md border border-[#2A3444] bg-[#0B0F14] p-3">
            <p className="text-[11px] text-[#7D8A99]">Emergency Control</p>
            <p className="mt-1 flex items-center gap-1.5 text-sm font-bold text-[#F85149]">
              <ShieldAlert className="h-4 w-4" aria-hidden="true" />
              4-State Kill Switch
            </p>
          </div>
        </div>

        <div className="divide-y divide-[#2A3444] rounded-md border border-[#2A3444] bg-[#0B0F14]">
          {CONTROL_GATES.map((row) => (
            <div key={row.gate} className="flex items-center justify-between px-3.5 py-2.5 text-xs">
              <span className="font-mono-num text-[#9AA7B4]">{row.gate}</span>
              <span className={`font-mono-num font-semibold ${row.tone}`}>{row.status}</span>
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between rounded-md border border-[#2A3444] bg-[#1A2230]/60 px-3.5 py-2 text-[11px] text-[#9AA7B4]">
          <span className="inline-flex items-center gap-1.5">
            <Lock className="h-3.5 w-3.5 text-[#58A6FF]" aria-hidden="true" />
            No fabricated performance or P&amp;L metrics displayed
          </span>
          <span className="font-mono-num text-[#7D8A99]">v0.1.0</span>
        </div>
      </div>
    </div>
  );
}
