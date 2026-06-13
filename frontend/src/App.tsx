import { useEffect, useMemo, useState } from "react";
import { CandidateDetail } from "./components/CandidateDetail";
import { DataQualityPanel } from "./components/DataQualityPanel";
import { FinvizHeader, NavItem } from "./components/FinvizHeader";
import { FilterBar } from "./components/FilterBar";
import { MarketSidebar } from "./components/MarketSidebar";
import { MarketContextStrip } from "./components/MarketContextStrip";
import { MarketIntelPanel } from "./components/MarketIntelPanel";
import { MenuPages } from "./components/MenuPages";
import { OperationalPanel } from "./components/OperationalPanel";
import { PresetBar } from "./components/PresetBar";
import { ScannerTable } from "./components/ScannerTable";
import { ScreenerToolbar, ScannerView, SortKey } from "./components/ScreenerToolbar";
import { SignalBoard } from "./components/SignalBoard";
import { addPortfolioItem, addScannerPreset, createBreakoutAlert, deletePortfolioItem, evaluateAlerts, fetchAdvisor, fetchApiHealth, fetchLatestScanner, fetchPortfolio, fetchRunHistory, fetchScannerPresets, getApiBase, runScanner } from "./lib/api";
import { AdvisorResponse, AlertEvaluationResponse, PortfolioItem, ScannerCandidate, ScannerPreset, ScannerResponse, ScannerRunRequest, ScannerRunSummary } from "./lib/types";

const DEFAULT_REQUEST: ScannerRunRequest = {
  mode: "premarket",
  min_premarket_gain_pct: 3,
  min_volume_vs_avg: 2,
  min_market_cap: 500_000_000,
  min_price: 2,
  max_price_preferred: 50,
  max_spread_pct: 0.75,
  min_relative_volume: 2,
  exclude_low_float: true,
  exclude_reverse_split: true,
  exclude_unconfirmed_catalysts: false,
  account_size: 25_000,
  max_risk_per_trade_pct: 1,
  max_daily_loss_pct: 3,
  max_candidates: 25
};

