from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class CatalystType(str, Enum):
    earnings = "Earnings"
    guidance = "Guidance"
    fda = "FDA"
    contract = "Contract"
    analyst = "Analyst Action"
    ma = "M&A"
    ai_deal = "AI Deal"
    sector = "Sector Momentum"
    geopolitical = "Geopolitical"
    macro = "Macroeconomic"
    rates = "Interest Rates"
    inflation = "Inflation"
    oil_energy = "Oil/Energy"
    currency_bonds = "Currency/Bonds"
    other = "Other"


class FreshnessBucket(str, Enum):
    today = "Today"
    yesterday_after_close = "Yesterday After Close"
    last_week = "Last Week"
    last_month = "Last Month"
    stale = "Stale"


class TradeDecision(str, Enum):
    strong_watch = "Strong Watch"
    watchlist = "Watchlist"
    no_trade = "No Trade"
    avoid = "Avoid"


class AlertType(str, Enum):
    vwap_reclaim = "VWAP_RECLAIM"
    premarket_high_break = "PREMARKET_HIGH_BREAK"
    support_loss = "SUPPORT_LOSS"
    spread_warning = "SPREAD_WARNING"
    catalyst_detected = "CATALYST_DETECTED"
    score_threshold = "SCANNER_SCORE_ABOVE_THRESHOLD"


