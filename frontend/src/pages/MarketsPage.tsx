import { useState } from 'react';
import { Columns2, Maximize2, Minimize2, PanelRight } from 'lucide-react';
import { CandlestickChart, type IndicatorConfig } from '@/components/CandlestickChart';
import { MarketWatchRail } from '@/components/MarketWatchRail';
import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { TechnicalDeskRail } from '@/components/TechnicalDeskRail';
import { TerminalBottomDrawer } from '@/components/TerminalBottomDrawer';
import {
  useMarketAnalysis,
  useMarketCandles,
  useMarketPairs,
  useMarketPrices,
  useMarketSession,
} from '@/hooks/useDashboardData';
import { splitFxQuote } from '@/lib/decimal';
import { higherTimeframe } from '@/lib/indicators';
import { useAppStore } from '@/stores/appStore';
import type { Timeframe } from '@/types/domain';

const TIMEFRAMES: Timeframe[] = ['M1', 'M5', 'M15', 'H1', 'H4', 'D1'];

const INDICATOR_TOGGLES: { key: keyof IndicatorConfig; label: string }[] = [
  { key: 'ema20', label: 'EMA20' },
  { key: 'ema50', label: 'EMA50' },
  { key: 'ema200', label: 'EMA200' },
  { key: 'bollinger', label: 'BB' },
  { key: 'volume', label: 'Vol' },
  { key: 'srZones', label: 'S/R' },
  { key: 'rsi', label: 'RSI' },
  { key: 'macd', label: 'MACD' },
];

const DEFAULT_INDICATORS: IndicatorConfig = {
  ema20: true,
  ema50: true,
  ema200: false,
  bollinger: false,
  volume: true,
  srZones: true,
  rsi: true,
  macd: false,
};

/**
 * Full-bleed Institutional FX Trader's Workspace (read-only analysis & market monitoring).
 * Zero unauthorized order submission controls.
 */
