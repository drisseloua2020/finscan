import { AlertCircle, CheckCircle2, DatabaseZap } from "lucide-react";
import { timeStamp } from "../lib/format";
import { DataQualityCheck } from "../lib/types";

interface Props {
  checks: DataQualityCheck[];
}

export function DataQualityPanel({ checks }: Props) {
  return (
    <section className="border border-line bg-white">
      <div className="flex items-center gap-2 border-b border-line bg-slate-100 px-2 py-1.5 text-xs font-black uppercase text-slate-600">
        <DatabaseZap className="h-4 w-4" />
        Data Quality
      </div>
      <div className="space-y-2 p-2">
        {checks.map((check) => (
          <div key={check.label} className={`border px-2 py-2 text-xs ${check.status === "Pass" ? "border-emerald-200 bg-emerald-50" : "border-amber-200 bg-amber-50"}`}>
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1 font-black text-ink">
                {check.status === "Pass" ? <CheckCircle2 className="h-3.5 w-3.5 text-buy" /> : <AlertCircle className="h-3.5 w-3.5 text-caution" />}
                {check.label}
              </div>
              <div className={check.status === "Pass" ? "font-black text-buy" : "font-black text-caution"}>{check.status}</div>
            </div>
            <div className="mt-1 text-slate-600">{check.message}</div>
            <div className="mt-1 text-slate-500">{check.severity} | {timeStamp(check.checked_at)}</div>
          </div>
        ))}
      </div>
    </section>
  );
}
