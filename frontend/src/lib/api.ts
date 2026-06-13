import { AdvisorResponse, Alert, AlertEvaluationResponse, PortfolioItem, PortfolioItemCreate, ScannerPreset, ScannerPresetCreate, ScannerResponse, ScannerRunRequest, ScannerRunSummary } from "./types";

const configuredBase = import.meta.env.VITE_API_BASE_URL;
const fallbackBases = [
  "http://127.0.0.1:8003/api",
  "http://127.0.0.1:8002/api",
  "http://127.0.0.1:8001/api",
  "http://127.0.0.1:8000/api",
  "http://localhost:8003/api",
  "http://localhost:8002/api",
  "http://localhost:8001/api",
  "http://localhost:8000/api"
];

const apiBases = Array.from(new Set([configuredBase, ...fallbackBases].filter(Boolean))) as string[];
let activeApiBase = apiBases[0];

export function getApiBase(): string {
  return activeApiBase;
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const errors: string[] = [];
  const bases = Array.from(new Set([activeApiBase, ...apiBases]));
  for (const base of bases) {
    try {
      const response = await fetch(`${base}${path}`, init);
      if (response.ok) {
        activeApiBase = base;
        return response;
      }
      errors.push(`${base}${path} returned ${response.status}`);
    } catch (error) {
      errors.push(`${base}${path} failed: ${error instanceof Error ? error.message : "network error"}`);
    }
  }
  throw new Error(`API unavailable. Tried: ${errors.join(" | ")}`);
}

export async function fetchLatestScanner(refresh = false): Promise<ScannerResponse> {
  const response = await request(`/scanner/results/latest${refresh ? "?refresh=true" : ""}`);
  return response.json();
}

export async function fetchAdvisor(): Promise<AdvisorResponse> {
  const response = await request("/advisor/market-moves");
  return response.json();
}

export async function runScanner(payload: ScannerRunRequest): Promise<ScannerResponse> {
  const response = await request("/scanner/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return response.json();
}

export async function createBreakoutAlert(ticker: string, threshold: number): Promise<Alert> {
  const response = await request("/alerts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ticker,
      alert_type: "PREMARKET_HIGH_BREAK",
      threshold,
      notes: "Created from scanner detail panel"
    })
  });
  return response.json();
}

export function latestScannerTableUrl(): string {
  return `${activeApiBase}/scanner/results/latest/table`;
}

export async function fetchRunHistory(limit = 10): Promise<ScannerRunSummary[]> {
  const response = await request(`/scanner/runs?limit=${limit}`);
  return response.json();
}

export async function evaluateAlerts(): Promise<AlertEvaluationResponse> {
  const response = await request("/alerts/evaluate", { method: "POST" });
  return response.json();
}

export async function fetchApiHealth(): Promise<Record<string, string>> {
  const response = await request("/health");
  return response.json();
}

export async function fetchPortfolio(): Promise<PortfolioItem[]> {
  const response = await request("/portfolio");
  return response.json();
}

export async function addPortfolioItem(payload: PortfolioItemCreate): Promise<PortfolioItem> {
  const response = await request("/portfolio", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return response.json();
}

export async function deletePortfolioItem(id: string): Promise<void> {
  await request(`/portfolio/${id}`, { method: "DELETE" });
}

export async function fetchScannerPresets(): Promise<ScannerPreset[]> {
  const response = await request("/scanner/presets");
  return response.json();
}

export async function addScannerPreset(payload: ScannerPresetCreate): Promise<ScannerPreset> {
  const response = await request("/scanner/presets", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return response.json();
}
