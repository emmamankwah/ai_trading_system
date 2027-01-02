import type { TradeAIDecisionTrace } from '@/types/domain';

interface Props {
  trace: TradeAIDecisionTrace;
}

export function AIDecisionTracePanel({ trace }: Props) {
  return (
    <section className="space-y-2.5 rounded-md border border-hairline bg-canvas p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-fg-primary">AI Engine Decision Trace</h3>
        <span className="rounded border border-accent-sky/45 bg-accent-sky/12 px-2 py-0.5 text-[11px] font-medium text-accent-sky">
          Evaluator: {trace.evaluator_id} → {trace.evaluator_verdict}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <div>
          <div className="text-[11px] text-fg-secondary">Technical Agent</div>
          <div className="font-medium text-fg-primary">
            {trace.technical_bias} ({trace.technical_confidence})
          </div>
        </div>
        <div>
          <div className="text-[11px] text-fg-secondary">ML Prediction</div>
          <div className="font-medium text-fg-primary">
            {trace.ml_prediction
              ? `${trace.ml_prediction.predicted_class} (${trace.ml_prediction.confidence})`
              : 'unavailable'}
          </div>
        </div>
        <div>
          <div className="text-[11px] text-fg-secondary">Fundamental</div>
          <div className="font-medium text-fg-primary">
            {trace.fundamental_assessment?.sentiment_label ?? 'NEUTRAL'}
          </div>
        </div>
        <div>
          <div className="text-[11px] text-fg-secondary">Fusion Decision</div>
          <div className="font-semibold text-fg-primary">
            {trace.fusion_action} ({trace.fusion_confidence})
          </div>
        </div>
      </div>

      {trace.explanation && (
        <p className="text-[11px] leading-relaxed text-fg-secondary">{trace.explanation.summary}</p>
      )}
    </section>
  );
}
