import { SideBadge } from '@/components/MarketBadges';
import type { HybridSignal } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface SignalCardProps {
  signal: HybridSignal;
}

export function SignalCard({ signal }: SignalCardProps) {
  return (
    <article className="space-y-2.5 rounded-md border border-hairline bg-surface-1 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-semibold text-fg-primary">{signal.symbol}</span>
          <span className="text-xs text-fg-secondary">{signal.timeframe}</span>
          <SideBadge side={signal.action} />
          {signal.evaluation && (
            <span
              className={`rounded border px-1.5 py-0.5 text-[11px] font-medium ${
                signal.evaluation.verdict === 'PASS'
                  ? 'border-gov-positive/45 bg-gov-positive/12 text-gov-positive'
                  : 'border-gov-negative/45 bg-gov-negative/12 text-gov-negative'
              }`}
            >
              Eval: {signal.evaluation.verdict}
            </span>
          )}
          {signal.risk_verdict && (
            <span className="rounded border border-accent-sky/45 bg-accent-sky/12 px-1.5 py-0.5 text-[11px] text-accent-sky">
              {signal.risk_verdict}
            </span>
          )}
        </div>
        <span className="font-mono-num text-[11px] text-fg-secondary">
          {formatUtcShort(signal.created_at_utc)}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
        <div className="rounded border border-hairline/80 bg-canvas px-2.5 py-1.5">
          <div className="text-[11px] text-fg-secondary">Technical</div>
          <div className="font-medium text-fg-primary">{signal.technical_bias}</div>
        </div>
        <div className="rounded border border-hairline/80 bg-canvas px-2.5 py-1.5">
          <div className="text-[11px] text-fg-secondary">ML Model</div>
          <div className="font-medium text-fg-primary">
            {signal.ml_prediction
              ? `${signal.ml_prediction.predicted_class} (${signal.ml_prediction.status})`
              : 'unavailable'}
          </div>
        </div>
        <div className="rounded border border-hairline/80 bg-canvas px-2.5 py-1.5">
          <div className="text-[11px] text-fg-secondary">Fundamental</div>
          <div className="font-medium text-fg-primary">
            {signal.fundamental_bias ? signal.fundamental_bias.sentiment_label : 'NEUTRAL'}
          </div>
        </div>
        <div className="rounded border border-hairline/80 bg-canvas px-2.5 py-1.5">
          <div className="text-[11px] text-fg-secondary">Confidence</div>
          <div className="font-mono-num font-semibold text-fg-primary">{signal.confidence}</div>
        </div>
      </div>

      {signal.explanation && (
        <p className="text-xs leading-relaxed text-fg-secondary">{signal.explanation.summary}</p>
      )}
      {signal.rejection_codes.length > 0 && (
        <div className="text-[11px] text-gov-negative">
          Rejected: {signal.rejection_codes.join(', ')}
        </div>
      )}
    </article>
  );
}
