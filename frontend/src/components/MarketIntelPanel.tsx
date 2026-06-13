import { CalendarClock, FileWarning, Newspaper, Rows3 } from "lucide-react";
import { ReactNode } from "react";
import { compact, money, pct, timeStamp } from "../lib/format";
import { ExcludedScannerItem, MarketContext } from "../lib/types";

interface Props {
  context: MarketContext;
  excluded: ExcludedScannerItem[];
}

export function MarketIntelPanel({ context, excluded }: Props) {
  return (
    <div className="grid gap-3">
      <Panel icon={<Newspaper className="h-4 w-4" />} title="Headlines">
        <div className="space-y-2">
          {context.macro_headlines.slice(0, 4).map((headline) => (
            <div key={`${headline.source}-${headline.headline}`} className="border-b border-line pb-2 last:border-b-0 last:pb-0">
              <div className="text-sm font-semibold text-ink">{headline.headline}</div>
              <div className="mt-1 text-xs text-slate-500">{headline.source} | {timeStamp(headline.published_at)}</div>
            </div>
          ))}
        </div>
      </Panel>

      <Panel icon={<CalendarClock className="h-4 w-4" />} title="Calendar">
        <div className="space-y-2">
          {[...context.economic_calendar, ...context.earnings_calendar].slice(0, 5).map((event) => (
            <div key={`${event.label}-${event.scheduled_for}`} className="grid grid-cols-[1fr_auto] gap-2 border-b border-line pb-2 text-sm last:border-b-0 last:pb-0">
              <div>
                <div className="font-semibold text-ink">{event.label}</div>
                <div className="text-xs text-slate-500">{event.event_type} | {event.impact}</div>
              </div>
              <div className="text-right text-xs font-semibold text-slate-500">{timeStamp(event.scheduled_for)}</div>
            </div>
          ))}
        </div>
      </Panel>

      <Panel icon={<FileWarning className="h-4 w-4" />} title="Rejected Movers">
        <div className="space-y-2">
          {excluded.slice(0, 5).map((item) => (
            <div key={item.ticker} className="border-b border-line pb-2 last:border-b-0 last:pb-0">
              <div className="flex items-center justify-between gap-2">
                <div className="font-bold text-ink">{item.ticker}</div>
                <div className="text-xs font-semibold text-slate-500">{money(item.price)} {pct(item.premarket_gain_pct)}</div>
              </div>
              <div className="mt-1 text-xs text-slate-600">{item.reasons[0]}</div>
              <div className="mt-1 flex gap-2 text-xs text-slate-500">
                <span>{item.decision}</span>
                <span>{item.vwap_status}</span>
                <span>{compact(item.market_cap)}</span>
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function Panel({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <section className="border border-line bg-white p-3">
      <div className="mb-3 flex items-center gap-2 border-b border-line pb-2 text-xs font-bold uppercase text-slate-500">
        {icon}
        <Rows3 className="h-3 w-3" />
        {title}
      </div>
      {children}
    </section>
  );
}
