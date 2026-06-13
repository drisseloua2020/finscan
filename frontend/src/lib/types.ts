export type TradeDecision = "Strong Watch" | "Watchlist" | "No Trade" | "Avoid";

export interface ScannerRunRequest {
  mode: string;
  min_premarket_gain_pct: number;
  min_volume_vs_avg: number;
  min_market_cap: number;
  min_price: number;
  max_price_preferred: number;
  max_spread_pct: number;
  min_relative_volume: number;
  exclude_low_float: boolean;
  exclude_reverse_split: boolean;
  exclude_unconfirmed_catalysts: boolean;
  account_size: number;
  max_risk_per_trade_pct: number;
  max_daily_loss_pct: number;
  max_candidates: number;
}

export interface DataQualityCheck {
  label: string;
  status: string;
  severity: string;
  message: string;
  checked_at: string;
}

export interface Bar {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  vwap?: number;
}

export interface RiskPlan {
  suggested_entry_low: number;
  suggested_entry_high: number;
  stop_loss: number;
  target_1: number;
  target_2?: number;
  risk_per_share: number;
  reward_per_share: number;
  risk_reward_ratio: number;
  suggested_position_size: number;
  total_trade_risk: number;
  max_daily_loss_dollars: number;
  warnings: string[];
}

export interface ScoreBreakdown {
  factors: Record<string, number>;
  penalties: Record<string, number>;
  raw_score: number;
}

export interface ScannerCandidate {
  rank: number;
  ticker: string;
  company_name: string;
  current_premarket_price: number;
  premarket_gain_pct: number;
  premarket_volume: number;
  premarket_volume_vs_avg: number;
  relative_volume: number;
  market_cap: number;
  float_shares?: number | null;
  bid_ask_spread: number;
  spread_pct: number;
  main_catalyst: string;
  news_summary: string;
  catalyst_freshness: string;
  catalyst_type: string;
  catalyst_confirmed: boolean;
  sector_momentum: string;
  technical_setup: string;
  vwap_status: string;
  key_support_level: number;
  key_resistance_level: number;
  suggested_entry_zone: string;
  stop_loss_level: number;
  first_profit_target: number;
  second_profit_target?: number;
  risk_reward_ratio: number;
  confidence_score: number;
  why_could_move_up: string;
  why_could_fail: string;
  risk_notes: string;
  final_trade_decision: TradeDecision;
  score: number;
  score_breakdown: ScoreBreakdown;
  risk: RiskPlan;
  market_data_timestamp: string;
  news_data_timestamp?: string | null;
  source_references: string[];
  chart_bars: Bar[];
}

export interface NewsItem {
  headline: string;
  summary: string;
  source: string;
  url: string;
  published_at: string;
  catalyst_type: string;
  freshness_bucket: string;
  confirmed: boolean;
  credibility_score: number;
}

export interface CalendarEvent {
  label: string;
  event_type: string;
  scheduled_for: string;
  impact: string;
  actual?: string | null;
  expected?: string | null;
  prior?: string | null;
  source: string;
}

export interface CrossAssetQuote {
  symbol: string;
  name: string;
  asset_class: string;
  last: number;
  change: number;
  change_pct: number;
  source: string;
  data_timestamp: string;
}

export interface IndexCandleSeries {
  symbol: string;
  name: string;
  change_pct: number;
  last: number;
  source: string;
  data_timestamp: string;
  bars: Bar[];
}

export interface InsiderActivity {
  ticker: string;
  insider_name: string;
  relationship: string;
  transaction_date: string;
  transaction_type: string;
  cost?: number | null;
  shares?: number | null;
  value?: number | null;
  source: string;
}

