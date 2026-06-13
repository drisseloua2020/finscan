# API Design

## Run Scanner

```http
POST /api/scanner/run
```

Returns a ranked set of candidates that pass the quality filters.

## Latest Results

```http
GET /api/scanner/results/latest
```

Returns the latest scanner run. If no run exists yet, the backend runs the scanner with default filters.

Use `refresh=true` to force a fresh provider call instead of returning the cached latest run:

```http
GET /api/scanner/results/latest?refresh=true
```

## Latest Results Table

```http
GET /api/scanner/results/latest/table
```

Returns a tab-separated table with the required morning scanner columns:

```text
Rank	Ticker	Price	Premarket %	Premarket Volume vs Avg	Catalyst	VWAP Status	Setup	Entry Zone	Stop Loss	Target 1	Risk/Reward	Confidence	Why It Could Move Up	Why It Could Fail
```

## Excluded Movers

```http
GET /api/scanner/results/latest/excluded
```

Returns rejected movers and the reason each was excluded from the main watchlist output.

## Ticker Detail

```http
GET /api/symbols/{ticker}/scanner-detail
```

Returns one candidate from the latest high-quality result set.

## Scanner Run History

```http
GET /api/scanner/runs?limit=25
GET /api/scanner/runs/{scanner_run_id}
```

The history endpoint returns persisted run summaries. The detail endpoint replays the full stored scanner response, including watchlist candidates, excluded movers, market context, timestamps, source references, score breakdowns, and risk payloads.

## Scanner Presets

```http
GET /api/scanner/presets
POST /api/scanner/presets
DELETE /api/scanner/presets/{preset_id}
```

Presets store reusable scanner request payloads. Default presets include:

- Balanced Morning
- Strict Quality
- VWAP Continuation

## Portfolio Watchlist

```http
GET /api/portfolio
POST /api/portfolio
DELETE /api/portfolio/{item_id}
```

Portfolio items store watchlist planning fields:

- Ticker
- Company name
- Planned entry
- Stop loss
- Target
- Quantity
- Thesis
- Risk notes
- Source scanner run id

## Market Context

```http
GET /api/market/context
```

Returns index, sector, macro, timestamp, and data-source context.

The market context object includes breadth, economic events, earnings events, and cross-asset quote groups used by the dashboard:

- Index futures
- Sector ETF changes
- Market breadth
- Macro headlines
- Economic calendar
- Earnings calendar
- Futures, commodities, forex, crypto, and bond quotes

Scanner responses also include `data_quality_checks`, which identify stale data, synthetic-provider mode, missing news coverage, or missing float coverage.

## Live Provider Mode

The API endpoints are provider-agnostic. To use live data, start the backend with a live provider and key:

```powershell
$env:DATA_PROVIDER="finnhub"
$env:FINNHUB_API_KEY="your-key"
$env:SCANNER_WATCHLIST="AAPL,MSFT,NVDA,AMZN,META,GOOGL,TSLA"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8003
```

Then call:

```http
GET /api/health
GET /api/scanner/results/latest?refresh=true
GET /api/advisor/market-moves
```

The current Finnhub adapter is watchlist-oriented and best for live quote/profile/news experimentation. A production premarket scanner should use a licensed provider that supplies premarket bars, volume, bid/ask quotes, corporate actions, float, and broad market snapshots.

## Alerts

```http
POST /api/alerts
POST /api/alerts/evaluate
GET /api/alerts
DELETE /api/alerts/{alert_id}
```

Supported alert types:

- `VWAP_RECLAIM`
- `PREMARKET_HIGH_BREAK`
- `SUPPORT_LOSS`
- `SPREAD_WARNING`
- `CATALYST_DETECTED`
- `SCANNER_SCORE_ABOVE_THRESHOLD`

`POST /api/alerts/evaluate` evaluates active alerts against the latest scanner output and returns triggered/waiting events.
