# Architecture

## Product Flow

```mermaid
flowchart TD
    A[Market Data Provider] --> B[Data Provider Adapter]
    C[News Provider] --> B
    B --> D[Scanner Service]
    D --> E[Technical Analysis]
    D --> F[News Intelligence]
    D --> G[Risk Engine]
    D --> H[Ranking Engine]
    D --> I[Explainability Engine]
    D --> N[Exclusion Audit]
    H --> J[FastAPI REST API]
    I --> J
    N --> J
    J --> O[Scanner Snapshot Repository]
    J --> K[React Dashboard]
    J --> L[Alerts API]
    J --> M[Audit/PostgreSQL Schema]
```

## Backend Modules

- `providers`: Normalizes market and news feeds into scan-ready snapshots.
- `news_intelligence`: Selects, classifies, and scores catalysts.
- `technical_analysis`: Calculates VWAP, support, resistance, gap, and momentum.
- `risk_engine`: Produces entry zones, stops, targets, position size, and risk warnings.
- `scoring`: Ranks candidates with transparent weighted factors and penalties.
- `scanner`: Coordinates filters, ranking, explainability, and API response shape.
- `scanner`: Also produces an exclusion audit list so weak movers are explainable without appearing in the main watchlist.
- `alerts`: In-memory alert service for MVP; PostgreSQL schema is included for production persistence.
- `db.repository`: SQLAlchemy scanner-run snapshot repository for local SQLite and PostgreSQL-compatible persistence.

## Data Provider Strategy

The scanner is intentionally provider-agnostic. Production deployments should use licensed real-time sources for:

- Quotes
- Trades
- Premarket bars
- Daily average volume
- Market cap
- Float
- Corporate actions
- News
- Analyst actions
- FDA decisions
- Earnings calendars
- Sector ETF movement
- Index futures or proxy ETFs

The default synthetic provider exists to make product evaluation immediate and safe. It must not be treated as live trading data.

## Safety Guardrails

The scanner filters out:

- Penny stocks
- Market caps below the configured threshold
- Weak volume
- Wide spreads
- No-news movers
- Recent reverse-split profiles
- Social-media-only movers
- Low-float manipulation candidates
- Candidates below VWAP

The output is a watchlist quality score, not a probability forecast.

## Finviz-Inspired Dashboard Elements

The dashboard borrows product patterns from Finviz's public screener page:

- Compact market context strip
- Breadth-like statistics
- Signal/ranked ticker table
- Screener view tabs and search
- Sector heatmap-style blocks
- News and calendar panels
- Futures/sector context
- Cross-asset quote tables for futures, commodities, forex, crypto, and bonds
- Clear data-source and timestamp disclosure

It intentionally does not scrape Finviz. Production data should come from licensed providers.
