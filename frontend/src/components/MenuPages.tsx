import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import { ReactNode } from "react";
import { CandlestickChart } from "./CandlestickChart";
import { NavItem } from "./FinvizHeader";
import { SignalBoard } from "./SignalBoard";
import { compact, money, pct, timeStamp } from "../lib/format";
import { AdvisorResponse, AdvisorSignal, AlertEvaluationResponse, CrossAssetQuote, IndexCandleSeries, PortfolioItem, ScannerCandidate, ScannerResponse, ScannerRunSummary } from "../lib/types";

interface Props {
  page: NavItem;
  response: ScannerResponse;
  advisor: AdvisorResponse | null;
  candidates: ScannerCandidate[];
  selectedCandidate?: ScannerCandidate;
  history: ScannerRunSummary[];
  alerts: AlertEvaluationResponse | null;
  portfolio: PortfolioItem[];
  onSelect: (candidate: ScannerCandidate) => void;
  onAddPortfolio: (candidate: ScannerCandidate) => void;
  onDeletePortfolio: (id: string) => void;
}

interface HomeProps {
  response: ScannerResponse;
  advisor: AdvisorResponse | null;
  candidates: ScannerCandidate[];
  history: ScannerRunSummary[];
  alerts: AlertEvaluationResponse | null;
  onSelect: (candidate: ScannerCandidate) => void;
}

export function MenuPages({ page, response, advisor, candidates, selectedCandidate, history, alerts, portfolio, onSelect, onAddPortfolio, onDeletePortfolio }: Props) {
  let content: ReactNode = null;
  if (page === "Home") content = <HomePage response={response} advisor={advisor} candidates={candidates} history={history} alerts={alerts} onSelect={onSelect} />;
  if (page === "News") content = <NewsPage response={response} candidates={candidates} />;
  if (page === "Advisor") content = advisor ? <AdvisorPage advisor={advisor} /> : <Panel title="Advisor">Advisor data is loading or unavailable. Refresh once the API is connected.</Panel>;
  if (page === "Charts") content = <ChartsPage candidates={candidates} selectedCandidate={selectedCandidate} onSelect={onSelect} />;
  if (page === "Maps") content = <MapsPage response={response} candidates={candidates} />;
  if (page === "Groups") content = <GroupsPage response={response} candidates={candidates} />;
  if (page === "Portfolio") content = <PortfolioPage candidates={candidates} portfolio={portfolio} onAddPortfolio={onAddPortfolio} onDeletePortfolio={onDeletePortfolio} />;
  if (page === "Insider") content = <InsiderPage response={response} />;
  if (page === "Futures") content = <AssetPage title="Futures & Commodities" quotes={response.market_context.cross_asset_quotes.filter((quote) => quote.asset_class === "Futures" || quote.asset_class === "Commodities")} />;
  if (page === "Forex") content = <AssetPage title="Forex & Bonds" quotes={response.market_context.cross_asset_quotes.filter((quote) => quote.asset_class === "Forex" || quote.asset_class === "Bonds")} />;
  if (page === "Crypto") content = <AssetPage title="Crypto" quotes={response.market_context.cross_asset_quotes.filter((quote) => quote.asset_class === "Crypto")} />;
  if (page === "Calendar") content = <CalendarPage response={response} />;
  return <PageFrame page={page} response={response}>{content}</PageFrame>;
}

