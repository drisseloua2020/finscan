import { AlertCircle, BadgeDollarSign, Bell, Info, Layers, Newspaper, Shield, Target } from "lucide-react";
import { ReactNode } from "react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { compact, money, pct, timeStamp } from "../lib/format";
import { ScannerCandidate } from "../lib/types";

interface Props {
  candidate?: ScannerCandidate;
  alertStatus?: string | null;
  onCreateAlert?: (candidate: ScannerCandidate) => void;
  onAddPortfolio?: (candidate: ScannerCandidate) => void;
}

export function CandidateDetail({ candidate, alertStatus, onCreateAlert, onAddPortfolio }: Props) {
  if (!candidate) {
    return (
      <aside className="border border-line bg-white p-4">
        <div className="text-sm font-semibold text-slate-600">No ticker selected.</div>
      </aside>
    );
  }

  const chartData = candidate.chart_bars.map((bar) => ({
    time: timeStamp(bar.timestamp).split(",").pop()?.trim() ?? "",
    close: bar.close,
    vwap: bar.vwap
  }));

  return (
    <aside className="space-y-3 border border-line bg-white p-4">
      <div className="flex items-start justify-between gap-3 border-b border-line pb-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-2xl font-bold text-ink">{candidate.ticker}</h2>
            <span className={`border px-2 py-1 text-xs font-bold ${candidate.final_trade_decision === "Strong Watch" ? "border-emerald-200 bg-emerald-50 text-buy" : "border-blue-200 bg-blue-50 text-blue-700"}`}>
              {candidate.final_trade_decision}
            </span>
          </div>
          <div className="text-sm text-slate-600">{candidate.company_name}</div>
        </div>
        <div className="text-right">
          <div className="text-2xl font-bold text-ink">{money(candidate.current_premarket_price)}</div>
          <div className="text-sm font-bold text-buy">{pct(candidate.premarket_gain_pct)} premarket</div>
        </div>
      </div>

      <div className="h-56 border border-line bg-panel p-2">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
            <defs>
              <linearGradient id="priceFill" x1="0" x2="0" y1="0" y2="1">
                <stop offset="5%" stopColor="#127c4a" stopOpacity={0.28} />
                <stop offset="95%" stopColor="#127c4a" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#d9dde5" strokeDasharray="3 3" />
            <XAxis dataKey="time" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
            <YAxis domain={["dataMin - 0.2", "dataMax + 0.2"]} tick={{ fontSize: 10 }} />
            <Tooltip formatter={(value: unknown) => money(Number(value))} />
            <Area type="monotone" dataKey="close" stroke="#127c4a" fill="url(#priceFill)" strokeWidth={2} dot={false} />
            <Area type="monotone" dataKey="vwap" stroke="#334155" fill="transparent" strokeWidth={1.5} dot={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <Stat label="Premkt Vol" value={compact(candidate.premarket_volume)} />
        <Stat label="Vol x Avg" value={`${candidate.premarket_volume_vs_avg.toFixed(2)}x`} />
        <Stat label="Rel Vol" value={`${candidate.relative_volume.toFixed(2)}x`} />
        <Stat label="Market Cap" value={compact(candidate.market_cap)} />
        <Stat label="Float" value={compact(candidate.float_shares)} />
        <Stat label="Spread" value={`${money(candidate.bid_ask_spread)} / ${pct(candidate.spread_pct)}`} />
      </div>

      <Section icon={<Newspaper className="h-4 w-4" />} title="Catalyst">
        <div className="text-sm font-semibold text-ink">{candidate.main_catalyst}</div>
        <div className="mt-1 text-sm text-slate-600">{candidate.news_summary}</div>
        <div className="mt-2 flex flex-wrap gap-2 text-xs font-semibold">
          <span className="border border-line bg-panel px-2 py-1">{candidate.catalyst_type}</span>
          <span className="border border-line bg-panel px-2 py-1">{candidate.catalyst_freshness}</span>
          <span className={`border px-2 py-1 ${candidate.catalyst_confirmed ? "border-emerald-200 bg-emerald-50 text-buy" : "border-amber-200 bg-amber-50 text-caution"}`}>
            {candidate.catalyst_confirmed ? "Confirmed" : "Unconfirmed"}
          </span>
        </div>
      </Section>

      <Section icon={<Layers className="h-4 w-4" />} title="Technical Levels">
        <div className="grid grid-cols-2 gap-2">
          <Stat label="VWAP" value={candidate.vwap_status} />
          <Stat label="Support" value={money(candidate.key_support_level)} />
          <Stat label="Resistance" value={money(candidate.key_resistance_level)} />
          <Stat label="Sector" value={candidate.sector_momentum} />
        </div>
      </Section>

      <Section icon={<BadgeDollarSign className="h-4 w-4" />} title="Risk Plan">
        <div className="grid grid-cols-2 gap-2">
          <Stat label="Entry" value={candidate.suggested_entry_zone} />
          <Stat label="Stop" value={money(candidate.stop_loss_level)} />
          <Stat label="Target 1" value={money(candidate.first_profit_target)} />
          <Stat label="Target 2" value={money(candidate.second_profit_target)} />
          <Stat label="Risk/Share" value={money(candidate.risk.risk_per_share)} />
          <Stat label="Position" value={`${candidate.risk.suggested_position_size} sh`} />
          <Stat label="Trade Risk" value={money(candidate.risk.total_trade_risk)} />
          <Stat label="Daily Max" value={money(candidate.risk.max_daily_loss_dollars)} />
        </div>
      </Section>

      <Section icon={<Target className="h-4 w-4" />} title="Score">
        <div className="grid grid-cols-2 gap-2">
          {Object.entries(candidate.score_breakdown.factors).slice(0, 8).map(([key, value]) => (
            <Stat key={key} label={key.replace(/_/g, " ")} value={value.toFixed(1)} />
          ))}
        </div>
      </Section>

      <Section icon={<Shield className="h-4 w-4" />} title="Explainability">
        <p className="text-sm text-slate-700">{candidate.why_could_move_up}</p>
        <p className="mt-2 text-sm text-slate-700">{candidate.why_could_fail}</p>
      </Section>

      {candidate.risk.warnings.length > 0 && (
        <Section icon={<AlertCircle className="h-4 w-4" />} title="Warnings">
          <ul className="space-y-1 text-sm text-caution">
            {candidate.risk.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </Section>
      )}

      <div className="flex items-center gap-2 border-t border-line pt-3 text-xs text-slate-500">
        <Info className="h-4 w-4" />
        <span>Market {timeStamp(candidate.market_data_timestamp)} | News {timeStamp(candidate.news_data_timestamp)}</span>
      </div>
      {alertStatus && <div className="border border-line bg-panel px-3 py-2 text-sm font-semibold text-slate-700">{alertStatus}</div>}
      <button className="inline-flex w-full items-center justify-center gap-2 border border-line bg-panel px-3 py-2 text-sm font-semibold text-ink hover:bg-slate-100" type="button" onClick={() => onCreateAlert?.(candidate)}>
        <Bell className="h-4 w-4" />
        Add Alert
      </button>
      <button className="inline-flex w-full items-center justify-center gap-2 bg-ink px-3 py-2 text-sm font-semibold text-white hover:bg-slate-700" type="button" onClick={() => onAddPortfolio?.(candidate)}>
        Add To Watchlist
      </button>
    </aside>
  );
}

function Section({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <section className="border border-line p-3">
      <div className="mb-2 flex items-center gap-2 text-xs font-bold uppercase text-slate-500">
        {icon}
        {title}
      </div>
      {children}
    </section>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0 border border-line bg-panel px-2 py-2">
      <div className="truncate text-xs font-semibold uppercase text-slate-500" title={label}>{label}</div>
      <div className="truncate text-sm font-bold text-ink" title={value}>{value}</div>
    </div>
  );
}
