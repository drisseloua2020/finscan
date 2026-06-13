import { Activity, BarChart3, Globe2, Layers3 } from "lucide-react";
import { ReactNode } from "react";
import { compact, pct, timeStamp } from "../lib/format";
import { MarketContext } from "../lib/types";

interface Props {
  context: MarketContext;
}

export function MarketSidebar({ context }: Props) {
  const breadth = context.market_breadth ?? {};
  const groupedQuotes = groupQuotes(context.cross_asset_quotes ?? []);
  const sectors = Object.entries(context.sector_etf_changes).sort((a, b) => b[1] - a[1]);

  return (
    <aside className="space-y-3">
      <Panel icon={<Activity className="h-4 w-4" />} title="Market Breadth">
        <BreadthRow label="Advancing" value={breadth.advancing_pct ?? 0} count={1516} />
        <BreadthRow label="Declining" value={breadth.declining_pct ?? 0} count={3855} inverse />
        <BreadthRow label="New Highs" value={breadth.new_highs ?? 0} count={Math.round(breadth.new_highs ?? 0)} raw />
        <BreadthRow label="New Lows" value={breadth.new_lows ?? 0} count={Math.round(breadth.new_lows ?? 0)} raw inverse />
        <BreadthRow label="Above SMA50" value={breadth.above_sma50_pct ?? 0} count={2621} />
        <BreadthRow label="Above SMA200" value={breadth.above_sma200_pct ?? 0} count={2635} />
      </Panel>

      <Panel icon={<Layers3 className="h-4 w-4" />} title="Sector Map">
        <div className="grid grid-cols-2 gap-1">
          {sectors.map(([sector, value]) => (
            <div key={sector} className={`min-h-14 border p-2 ${toneClass(value)}`}>
              <div className="truncate text-xs font-bold" title={sector}>{sector}</div>
              <div className="mt-1 text-lg font-black">{pct(value)}</div>
            </div>
          ))}
        </div>
      </Panel>

      {Object.entries(groupedQuotes).map(([group, quotes]) => (
        <Panel key={group} icon={<Globe2 className="h-4 w-4" />} title={group}>
          <table className="w-full text-xs">
            <thead className="text-slate-500">
              <tr>
                <th className="py-1 text-left">Symbol</th>
                <th className="py-1 text-right">Last</th>
                <th className="py-1 text-right">Change</th>
              </tr>
            </thead>
            <tbody>
              {quotes.map((quote) => (
                <tr key={`${quote.asset_class}-${quote.symbol}`} className="border-t border-line">
                  <td className="py-1 font-bold text-ink" title={`${quote.name} | ${timeStamp(quote.data_timestamp)}`}>{quote.symbol}</td>
                  <td className="py-1 text-right font-semibold">{quote.last < 10 ? quote.last.toFixed(4) : compact(quote.last)}</td>
                  <td className={`py-1 text-right font-bold ${quote.change_pct >= 0 ? "text-buy" : "text-danger"}`}>{pct(quote.change_pct)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      ))}

      <Panel icon={<BarChart3 className="h-4 w-4" />} title="Index Direction">
        <MiniQuote label="SPY" value={context.spy_change_pct} />
        <MiniQuote label="QQQ" value={context.qqq_change_pct} />
        <MiniQuote label="IWM" value={context.iwm_change_pct} />
      </Panel>
    </aside>
  );
}

function Panel({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <section className="border border-line bg-white">
      <div className="flex items-center gap-2 border-b border-line bg-slate-100 px-2 py-1.5 text-xs font-black uppercase text-slate-600">
        {icon}
        {title}
      </div>
      <div className="p-2">{children}</div>
    </section>
  );
}

function BreadthRow({ label, value, count, raw = false, inverse = false }: { label: string; value: number; count: number; raw?: boolean; inverse?: boolean }) {
  const pctValue = raw ? Math.min(100, value / 3) : value;
  const positive = inverse ? value < 50 : value >= 50;
  return (
    <div className="mb-2 last:mb-0">
      <div className="mb-1 flex justify-between text-xs font-bold text-slate-600">
        <span>{label}</span>
        <span>{raw ? compact(count) : `${value.toFixed(1)}% (${compact(count)})`}</span>
      </div>
      <div className="h-2 bg-slate-200">
        <div className={`h-2 ${positive ? "bg-buy" : "bg-danger"}`} style={{ width: `${Math.max(4, Math.min(100, pctValue))}%` }} />
      </div>
    </div>
  );
}

function MiniQuote({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex justify-between border-b border-line py-1 text-sm last:border-b-0">
      <span className="font-bold">{label}</span>
      <span className={`font-black ${value >= 0 ? "text-buy" : "text-danger"}`}>{pct(value)}</span>
    </div>
  );
}

function groupQuotes(quotes: MarketContext["cross_asset_quotes"]) {
  return quotes.reduce<Record<string, typeof quotes>>((groups, quote) => {
    const key = quote.asset_class === "Commodities" ? "Futures & Commodities" : quote.asset_class;
    groups[key] = groups[key] ?? [];
    groups[key].push(quote);
    return groups;
  }, {});
}

function toneClass(value: number) {
  if (value >= 0.35) return "border-emerald-300 bg-emerald-100 text-buy";
  if (value >= 0) return "border-emerald-200 bg-emerald-50 text-emerald-800";
  if (value > -0.35) return "border-red-200 bg-red-50 text-red-700";
  return "border-red-300 bg-red-100 text-danger";
}