class Bar(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    vwap: Optional[float] = None


class NewsItem(BaseModel):
    headline: str
    summary: str
    source: str
    url: str
    published_at: datetime
    catalyst_type: CatalystType = CatalystType.other
    freshness_bucket: FreshnessBucket = FreshnessBucket.stale
    confirmed: bool = False
    credibility_score: float = Field(default=0.5, ge=0, le=1)


class CalendarEvent(BaseModel):
    label: str
    event_type: str
    scheduled_for: datetime
    impact: str = "Medium"
    actual: Optional[str] = None
    expected: Optional[str] = None
    prior: Optional[str] = None
    source: str = ""


class CrossAssetQuote(BaseModel):
    symbol: str
    name: str
    asset_class: str
    last: float
    change: float
    change_pct: float
    source: str = ""
    data_timestamp: datetime


class IndexCandleSeries(BaseModel):
    symbol: str
    name: str
    change_pct: float
    last: float
    source: str = ""
    data_timestamp: datetime
    bars: List[Bar] = Field(default_factory=list)


class InsiderActivity(BaseModel):
    ticker: str
    insider_name: str
    relationship: str
    transaction_date: datetime
    transaction_type: str
    cost: Optional[float] = None
    shares: Optional[int] = None
    value: Optional[float] = None
    source: str = ""


class StockSnapshot(BaseModel):
    ticker: str
    company_name: str
    exchange: str = "NASDAQ"
    sector: str
    industry: str = ""
    current_price: float
    previous_close: float
    premarket_high: float
    premarket_low: float
    premarket_volume: int
    avg_premarket_volume: int
    avg_daily_volume: int
    relative_volume: float
    market_cap: float
    float_shares: Optional[float] = None
    bid: float
    ask: float
    bid_size: int = 0
    ask_size: int = 0
    bars: List[Bar] = Field(default_factory=list)
    news: List[NewsItem] = Field(default_factory=list)
    quote_timestamp: datetime
    last_trade_timestamp: datetime
    data_source: str
    reverse_split_recent: bool = False
    social_hype_only: bool = False
    low_float_risk: bool = False


class MarketContext(BaseModel):
    as_of: datetime
    spy_change_pct: float
    qqq_change_pct: float
    iwm_change_pct: float
    index_futures: Dict[str, float] = Field(default_factory=dict)
    sector_etf_changes: Dict[str, float] = Field(default_factory=dict)
    macro_headlines: List[NewsItem] = Field(default_factory=list)
    market_breadth: Dict[str, float] = Field(default_factory=dict)
    economic_calendar: List[CalendarEvent] = Field(default_factory=list)
    earnings_calendar: List[CalendarEvent] = Field(default_factory=list)
    cross_asset_quotes: List[CrossAssetQuote] = Field(default_factory=list)
    index_candles: List[IndexCandleSeries] = Field(default_factory=list)
    insider_activity: List[InsiderActivity] = Field(default_factory=list)
    risk_regime: str = "Neutral"
    data_sources: List[str] = Field(default_factory=list)


class TechnicalSnapshot(BaseModel):
    vwap: float
    vwap_status: str
    premarket_gain_pct: float
    premarket_volume_vs_avg: float
    gap_pct: float
    momentum_score: float
    support_level: float
    resistance_level: float
    distance_from_vwap_pct: float
    distance_to_resistance_pct: float
    distance_to_support_pct: float
    setup_label: str


class RiskPlan(BaseModel):
    suggested_entry_low: float
    suggested_entry_high: float
    stop_loss: float
    target_1: float
    target_2: Optional[float]
    risk_per_share: float
    reward_per_share: float
    risk_reward_ratio: float
    suggested_position_size: int
    total_trade_risk: float
    max_daily_loss_dollars: float
    warnings: List[str] = Field(default_factory=list)


class ScoreBreakdown(BaseModel):
    factors: Dict[str, float]
    penalties: Dict[str, float]
    raw_score: float


class DataQualityCheck(BaseModel):
    label: str
    status: str
    severity: str
    message: str
    checked_at: datetime


class ScannerRunRequest(BaseModel):
    mode: str = "premarket"
    min_premarket_gain_pct: float = 3.0
    min_volume_vs_avg: float = 2.0
    min_market_cap: float = 500_000_000
    min_price: float = 2.0
    max_price_preferred: float = 50.0
    max_spread_pct: float = 0.75
    min_relative_volume: float = 2.0
    exclude_low_float: bool = True
    exclude_reverse_split: bool = True
    exclude_unconfirmed_catalysts: bool = False
    account_size: float = 25_000
    max_risk_per_trade_pct: float = 1.0
    max_daily_loss_pct: float = 3.0
    max_candidates: int = 25


class ScannerCandidate(BaseModel):
    rank: int
    ticker: str
    company_name: str
    current_premarket_price: float
    premarket_gain_pct: float
    premarket_volume: int
    premarket_volume_vs_avg: float
    relative_volume: float
    market_cap: float
    float_shares: Optional[float]
    bid_ask_spread: float
    spread_pct: float
    main_catalyst: str
    news_summary: str
    catalyst_freshness: FreshnessBucket
    catalyst_type: CatalystType
    catalyst_confirmed: bool
    sector_momentum: str
    technical_setup: str
    vwap_status: str
    key_support_level: float
    key_resistance_level: float
    suggested_entry_zone: str
    stop_loss_level: float
    first_profit_target: float
    second_profit_target: Optional[float]
    risk_reward_ratio: float
    confidence_score: int
    why_could_move_up: str
    why_could_fail: str
    risk_notes: str
    final_trade_decision: TradeDecision
    score: float
    score_breakdown: ScoreBreakdown
    risk: RiskPlan
    market_data_timestamp: datetime
    news_data_timestamp: Optional[datetime]
    source_references: List[str] = Field(default_factory=list)
    chart_bars: List[Bar] = Field(default_factory=list)


class ExcludedScannerItem(BaseModel):
    ticker: str
    company_name: str
    price: float
    premarket_gain_pct: float
    premarket_volume_vs_avg: float
    relative_volume: float
    market_cap: float
    spread_pct: float
    vwap_status: str
    main_catalyst: Optional[str] = None
    catalyst_confirmed: Optional[bool] = None
    decision: TradeDecision
    score: float
    reasons: List[str] = Field(default_factory=list)
    market_data_timestamp: datetime
    news_data_timestamp: Optional[datetime] = None


class ScannerRunResponse(BaseModel):
    scanner_run_id: str
    mode: str
    market_data_timestamp: datetime
    news_data_timestamp: Optional[datetime]
    generated_at: datetime
    message: str
    results: List[ScannerCandidate]
    excluded: List[ExcludedScannerItem] = Field(default_factory=list)
    market_context: MarketContext
    data_quality_checks: List[DataQualityCheck] = Field(default_factory=list)
    disclaimer: str


class AdvisorProjection(BaseModel):
    horizon: str
    base_case_pct: float
    bull_case_pct: float
    bear_case_pct: float
    confidence: int
    thesis: str
    failure_conditions: str


class AdvisorSignal(BaseModel):
    rank: int
    ticker: str
    company_name: str
    category: str
    sector: str
    current_price: float
    premarket_change_pct: float
    premarket_volume_vs_avg: float
    relative_volume: float
    market_cap: float
    vwap_status: str
    signal: str
    direction_score: float
    intraday_confidence: int
    catalyst_summary: str
    technical_context: str
    macro_sensitivity: str
    key_level: float
    risk_notes: str
    projected_six_month: AdvisorProjection
    projected_one_year: AdvisorProjection
    data_timestamp: datetime
    source: str


class AdvisorResponse(BaseModel):
    as_of: datetime
    market_data_timestamp: datetime
    risk_regime: str
    market_summary: str
    index_candles: List[IndexCandleSeries] = Field(default_factory=list)
    mega_cap_signals: List[AdvisorSignal] = Field(default_factory=list)
    secondary_signals: List[AdvisorSignal] = Field(default_factory=list)
    possible_upside_movers: List[AdvisorSignal] = Field(default_factory=list)
    possible_downside_movers: List[AdvisorSignal] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    disclaimer: str


class ScannerRunSummary(BaseModel):
    scanner_run_id: str
    mode: str
    generated_at: datetime
    market_data_timestamp: datetime
    news_data_timestamp: Optional[datetime]
    message: str
    result_count: int
    excluded_count: int


class AlertCreate(BaseModel):
    ticker: str
    alert_type: AlertType
    threshold: Optional[float] = None
    notes: str = ""


class Alert(AlertCreate):
    id: str
    created_at: datetime
    active: bool = True


class AlertEvent(BaseModel):
    alert_id: str
    ticker: str
    alert_type: AlertType
    triggered: bool
    message: str
    price: Optional[float] = None
    threshold: Optional[float] = None
    generated_at: datetime
    data_timestamp: Optional[datetime] = None


class AlertEvaluationResponse(BaseModel):
    generated_at: datetime
    active_alert_count: int
    triggered_count: int
    events: List[AlertEvent]


class PortfolioItemCreate(BaseModel):
    ticker: str
    company_name: str = ""
    planned_entry: Optional[float] = None
    stop_loss: Optional[float] = None
    target_1: Optional[float] = None
    quantity: Optional[int] = None
    thesis: str = ""
    risk_notes: str = ""
    source_scanner_run_id: Optional[str] = None


class PortfolioItem(PortfolioItemCreate):
    id: str
    active: bool = True
    created_at: datetime
    updated_at: datetime


class ScannerPresetCreate(BaseModel):
    name: str
    description: str = ""
    request: ScannerRunRequest = Field(default_factory=ScannerRunRequest)


class ScannerPreset(ScannerPresetCreate):
    id: str
    is_default: bool = False
    created_at: datetime
    updated_at: datetime
