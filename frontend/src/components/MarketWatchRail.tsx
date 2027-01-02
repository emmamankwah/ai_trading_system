import { compareDecimal, splitFxQuote } from '@/lib/decimal';
import { QueryPanelState } from '@/components/StatePanel';
import type { DecimalString, Instrument, PriceTick } from '@/types/domain';

interface Props {
  instruments: Instrument[];
  snapshotPrices: PriceTick[];
  liveTicks: Record<string, PriceTick & { prevBid?: DecimalString }>;
  selectedSymbol: string;
  onSelectSymbol: (symbol: string) => void;
  wsOpen: boolean;
  isLoading?: boolean;
  error?: unknown;
  onRetry?: () => void;
}

/**
 * Institutional FX Market Watch rail (read-only quotes — zero order execution controls).
 */
export function MarketWatchRail({
  instruments,
  snapshotPrices,
  liveTicks,
  selectedSymbol,
  onSelectSymbol,
  wsOpen,
  isLoading = false,
  error,
  onRetry,
}: Props) {
  return (
    <aside className="flex h-full w-full shrink-0 flex-col border-r border-hairline bg-surface-1 lg:w-64">
      <div className="flex h-9 shrink-0 items-center justify-between border-b border-hairline px-3">
        <span className="text-[11px] font-semibold tracking-wider text-fg-secondary">
          MARKET WATCH
        </span>
        <span
          className={`inline-flex items-center gap-1.5 text-[11px] font-medium ${
            wsOpen ? 'text-gov-positive' : 'text-fg-secondary'
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${wsOpen ? 'bg-gov-positive' : 'bg-fg-muted'}`}
            aria-hidden="true"
          />
          {wsOpen ? 'LIVE' : 'POLL'}
        </span>
      </div>

      <div className="flex-1 divide-y divide-hairline/70 overflow-y-auto">
        {isLoading ? (
          <div className="space-y-2 p-3" aria-busy="true" aria-label="Loading market pairs">
            {Array.from({ length: 6 }, (_, idx) => (
              <div
                key={idx}
                className="h-14 animate-pulse rounded border border-hairline bg-surface-2/70"
              />
            ))}
          </div>
        ) : error ? (
          <div className="p-3">
            <QueryPanelState
              isLoading={false}
              error={error}
              onRetry={onRetry}
              title="Market Watch"
            />
          </div>
        ) : instruments.length === 0 ? (
          <div className="p-4 text-xs text-fg-muted">
            No active FX pairs configured on the feed yet.
          </div>
        ) : (
          instruments.map((inst) => {
            const live = liveTicks[inst.symbol];
            const snap = snapshotPrices.find((p) => p.symbol === inst.symbol);
            const tick = live ?? snap;
            const dir =
              live?.prevBid && live.bid ? compareDecimal(live.bid, live.prevBid) : 0;
            const isSelected = inst.symbol === selectedSymbol;
            const bidParts = splitFxQuote(tick?.bid, inst.price_digits);
            const askParts = splitFxQuote(tick?.ask, inst.price_digits);
            const dirColor =
              dir > 0 ? 'text-market-bull' : dir < 0 ? 'text-market-bear' : 'text-fg-primary';

            return (
              <button
                key={inst.symbol}
                type="button"
                aria-pressed={isSelected}
                onClick={() => onSelectSymbol(inst.symbol)}
                className={`block w-full px-3 py-2.5 text-left transition-colors ${
                  isSelected
                    ? 'border-l-2 border-l-accent-sky bg-surface-2'
                    : 'border-l-2 border-l-transparent hover:bg-surface-2/55'
                }`}
              >
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-xs font-bold tracking-tight text-fg-primary">
                    {inst.display_symbol}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <span className={`text-[11px] font-semibold ${dirColor}`} aria-hidden="true">
                      {dir > 0 ? '▲' : dir < 0 ? '▼' : '—'}
                    </span>
                    <span className="rounded bg-canvas px-1.5 py-0.5 font-mono-num text-[11px] text-fg-secondary">
                      {tick ? `${tick.spread_pips}p` : '—'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-1.5">
                  <div className="rounded border border-hairline bg-canvas px-2 py-1">
                    <div className="text-[11px] uppercase tracking-wide text-fg-muted">Bid</div>
                    <div className={`mt-0.5 font-mono-num leading-none ${dirColor}`}>
                      {bidParts ? (
                        <>
                          <span className="text-[11px] opacity-80">{bidParts.big}</span>
                          <span className="text-[15px] font-bold">{bidParts.pips}</span>
                          {bidParts.pipette && (
                            <sup className="ml-0.5 text-[11px] font-semibold">{bidParts.pipette}</sup>
                          )}
                        </>
                      ) : (
                        <span className="text-xs text-fg-muted">—</span>
                      )}
                    </div>
                  </div>

                  <div className="rounded border border-hairline bg-canvas px-2 py-1">
                    <div className="text-[11px] uppercase tracking-wide text-fg-muted">Ask</div>
                    <div className="mt-0.5 font-mono-num leading-none text-fg-primary">
                      {askParts ? (
                        <>
                          <span className="text-[11px] opacity-80">{askParts.big}</span>
                          <span className="text-[15px] font-bold">{askParts.pips}</span>
                          {askParts.pipette && (
                            <sup className="ml-0.5 text-[11px] font-semibold">{askParts.pipette}</sup>
                          )}
                        </>
                      ) : (
                        <span className="text-xs text-fg-muted">—</span>
                      )}
                    </div>
                  </div>
                </div>
              </button>
            );
          })
        )}
      </div>

      <div className="shrink-0 border-t border-hairline px-3 py-2 text-[11px] text-fg-muted">
        Read-only quotes · Demo MT5 feed
      </div>
    </aside>
  );
}
