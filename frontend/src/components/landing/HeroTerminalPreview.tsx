import { CheckCircle2, Lock, ShieldAlert, ShieldCheck } from 'lucide-react';
import { useSystemHealth } from '@/hooks/useDashboardData';

const BOUNDARY_ROWS = [
  { label: 'Execution Ceiling', detail: 'Hard-locked demo & paper simulation', tone: 'text-gov-positive' },
  { label: 'Risk Policy Engine', detail: 'Deterministic pre-trade gates 0–9', tone: 'text-accent-sky' },
  { label: 'Broker Credentials', detail: 'Isolated outside browser & AI agents', tone: 'text-gov-positive' },
];

const PREVIEW_CANDLES = [
  { x: 24, open: 62, close: 50, high: 45, low: 68 },
  { x: 46, open: 50, close: 56, high: 47, low: 60 },
  { x: 68, open: 56, close: 44, high: 40, low: 59 },
  { x: 90, open: 44, close: 38, high: 34, low: 48 },
  { x: 112, open: 38, close: 46, high: 36, low: 51 },
  { x: 134, open: 46, close: 40, high: 35, low: 49 },
  { x: 156, open: 40, close: 30, high: 26, low: 43 },
  { x: 178, open: 30, close: 34, high: 27, low: 39 },
  { x: 200, open: 34, close: 26, high: 22, low: 38 },
  { x: 222, open: 26, close: 32, high: 24, low: 36 },
  { x: 244, open: 32, close: 24, high: 19, low: 35 },
  { x: 266, open: 24, close: 28, high: 21, low: 33 },
  { x: 288, open: 28, close: 20, high: 16, low: 31 },
  { x: 310, open: 20, close: 24, high: 17, low: 29 },
  { x: 332, open: 24, close: 18, high: 14, low: 26 },
];

export function HeroTerminalPreview() {
  const health = useSystemHealth();
  const isOnline = Boolean(health.data);

  return (
    <div className="overflow-hidden rounded-xl border border-hairline bg-surface-1 shadow-2xl">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline bg-surface-2 px-4 py-2.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-fg-primary">
          <ShieldCheck className="h-4 w-4 text-gov-positive" aria-hidden="true" />
          FX Desk &amp; Risk Gate Preview
        </div>
        {isOnline && health.data ? (
          <span className="rounded border border-gov-positive/50 bg-gov-positive/14 px-2 py-0.5 text-[11px] font-bold text-gov-positive">
            CONTROL PLANE ONLINE · {health.data.execution_mode.toUpperCase()}
          </span>
        ) : (
          <span className="rounded border border-gov-warning/55 bg-gov-warning/12 px-2 py-0.5 text-[11px] font-bold text-gov-warning">
            DEMO DESK SPEC
          </span>
        )}
      </div>

      <div className="space-y-4 p-5">
        {/* Illustrative FX Desk Chart Layout (zero fabricated prices or P&L) */}
        <div className="rounded-md border border-hairline bg-canvas p-3">
          <div className="mb-2 flex items-center justify-between text-[11px]">
            <span className="font-semibold text-fg-primary">Desk Chart Layout</span>
            <span className="text-fg-muted">Live MT5 Bid OHLC in Console</span>
          </div>
          <svg
            viewBox="0 0 360 92"
            role="img"
            aria-label="Illustrative candlestick chart layout preview with moving average line"
            className="h-24 w-full"
          >
            <line x1="0" y1="23" x2="360" y2="23" stroke="var(--theme-surface-2)" strokeWidth="1" />
            <line x1="0" y1="46" x2="360" y2="46" stroke="var(--theme-surface-2)" strokeWidth="1" />
            <line x1="0" y1="69" x2="360" y2="69" stroke="var(--theme-surface-2)" strokeWidth="1" />
            <polyline
              fill="none"
              stroke="var(--theme-accent-sky)"
              strokeWidth="1.5"
              strokeOpacity="0.85"
              points="24,60 46,56 68,51 90,46 112,44 134,42 156,37 178,34 200,31 222,30 244,28 266,26 288,24 310,22 332,20"
            />
            {PREVIEW_CANDLES.map((c) => {
              const bull = c.close <= c.open;
              const color = bull ? 'var(--theme-market-bull)' : 'var(--theme-market-bear)';
              const bodyTop = Math.min(c.open, c.close);
              const bodyHeight = Math.max(2, Math.abs(c.close - c.open));
              return (
                <g key={c.x}>
                  <line x1={c.x} y1={c.high} x2={c.x} y2={c.low} stroke={color} strokeWidth="1.5" />
                  <rect
                    x={c.x - 5}
                    y={bodyTop}
                    width="10"
                    height={bodyHeight}
                    rx="1"
                    fill={color}
                  />
                </g>
              );
            })}
          </svg>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-md border border-hairline bg-canvas p-3">
            <p className="text-[11px] text-fg-muted">Broker Boundary</p>
            <p className="mt-1 flex items-center gap-1.5 text-sm font-bold text-gov-positive">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              6-Point DemoGuard
            </p>
          </div>
          <div className="rounded-md border border-hairline bg-canvas p-3">
            <p className="text-[11px] text-fg-muted">Emergency Control</p>
            <p className="mt-1 flex items-center gap-1.5 text-sm font-bold text-gov-negative">
              <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
              4-State Kill Switch
            </p>
          </div>
        </div>

        <div className="divide-y divide-hairline rounded-md border border-hairline bg-canvas">
          {BOUNDARY_ROWS.map((row) => (
            <div
              key={row.label}
              className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs"
            >
              <span className="font-medium text-fg-primary">{row.label}</span>
              <span className={`font-medium ${row.tone}`}>{row.detail}</span>
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between rounded-md border border-hairline bg-surface-2/65 px-3.5 py-2 text-[11px] text-fg-secondary">
          <span className="inline-flex items-center gap-1.5">
            <Lock className="h-3.5 w-3.5 text-accent-sky" aria-hidden="true" />
            No fabricated performance or P&amp;L metrics displayed
          </span>
          <span className="font-mono-num text-fg-muted">v0.1.0</span>
        </div>
      </div>
    </div>
  );
}