function HomePage({ response, advisor, candidates, history, alerts, onSelect }: HomeProps) {
  const top = candidates[0];
  const averageScore = average(candidates.map((candidate) => candidate.score));
  const totalTradeRisk = candidates.reduce((sum, candidate) => sum + candidate.risk.total_trade_risk, 0);
  const indexCandles = response.market_context.index_candles.length ? response.market_context.index_candles : advisor?.index_candles ?? [];
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-4">
        <Metric label="Candidates" value={String(candidates.length)} detail={response.message} tone="neutral" />
        <Metric label="Avg Score" value={averageScore.toFixed(1)} detail="Watchlist quality" tone={averageScore >= 80 ? "good" : "neutral"} />
        <Metric label="Top Setup" value={top?.ticker ?? "-"} detail={top ? `${top.confidence_score}/10 confidence` : "-"} tone="good" />
        <Metric label="Modeled Risk" value={money(totalTradeRisk)} detail="Across visible candidates" tone="caution" />
      </div>
      <IndexCandlesPanel series={indexCandles} />
      <SignalBoard candidates={candidates} excluded={response.excluded} onSelect={onSelect} />
      <Panel title="Market Snapshot">
        <div className="grid gap-2 md:grid-cols-3">
          <MiniMetric label="SPY" value={pct(response.market_context.spy_change_pct)} positive={response.market_context.spy_change_pct >= 0} />
          <MiniMetric label="QQQ" value={pct(response.market_context.qqq_change_pct)} positive={response.market_context.qqq_change_pct >= 0} />
          <MiniMetric label="IWM" value={pct(response.market_context.iwm_change_pct)} positive={response.market_context.iwm_change_pct >= 0} />
        </div>
      </Panel>
      <Panel title="Morning Decision Summary">
        <SimpleTable
          headers={["Ticker", "Decision", "Setup", "Risk/Reward", "Failure Reason"]}
          rows={candidates.map((candidate) => [
            candidate.ticker,
            candidate.final_trade_decision,
            candidate.technical_setup,
            candidate.risk_reward_ratio.toFixed(2),
            candidate.why_could_fail,
          ])}
        />
      </Panel>
      <Panel title="Recent Runs">
        <SimpleTable
          headers={["Run", "Time", "Kept", "Excluded", "Message"]}
          rows={history.slice(0, 6).map((run) => [
            run.scanner_run_id.slice(0, 8),
            timeStamp(run.generated_at),
            String(run.result_count),
            String(run.excluded_count),
            run.message,
          ])}
        />
      </Panel>
      <Panel title="Alerts">
        <div className="text-sm font-semibold text-ink">{alerts ? `${alerts.triggered_count} triggered / ${alerts.active_alert_count} active` : "No alert evaluation yet"}</div>
      </Panel>
    </div>
  );
}

function IndexCandlesPanel({ series }: { series: IndexCandleSeries[] }) {
  const ordered = ["ES", "NQ", "YM", "RTY"]
    .map((symbol) => series.find((item) => item.symbol === symbol))
    .filter(Boolean) as IndexCandleSeries[];
  const visible = ordered.length ? ordered : series.slice(0, 4);
  return (
    <Panel title="Major Index Japanese Candles">
      <div className="grid gap-3 xl:grid-cols-2">
        {visible.map((item) => (
          <CandlestickChart key={item.symbol} series={item} compact />
        ))}
      </div>
    </Panel>
  );
}

function AdvisorPage({ advisor }: { advisor: AdvisorResponse }) {
  const upsideAvg = average(advisor.possible_upside_movers.map((item) => item.direction_score));
  const downsideAvg = average(advisor.possible_downside_movers.map((item) => item.direction_score));
  const bullishCount = [...advisor.mega_cap_signals, ...advisor.secondary_signals].filter((item) => item.direction_score >= 58).length;
  const bearishCount = [...advisor.mega_cap_signals, ...advisor.secondary_signals].filter((item) => item.direction_score <= 46).length;
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-4">
        <Metric label="Regime" value={advisor.risk_regime} detail={timeStamp(advisor.as_of)} tone="neutral" />
        <Metric label="Upside Watches" value={String(bullishCount)} detail={`Avg score ${upsideAvg.toFixed(1)}`} tone="good" />
        <Metric label="Downside Watches" value={String(bearishCount)} detail={`Avg score ${downsideAvg.toFixed(1)}`} tone={bearishCount > bullishCount ? "bad" : "caution"} />
        <Metric label="Universe" value={String(advisor.mega_cap_signals.length + advisor.secondary_signals.length)} detail="Mega-cap plus secondary liquid names" tone="neutral" />
      </div>

      <Panel title="Advisor Market Read">
        <div className="text-sm font-semibold leading-6 text-ink">{advisor.market_summary}</div>
        <div className="mt-2 text-xs font-semibold text-slate-500">Market data {timeStamp(advisor.market_data_timestamp)} | Advisor {timeStamp(advisor.as_of)}</div>
      </Panel>

      <div className="grid gap-3 xl:grid-cols-2">
        <AdvisorMoverCards title="Possible Upside Movers" signals={advisor.possible_upside_movers} positive />
        <AdvisorMoverCards title="Possible Downside Movers" signals={advisor.possible_downside_movers} />
      </div>

      <Panel title="Mega-Cap / FAANG+ Advisor">
        <AdvisorSignalTable signals={advisor.mega_cap_signals} />
      </Panel>

      <Panel title="Secondary Large-Cap And Scanner Momentum Advisor">
        <AdvisorSignalTable signals={advisor.secondary_signals} />
      </Panel>

      <div className="grid gap-3 xl:grid-cols-2">
        <Panel title="6-Month Scenario Projection">
          <ProjectionTable signals={[...advisor.mega_cap_signals, ...advisor.secondary_signals].slice(0, 14)} horizon="six" />
        </Panel>
        <Panel title="1-Year Scenario Projection">
          <ProjectionTable signals={[...advisor.mega_cap_signals, ...advisor.secondary_signals].slice(0, 14)} horizon="one" />
        </Panel>
      </div>

      <div className="grid gap-3 xl:grid-cols-2">
        <Panel title="Advisor Assumptions">
          <ul className="space-y-2 text-sm font-semibold text-slate-600">
            {advisor.assumptions.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </Panel>
        <Panel title="Advisor Warnings">
          <ul className="space-y-2 text-sm font-semibold text-slate-600">
            {advisor.warnings.map((item) => <li key={item}>{item}</li>)}
          </ul>
          <div className="mt-3 border-t border-line pt-2 text-xs leading-5 text-slate-500">{advisor.disclaimer}</div>
        </Panel>
      </div>
    </div>
  );
}

