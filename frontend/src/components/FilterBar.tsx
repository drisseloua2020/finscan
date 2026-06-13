import { Play, RotateCcw } from "lucide-react";
import { ScannerRunRequest } from "../lib/types";

interface Props {
  value: ScannerRunRequest;
  loading: boolean;
  onChange: (next: ScannerRunRequest) => void;
  onSubmit: () => void;
  onReset: () => void;
}

export function FilterBar({ value, loading, onChange, onSubmit, onReset }: Props) {
  const setNumber = (key: keyof ScannerRunRequest, raw: string) => {
    onChange({ ...value, [key]: Number(raw) });
  };
  const setBoolean = (key: keyof ScannerRunRequest, checked: boolean) => {
    onChange({ ...value, [key]: checked });
  };
  return (
    <section className="border-b border-line bg-panel">
      <div className="mx-auto grid max-w-[1600px] gap-3 px-4 py-3 xl:grid-cols-[1fr_auto]">
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4 xl:grid-cols-8">
          <NumberField label="Premarket %" value={value.min_premarket_gain_pct} step="0.5" onChange={(raw) => setNumber("min_premarket_gain_pct", raw)} />
          <NumberField label="Vol x Avg" value={value.min_volume_vs_avg} step="0.25" onChange={(raw) => setNumber("min_volume_vs_avg", raw)} />
          <NumberField label="Rel Vol" value={value.min_relative_volume} step="0.25" onChange={(raw) => setNumber("min_relative_volume", raw)} />
          <NumberField label="Min Cap" value={value.min_market_cap} step="50000000" onChange={(raw) => setNumber("min_market_cap", raw)} />
          <NumberField label="Min Price" value={value.min_price} step="0.5" onChange={(raw) => setNumber("min_price", raw)} />
          <NumberField label="Max Spread %" value={value.max_spread_pct} step="0.05" onChange={(raw) => setNumber("max_spread_pct", raw)} />
          <NumberField label="Account" value={value.account_size} step="1000" onChange={(raw) => setNumber("account_size", raw)} />
          <NumberField label="Risk %" value={value.max_risk_per_trade_pct} step="0.1" onChange={(raw) => setNumber("max_risk_per_trade_pct", raw)} />
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <Toggle label="No Low Float" checked={value.exclude_low_float} onChange={(checked) => setBoolean("exclude_low_float", checked)} />
          <Toggle label="No Splits" checked={value.exclude_reverse_split} onChange={(checked) => setBoolean("exclude_reverse_split", checked)} />
          <Toggle label="Confirmed Only" checked={value.exclude_unconfirmed_catalysts} onChange={(checked) => setBoolean("exclude_unconfirmed_catalysts", checked)} />
          <button className="inline-flex h-10 items-center gap-2 border border-line bg-white px-3 text-sm font-semibold text-ink hover:bg-slate-50" onClick={onReset} type="button">
            <RotateCcw className="h-4 w-4" />
            Reset
          </button>
          <button className="inline-flex h-10 items-center gap-2 bg-ink px-4 text-sm font-semibold text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:bg-slate-400" onClick={onSubmit} type="button" disabled={loading}>
            <Play className="h-4 w-4" />
            {loading ? "Scanning" : "Run Scan"}
          </button>
        </div>
      </div>
    </section>
  );
}

function NumberField({ label, value, step, onChange }: { label: string; value: number; step: string; onChange: (value: string) => void }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-semibold uppercase text-slate-500">{label}</span>
      <input className="h-9 w-full border border-line bg-white px-2 text-sm font-semibold text-ink outline-none focus:border-slate-500" type="number" value={value} step={step} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function Toggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (checked: boolean) => void }) {
  return (
    <label className="inline-flex h-10 items-center gap-2 border border-line bg-white px-3 text-sm font-semibold text-ink">
      <input className="h-4 w-4 accent-slate-900" type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      {label}
    </label>
  );
}
