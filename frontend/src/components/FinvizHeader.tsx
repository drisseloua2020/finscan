import { Download, RefreshCw, Search, ShieldCheck } from "lucide-react";
import { latestScannerTableUrl } from "../lib/api";

export const navItems = ["Home", "News", "Screener", "Advisor", "Charts", "Maps", "Groups", "Portfolio", "Insider", "Futures", "Forex", "Crypto", "Calendar"] as const;
export type NavItem = (typeof navItems)[number];

interface Props {
  query: string;
  loading: boolean;
  activeItem: NavItem;
  onQueryChange: (value: string) => void;
  onNavChange: (item: NavItem) => void;
  onRefresh: () => void;
}

export function FinvizHeader({ query, loading, activeItem, onQueryChange, onNavChange, onRefresh }: Props) {
  return (
    <header className="border-b border-slate-300 bg-[#eef1f5]">
      <div className="mx-auto max-w-[1660px] px-3 pt-3">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-buy" />
            <div>
              <h1 className="text-2xl font-black tracking-normal text-ink">Intraday Scanner</h1>
              <div className="text-xs font-semibold uppercase text-slate-500">Bullish morning setups | risk managed</div>
            </div>
          </div>
          <div className="flex flex-1 flex-col gap-2 md:flex-row lg:max-w-3xl">
            <label className="relative flex-1">
              <Search className="pointer-events-none absolute left-2 top-2.5 h-4 w-4 text-slate-400" />
              <input
                className="h-9 w-full border border-slate-400 bg-white pl-8 pr-2 text-sm font-semibold text-ink outline-none focus:border-slate-700"
                placeholder="Search ticker, catalyst, sector, or setup"
                value={query}
                onChange={(event) => onQueryChange(event.target.value)}
              />
            </label>
            <a className="inline-flex h-9 items-center justify-center gap-2 border border-slate-400 bg-white px-3 text-sm font-bold text-ink hover:bg-slate-100" href={latestScannerTableUrl()} target="_blank" rel="noreferrer">
              <Download className="h-4 w-4" />
              Export
            </a>
            <button className="inline-flex h-9 items-center justify-center gap-2 border border-slate-400 bg-white px-3 text-sm font-bold text-ink hover:bg-slate-100 disabled:opacity-50" onClick={onRefresh} disabled={loading} type="button">
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>
        <nav className="mt-3 flex flex-wrap border border-slate-300 bg-slate-800 text-xs font-bold uppercase text-white">
          {navItems.map((item) => (
            <button key={item} className={`border-r border-slate-600 px-3 py-2 hover:bg-slate-700 ${activeItem === item ? "bg-buy" : ""}`} type="button" onClick={() => onNavChange(item)}>
              {item}
            </button>
          ))}
        </nav>
      </div>
    </header>
  );
}
