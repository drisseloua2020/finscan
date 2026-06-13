import { BellRing, History, RadioTower } from "lucide-react";
import { money, timeStamp } from "../lib/format";
import { AlertEvaluationResponse, ScannerRunSummary } from "../lib/types";

interface Props {
  history: ScannerRunSummary[];
  alerts?: AlertEvaluationResponse | null;
}

export function OperationalPanel({ history, alerts }: Props) {
  return (
    <div className="grid gap-3">
      <section className="border border-line bg-white p-3">
        <div className="mb-3 flex items-center gap-2 border-b border-line pb-2 text-xs font-bold uppercase text-slate-500">
          <History className="h-4 w-4" />
          Run History
        </div>
        <div className="space-y-2">
          {history.slice(0, 6).map((run) => (
            <div key={run.scanner_run_id} className="grid grid-cols-[1fr_auto] gap-2 border-b border-line pb-2 text-sm last:border-b-0 last:pb-0">
              <div>
                <div className="font-semibold text-ink">{run.message}</div>
                <div className="text-xs text-slate-500">{run.scanner_run_id.slice(0, 8)} | {run.mode}</div>
              </div>
              <div className="text-right">
                <div className="text-xs font-bold text-ink">{run.result_count} kept / {run.excluded_count} cut</div>
                <div className="text-xs text-slate-500">{timeStamp(run.generated_at)}</div>
              </div>
            </div>
          ))}
          {history.length === 0 && <div className="text-sm text-slate-600">No persisted scanner runs yet.</div>}
        </div>
      </section>

      <section className="border border-line bg-white p-3">
        <div className="mb-3 flex items-center gap-2 border-b border-line pb-2 text-xs font-bold uppercase text-slate-500">
          <BellRing className="h-4 w-4" />
          Alert Evaluation
        </div>
        <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-ink">
          <RadioTower className="h-4 w-4 text-buy" />
          {alerts ? `${alerts.triggered_count} triggered / ${alerts.active_alert_count} active` : "No alert evaluation yet"}
        </div>
        <div className="space-y-2">
          {alerts?.events.slice(0, 6).map((event) => (
            <div key={event.alert_id} className={`border px-2 py-2 text-sm ${event.triggered ? "border-emerald-200 bg-emerald-50" : "border-line bg-panel"}`}>
              <div className="flex items-center justify-between gap-2">
                <div className="font-bold text-ink">{event.ticker} {event.alert_type}</div>
                <div className={event.triggered ? "text-xs font-bold text-buy" : "text-xs font-bold text-slate-500"}>
                  {event.triggered ? "Triggered" : "Waiting"}
                </div>
              </div>
              <div className="mt-1 text-xs text-slate-600">{event.message}</div>
              {event.price && <div className="mt-1 text-xs text-slate-500">Price {money(event.price)} | {timeStamp(event.generated_at)}</div>}
            </div>
          ))}
          {alerts && alerts.events.length === 0 && <div className="text-sm text-slate-600">No active alerts.</div>}
        </div>
      </section>
    </div>
  );
}