function AdvisorMoverCards({ title, signals, positive = false }: { title: string; signals: AdvisorSignal[]; positive?: boolean }) {
  return (
    <Panel title={title}>
      <div className="space-y-2">
        {signals.slice(0, 8).map((signal) => (
          <div key={`${title}-${signal.ticker}`} className="border border-line bg-panel p-2">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-sm font-black text-ink">{signal.ticker} <span className="font-semibold text-slate-500">{signal.company_name}</span></div>
                <div className="mt-1 text-xs font-semibold text-slate-600">{signal.signal} | {signal.vwap_status} | {signal.category}</div>
              </div>
              <div className="text-right">
                <div className={`text-lg font-black ${positive ? "text-buy" : "text-danger"}`}>{signal.direction_score.toFixed(1)}</div>
                <div className={`text-xs font-black ${signal.premarket_change_pct >= 0 ? "text-buy" : "text-danger"}`}>{pct(signal.premarket_change_pct)}</div>
              </div>
            </div>
            <div className="mt-2 grid gap-2 text-xs font-semibold text-slate-600 md:grid-cols-3">
              <span>Vol {signal.premarket_volume_vs_avg.toFixed(2)}x</span>
              <span>6M base {pct(signal.projected_six_month.base_case_pct)}</span>
              <span>1Y base {pct(signal.projected_one_year.base_case_pct)}</span>
            </div>
            <div className="mt-2 text-xs leading-5 text-slate-600">{signal.risk_notes}</div>
          </div>
        ))}
        {signals.length === 0 && <div className="text-sm font-semibold text-slate-500">No strong signals in this bucket right now.</div>}
      </div>
    </Panel>
  );
}