export interface MarketContext {
  as_of: string;
  spy_change_pct: number;
  qqq_change_pct: number;
  iwm_change_pct: number;
  index_futures: Record<string, number>;
  sector_etf_changes: Record<string, number>;
  macro_headlines: NewsItem[];
  market_breadth: Record<string, number>;
  economic_calendar: CalendarEvent[];
  earnings_calendar: CalendarEvent[];
  cross_asset_quotes: CrossAssetQuote[];
  index_candles: IndexCandleSeries[];
  insider_activity: InsiderActivity[];
  risk_regime: string;
  data_sources: string[];
}

export interface ExcludedScannerItem {
  ticker: string;
  company_name: string;
  price: number;
  premarket_gain_pct: number;
  premarket_volume_vs_avg: number;
  relative_volume: number;
  market_cap: number;
  spread_pct: number;
  vwap_status: string;
  main_catalyst?: string | null;
  catalyst_confirmed?: boolean | null;
  decision: TradeDecision;
  score: number;
  reasons: string[];
  market_data_timestamp: string;
  news_data_timestamp?: string | null;
}

export interface ScannerResponse {
  scanner_run_id: string;
  mode: string;
  market_data_timestamp: string;
  news_data_timestamp?: string | null;
  generated_at: string;
  message: string;
  results: ScannerCandidate[];
  excluded: ExcludedScannerItem[];
  market_context: MarketContext;
  data_quality_checks: DataQualityCheck[];
  disclaimer: string;
}

export interface AdvisorProjection {
  horizon: string;
  base_case_pct: number;
  bull_case_pct: number;
  bear_case_pct: number;
  confidence: number;
  thesis: string;
  failure_conditions: string;
}

export interface AdvisorSignal {
  rank: number;
  ticker: string;
  company_name: string;
  category: string;
  sector: string;
  current_price: number;
  premarket_change_pct: number;
  premarket_volume_vs_avg: number;
  relative_volume: number;
  market_cap: number;
  vwap_status: string;
  signal: string;
  direction_score: number;
  intraday_confidence: number;
  catalyst_summary: string;
  technical_context: string;
  macro_sensitivity: string;
  key_level: number;
  risk_notes: string;
  projected_six_month: AdvisorProjection;
  projected_one_year: AdvisorProjection;
  data_timestamp: string;
  source: string;
}

export interface AdvisorResponse {
  as_of: string;
  market_data_timestamp: string;
  risk_regime: string;
  market_summary: string;
  index_candles: IndexCandleSeries[];
  mega_cap_signals: AdvisorSignal[];
  secondary_signals: AdvisorSignal[];
  possible_upside_movers: AdvisorSignal[];
  possible_downside_movers: AdvisorSignal[];
  assumptions: string[];
  warnings: string[];
  disclaimer: string;
}

export interface Alert {
  id: string;
  ticker: string;
  alert_type: string;
  threshold?: number | null;
  notes: string;
  created_at: string;
  active: boolean;
}

export interface ScannerRunSummary {
  scanner_run_id: string;
  mode: string;
  generated_at: string;
  market_data_timestamp: string;
  news_data_timestamp?: string | null;
  message: string;
  result_count: number;
  excluded_count: number;
}

export interface AlertEvent {
  alert_id: string;
  ticker: string;
  alert_type: string;
  triggered: boolean;
  message: string;
  price?: number | null;
  threshold?: number | null;
  generated_at: string;
  data_timestamp?: string | null;
}

export interface AlertEvaluationResponse {
  generated_at: string;
  active_alert_count: number;
  triggered_count: number;
  events: AlertEvent[];
}

export interface PortfolioItemCreate {
  ticker: string;
  company_name?: string;
  planned_entry?: number | null;
  stop_loss?: number | null;
  target_1?: number | null;
  quantity?: number | null;
  thesis?: string;
  risk_notes?: string;
  source_scanner_run_id?: string | null;
}

export interface PortfolioItem extends PortfolioItemCreate {
  id: string;
  active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ScannerPresetCreate {
  name: string;
  description: string;
  request: ScannerRunRequest;
}

export interface ScannerPreset extends ScannerPresetCreate {
  id: string;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}