export function MarketsPage() {
  const pairs = useMarketPairs();
  const prices = useMarketPrices();
  const session = useMarketSession();
  const liveTicks = useAppStore((s) => s.ticks);
  const marketWsOpen = useAppStore((s) => s.channels.market.status === 'open');

  const [selectedSymbol, setSelectedSymbol] = useState('EURUSD');
  const [tf, setTf] = useState<Timeframe>('M15');
  const [splitMtf, setSplitMtf] = useState(false);
  const [zenMode, setZenMode] = useState(false);
  const [deskDrawerOpen, setDeskDrawerOpen] = useState(false);
  const [indicators, setIndicators] = useState<IndicatorConfig>(DEFAULT_INDICATORS);

  const secondaryTf = higherTimeframe(tf);
  const candles = useMarketCandles(selectedSymbol, tf);
  const secondaryCandles = useMarketCandles(selectedSymbol, secondaryTf);
  const analysis = useMarketAnalysis(selectedSymbol, tf);
  const secondaryAnalysis = useMarketAnalysis(selectedSymbol, secondaryTf);

  const activeInst = pairs.data?.find((p) => p.symbol === selectedSymbol);
  const activeLiveTick =
    liveTicks[selectedSymbol] ?? prices.data?.find((p) => p.symbol === selectedSymbol);
  const bidParts = splitFxQuote(activeLiveTick?.bid, activeInst?.price_digits ?? 5);
  const askParts = splitFxQuote(activeLiveTick?.ask, activeInst?.price_digits ?? 5);

  function toggleIndicator(key: keyof IndicatorConfig) {
    setIndicators((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  return (
    <div className="flex min-h-[calc(100vh-3rem)] flex-col bg-canvas lg:h-[calc(100vh-3rem)] lg:flex-row lg:overflow-hidden">
      {!zenMode && (
        <div className="w-full shrink-0 lg:w-64">
          <MarketWatchRail
            instruments={pairs.data ?? []}
            snapshotPrices={prices.data ?? []}
            liveTicks={liveTicks}
            selectedSymbol={selectedSymbol}
            onSelectSymbol={setSelectedSymbol}
            wsOpen={marketWsOpen}
            isLoading={pairs.isLoading}
            error={pairs.error}
            onRetry={() => void pairs.refetch()}
          />
        </div>
      )}

      {/* Center Chart + Bottom Terminal Drawer */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {/* Compact Terminal Toolbar */}
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-hairline bg-surface-1 px-3 py-1.5">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-sm font-bold tracking-tight text-fg-primary">
              {activeInst?.display_symbol ?? selectedSymbol}
            </span>
            {bidParts && askParts && (
              <div className="hidden items-center gap-2 font-mono-num text-xs sm:flex">
                <span className="text-market-bull">
                  {bidParts.big}
                  <strong className="text-sm">{bidParts.pips}</strong>
                  {bidParts.pipette && <sup className="text-[11px]">{bidParts.pipette}</sup>}
                </span>
                <span className="text-border-strong">/</span>
                <span className="text-market-bear">
                  {askParts.big}
                  <strong className="text-sm">{askParts.pips}</strong>
                  {askParts.pipette && <sup className="text-[11px]">{askParts.pipette}</sup>}
                </span>
                <span className="rounded bg-surface-2 px-1.5 py-0.5 text-[11px] text-fg-secondary">
                  {activeLiveTick?.spread_pips ?? '—'}p
                </span>
              </div>
            )}
            <div className="flex gap-0.5" role="group" aria-label="Timeframe">
              {TIMEFRAMES.map((item) => (
                <button
                  key={item}
                  type="button"
                  aria-pressed={tf === item}
                  onClick={() => setTf(item)}
                  className={`rounded px-2 py-0.5 text-[11px] font-semibold transition-colors ${
                    tf === item
                      ? 'bg-accent-primary text-on-primary'
                      : 'text-fg-secondary hover:bg-surface-2 hover:text-fg-primary'
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1">
            {INDICATOR_TOGGLES.map(({ key, label }) => {
              const active = indicators[key];
              return (
                <button
                  key={key}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleIndicator(key)}
                  className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold transition-colors ${
                    active
                      ? 'border-accent-sky/55 bg-accent-sky/15 text-accent-sky'
                      : 'border-hairline bg-canvas text-fg-muted hover:text-fg-primary'
                  }`}
                >
                  {label}
                </button>
              );
            })}

            <div className="mx-1 h-4 w-px bg-hairline" aria-hidden="true" />

            <button
              type="button"
              aria-pressed={splitMtf}
              onClick={() => setSplitMtf((v) => !v)}
              title="Toggle Split MTF View"
              className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[11px] font-semibold ${
                splitMtf
                  ? 'border-accent-sky/55 bg-accent-sky/15 text-accent-sky'
                  : 'border-hairline bg-canvas text-fg-secondary hover:text-fg-primary'
              }`}
            >
              <Columns2 className="h-3 w-3" aria-hidden="true" />
              Split
            </button>

            <button
              type="button"
              aria-pressed={zenMode}
              onClick={() => setZenMode((v) => !v)}
              title={zenMode ? 'Exit Zen Mode' : 'Zen Fullscreen Chart'}
              className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[11px] font-semibold ${
                zenMode
                  ? 'border-accent-sky/55 bg-accent-sky/15 text-accent-sky'
                  : 'border-hairline bg-canvas text-fg-secondary hover:text-fg-primary'
              }`}
            >
              {zenMode ? (
                <Minimize2 className="h-3 w-3" aria-hidden="true" />
              ) : (
                <Maximize2 className="h-3 w-3" aria-hidden="true" />
              )}
              Zen
            </button>

            {!zenMode && (
              <button
                type="button"
                aria-pressed={deskDrawerOpen}
                aria-label="Toggle Technical Desk panel"
                onClick={() => setDeskDrawerOpen((v) => !v)}
                className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[11px] font-semibold xl:hidden ${
                  deskDrawerOpen
                    ? 'border-accent-sky/55 bg-accent-sky/15 text-accent-sky'
                    : 'border-hairline bg-canvas text-fg-secondary hover:text-fg-primary'
                }`}
              >
                <PanelRight className="h-3 w-3" aria-hidden="true" />
                Desk
              </button>
            )}
          </div>
        </div>

        {/* Chart Canvas (flex-fills viewport height cleanly) */}
        <div className="flex min-h-[340px] flex-1 flex-col bg-canvas">
          {pairs.error ? (
            <div className="p-4">
              <QueryPanelState
                isLoading={pairs.isLoading}
                error={pairs.error}
                onRetry={() => void pairs.refetch()}
                title="Market Pairs"
              />
            </div>
          ) : candles.isLoading || candles.error ? (
            <div className="p-4">
              <QueryPanelState
                isLoading={candles.isLoading}
                error={candles.error}
                onRetry={() => void candles.refetch()}
                title="Market Candles"
              />
            </div>
          ) : candles.data && candles.data.length === 0 ? (
            <div className="p-6">
              <EmptyStateCard
                message="No completed candles ingested yet"
                detail="Start the MT5 Demo Gateway and run start_local_dashboard.ps1 -EnableMt5Feed to stream live Bid OHLC bars."
              />
            </div>
          ) : (
            <div
              className={
                splitMtf
                  ? 'grid min-h-[340px] flex-1 grid-cols-1 divide-y divide-hairline xl:grid-cols-2 xl:divide-x xl:divide-y-0'
                  : 'flex min-h-[340px] flex-1 flex-col'
              }
            >
              <div className="flex min-h-[340px] flex-1 flex-col">
                <CandlestickChart
                  candles={candles.data ?? []}
                  symbol={selectedSymbol}
                  timeframe={tf}
                  priceDigits={activeInst?.price_digits ?? 5}
                  liveTick={activeLiveTick}
                  srZones={analysis.data?.sr_zones}
                  indicators={indicators}
                />
              </div>
              {splitMtf && (
                <div className="flex min-h-[340px] flex-1 flex-col">
                  {secondaryCandles.isLoading || secondaryCandles.error ? (
                    <div className="p-4">
                      <QueryPanelState
                        isLoading={secondaryCandles.isLoading}
                        error={secondaryCandles.error}
                        onRetry={() => void secondaryCandles.refetch()}
                        title={`${selectedSymbol} ${secondaryTf} Candles`}
                      />
                    </div>
                  ) : secondaryCandles.data && secondaryCandles.data.length === 0 ? (
                    <div className="p-4">
                      <EmptyStateCard
                        message={`No completed ${secondaryTf} candles yet`}
                        detail="Higher timeframe bars populate automatically as candles close."
                      />
                    </div>
                  ) : (
                    <CandlestickChart
                      candles={secondaryCandles.data ?? []}
                      symbol={selectedSymbol}
                      timeframe={secondaryTf}
                      priceDigits={activeInst?.price_digits ?? 5}
                      liveTick={activeLiveTick}
                      srZones={secondaryAnalysis.data?.sr_zones}
                      indicators={indicators}
                    />
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Docked Bottom Terminal Drawer */}
        {!zenMode && <TerminalBottomDrawer session={session.data} />}
      </div>

      {/* Right Technical Desk Rail (pinned xl+) */}
      {!zenMode && (
        <div className="hidden xl:block xl:w-72 xl:shrink-0">
          <TechnicalDeskRail
            symbol={selectedSymbol}
            timeframe={tf}
            instrument={activeInst}
            liveTick={activeLiveTick}
            analysis={analysis.data}
            session={session.data}
          />
        </div>
      )}

      {/* Slide-over Technical Desk drawer on <1280px viewports */}
      {!zenMode && deskDrawerOpen && (
        <>
          <div
            aria-hidden="true"
            onClick={() => setDeskDrawerOpen(false)}
            className="fixed inset-0 z-20 bg-black/50 xl:hidden"
          />
          <div className="fixed inset-y-12 right-0 z-30 w-72 max-w-[calc(100%-2rem)] shadow-2xl xl:hidden">
            <TechnicalDeskRail
              symbol={selectedSymbol}
              timeframe={tf}
              instrument={activeInst}
              liveTick={activeLiveTick}
              analysis={analysis.data}
              session={session.data}
              onClose={() => setDeskDrawerOpen(false)}
            />
          </div>
        </>
      )}
    </div>
  );
}