function AdvisorSignalTable({ signals }: { signals: AdvisorSignal[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[1180px] text-left text-sm">
        <thead className="bg-slate-100 text-xs uppercase text-slate-600">
          <tr>
            {["Rank", "Ticker", "Signal", "Price", "Premkt", "Vol vs Avg", "Rel Vol", "Score", "Conf", "VWAP", "6M Base", "1Y Base", "Catalyst", "Risk"].map((header) => <th key={header} className="px-2 py-1.5">{header}</th>)}
          </tr>
        </thead>
        <tbody>
          {signals.map((signal) => (
            <tr key={signal.ticker} className="border-t border-line">
              <td className="px-2 py-1.5 font-bold">{signal.rank}</td>
              <td className="px-2 py-1.5">
                <div className="font-black text-ink">{signal.ticker}</div>
                <div className="max-w-36 truncate text-xs text-slate-500" title={signal.company_name}>{signal.company_name}</div>
              </td>
              <td className="px-2 py-1.5"><SignalBadge signal={signal.signal} /></td>
              <td className="px-2 py-1.5">{money(signal.current_price)}</td>
              <td className={`px-2 py-1.5 font-black ${signal.premarket_change_pct >= 0 ? "text-buy" : "text-danger"}`}>{pct(signal.premarket_change_pct)}</td>
              <td className="px-2 py-1.5">{signal.premarket_volume_vs_avg.toFixed(2)}x</td>
              <td className="px-2 py-1.5">{signal.relative_volume.toFixed(2)}x</td>
              <td className="px-2 py-1.5 font-black">{signal.direction_score.toFixed(1)}</td>
              <td className="px-2 py-1.5">{signal.intraday_confidence}/10</td>
              <td className="px-2 py-1.5">{signal.vwap_status}</td>
              <td className={projectionClass(signal.projected_six_month.base_case_pct)}>{pct(signal.projected_six_month.base_case_pct)}</td>
              <td className={projectionClass(signal.projected_one_year.base_case_pct)}>{pct(signal.projected_one_year.base_case_pct)}</td>
              <td className="max-w-72 px-2 py-1.5 text-xs leading-5 text-slate-600">{signal.catalyst_summary}</td>
              <td className="max-w-72 px-2 py-1.5 text-xs leading-5 text-slate-600">{signal.risk_notes}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {signals.length === 0 && <div className="p-3 text-sm font-semibold text-slate-500">No advisor signals available.</div>}
    </div>
  );
}

function ProjectionTable({ signals, horizon }: { signals: AdvisorSignal[]; horizon: "six" | "one" }) {
  return (
    <SimpleTable
      headers={["Ticker", "Base", "Bull", "Bear", "Confidence", "Thesis"]}
      rows={signals.map((signal) => {
        const projection = horizon === "six" ? signal.projected_six_month : signal.projected_one_year;
        return [
          signal.ticker,
          pct(projection.base_case_pct),
          pct(projection.bull_case_pct),
          pct(projection.bear_case_pct),
          `${projection.confidence}/10`,
          projection.thesis,
        ];
      })}
    />
  );
}

function SignalBadge({ signal }: { signal: string }) {
  const tone = signal.includes("Upside") || signal.includes("Constructive")
    ? "border-emerald-200 bg-emerald-50 text-buy"
    : signal.includes("Downside")
      ? "border-red-200 bg-red-50 text-danger"
      : "border-slate-200 bg-slate-50 text-slate-600";
  return <span className={`inline-flex min-w-28 justify-center border px-2 py-1 text-xs font-black ${tone}`}>{signal}</span>;
}

function projectionClass(value: number) {
  return `px-2 py-1.5 font-black ${value >= 0 ? "text-buy" : "text-danger"}`;
}

function NewsPage({ response, candidates }: { response: ScannerResponse; candidates: ScannerCandidate[] }) {
  const confirmedCount = candidates.filter((candidate) => candidate.catalyst_confirmed).length;
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-3">
        <Metric label="Confirmed Catalysts" value={`${confirmedCount}/${candidates.length}`} detail="Ticker-specific scanner catalysts" tone={confirmedCount === candidates.length ? "good" : "caution"} />
        <Metric label="Macro Headlines" value={String(response.market_context.macro_headlines.length)} detail="Market-moving context feed" tone="neutral" />
        <Metric label="Rejected News Risk" value={String(response.excluded.length)} detail="Excluded movers with weak or unclear catalyst risk" tone="caution" />
      </div>
      <div className="grid gap-3 xl:grid-cols-2">
      <Panel title="Headlines">
        <div className="space-y-2">
          {response.market_context.macro_headlines.map((headline) => (
            <ArticleRow key={headline.headline} time={timeStamp(headline.published_at)} title={headline.headline} detail={`${headline.source} | ${headline.catalyst_type}`} />
          ))}
        </div>
      </Panel>
      <Panel title="Ticker Catalysts">
        <div className="space-y-2">
          {candidates.map((candidate) => (
            <ArticleRow key={candidate.ticker} time={candidate.catalyst_freshness} title={`${candidate.ticker}: ${candidate.main_catalyst}`} detail={`${candidate.catalyst_type} | ${candidate.catalyst_confirmed ? "Confirmed" : "Unconfirmed"}`} />
          ))}
        </div>
      </Panel>
      <Panel title="Rejected News Risk">
        <div className="space-y-2">
          {response.excluded.map((item) => (
            <ArticleRow key={item.ticker} time={item.decision} title={`${item.ticker}: ${item.main_catalyst ?? "No credible catalyst"}`} detail={item.reasons[0]} />
          ))}
        </div>
      </Panel>
      </div>
    </div>
  );
}

function ChartsPage({ candidates, selectedCandidate, onSelect }: { candidates: ScannerCandidate[]; selectedCandidate?: ScannerCandidate; onSelect: (candidate: ScannerCandidate) => void }) {
  const selected = selectedCandidate ?? candidates[0];
  return (
    <div className="space-y-3">
      <Panel title={selected ? `${selected.ticker} Intraday Chart` : "Chart"}>
        {selected && <LargeChart candidate={selected} />}
      </Panel>
      {selected && (
        <Panel title="Technical Readout">
          <SimpleTable
            headers={["Ticker", "VWAP", "Support", "Resistance", "Entry", "Stop", "Target 1", "Setup"]}
            rows={[[selected.ticker, selected.vwap_status, money(selected.key_support_level), money(selected.key_resistance_level), selected.suggested_entry_zone, money(selected.stop_loss_level), money(selected.first_profit_target), selected.technical_setup]]}
          />
        </Panel>
      )}
      <div className="grid gap-3 lg:grid-cols-2">
        {candidates.map((candidate) => (
          <button key={candidate.ticker} className="border border-line bg-white p-2 text-left hover:bg-slate-50" type="button" onClick={() => onSelect(candidate)}>
            <div className="mb-2 flex justify-between text-sm font-black">
              <span>{candidate.ticker}</span>
              <span className="text-buy">{pct(candidate.premarket_gain_pct)}</span>
            </div>
            <LargeChart candidate={candidate} compact />
          </button>
        ))}
      </div>
    </div>
  );
}

function MapsPage({ response, candidates }: { response: ScannerResponse; candidates: ScannerCandidate[] }) {
  return (
    <div className="space-y-3">
      <Panel title="Sector Performance Map">
        <div className="grid grid-cols-2 gap-2 md:grid-cols-3 xl:grid-cols-4">
          {Object.entries(response.market_context.sector_etf_changes).map(([sector, value]) => (
            <HeatCell key={sector} label={sector} value={pct(value)} intensity={value} />
          ))}
        </div>
      </Panel>
      <Panel title="Candidate Quality Map">
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
          {candidates.map((candidate) => (
            <HeatCell key={candidate.ticker} label={candidate.ticker} value={`${candidate.score.toFixed(1)} | ${pct(candidate.premarket_gain_pct)}`} intensity={(candidate.score - 70) / 20} />
          ))}
        </div>
      </Panel>
      <Panel title="Risk Map">
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
          {candidates.map((candidate) => (
            <HeatCell key={`${candidate.ticker}-risk`} label={`${candidate.ticker} R/R`} value={candidate.risk_reward_ratio.toFixed(2)} intensity={candidate.risk_reward_ratio - 1.5} />
          ))}
        </div>
      </Panel>
    </div>
  );
}

function GroupsPage({ response, candidates }: { response: ScannerResponse; candidates: ScannerCandidate[] }) {
  const groups = groupBySector(candidates);
  return (
    <div className="space-y-3">
      <Panel title="Groups">
        <SimpleTable
          headers={["Group", "Count", "Avg Score", "Avg Gain", "Sector ETF"]}
          rows={Object.entries(groups).map(([sector, items]) => [
            sector,
            String(items.length),
            average(items.map((item) => item.score)).toFixed(1),
            pct(average(items.map((item) => item.premarket_gain_pct))),
            pct(response.market_context.sector_etf_changes[sector] ?? 0),
          ])}
        />
      </Panel>
      <Panel title="Group Members">
        <SimpleTable
          headers={["Ticker", "Group", "Score", "Premarket %", "Catalyst"]}
          rows={candidates.map((candidate) => [
            candidate.ticker,
            sectorFromCandidate(candidate),
            candidate.score.toFixed(1),
            pct(candidate.premarket_gain_pct),
            candidate.catalyst_type,
          ])}
        />
      </Panel>
      <Panel title="Sector Rejected Movers">
        <SimpleTable
          headers={["Ticker", "Sector/Context", "Decision", "Score", "Reason"]}
          rows={response.excluded.map((item) => [
            item.ticker,
            item.vwap_status,
            item.decision,
            item.score.toFixed(1),
            item.reasons[0] ?? "-",
          ])}
        />
      </Panel>
    </div>
  );
}

function PortfolioPage({ candidates, portfolio, onAddPortfolio, onDeletePortfolio }: { candidates: ScannerCandidate[]; portfolio: PortfolioItem[]; onAddPortfolio: (candidate: ScannerCandidate) => void; onDeletePortfolio: (id: string) => void }) {
  const totalRisk = candidates.reduce((sum, item) => sum + item.risk.total_trade_risk, 0);
  const maxDaily = candidates[0]?.risk.max_daily_loss_dollars ?? 0;
  const savedRisk = portfolio.reduce((sum, item) => {
    if (!item.planned_entry || !item.stop_loss || !item.quantity) return sum;
    return sum + Math.max(item.planned_entry - item.stop_loss, 0) * item.quantity;
  }, 0);
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-3">
        <Metric label="Watchlist Names" value={String(candidates.length)} detail="Current scanner candidates" tone="neutral" />
        <Metric label="Saved Risk" value={money(savedRisk)} detail="Saved watchlist estimate" tone={savedRisk <= maxDaily ? "good" : "caution"} />
        <Metric label="Daily Limit" value={money(maxDaily)} detail="From risk settings" tone={savedRisk <= maxDaily ? "good" : "bad"} />
      </div>
      <Panel title="Saved Watchlist">
        <SimpleTable
          headers={["Ticker", "Entry", "Stop", "Target", "Qty", "Thesis", "Action"]}
          rows={portfolio.map((item) => [
            item.ticker,
            item.planned_entry ? money(item.planned_entry) : "-",
            item.stop_loss ? money(item.stop_loss) : "-",
            item.target_1 ? money(item.target_1) : "-",
            item.quantity ? String(item.quantity) : "-",
            item.thesis ?? "-",
            "Remove",
          ])}
        />
        <div className="mt-2 flex flex-wrap gap-2">
          {portfolio.map((item) => (
            <button key={item.id} className="border border-line bg-panel px-2 py-1 text-xs font-bold hover:bg-slate-100" type="button" onClick={() => onDeletePortfolio(item.id)}>
              Remove {item.ticker}
            </button>
          ))}
        </div>
      </Panel>
      <Panel title="Risk-Managed Watchlist">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[860px] text-left text-sm">
            <thead className="bg-slate-100 text-xs uppercase text-slate-600">
              <tr>
                {["Ticker", "Entry", "Stop", "Target", "Shares", "Risk", "Decision", "Action"].map((header) => <th key={header} className="px-2 py-1.5">{header}</th>)}
              </tr>
            </thead>
            <tbody>
              {candidates.map((candidate) => (
                <tr key={candidate.ticker} className="border-t border-line">
                  <td className="px-2 py-1.5 font-black">{candidate.ticker}</td>
                  <td className="px-2 py-1.5">{candidate.suggested_entry_zone}</td>
                  <td className="px-2 py-1.5">{money(candidate.stop_loss_level)}</td>
                  <td className="px-2 py-1.5">{money(candidate.first_profit_target)}</td>
                  <td className="px-2 py-1.5">{candidate.risk.suggested_position_size}</td>
                  <td className="px-2 py-1.5">{money(candidate.risk.total_trade_risk)}</td>
                  <td className="px-2 py-1.5">{candidate.final_trade_decision}</td>
                  <td className="px-2 py-1.5">
                    <button className="border border-line bg-panel px-2 py-1 text-xs font-bold hover:bg-slate-100" type="button" onClick={() => onAddPortfolio(candidate)}>Save</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel title="Position Sizing Guardrails">
        <SimpleTable
          headers={["Rule", "Current State"]}
          rows={[
            ["Max daily loss", money(maxDaily)],
            ["Total modeled risk", money(totalRisk)],
            ["Risk utilization", maxDaily ? `${((totalRisk / maxDaily) * 100).toFixed(1)}%` : "-"],
            ["Reminder", "Watchlist output only; verify live spread, fills, and news before action."],
          ]}
        />
      </Panel>
    </div>
  );
}

function InsiderPage({ response }: { response: ScannerResponse }) {
  const activity = response.market_context.insider_activity ?? [];
  const buyValue = activity.filter((item) => item.transaction_type.toLowerCase().includes("buy")).reduce((sum, item) => sum + (item.value ?? 0), 0);
  const saleValue = activity.filter((item) => item.transaction_type.toLowerCase().includes("sale")).reduce((sum, item) => sum + (item.value ?? 0), 0);
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-3">
        <Metric label="Records" value={String(activity.length)} detail="Latest demo insider records" tone="neutral" />
        <Metric label="Buy Value" value={money(buyValue)} detail="Open-market demo buys" tone="good" />
        <Metric label="Sale Value" value={money(saleValue)} detail="Demo sales/proposed sales" tone="caution" />
      </div>
      <Panel title="Insider Activity">
        <SimpleTable
          headers={["Ticker", "Insider", "Relationship", "Date", "Transaction", "Cost", "Shares", "Value"]}
          rows={activity.map((item) => [
            item.ticker,
            item.insider_name,
            item.relationship,
            timeStamp(item.transaction_date),
            item.transaction_type,
            item.cost ? money(item.cost) : "-",
            item.shares ? compact(item.shares) : "-",
            item.value ? money(item.value) : "-",
          ])}
        />
        <div className="mt-2 text-xs text-slate-500">Demo feed. Production deployments should connect SEC Form 4 or licensed insider feeds.</div>
      </Panel>
    </div>
  );
}

function AssetPage({ title, quotes }: { title: string; quotes: CrossAssetQuote[] }) {
  const positive = quotes.filter((quote) => quote.change_pct >= 0).length;
  return (
    <div className="space-y-3">
      <div className="grid gap-3 md:grid-cols-3">
        <Metric label="Instruments" value={String(quotes.length)} detail={title} tone="neutral" />
        <Metric label="Positive" value={`${positive}/${quotes.length}`} detail="Green cross-asset prints" tone={positive >= quotes.length / 2 ? "good" : "caution"} />
        <Metric label="Avg Change" value={pct(average(quotes.map((quote) => quote.change_pct)))} detail="Simple average" tone={average(quotes.map((quote) => quote.change_pct)) >= 0 ? "good" : "bad"} />
      </div>
      <Panel title={title}>
        <SimpleTable
          headers={["Symbol", "Name", "Last", "Change", "Change %", "Timestamp"]}
          rows={quotes.map((quote) => [
            quote.symbol,
            quote.name,
            quote.last < 10 ? quote.last.toFixed(4) : compact(quote.last),
            quote.change.toFixed(2),
            pct(quote.change_pct),
            timeStamp(quote.data_timestamp),
          ])}
        />
      </Panel>
      <Panel title="Cross-Asset Direction">
        <div className="grid gap-2 md:grid-cols-3">
          {quotes.map((quote) => (
            <HeatCell key={quote.symbol} label={quote.symbol} value={pct(quote.change_pct)} intensity={quote.change_pct} />
          ))}
        </div>
      </Panel>
    </div>
  );
}

function CalendarPage({ response }: { response: ScannerResponse }) {
  const events = [...response.market_context.economic_calendar, ...response.market_context.earnings_calendar].sort((a, b) => new Date(a.scheduled_for).getTime() - new Date(b.scheduled_for).getTime());
  return (
    <div className="space-y-3">
      <Panel title="Full Day Agenda">
        <SimpleTable
          headers={["Time", "Type", "Impact", "Event", "Expected/Prior"]}
          rows={events.map((event) => [
            timeStamp(event.scheduled_for),
            event.event_type,
            event.impact,
            event.label,
            `${event.expected ?? "-"} / ${event.prior ?? "-"}`,
          ])}
        />
      </Panel>
      <div className="grid gap-3 xl:grid-cols-2">
      <Panel title="Economic Calendar">
        <SimpleTable
          headers={["Time", "Impact", "Release", "Actual", "Expected", "Prior"]}
          rows={response.market_context.economic_calendar.map((event) => [
            timeStamp(event.scheduled_for),
            event.impact,
            event.label,
            event.actual ?? "-",
            event.expected ?? "-",
            event.prior ?? "-",
          ])}
        />
      </Panel>
      <Panel title="Earnings Calendar">
        <SimpleTable
          headers={["Time", "Impact", "Release", "Source"]}
          rows={response.market_context.earnings_calendar.map((event) => [
            timeStamp(event.scheduled_for),
            event.impact,
            event.label,
            event.source,
          ])}
        />
      </Panel>
      </div>
    </div>
  );
}

function LargeChart({ candidate, compact = false }: { candidate: ScannerCandidate; compact?: boolean }) {
  const data = candidate.chart_bars.map((bar) => ({
    time: timeStamp(bar.timestamp).split(",").pop()?.trim() ?? "",
    close: bar.close,
    vwap: bar.vwap,
  }));
  return (
    <div className={compact ? "h-36" : "h-[420px]"}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
          <defs>
            <linearGradient id={`chartFill-${candidate.ticker}`} x1="0" x2="0" y1="0" y2="1">
              <stop offset="5%" stopColor="#127c4a" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#127c4a" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#d9dde5" strokeDasharray="3 3" />
          <XAxis dataKey="time" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
          <YAxis domain={["dataMin - 0.2", "dataMax + 0.2"]} tick={{ fontSize: 10 }} />
          <Tooltip formatter={(value: unknown) => money(Number(value))} />
          <Area type="monotone" dataKey="close" stroke="#127c4a" fill={`url(#chartFill-${candidate.ticker})`} strokeWidth={2} dot={false} />
          <Area type="monotone" dataKey="vwap" stroke="#334155" fill="transparent" strokeWidth={1.5} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="border border-line bg-white">
      <div className="border-b border-line bg-slate-100 px-2 py-1.5 text-xs font-black uppercase text-slate-600">{title}</div>
      <div className="p-3">{children}</div>
    </section>
  );
}

function PageFrame({ page, response, children }: { page: NavItem; response: ScannerResponse; children: ReactNode }) {
  const description = pageDescriptions[page];
  return (
    <div className="space-y-3">
      <section className="border border-line bg-white p-3">
        <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
          <div>
            <div className="text-lg font-black text-ink">{page}</div>
            <div className="mt-1 text-sm font-semibold text-slate-600">{description}</div>
          </div>
          <div className="text-xs font-semibold text-slate-500">
            Generated {timeStamp(response.generated_at)} | Market {timeStamp(response.market_data_timestamp)} | Sources {response.market_context.data_sources.join(", ")}
          </div>
        </div>
      </section>
      {children}
    </div>
  );
}

const pageDescriptions: Record<NavItem, string> = {
  Home: "Morning command center: setup counts, market pulse, signals, runs, and alerts.",
  News: "Catalyst intelligence: macro headlines, ticker catalysts, and rejected-news risk.",
  Screener: "Ranked scanner output with filters, score breakdowns, technicals, and risk controls.",
  Advisor: "Scenario advisor for mega-cap, FAANG+, NVIDIA, and secondary liquid movers.",
  Charts: "Intraday chart review with VWAP overlays and technical levels.",
  Maps: "Sector and candidate heatmaps for quick relative-strength scanning.",
  Groups: "Sector grouping and member quality summary.",
  Portfolio: "Risk-managed watchlist and position-sizing guardrails.",
  Insider: "Insider activity table for context, sourced from demo or production feeds.",
  Futures: "Index futures and commodity context for market-regime analysis.",
  Forex: "Forex and Treasury yield context for macro/rate sensitivity.",
  Crypto: "Crypto cross-asset risk appetite context.",
  Calendar: "Economic and earnings calendar for event-risk awareness.",
};

function Metric({ label, value, detail, tone }: { label: string; value: string; detail: string; tone: "good" | "bad" | "caution" | "neutral" }) {
  const toneClass = tone === "good" ? "text-buy" : tone === "bad" ? "text-danger" : tone === "caution" ? "text-caution" : "text-ink";
  return (
    <div className="border border-line bg-white p-3">
      <div className="text-xs font-black uppercase text-slate-500">{label}</div>
      <div className={`mt-1 text-2xl font-black ${toneClass}`}>{value}</div>
      <div className="mt-1 truncate text-xs font-semibold text-slate-500" title={detail}>{detail}</div>
    </div>
  );
}

function MiniMetric({ label, value, positive }: { label: string; value: string; positive: boolean }) {
  return (
    <div className="border border-line bg-panel p-2">
      <div className="text-xs font-bold uppercase text-slate-500">{label}</div>
      <div className={`text-xl font-black ${positive ? "text-buy" : "text-danger"}`}>{value}</div>
    </div>
  );
}

function ArticleRow({ time, title, detail }: { time: string; title: string; detail: string }) {
  return (
    <div className="border-b border-line pb-2 last:border-b-0">
      <div className="text-xs font-bold text-slate-500">{time}</div>
      <div className="text-sm font-bold text-ink">{title}</div>
      <div className="mt-1 text-xs text-slate-600">{detail}</div>
    </div>
  );
}

function HeatCell({ label, value, intensity }: { label: string; value: string; intensity: number }) {
  const tone = intensity >= 0.35 ? "bg-emerald-200 text-buy border-emerald-300" : intensity >= 0 ? "bg-emerald-50 text-emerald-800 border-emerald-200" : intensity > -0.35 ? "bg-red-50 text-red-700 border-red-200" : "bg-red-200 text-danger border-red-300";
  return (
    <div className={`min-h-20 border p-3 ${tone}`}>
      <div className="truncate text-xs font-black uppercase" title={label}>{label}</div>
      <div className="mt-2 text-xl font-black">{value}</div>
    </div>
  );
}

function SimpleTable({ headers, rows }: { headers: string[]; rows: string[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px] text-left text-sm">
        <thead className="bg-slate-100 text-xs uppercase text-slate-600">
          <tr>
            {headers.map((header) => <th key={header} className="px-2 py-1.5">{header}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={`${row[0]}-${index}`} className="border-t border-line">
              {row.map((cell, cellIndex) => (
                <td key={`${cell}-${cellIndex}`} className="px-2 py-1.5 align-top">{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && <div className="p-3 text-sm font-semibold text-slate-500">No records available.</div>}
    </div>
  );
}

function groupBySector(candidates: ScannerCandidate[]) {
  return candidates.reduce<Record<string, ScannerCandidate[]>>((groups, candidate) => {
    const sector = sectorFromCandidate(candidate);
    groups[sector] = groups[sector] ?? [];
    groups[sector].push(candidate);
    return groups;
  }, {});
}

function sectorFromCandidate(candidate: ScannerCandidate) {
  return candidate.sector_momentum.split(":")[0] || "Unknown";
}

function average(values: number[]) {
  if (values.length === 0) return 0;
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}
