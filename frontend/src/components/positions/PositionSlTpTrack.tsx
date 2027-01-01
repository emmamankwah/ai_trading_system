import type { Position } from '@/types/domain';
import { toChartNumber } from '@/lib/decimal';

interface Props {
  position: Position;
}

export function PositionSlTpTrack({ position }: Props) {
  const sl = toChartNumber(position.current_sl);
  const tp = toChartNumber(position.current_tp);
  const entry = toChartNumber(position.entry_price);
  const low = Math.min(sl, tp);
  const span = Math.abs(tp - sl) || 1;
  const entryPct = Math.min(100, Math.max(0, ((entry - low) / span) * 100));

  return (
    <div className="space-y-1">
      <div className="flex justify-between font-mono-num text-[10px] text-[#9AA7B4]">
        <span>SL {position.current_sl}</span>
        <span>Entry {position.entry_price}</span>
        <span>TP {position.current_tp}</span>
      </div>
      <div className="relative h-1.5 w-full overflow-hidden rounded bg-[#0B0F14]">
        <div
          className={`absolute inset-y-0 ${
            position.side === 'BUY' ? 'right-0 bg-[#2EA043]/40' : 'left-0 bg-[#2EA043]/40'
          }`}
          style={{ width: position.side === 'BUY' ? `${100 - entryPct}%` : `${entryPct}%` }}
        />
        <div
          className="absolute top-0 h-full w-0.5 bg-[#58A6FF]"
          style={{ left: `${entryPct}%` }}
        />
      </div>
    </div>
  );
}
