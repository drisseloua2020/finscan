# Intraday Bullish Scanner

End-to-end U.S. morning-session stock scanner built from the requested fintech specification.

The app combines a Python FastAPI backend with a React/TypeScript dashboard. It ranks only realistic bullish intraday watchlist candidates and includes catalyst freshness, VWAP status, liquidity, bid/ask spread, sector context, risk/reward, position sizing, warnings, and failure reasons.

This product is for informational and educational use only. It is not financial advice, a recommendation to buy or sell, or a guarantee of performance.

## What Is Implemented

- FastAPI REST backend
- React + TypeScript + Tailwind dashboard
- Finviz-inspired dense screener table and market context strip
- Finviz-inspired breadth, macro headline, earnings calendar, and rejected-mover panels
- Finviz-inspired top navigation, ticker search, signal boards, sector heatmap, and cross-asset quote tables
- Screener view modes: overview, technical, news, risk, and quality
- Pluggable data-provider interface
- Dynamic synthetic provider for immediate local use
- Finnhub watchlist adapter for live quote/profile/news experimentation
- News catalyst classification and freshness handling
- Premarket gain, relative volume, liquidity, spread, and market-cap filters
- VWAP, support, resistance, premarket structure, and momentum calculations
- Ranking engine with transparent score breakdown
- Risk engine with entry zone, stop, targets, risk/reward, position size, and warnings
- Explainability engine with bullish and failure reasons
- Alert API and dashboard alert action
- Exact TSV export for the requested morning scanner table format
- Rejected-mover audit trail with exclusion reasons
- Persistent scanner-run history using a portable SQLAlchemy snapshot repository
- Evaluated alert triggers against the latest scanner output
- Frontend API fallback across common local backend ports with visible scanner/API status
- Saved portfolio/watchlist items with planned entry, stop, target, quantity, thesis, and risk notes
- Scanner presets for reusable morning scanner configurations
- Data-quality checks for freshness, provider mode, news coverage, and float coverage
- PostgreSQL production schema
- Docker Compose for backend, frontend, Postgres, and Redis

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs at:

```text
http://localhost:8000
```

API docs:

```text
http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at:

```text
http://localhost:5173
```

## Docker

```bash
docker compose up --build
```

Services:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- Postgres: `localhost:5432`
- Redis: `localhost:6379`

## Dashboard Layout

The UI is arranged as a dense research workstation:

- Top navigation and ticker/catalyst search
- Filter strip for scanner thresholds and risk settings
- Market context strip with timestamps and breadth
- Left column with market breadth, sector map, futures, commodities, forex, crypto, and bonds
- Center column with signal boards and tabbed screener views
- Right column with selected ticker chart, catalyst, technicals, risk plan, news, calendar, rejected movers, run history, and alert evaluation

See `docs/TAB_REQUIREMENTS.md` for the product-readiness checklist behind each menu tab.

## Live Data

The default provider is:

```text
DATA_PROVIDER=dynamic
```

The dynamic provider uses clearly labeled synthetic, time-varying data so the product can be evaluated without paid API keys. It is not live market data.

To use the Finnhub watchlist adapter:

```text
DATA_PROVIDER=finnhub
FINNHUB_API_KEY=your-key
SCANNER_WATCHLIST=IONQ,RKLB,SOFI,HIMS,PLTR
```

Then restart the backend. The existing scanner endpoints will return live-provider payloads:

```http
GET  /api/health
GET  /api/scanner/results/latest?refresh=true
POST /api/scanner/run
GET  /api/advisor/market-moves
```

The current Finnhub adapter is suitable for live quote/profile/news experimentation on a configured watchlist. Production-grade broad premarket scanning needs a licensed provider with premarket aggregates, bid/ask quotes, volume, float, corporate actions, and market-wide mover snapshots.

For production-grade broad market scanning, connect a licensed provider such as Polygon.io, Alpaca, IEX Cloud, Benzinga, Dow Jones, Reuters, or another data vendor that permits real-time redistribution and premarket access.

## Core API

```http
POST /api/scanner/run
GET  /api/scanner/results/latest
GET  /api/scanner/results/latest/table
GET  /api/scanner/results/latest/excluded
GET  /api/scanner/runs
GET  /api/scanner/runs/{scanner_run_id}
GET  /api/scanner/presets
POST /api/scanner/presets
DELETE /api/scanner/presets/{preset_id}
GET  /api/symbols/{ticker}/scanner-detail
GET  /api/market/context
POST /api/alerts
POST /api/alerts/evaluate
GET  /api/alerts
DELETE /api/alerts/{alert_id}
GET  /api/portfolio
POST /api/portfolio
DELETE /api/portfolio/{item_id}
```

Example scanner run:

```json
{
  "mode": "premarket",
  "min_premarket_gain_pct": 3,
  "min_volume_vs_avg": 2,
  "min_market_cap": 500000000,
  "min_price": 2,
  "max_spread_pct": 0.75,
  "min_relative_volume": 2,
  "exclude_low_float": true,
  "exclude_reverse_split": true,
  "exclude_unconfirmed_catalysts": false,
  "account_size": 25000,
  "max_risk_per_trade_pct": 1,
  "max_daily_loss_pct": 3,
  "max_candidates": 25
}
```

## Project Structure

```text
backend/
  app/
    api/
    core/
    db/
    models/
    providers/
    services/
frontend/
  src/
    components/
    lib/
docs/
infra/
```

## Tests

```bash
cd backend
pytest
```

The included tests verify that the demo scanner returns only watchlist-quality candidates and can correctly return the required no-setup message under strict filters.

## Local Restart Runbook

If the browser points at an old app or the backend returns `404` for newer routes, stop the old listeners and restart:

```powershell
netstat -ano | Select-String ':8003'
netstat -ano | Select-String ':5174'
Stop-Process -Id <backend_pid>,<frontend_pid> -Force

cd C:\Users\dripr\OneDrive\Documents\StockAnalyzer\backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8003
```

In another PowerShell window:

```powershell
cd C:\Users\dripr\OneDrive\Documents\StockAnalyzer\frontend
$env:VITE_API_BASE_URL="http://127.0.0.1:8003/api"
npm run dev -- --host 127.0.0.1 --port 5174
```

## Finviz Reference

Finviz is used as a product-layout reference for dense scanner tables, signal labels, breadth/context panels, headlines, calendars, futures/market context, and explicit data-delay disclosure. This app does not scrape Finviz as a data provider.
