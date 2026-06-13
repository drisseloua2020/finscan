CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS symbols (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ticker TEXT UNIQUE NOT NULL,
    company_name TEXT NOT NULL,
    exchange TEXT,
    sector TEXT,
    industry TEXT,
    market_cap NUMERIC,
    float_shares NUMERIC,
    is_active BOOLEAN DEFAULT TRUE,
    reverse_split_recent BOOLEAN DEFAULT FALSE,
    last_updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS market_quotes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol_id UUID REFERENCES symbols(id),
    bid NUMERIC,
    ask NUMERIC,
    last_price NUMERIC,
    bid_size NUMERIC,
    ask_size NUMERIC,
    spread NUMERIC,
    spread_pct NUMERIC,
    data_timestamp TIMESTAMPTZ NOT NULL,
    provider TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_market_quotes_symbol_ts ON market_quotes(symbol_id, data_timestamp DESC);

CREATE TABLE IF NOT EXISTS intraday_bars (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol_id UUID REFERENCES symbols(id),
    timeframe TEXT NOT NULL,
    open NUMERIC NOT NULL,
    high NUMERIC NOT NULL,
    low NUMERIC NOT NULL,
    close NUMERIC NOT NULL,
    volume NUMERIC NOT NULL,
    vwap NUMERIC,
    bar_timestamp TIMESTAMPTZ NOT NULL,
    provider TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_intraday_bars_symbol_ts ON intraday_bars(symbol_id, timeframe, bar_timestamp DESC);

CREATE TABLE IF NOT EXISTS news_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol_id UUID REFERENCES symbols(id),
    headline TEXT NOT NULL,
    summary TEXT,
    url TEXT,
    source TEXT,
    catalyst_type TEXT,
    freshness_bucket TEXT,
    is_confirmed BOOLEAN DEFAULT FALSE,
    credibility_score NUMERIC,
    published_at TIMESTAMPTZ NOT NULL,
    ingested_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_news_symbol_published ON news_items(symbol_id, published_at DESC);

CREATE TABLE IF NOT EXISTS market_context_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    spy_change_pct NUMERIC,
    qqq_change_pct NUMERIC,
    iwm_change_pct NUMERIC,
    index_futures JSONB,
    sector_etf_changes JSONB,
    risk_regime TEXT,
    data_sources JSONB,
    data_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scanner_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_type TEXT NOT NULL,
    request_payload JSONB,
    market_data_timestamp TIMESTAMPTZ,
    news_data_timestamp TIMESTAMPTZ,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    status TEXT NOT NULL,
    disclaimer TEXT
);

CREATE TABLE IF NOT EXISTS scanner_run_snapshots (
    scanner_run_id TEXT PRIMARY KEY,
    generated_at TEXT NOT NULL,
    mode TEXT NOT NULL,
    market_data_timestamp TEXT NOT NULL,
    news_data_timestamp TEXT,
    message TEXT NOT NULL,
    result_count INTEGER NOT NULL,
    excluded_count INTEGER NOT NULL,
    request_json TEXT NOT NULL,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_scanner_run_snapshots_generated
ON scanner_run_snapshots(generated_at DESC);

CREATE TABLE IF NOT EXISTS scanner_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scanner_run_id UUID REFERENCES scanner_runs(id),
    symbol_id UUID REFERENCES symbols(id),
    rank INTEGER,
    score NUMERIC,
    confidence_score INTEGER,
    decision TEXT,
    price NUMERIC,
    premarket_gain_pct NUMERIC,
    premarket_volume NUMERIC,
    premarket_volume_vs_avg NUMERIC,
    relative_volume NUMERIC,
    market_cap NUMERIC,
    float_shares NUMERIC,
    spread NUMERIC,
    spread_pct NUMERIC,
    vwap_status TEXT,
    support_level NUMERIC,
    resistance_level NUMERIC,
    entry_low NUMERIC,
    entry_high NUMERIC,
    stop_loss NUMERIC,
    target_1 NUMERIC,
    target_2 NUMERIC,
    risk_reward NUMERIC,
    main_catalyst TEXT,
    catalyst_type TEXT,
    catalyst_freshness TEXT,
    catalyst_confirmed BOOLEAN,
    why_move_up TEXT,
    why_fail TEXT,
    risk_notes TEXT,
    score_breakdown JSONB,
    risk_payload JSONB,
    source_references JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scanner_results_run_rank ON scanner_results(scanner_run_id, rank);
CREATE INDEX IF NOT EXISTS idx_scanner_results_symbol_created ON scanner_results(symbol_id, created_at DESC);

CREATE TABLE IF NOT EXISTS scanner_exclusions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scanner_run_id UUID REFERENCES scanner_runs(id),
    symbol_id UUID REFERENCES symbols(id),
    price NUMERIC,
    premarket_gain_pct NUMERIC,
    premarket_volume_vs_avg NUMERIC,
    relative_volume NUMERIC,
    market_cap NUMERIC,
    spread_pct NUMERIC,
    vwap_status TEXT,
    main_catalyst TEXT,
    catalyst_confirmed BOOLEAN,
    decision TEXT,
    score NUMERIC,
    reasons JSONB,
    market_data_timestamp TIMESTAMPTZ,
    news_data_timestamp TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scanner_exclusions_run_score ON scanner_exclusions(scanner_run_id, score DESC);

CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID,
    symbol_id UUID REFERENCES symbols(id),
    alert_type TEXT NOT NULL,
    threshold NUMERIC,
    notes TEXT,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS portfolio_items (
    id TEXT PRIMARY KEY,
    ticker TEXT NOT NULL,
    company_name TEXT,
    planned_entry NUMERIC,
    stop_loss NUMERIC,
    target_1 NUMERIC,
    quantity INTEGER,
    thesis TEXT,
    risk_notes TEXT,
    source_scanner_run_id TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_portfolio_items_ticker_active ON portfolio_items(ticker, active);

CREATE TABLE IF NOT EXISTS scanner_presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    request_json TEXT NOT NULL,
    is_default INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID,
    event_type TEXT NOT NULL,
    entity_type TEXT,
    entity_id UUID,
    payload JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);
