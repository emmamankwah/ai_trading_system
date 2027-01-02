import { Check, Minus, X } from 'lucide-react';
import { formatUtcShort, formatUtcTime, pipDistance, toChartNumber } from '@/lib/decimal';
import type {
  Instrument,
  PriceTick,
  SessionState,
  TechnicalAnalysisView,
  Timeframe,
} from '@/types/domain';

interface Props {
  symbol: string;
  timeframe: Timeframe;
  instrument?: Instrument;
  liveTick?: PriceTick;
  analysis?: TechnicalAnalysisView;
  session?: SessionState;
  onClose?: () => void;
}

function computeBiasPercent(analysis?: TechnicalAnalysisView): {
  pct: number;
  label: string;
  colorClass: string;
} {
  if (!analysis || analysis.status !== 'ok') {
    return { pct: 50, label: 'INSUFFICIENT DATA', colorClass: 'text-fg-muted' };
  }
  const t = (analysis.trend ?? '').toLowerCase();
  const s = (analysis.trend_strength ?? '').toLowerCase();
  const list = analysis.checklist ?? [];
  const scored = list.filter((i) => i.passed !== null);
  const ratio = scored.length > 0 ? scored.filter((i) => i.passed).length / scored.length : 0.5;

  if (t.includes('bull') || t.includes('up')) {
    const base = s.includes('strong') ? 76 : 64;
    return {
      pct: Math.round(Math.min(96, base * 0.7 + ratio * 100 * 0.3)),
      label: s.includes('strong') ? 'STRONG BULLISH' : 'BULLISH BIAS',
      colorClass: 'text-market-bull',
    };
  }
  if (t.includes('bear') || t.includes('down')) {
    const base = s.includes('strong') ? 24 : 36;
    return {
      pct: Math.round(Math.max(4, base * 0.7 + ratio * 100 * 0.3)),
      label: s.includes('strong') ? 'STRONG BEARISH' : 'BEARISH BIAS',
      colorClass: 'text-market-bear',
    };
  }
  return {
    pct: Math.round(40 + ratio * 20),
    label: 'NEUTRAL / SIDEWAYS',
    colorClass: 'text-gov-warning',
  };
}

/**
 * Right-hand Technical Desk rail showing server-computed bias, checklist, S/R pip distance,
 * and session/blackout status.
 */
