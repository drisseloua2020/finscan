import { Activity, Database, ShieldAlert, TrendingUp } from "lucide-react";
import { ReactNode } from "react";
import { compact, pct, timeStamp } from "../lib/format";
import { MarketContext } from "../lib/types";

interface Props {
  context: MarketContext;
  marketTimestamp: string;
  newsTimestamp?: string | null;
}

export function MarketContextStrip({ context, marketTimestamp, newsTimestamp }: Props) {
  const sectors = Object.entries(context.sector_etf_changes).sort((a, b) => b[1] - a[1]).slice(0, 6);
  const breadth = context.market_breadth ?? {};
  return (
    <section className="border-y border-line bg-white">
      <div className="mx-auto grid max-w-[1600px] grid-cols-1 gap-3 px-4 py-3 lg:grid-cols-[1.2fr_1fr_1.6fr]">
        <div className="grid grid-cols-3 gap-2">
          <Metric label="SPY" value={pct(context.spy_change_pct)} tone={context.spy_change_pct >= 0 ? "good" : "bad"} />
          <Metric label="QQQ" value={pct(context.qqq_change_pct)} tone={context.qqq_change_pct >= 0 ? "good" : "bad"} />
          <Metric label="IWM" value={pct(context.iwm_change_pct)} tone={context.iwm_change_pct >= 0 ? "good" : "bad"} />
        </div>
        <div className="flex items-center gap-3 border border-line bg-panel px-3 py-2">
          <ShieldAlert className="h-4 w-4 text-caution" />
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500">Risk Regime</div>
            <div className="text-sm font-semibold text-ink">{context.risk_regime}</div>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
          <Stamp icon={<Activity className="h-4 w-4" />} label="Market Data" value={timeStamp(marketTimestamp)} />
          <Stamp icon={<Database className="h-4 w-4" />} label="News Data" value={timeStamp(newsTimestamp)} />
          <Stamp label="Provider" value={context.data_sources.join(", ") || "-"} />
          <Stamp label="Futures" value={compact(Object.values(context.index_futures).reduce((sum, item) => sum + item, 0) / Math.max(Object.values(context.index_futures).length, 1)) + "% avg"} />
        </div>
      </div>
      <div className="mx-auto flex max-w-[1600px] flex-wrap gap-2 px-4 pb-3">
        <span className="border border-line bg-panel px-2 py-1 text-xs font-semibold text-slate-700">
          Adv {pct(breadth.advancing_pct ?? 0)}
        </span>
        <span className="border border-line bg-panel px-2 py-1 text-xs font-semibold text-slate-700">
          Dec {pct(breadth.declining_pct ?? 0)}
        </span>
        <span className="border border-line bg-panel px-2 py-1 text-xs font-semibold text-slate-700">
          Highs {compact(breadth.new_highs)}
        </span>
        <span className="border border-line bg-panel px-2 py-1 text-xs font-semibold text-slate-700">
          Lows {compact(breadth.new_lows)}
        </span>
        {sectors.map(([sector, value]) => (
          <span key={sector} className={`inline-flex items-center gap-1 border px-2 py-1 text-xs font-semibold ${value >= 0 ? "border-emerald-200 bg-emerald-50 text-buy" : "border-red-200 bg-red-50 text-danger"}`}>
            <TrendingUp className="h-3 w-3" />
            {sector} {pct(value)}
          </span>
        ))}
      </div>
    </section>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone: "good" | "bad" }) {
  return (
    <div className="border border-line bg-panel px-3 py-2">
      <div className="text-xs font-semibold uppercase text-slate-500">{label}</div>
      <div className={`text-lg font-bold ${tone === "good" ? "text-buy" : "text-danger"}`}>{value}</div>
    </div>
  );
}

function Stamp({ icon, label, value }: { icon?: ReactNode; label: string; value: string }) {
  return (
    <div className="border border-line bg-panel px-3 py-2">
      <div className="flex items-center gap-1 text-xs font-semibold uppercase text-slate-500">
        {icon}
        {label}
      </div>
      <div className="truncate text-sm font-semibold text-ink" title={value}>
        {value}
      </div>
    </div>
  );
}
