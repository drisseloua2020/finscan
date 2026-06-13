import { Bar, IndexCandleSeries } from "../lib/types";
import { money, pct, timeStamp } from "../lib/format";

interface CandlestickChartProps {
  series: IndexCandleSeries;
  compact?: boolean;
}

export function CandlestickChart({ series, compact = false }: CandlestickChartProps) {
  const bars = series.bars ?? [];
  const width = 720;
  const height = compact ? 180 : 240;
  const padding = { top: 14, right: 16, bottom: 24, left: 48 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;
  const highs = bars.map((bar) => bar.high);
  const lows = bars.map((bar) => bar.low);
  const max = Math.max(...highs, series.last);
  const min = Math.min(...lows, series.last);
  const range = Math.max(max - min, 0.01);
  const y = (value: number) => padding.top + ((max - value) / range) * chartHeight;
  const x = (index: number) => padding.left + (bars.length <= 1 ? chartWidth / 2 : (index / (bars.length - 1)) * chartWidth);
  const step = bars.length <= 1 ? chartWidth : chartWidth / bars.length;
  const candleWidth = Math.max(4, Math.min(12, step * 0.58));
  const positive = series.change_pct >= 0;

  return (
    <div className="border border-line bg-white">
      <div className="flex items-start justify-between gap-2 border-b border-line bg-slate-100 px-2 py-1.5">
        <div>
          <div className="text-xs font-black uppercase text-slate-600">{series.name}</div>
          <div className="text-[11px] font-semibold text-slate-500">{series.symbol} | {timeStamp(series.data_timestamp)}</div>
        </div>
        <div className="text-right">
          <div className="text-sm font-black text-ink">{series.last.toLocaleString(undefined, { maximumFractionDigits: 2 })}</div>
          <div className={`text-xs font-black ${positive ? "text-buy" : "text-danger"}`}>{pct(series.change_pct)}</div>
        </div>
      </div>
      <div className={compact ? "h-48 p-2" : "h-64 p-2"}>
        {bars.length ? (
          <svg className="h-full w-full" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${series.name} candlestick chart`}>
            <rect x={0} y={0} width={width} height={height} fill="#ffffff" />
            {[0, 0.25, 0.5, 0.75, 1].map((ratio) => {
              const lineY = padding.top + chartHeight * ratio;
              const value = max - range * ratio;
              return (
                <g key={ratio}>
                  <line x1={padding.left} x2={width - padding.right} y1={lineY} y2={lineY} stroke="#e2e8f0" strokeDasharray="3 3" />
                  <text x={8} y={lineY + 4} fill="#64748b" fontSize={10} fontWeight={700}>{value.toFixed(value > 1000 ? 0 : 2)}</text>
                </g>
              );
            })}
            {bars.map((bar, index) => (
              <Candle key={`${bar.timestamp}-${index}`} bar={bar} x={x(index)} y={y} width={candleWidth} />
            ))}
            <line x1={padding.left} x2={width - padding.right} y1={y(series.last)} y2={y(series.last)} stroke="#334155" strokeWidth={1} />
            <text x={width - padding.right - 72} y={height - 6} fill="#64748b" fontSize={10} fontWeight={700}>
              {timeStamp(bars[0].timestamp).split(",").pop()?.trim()} to {timeStamp(bars[bars.length - 1].timestamp).split(",").pop()?.trim()}
            </text>
          </svg>
        ) : (
          <div className="flex h-full items-center justify-center text-sm font-semibold text-slate-500">No candle data available.</div>
        )}
      </div>
      <div className="grid grid-cols-3 border-t border-line text-xs font-semibold text-slate-600">
        <div className="border-r border-line px-2 py-1">Open {bars[0] ? money(bars[0].open) : "-"}</div>
        <div className="border-r border-line px-2 py-1">High {bars.length ? money(Math.max(...highs)) : "-"}</div>
        <div className="px-2 py-1">Low {bars.length ? money(Math.min(...lows)) : "-"}</div>
      </div>
    </div>
  );
}

function Candle({ bar, x, y, width }: { bar: Bar; x: number; y: (value: number) => number; width: number }) {
  const green = bar.close >= bar.open;
  const color = green ? "#127c4a" : "#b91c1c";
  const openY = y(bar.open);
  const closeY = y(bar.close);
  const highY = y(bar.high);
  const lowY = y(bar.low);
  const bodyTop = Math.min(openY, closeY);
  const bodyHeight = Math.max(Math.abs(closeY - openY), 1);
  return (
    <g>
      <line x1={x} x2={x} y1={highY} y2={lowY} stroke={color} strokeWidth={1.3} />
      <rect x={x - width / 2} y={bodyTop} width={width} height={bodyHeight} fill={green ? "#d8f3e6" : "#fee2e2"} stroke={color} strokeWidth={1.2} />
    </g>
  );
}
