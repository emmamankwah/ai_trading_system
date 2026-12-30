import { compareDecimal, splitFxQuote } from '@/lib/decimal';
import type { DecimalString, Instrument, PriceTick } from '@/types/domain';

interface Props {
  instruments: Instrument[];
  snapshotPrices: PriceTick[];
  liveTicks: Record<string, PriceTick & { prevBid?: DecimalString }>;
  selectedSymbol: string;
  onSelectSymbol: (symbol: string) => void;
  wsOpen: boolean;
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
}: Props) {
  return (
    <aside className="flex h-full w-full shrink-0 flex-col border-r border-[#2A3444] bg-[#0E141C] lg:w-64">
      <div className="flex h-9 items-center justify-between border-b border-[#2A3444] px-3">
        <span className="text-[11px] font-semibold tracking-wider text-[#9AA7B4]">
          MARKET WATCH
        </span>
        <span
          className={`inline-flex items-center gap-1 text-[10px] font-medium ${
            wsOpen ? 'text-[#3FB950]' : 'text-[#9AA7B4]'
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${wsOpen ? 'bg-[#3FB950]' : 'bg-[#7D8A99]'}`}
          />
          {wsOpen ? 'LIVE' : 'POLL'}
        </span>
      </div>

      <div className="flex-1 divide-y divide-[#1D2633] overflow-y-auto">
        {instruments.map((inst) => {
          const live = liveTicks[inst.symbol];
          const snap = snapshotPrices.find((p) => p.symbol === inst.symbol);
          const tick = live ?? snap;
          const dir =
            live?.prevBid && live.bid ? compareDecimal(live.bid, live.prevBid) : 0;
          const isSelected = inst.symbol === selectedSymbol;
          const bidParts = splitFxQuote(tick?.bid, inst.price_digits);
          const askParts = splitFxQuote(tick?.ask, inst.price_digits);
          const dirColor =
            dir > 0 ? 'text-[#26A69A]' : dir < 0 ? 'text-[#EF5350]' : 'text-[#E6EDF3]';

          return (
            <button
              key={inst.symbol}
              type="button"
              onClick={() => onSelectSymbol(inst.symbol)}
              className={`block w-full px-3 py-2.5 text-left transition-colors ${
                isSelected
                  ? 'border-l-2 border-l-[#58A6FF] bg-[#161F2C]'
                  : 'border-l-2 border-l-transparent hover:bg-[#131B26]'
              }`}
            >
              <div className="mb-1.5 flex items-center justify-between">
                <span className="text-xs font-bold tracking-tight text-[#E6EDF3]">
                  {inst.display_symbol}
                </span>
                <div className="flex items-center gap-1.5">
                  <span className={`text-[10px] font-semibold ${dirColor}`}>
                    {dir > 0 ? '▲' : dir < 0 ? '▼' : '—'}
                  </span>
                  <span className="rounded bg-[#1D2633] px-1.5 py-0.5 font-mono-num text-[10px] text-[#9AA7B4]">
                    {tick ? `${tick.spread_pips}p` : '—'}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-1.5">
                <div className="rounded border border-[#1E2937] bg-[#0B0F14] px-2 py-1">
                  <div className="text-[9px] uppercase tracking-wide text-[#7D8A99]">Bid</div>
                  <div className={`font-mono-num leading-none ${dirColor}`}>
                    {bidParts ? (
                      <>
                        <span className="text-[11px] opacity-80">{bidParts.big}</span>
                        <span className="text-[15px] font-bold">{bidParts.pips}</span>
                        {bidParts.pipette && (
                          <sup className="ml-0.5 text-[10px] font-semibold">{bidParts.pipette}</sup>
                        )}
                      </>
                    ) : (
                      <span className="text-xs text-[#7D8A99]">—</span>
                    )}
                  </div>
                </div>

                <div className="rounded border border-[#1E2937] bg-[#0B0F14] px-2 py-1">
                  <div className="text-[9px] uppercase tracking-wide text-[#7D8A99]">Ask</div>
                  <div className="font-mono-num leading-none text-[#E6EDF3]">
                    {askParts ? (
                      <>
                        <span className="text-[11px] opacity-80">{askParts.big}</span>
                        <span className="text-[15px] font-bold">{askParts.pips}</span>
                        {askParts.pipette && (
                          <sup className="ml-0.5 text-[10px] font-semibold">{askParts.pipette}</sup>
                        )}
                      </>
                    ) : (
                      <span className="text-xs text-[#7D8A99]">—</span>
                    )}
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      <div className="border-t border-[#2A3444] px-3 py-2 text-[10px] text-[#7D8A99]">
        Read-only quotes · Demo MT5 feed
      </div>
    </aside>
  );
}
