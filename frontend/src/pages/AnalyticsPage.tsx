import { EmptyStateCard, QueryPanelState } from '@/components/StatePanel';
import { useClosedTrades } from '@/hooks/useDashboardData';

export function AnalyticsPage() {
  const history = useClosedTrades();
  const hasTrades = Boolean(history.data && history.data.items.length > 0);

  return (
    <div className="space-y-5">
      <h1 className="text-lg font-semibold text-[#E6EDF3]">
        Performance &amp; Backtest Comparison
      </h1>

      {history.isLoading || history.error ? (
        <QueryPanelState
          isLoading={history.isLoading}
          error={history.error}
          onRetry={() => void history.refetch()}
          title="Performance Analytics"
        />
      ) : !hasTrades ? (
        <EmptyStateCard
          message="No closed demo trades yet. Performance metrics appear after the first closed trade."
          detail="Nothing on this page is estimated or simulated. Equity curves and ML quality cards remain hidden until at least 1 closed demo trade exists."
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">
              Trading Profitability (Post-Cost)
            </h2>
            <p className="mt-1 text-xs text-[#9AA7B4]">
              Computed server-side over {history.data?.items.length} closed demo trade(s).
            </p>
          </section>
          <section className="rounded-md border border-[#2A3444] bg-[#121821] p-4">
            <h2 className="text-sm font-semibold text-[#E6EDF3]">
              ML Prediction Quality (Separate — Not Profit)
            </h2>
            <p className="mt-1 text-xs text-[#9AA7B4]">
              Prediction accuracy ≠ trading profitability.
            </p>
          </section>
        </div>
      )}
    </div>
  );
}
