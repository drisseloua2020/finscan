import { SlidersHorizontal } from "lucide-react";

export type ScannerView = "overview" | "technical" | "news" | "risk" | "quality";
export type SortKey = "rank" | "score" | "gain" | "volume" | "rr" | "spread";

interface Props {
  view: ScannerView;
  sortKey: SortKey;
  resultCount: number;
  totalCount: number;
  onViewChange: (view: ScannerView) => void;
  onSortChange: (sortKey: SortKey) => void;
}

const views: ScannerView[] = ["overview", "technical", "news", "risk", "quality"];
const sortOptions: Array<{ label: string; value: SortKey }> = [
  { label: "Rank", value: "rank" },
  { label: "Score", value: "score" },
  { label: "Premarket %", value: "gain" },
  { label: "Volume x Avg", value: "volume" },
  { label: "Risk/Reward", value: "rr" },
  { label: "Spread", value: "spread" }
];

export function ScreenerToolbar({ view, sortKey, resultCount, totalCount, onViewChange, onSortChange }: Props) {
  return (
    <div className="border border-line bg-white">
      <div className="flex flex-col gap-2 border-b border-line bg-slate-100 px-2 py-2 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-2 text-xs font-black uppercase text-slate-600">
          <SlidersHorizontal className="h-4 w-4" />
          Screener
          <span className="font-semibold normal-case text-slate-500">{resultCount} shown / {totalCount} total</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {views.map((item) => (
            <button key={item} className={`border px-2 py-1 text-xs font-bold uppercase ${view === item ? "border-slate-800 bg-slate-800 text-white" : "border-line bg-white text-slate-700 hover:bg-slate-50"}`} type="button" onClick={() => onViewChange(item)}>
              {item}
            </button>
          ))}
          <select className="border border-line bg-white px-2 py-1 text-xs font-bold uppercase text-slate-700" value={sortKey} onChange={(event) => onSortChange(event.target.value as SortKey)}>
            {sortOptions.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </div>
      </div>
    </div>
  );
}
