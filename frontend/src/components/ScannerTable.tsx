import { AlertTriangle, CheckCircle2, ShieldCheck } from "lucide-react";
import { ReactNode } from "react";
import { compact, money, pct, timeStamp } from "../lib/format";
import { ScannerCandidate } from "../lib/types";
import { ScannerView } from "./ScreenerToolbar";

interface Props {
  candidates: ScannerCandidate[];
  selectedTicker?: string;
  view?: ScannerView;
  onSelect: (candidate: ScannerCandidate) => void;
}

export function ScannerTable({ candidates, selectedTicker, view = "overview", onSelect }: Props) {
  if (candidates.length === 0) {
    return (
      <div className="flex min-h-[360px] items-center justify-center border border-line bg-white">
        <div className="max-w-xl px-6 text-center">
          <div className="text-xl font-bold text-ink">No strong bullish intraday setups found right now.</div>
        </div>
      </div>
    );
  }
  if (view === "technical") {
    return (
      <TableShell minWidth="1160px" headers={["Rank", "Ticker", "Price", "Premkt %", "VWAP", "Support", "Resistance", "Entry", "Stop", "Target 1", "R/R", "Setup"]}>
        {candidates.map((candidate) => (
          <Row key={candidate.ticker} candidate={candidate} selectedTicker={selectedTicker} onSelect={onSelect}>
            <Td className="font-bold">{candidate.rank}</Td>
            <TickerCell candidate={candidate} />
            <Td className="font-semibold">{money(candidate.current_premarket_price)}</Td>
            <Td className="font-bold text-buy">{pct(candidate.premarket_gain_pct)}</Td>
            <Td>{candidate.vwap_status}</Td>
            <Td>{money(candidate.key_support_level)}</Td>
            <Td>{money(candidate.key_resistance_level)}</Td>
            <Td className="font-semibold">{candidate.suggested_entry_zone}</Td>
            <Td>{money(candidate.stop_loss_level)}</Td>
            <Td>{money(candidate.first_profit_target)}</Td>
            <Td className={candidate.risk_reward_ratio >= 2 ? "font-bold text-buy" : "font-semibold text-caution"}>{candidate.risk_reward_ratio.toFixed(2)}</Td>
            <Td className="truncate" title={candidate.technical_setup}>{candidate.technical_setup}</Td>
          </Row>
        ))}
      </TableShell>
    );
  }
  if (view === "news") {
    return (
      <TableShell minWidth="1240px" headers={["Rank", "Ticker", "Catalyst", "Freshness", "Confirmed", "News Summary", "Why It Could Move Up", "Why It Could Fail"]}>
        {candidates.map((candidate) => (
          <Row key={candidate.ticker} candidate={candidate} selectedTicker={selectedTicker} onSelect={onSelect}>
            <Td className="font-bold">{candidate.rank}</Td>
            <TickerCell candidate={candidate} />
            <Td className="font-semibold">{candidate.catalyst_type}</Td>
            <Td>{candidate.catalyst_freshness}</Td>
            <Td className={candidate.catalyst_confirmed ? "font-bold text-buy" : "font-bold text-caution"}>{candidate.catalyst_confirmed ? "Yes" : "No"}</Td>
            <Td className="truncate" title={candidate.news_summary}>{candidate.news_summary}</Td>
            <Td className="truncate" title={candidate.why_could_move_up}>{candidate.why_could_move_up}</Td>
            <Td className="truncate" title={candidate.why_could_fail}>{candidate.why_could_fail}</Td>
          </Row>
        ))}
      </TableShell>
    );
  }
  if (view === "risk") {
    return (
      <TableShell minWidth="1200px" headers={["Rank", "Ticker", "Entry", "Stop", "Target 1", "Target 2", "R/R", "Risk/Share", "Position", "Trade Risk", "Warnings"]}>
        {candidates.map((candidate) => (
          <Row key={candidate.ticker} candidate={candidate} selectedTicker={selectedTicker} onSelect={onSelect}>
            <Td className="font-bold">{candidate.rank}</Td>
            <TickerCell candidate={candidate} />
            <Td className="font-semibold">{candidate.suggested_entry_zone}</Td>
            <Td>{money(candidate.stop_loss_level)}</Td>
            <Td>{money(candidate.first_profit_target)}</Td>
            <Td>{money(candidate.second_profit_target)}</Td>
            <Td className={candidate.risk_reward_ratio >= 2 ? "font-bold text-buy" : "font-semibold text-caution"}>{candidate.risk_reward_ratio.toFixed(2)}</Td>
            <Td>{money(candidate.risk.risk_per_share)}</Td>
            <Td>{candidate.risk.suggested_position_size}</Td>
            <Td>{money(candidate.risk.total_trade_risk)}</Td>
            <Td className="truncate" title={candidate.risk.warnings.join("; ")}>{candidate.risk.warnings.length || "Clear"}</Td>
          </Row>
        ))}
      </TableShell>
    );
  }
  if (view === "quality") {
    return (
      <TableShell minWidth="1180px" headers={["Rank", "Ticker", "Score", "Confidence", "Decision", "Market Cap", "Float", "Spread", "Rel Vol", "Sector", "Risk Notes"]}>
        {candidates.map((candidate) => (
          <Row key={candidate.ticker} candidate={candidate} selectedTicker={selectedTicker} onSelect={onSelect}>
            <Td className="font-bold">{candidate.rank}</Td>
            <TickerCell candidate={candidate} />
            <Td className="font-black text-buy">{candidate.score.toFixed(2)}</Td>
            <Td>{candidate.confidence_score}/10</Td>
            <Td className="font-bold">{candidate.final_trade_decision}</Td>
            <Td>{compact(candidate.market_cap)}</Td>
            <Td>{compact(candidate.float_shares)}</Td>
            <Td className={candidate.spread_pct <= 0.25 ? "font-bold text-buy" : "font-bold text-caution"}>{pct(candidate.spread_pct)}</Td>
            <Td>{candidate.relative_volume.toFixed(2)}x</Td>
            <Td className="truncate" title={candidate.sector_momentum}>{candidate.sector_momentum}</Td>
            <Td className="truncate" title={candidate.risk_notes}>{candidate.risk_notes}</Td>
          </Row>
        ))}
      </TableShell>
    );
  }
  return (
    <div className="overflow-x-auto border border-line bg-white">
      <table className="min-w-[1480px] table-fixed text-left text-sm">
        <thead className="bg-slate-100 text-xs uppercase text-slate-600">
          <tr>
            <Th className="w-12">Rank</Th>
            <Th className="w-24">Ticker</Th>
            <Th className="w-28">Price</Th>
            <Th className="w-28">Premkt %</Th>
            <Th className="w-32">Vol x Avg</Th>
            <Th className="w-44">Catalyst</Th>
            <Th className="w-36">VWAP</Th>
            <Th className="w-48">Setup</Th>
            <Th className="w-36">Entry</Th>
            <Th className="w-28">Stop</Th>
            <Th className="w-28">Target 1</Th>
            <Th className="w-24">R/R</Th>
            <Th className="w-28">Confidence</Th>
            <Th className="w-64">Why Up</Th>
            <Th className="w-64">Why Fail</Th>
          </tr>
        </thead>
        <tbody>
          {candidates.map((candidate) => {
            const selected = candidate.ticker === selectedTicker;
            return (
              <tr key={candidate.ticker} className={`cursor-pointer border-t border-line hover:bg-slate-50 ${selected ? "bg-emerald-50" : ""}`} onClick={() => onSelect(candidate)}>
                <Td className="font-bold">{candidate.rank}</Td>
                <Td>
                  <div className="font-bold text-ink">{candidate.ticker}</div>
                  <div className="truncate text-xs text-slate-500" title={candidate.company_name}>{candidate.company_name}</div>
                </Td>
                <Td className="font-semibold">{money(candidate.current_premarket_price)}</Td>
                <Td className="font-bold text-buy">{pct(candidate.premarket_gain_pct)}</Td>
                <Td>
                  <div className="font-semibold">{candidate.premarket_volume_vs_avg.toFixed(2)}x</div>
                  <div className="text-xs text-slate-500">{compact(candidate.premarket_volume)}</div>
                </Td>
                <Td>
                  <div className="flex items-center gap-1 font-semibold text-ink">
                    {candidate.catalyst_confirmed ? <CheckCircle2 className="h-4 w-4 text-buy" /> : <AlertTriangle className="h-4 w-4 text-caution" />}
                    {candidate.catalyst_type}
                  </div>
                  <div className="truncate text-xs text-slate-500" title={candidate.main_catalyst}>{candidate.catalyst_freshness}</div>
                </Td>
                <Td>{candidate.vwap_status}</Td>
                <Td className="truncate" title={candidate.technical_setup}>{candidate.technical_setup}</Td>
                <Td className="font-semibold">{candidate.suggested_entry_zone}</Td>
                <Td>{money(candidate.stop_loss_level)}</Td>
                <Td>{money(candidate.first_profit_target)}</Td>
                <Td className={candidate.risk_reward_ratio >= 2 ? "font-bold text-buy" : "font-semibold text-caution"}>{candidate.risk_reward_ratio.toFixed(2)}</Td>
                <Td>
                  <span className={`inline-flex items-center gap-1 border px-2 py-1 text-xs font-bold ${candidate.final_trade_decision === "Strong Watch" ? "border-emerald-200 bg-emerald-50 text-buy" : "border-blue-200 bg-blue-50 text-blue-700"}`}>
                    <ShieldCheck className="h-3 w-3" />
                    {candidate.confidence_score}/10
                  </span>
                </Td>
                <Td className="truncate text-xs" title={candidate.why_could_move_up}>{candidate.why_could_move_up}</Td>
                <Td className="truncate text-xs" title={candidate.why_could_fail}>{candidate.why_could_fail}</Td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function TableShell({ headers, minWidth, children }: { headers: string[]; minWidth: string; children: ReactNode }) {
  return (
    <div className="overflow-x-auto border border-line bg-white">
      <table className="table-fixed text-left text-sm" style={{ minWidth }}>
        <thead className="bg-slate-100 text-xs uppercase text-slate-600">
          <tr>
            {headers.map((header) => (
              <Th key={header}>{header}</Th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

function Row({ candidate, selectedTicker, onSelect, children }: { candidate: ScannerCandidate; selectedTicker?: string; onSelect: (candidate: ScannerCandidate) => void; children: ReactNode }) {
  const selected = candidate.ticker === selectedTicker;
  return (
    <tr className={`cursor-pointer border-t border-line hover:bg-slate-50 ${selected ? "bg-emerald-50" : ""}`} onClick={() => onSelect(candidate)}>
      {children}
    </tr>
  );
}

function TickerCell({ candidate }: { candidate: ScannerCandidate }) {
  return (
    <Td>
      <div className="font-bold text-ink">{candidate.ticker}</div>
      <div className="truncate text-xs text-slate-500" title={candidate.company_name}>{candidate.company_name}</div>
    </Td>
  );
}

function Th({ children, className = "", title }: { children: ReactNode; className?: string; title?: string }) {
  return <th className={`px-3 py-2 font-bold ${className}`} title={title}>{children}</th>;
}

function Td({ children, className = "", title }: { children: ReactNode; className?: string; title?: string }) {
  return <td className={`px-3 py-2 align-top ${className}`} title={title}>{children}</td>;
}