export default function App() {
  const [request, setRequest] = useState<ScannerRunRequest>(DEFAULT_REQUEST);
  const [response, setResponse] = useState<ScannerResponse | null>(null);
  const [selectedTicker, setSelectedTicker] = useState<string | undefined>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [alertStatus, setAlertStatus] = useState<string | null>(null);
  const [history, setHistory] = useState<ScannerRunSummary[]>([]);
  const [alertEvaluation, setAlertEvaluation] = useState<AlertEvaluationResponse | null>(null);
  const [portfolio, setPortfolio] = useState<PortfolioItem[]>([]);
  const [presets, setPresets] = useState<ScannerPreset[]>([]);
  const [advisor, setAdvisor] = useState<AdvisorResponse | null>(null);
  const [query, setQuery] = useState("");
  const [view, setView] = useState<ScannerView>("overview");
  const [sortKey, setSortKey] = useState<SortKey>("rank");
  const [activePage, setActivePage] = useState<NavItem>("Screener");
  const [apiStatus, setApiStatus] = useState<string>("Checking API");

  useEffect(() => {
    loadLatest();
    const id = window.setInterval(loadLatest, 60_000);
    return () => window.clearInterval(id);
  }, []);

  async function loadLatest(refresh = false) {
    try {
      setError(null);
      const latest = await fetchLatestScanner(refresh);
      const health = await fetchApiHealth();
      setApiStatus(`${health.status ?? "ok"} | ${health.provider ?? "provider"} | ${getApiBase()}`);
      setResponse(latest);
      refreshOperationalData();
      refreshAdvisor();
      if (!selectedTicker && latest.results[0]) {
        setSelectedTicker(latest.results[0].ticker);
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unable to load scanner data.";
      setError(message);
      setApiStatus(`API error | ${getApiBase()}`);
    } finally {
      setLoading(false);
    }
  }

  async function submitScan() {
    try {
      setLoading(true);
      setError(null);
      const next = await runScanner(request);
      const health = await fetchApiHealth();
      setApiStatus(`${health.status ?? "ok"} | ${health.provider ?? "provider"} | ${getApiBase()}`);
      setResponse(next);
      setSelectedTicker(next.results[0]?.ticker);
      refreshOperationalData();
      refreshAdvisor();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unable to run scanner.";
      setError(message);
      setApiStatus(`Scanner failed | ${getApiBase()}`);
    } finally {
      setLoading(false);
    }
  }

  async function addAlert(candidate: ScannerCandidate) {
    try {
      const alert = await createBreakoutAlert(candidate.ticker, candidate.key_resistance_level);
      setAlertStatus(`Alert ${alert.id.slice(0, 8)} added for ${candidate.ticker}.`);
      const evaluated = await evaluateAlerts();
      setAlertEvaluation(evaluated);
    } catch (err) {
      setAlertStatus(err instanceof Error ? err.message : "Unable to add alert.");
    }
  }

  async function refreshOperationalData() {
    try {
      const [nextHistory, nextAlerts, nextPortfolio, nextPresets] = await Promise.all([fetchRunHistory(8), evaluateAlerts(), fetchPortfolio(), fetchScannerPresets()]);
      setHistory(nextHistory);
      setAlertEvaluation(nextAlerts);
      setPortfolio(nextPortfolio);
      setPresets(nextPresets);
    } catch {
      // Operational panels are non-blocking; scanner results remain usable.
    }
  }

  async function refreshAdvisor() {
    try {
      setAdvisor(await fetchAdvisor());
    } catch {
      setAdvisor(null);
    }
  }

  async function saveCandidateToPortfolio(candidate: ScannerCandidate) {
    const entry = (candidate.risk.suggested_entry_low + candidate.risk.suggested_entry_high) / 2;
    await addPortfolioItem({
      ticker: candidate.ticker,
      company_name: candidate.company_name,
      planned_entry: Number(entry.toFixed(2)),
      stop_loss: candidate.stop_loss_level,
      target_1: candidate.first_profit_target,
      quantity: candidate.risk.suggested_position_size,
      thesis: candidate.why_could_move_up,
      risk_notes: candidate.risk_notes,
      source_scanner_run_id: response?.scanner_run_id ?? null,
    });
    setPortfolio(await fetchPortfolio());
  }

  async function removePortfolioItem(id: string) {
    await deletePortfolioItem(id);
    setPortfolio(await fetchPortfolio());
  }

  async function saveCurrentPreset() {
    const name = `Custom ${new Date().toLocaleTimeString()}`;
    const preset = await addScannerPreset({ name, description: "Saved from current dashboard filters.", request });
    setPresets((current) => [preset, ...current]);
  }

  function applyPreset(preset: ScannerPreset) {
    setRequest(preset.request);
  }

  const selectedCandidate = useMemo<ScannerCandidate | undefined>(
    () => response?.results.find((candidate) => candidate.ticker === selectedTicker) ?? response?.results[0],
    [response, selectedTicker]
  );

  const displayedCandidates = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    const filtered = (response?.results ?? []).filter((candidate) => {
      if (!normalizedQuery) return true;
      return [
        candidate.ticker,
        candidate.company_name,
        candidate.main_catalyst,
        candidate.catalyst_type,
        candidate.vwap_status,
        candidate.technical_setup,
        candidate.sector_momentum,
      ]
        .join(" ")
        .toLowerCase()
        .includes(normalizedQuery);
    });
    return [...filtered].sort((a, b) => {
      if (sortKey === "score") return b.score - a.score;
      if (sortKey === "gain") return b.premarket_gain_pct - a.premarket_gain_pct;
      if (sortKey === "volume") return b.premarket_volume_vs_avg - a.premarket_volume_vs_avg;
      if (sortKey === "rr") return b.risk_reward_ratio - a.risk_reward_ratio;
      if (sortKey === "spread") return a.spread_pct - b.spread_pct;
      return a.rank - b.rank;
    });
  }, [query, response?.results, sortKey]);

  return (
    <div className="min-h-screen bg-panel text-ink">
      <FinvizHeader query={query} loading={loading} activeItem={activePage} onQueryChange={setQuery} onNavChange={setActivePage} onRefresh={() => loadLatest(true)} />

      {activePage === "Screener" && <FilterBar value={request} loading={loading} onChange={setRequest} onSubmit={submitScan} onReset={() => setRequest(DEFAULT_REQUEST)} />}

      {response && (
        <MarketContextStrip context={response.market_context} marketTimestamp={response.market_data_timestamp} newsTimestamp={response.news_data_timestamp} />
      )}

      <main className="mx-auto grid max-w-[1660px] gap-3 px-3 py-3 xl:grid-cols-[280px_minmax(0,1fr)_420px]">
        {response && <MarketSidebar context={response.market_context} />}

        <section className="space-y-3">
          <div className="flex flex-col gap-2 border border-line bg-white px-3 py-2 md:flex-row md:items-center md:justify-between">
            <div>
              <div className="text-sm font-bold text-ink">{response?.message ?? "Loading scanner..."}</div>
              <div className="mt-1 text-xs font-semibold text-slate-500">{apiStatus}</div>
            </div>
            <div className="text-xs font-semibold text-slate-500">Run ID: {response?.scanner_run_id ?? "-"}</div>
          </div>

          {error && <div className="border border-red-200 bg-red-50 px-3 py-2 text-sm font-semibold text-danger">{error}</div>}

          {activePage === "Screener" ? (
            <>
              <PresetBar presets={presets} activeRequest={request} onApply={applyPreset} onSave={saveCurrentPreset} />

              {response && <SignalBoard candidates={response.results} excluded={response.excluded} onSelect={(candidate) => setSelectedTicker(candidate.ticker)} />}

              <ScreenerToolbar view={view} sortKey={sortKey} resultCount={displayedCandidates.length} totalCount={response?.results.length ?? 0} onViewChange={setView} onSortChange={setSortKey} />

              <ScannerTable candidates={displayedCandidates} selectedTicker={selectedCandidate?.ticker} view={view} onSelect={(candidate) => setSelectedTicker(candidate.ticker)} />
            </>
          ) : response ? (
            <MenuPages page={activePage} response={response} advisor={advisor} candidates={displayedCandidates} selectedCandidate={selectedCandidate} history={history} alerts={alertEvaluation} portfolio={portfolio} onSelect={(candidate) => setSelectedTicker(candidate.ticker)} onAddPortfolio={saveCandidateToPortfolio} onDeletePortfolio={removePortfolioItem} />
          ) : (
            <div className="border border-line bg-white p-4 text-sm font-semibold text-slate-600">Loading...</div>
          )}

          {response && (
            <div className="border border-line bg-white p-3 text-xs leading-5 text-slate-600">
              {response.disclaimer}
            </div>
          )}
        </section>

        <aside className="space-y-3">
          {response && <DataQualityPanel checks={response.data_quality_checks} />}
          <CandidateDetail candidate={selectedCandidate} alertStatus={alertStatus} onCreateAlert={addAlert} onAddPortfolio={saveCandidateToPortfolio} />
          {response && <MarketIntelPanel context={response.market_context} excluded={response.excluded} />}
          <OperationalPanel history={history} alerts={alertEvaluation} />
        </aside>
      </main>
    </div>
  );
}
