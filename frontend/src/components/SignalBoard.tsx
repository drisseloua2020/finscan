import { AlertTriangle, CheckCircle2, Gauge, TrendingUp } from "lucide-react";
import { ReactNode } from "react";
import { compact, money, pct } from "../lib/format";
import { ExcludedScannerItem, ScannerCandidate } from "../lib/types";

interface Props {
  candidates: ScannerCandidate[];
  excluded: ExcludedScannerItem[];
  onSelect: (candidate: ScannerCandidate) => void;
}

export function SignalBoard({ candidates, excluded, onSelect }: Props) {
  const topVolume = [...candidates].sort((a, b) => b.premarket_volume_vs_avg - a.premarket_volume_vs_avg).slice(0, 5);
  const vwapNames = candidates.filter((candidate) => candidate.vwap_status.includes("VWAP")).slice(0, 5);
  const topRejected = [...excluded].sort((a, b) => b.premarket_gain_pct - a.premarket_gain_pct).slice(0, 5);

  return (
    <div className="grid gap-3 lg:grid-cols-2 2xl:grid-cols-4">
      <SignalPanel icon={<TrendingUp className="h-4 w-4" />} title="Top Bullish Setups">
        {candidates.slice(0, 6).map((candidate) => (
          <SignalButton key={candidate.ticker} ticker={candidate.ticker} label={`${pct(candidate.premarket_gain_pct)} | ${candidate.confidence_score}/10`} value={money(candidate.current_premarket_price)} onClick={() => onSelect(candidate)} />
        ))}
      </SignalPanel>
      <SignalPanel icon={<Gauge className="h-4 w-4" />} title="Unusual Volume">
        {topVolume.map((candidate) => (
          <SignalButton key={candidate.ticker} ticker={candidate.ticker} label={`${candidate.premarket_volume_vs_avg.toFixed(2)}x avg`} value={compact(candidate.premarket_volume)} onClick={() => onSelect(candidate)} />
        ))}
      </SignalPanel>
      <SignalPanel icon={<AlertTriangle className="h-4 w-4" />} title="Rejected Movers">
        {topRejected.map((item) => (
          <div key={item.ticker} className="grid grid-cols-[56px_1fr_auto] gap-2 border-b border-line py-1 text-xs last:border-b-0">
            <span className="font-black text-danger">{item.ticker}</span>
            <span className="truncate text-slate-600" title={item.reasons.join(" ")}>{item.reasons[0]}</span>
            <span className="font-bold text-danger">{pct(item.premarket_gain_pct)}</span>
          </div>
        ))}
      </SignalPanel>
      <SignalPanel icon={<CheckCircle2 className="h-4 w-4" />} title="VWAP Positive">
        {vwapNames.map((candidate) => (
          <SignalButton key={candidate.ticker} ticker={candidate.ticker} label={candidate.vwap_status} value={`${candidate.risk_reward_ratio.toFixed(2)} R/R`} onClick={() => onSelect(candidate)} />
        ))}
      </SignalPanel>
    </div>
  );
}

function SignalPanel({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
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

function SignalButton({ ticker, label, value, onClick }: { ticker: string; label: string; value: string; onClick: () => void }) {
  return (
    <button className="grid w-full grid-cols-[64px_1fr_auto] gap-2 border-b border-line py-1 text-left text-xs last:border-b-0 hover:bg-slate-50" type="button" onClick={onClick}>
      <span className="font-black text-buy">{ticker}</span>
      <span className="truncate text-slate-600">{label}</span>
      <span className="font-bold text-ink">{value}</span>
    </button>
  );
}
