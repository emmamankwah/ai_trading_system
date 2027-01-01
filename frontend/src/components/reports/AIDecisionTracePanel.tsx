import type { TradeAIDecisionTrace } from '@/types/domain';

interface Props {
  trace: TradeAIDecisionTrace;
}

export function AIDecisionTracePanel({ trace }: Props) {
  return (
    <section className="space-y-2.5 rounded-md border border-[#2A3444] bg-[#0B0F14] p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-[#E6EDF3]">AI Engine Decision Trace</h3>
        <span className="rounded border border-[#58A6FF]/40 bg-[#58A6FF]/10 px-2 py-0.5 text-[10px] font-medium text-[#58A6FF]">
          Evaluator: {trace.evaluator_id} → {trace.evaluator_verdict}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <div>
          <div className="text-[10px] text-[#9AA7B4]">Technical Agent</div>
          <div className="font-medium text-[#E6EDF3]">
            {trace.technical_bias} ({trace.technical_confidence})
          </div>
        </div>
        <div>
          <div className="text-[10px] text-[#9AA7B4]">ML Prediction</div>
          <div className="font-medium text-[#E6EDF3]">
            {trace.ml_prediction
              ? `${trace.ml_prediction.predicted_class} (${trace.ml_prediction.confidence})`
              : 'unavailable'}
          </div>
        </div>
        <div>
          <div className="text-[10px] text-[#9AA7B4]">Fundamental</div>
          <div className="font-medium text-[#E6EDF3]">
            {trace.fundamental_assessment?.sentiment_label ?? 'NEUTRAL'}
          </div>
        </div>
        <div>
          <div className="text-[10px] text-[#9AA7B4]">Fusion Decision</div>
          <div className="font-semibold text-[#E6EDF3]">
            {trace.fusion_action} ({trace.fusion_confidence})
          </div>
        </div>
      </div>

      {trace.explanation && (
        <p className="text-[11px] leading-relaxed text-[#C9D1D9]">{trace.explanation.summary}</p>
      )}
    </section>
  );
}