export function TechnicalDeskRail({
  symbol,
  timeframe,
  instrument,
  liveTick,
  analysis,
  session,
  onClose,
}: Props) {
  const bias = computeBiasPercent(analysis);
  const zones = analysis?.sr_zones ?? [];

  return (
    <aside className="flex h-full w-full shrink-0 flex-col border-l border-hairline bg-surface-1 xl:w-72">
      <div className="flex h-9 shrink-0 items-center justify-between border-b border-hairline px-3">
        <span className="text-[11px] font-semibold tracking-wider text-fg-secondary">
          TECHNICAL DESK
        </span>
        <div className="flex items-center gap-2">
          <span className="font-mono-num text-[11px] text-accent-sky">
            {symbol} · {timeframe}
          </span>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close technical desk"
              className="rounded p-0.5 text-fg-secondary hover:bg-surface-2 hover:text-fg-primary"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          )}
        </div>
      </div>

      <div className="flex-1 divide-y divide-hairline/70 overflow-y-auto text-xs">
        {/* Market Bias Gauge */}
        <div className="p-3">
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wide text-fg-muted">
              Market Bias
            </span>
            <span className={`text-[11px] font-bold ${bias.colorClass}`}>{bias.label}</span>
          </div>
          <div className="relative h-2 w-full overflow-hidden rounded-full bg-gradient-to-r from-market-bear/60 via-gov-warning/50 to-market-bull/60">
            <div
              className="absolute top-0 h-full w-1 rounded bg-fg-primary shadow"
              style={{ left: `calc(${bias.pct}% - 2px)` }}
            />
          </div>
          <div className="mt-1 flex justify-between text-[11px] text-fg-muted">
            <span>BEAR</span>
            <span>NEUTRAL</span>
            <span>BULL</span>
          </div>

          {analysis && analysis.status === 'ok' ? (
            <div className="mt-2.5 grid grid-cols-2 gap-1.5 text-[11px]">
              <RegimeCell label="Trend" value={analysis.trend ?? '—'} />
              <RegimeCell label="Strength" value={analysis.trend_strength ?? '—'} />
              <RegimeCell label="Volatility" value={analysis.volatility_class ?? '—'} />
              <RegimeCell label="Condition" value={analysis.market_condition ?? '—'} />
            </div>
          ) : (
            <p className="mt-2 text-[11px] text-fg-muted">
              {analysis
                ? `Need ${analysis.bars_required} bars (${analysis.bars_available} loaded)`
                : 'Awaiting completed bars...'}
            </p>
          )}
        </div>

        {/* Deterministic Checklist */}
        {analysis && analysis.status === 'ok' && (
          <div className="p-3">
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-fg-muted">
              Technical Checklist
            </div>
            <ul className="space-y-1.5">
              {(analysis.checklist ?? []).map((item) => (
                <li key={item.key} className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="truncate text-fg-secondary">{item.label}</span>
                  <span className="inline-flex shrink-0 items-center">
                    {item.passed === true ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-gov-positive" aria-hidden="true" />
                        <span className="sr-only">Passed</span>
                      </>
                    ) : item.passed === false ? (
                      <>
                        <X className="h-3.5 w-3.5 text-gov-negative" aria-hidden="true" />
                        <span className="sr-only">Failed</span>
                      </>
                    ) : (
                      <>
                        <Minus className="h-3.5 w-3.5 text-fg-muted" aria-hidden="true" />
                        <span className="sr-only">Not applicable</span>
                      </>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Key S/R Levels with pip distance from live Bid */}
        <div className="p-3">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-fg-muted">
            Key S/R Levels
          </div>
          {zones.length === 0 ? (
            <p className="text-[11px] text-fg-muted">No confirmed S/R zones yet</p>
          ) : (
            <div className="space-y-1.5">
              {zones.slice(0, 6).map((z, idx) => {
                const isSupport = z.zone_type === 'support';
                const midNum = (toChartNumber(z.zone_low) + toChartNumber(z.zone_high)) / 2;
                const midStr = midNum.toFixed(instrument?.price_digits ?? 5);
                const dist = pipDistance(midStr, liveTick?.bid, instrument?.pip_size);
                return (
                  <div
                    key={`${z.zone_type}-${z.zone_low}-${idx}`}
                    className="rounded border border-hairline bg-canvas px-2 py-1.5"
                  >
                    <div className="flex items-center justify-between text-[11px]">
                      <span
                        className={`font-semibold uppercase ${
                          isSupport ? 'text-market-bull' : 'text-market-bear'
                        }`}
                      >
                        {isSupport ? 'S' : 'R'} · {z.touches}x
                      </span>
                      <span className="font-mono-num text-fg-primary">{midStr}</span>
                      <span className="font-mono-num text-[11px] text-fg-secondary">
                        {dist === '—' ? '—' : `${dist}p`}
                      </span>
                    </div>
                    <div className="mt-1 h-1 w-full overflow-hidden rounded bg-surface-2">
                      <div
                        className={`h-full ${isSupport ? 'bg-market-bull/75' : 'bg-market-bear/75'}`}
                        style={{ width: `${Math.min(100, Math.round(z.strength * 100))}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Session & Blackout Status */}
        <div className="p-3">
          <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-fg-muted">
            Session &amp; Blackout
          </div>
          {session ? (
            <div className="space-y-1.5 text-[11px]">
              <div className="flex flex-wrap gap-1">
                {session.active_sessions.length > 0 ? (
                  session.active_sessions.map((s) => (
                    <span
                      key={s}
                      className="rounded bg-surface-2 px-1.5 py-0.5 text-[11px] font-medium text-accent-sky"
                    >
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-fg-muted">Off-hours</span>
                )}
                <span className="rounded bg-canvas px-1.5 py-0.5 font-mono-num text-[11px] text-fg-secondary">
                  {session.stale_regime}
                </span>
              </div>
              {session.active_blackout ? (
                <div className="rounded border border-gov-warning/55 bg-gov-warning/12 px-2 py-1 text-[11px] text-gov-warning">
                  {session.active_blackout.label} (until{' '}
                  {formatUtcTime(session.active_blackout.ends_at_utc)} UTC)
                </div>
              ) : session.next_blackout ? (
                <div className="text-[11px] text-fg-secondary">
                  Next: {session.next_blackout.label} at{' '}
                  {formatUtcShort(session.next_blackout.starts_at_utc)} UTC
                </div>
              ) : (
                <div className="text-[11px] text-gov-positive">No active blackout</div>
              )}
            </div>
          ) : (
            <p className="text-[11px] text-fg-muted">Loading session...</p>
          )}
        </div>
      </div>
    </aside>
  );
}

function RegimeCell({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-hairline bg-canvas px-2 py-1">
      <div className="text-[11px] uppercase text-fg-muted">{label}</div>
      <div className="truncate font-semibold text-fg-primary">{value}</div>
    </div>
  );
}
