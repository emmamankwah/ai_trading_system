import type { HybridSignal } from '@/types/domain';
import { formatUtcShort } from '@/lib/decimal';

interface SignalCardProps {
  signal: HybridSignal;
}

const ACTION_STYLES: Record<HybridSignal['action'], string> = {
  BUY: 'border-[#2EA043]/50 bg-[#2EA043]/15 text-[#56D364]',
  SELL: 'border-[#F85149]/50 bg-[#F85149]/15 text-[#FF7B72]',
  HOLD: 'border-[#6E7681]/40 bg-[#6E7681]/10 text-[#9AA7B4]',
};

export function SignalCard({ signal }: SignalCardProps) {
  return (
    <article className="space-y-2.5 rounded-md border border-[#2A3444] bg-[#121821] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-[#E6EDF3]">{signal.symbol}</span>
          <span className="text-xs text-[#9AA7B4]">{signal.timeframe}</span>
          <span
            className={`rounded border px-2 py-0.5 text-[11px] font-semibold ${ACTION_STYLES[signal.action]}`}
          >
            {signal.action}
          </span>
          {signal.evaluation && (
            <span
              className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${
                signal.evaluation.verdict === 'PASS'
                  ? 'border-[#2EA043]/40 bg-[#2EA043]/10 text-[#56D364]'
                  : 'border-[#F85149]/40 bg-[#F85149]/10 text-[#FF7B72]'
              }`}
            >
              Eval: {signal.evaluation.verdict}
            </span>
          )}
          {signal.risk_verdict && (
            <span className="rounded border border-[#58A6FF]/40 bg-[#58A6FF]/10 px-1.5 py-0.5 text-[10px] text-[#58A6FF]">
              {signal.risk_verdict}
            </span>
          )}
        </div>
        <span className="font-mono-num text-[11px] text-[#9AA7B4]">
          {formatUtcShort(signal.created_at_utc)}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
        <div className="rounded border border-[#2A3444]/70 bg-[#0B0F14] px-2.5 py-1.5">
          <div className="text-[10px] text-[#9AA7B4]">Technical</div>
          <div className="font-medium text-[#E6EDF3]">{signal.technical_bias}</div>
        </div>
        <div className="rounded border border-[#2A3444]/70 bg-[#0B0F14] px-2.5 py-1.5">
          <div className="text-[10px] text-[#9AA7B4]">ML Model</div>
          <div className="font-medium text-[#E6EDF3]">
            {signal.ml_prediction
              ? `${signal.ml_prediction.predicted_class} (${signal.ml_prediction.status})`
              : 'unavailable'}
          </div>
        </div>
        <div className="rounded border border-[#2A3444]/70 bg-[#0B0F14] px-2.5 py-1.5">
          <div className="text-[10px] text-[#9AA7B4]">Fundamental</div>
          <div className="font-medium text-[#E6EDF3]">
            {signal.fundamental_bias ? signal.fundamental_bias.sentiment_label : 'NEUTRAL'}
          </div>
        </div>
        <div className="rounded border border-[#2A3444]/70 bg-[#0B0F14] px-2.5 py-1.5">
          <div className="text-[10px] text-[#9AA7B4]">Confidence</div>
          <div className="font-mono-num font-semibold text-[#E6EDF3]">{signal.confidence}</div>
        </div>
      </div>

      {signal.explanation && (
        <p className="text-xs leading-relaxed text-[#C9D1D9]">{signal.explanation.summary}</p>
      )}
      {signal.rejection_codes.length > 0 && (
        <div className="text-[11px] text-[#FF7B72]">
          Rejected: {signal.rejection_codes.join(', ')}
        </div>
      )}
    </article>
  );
}
