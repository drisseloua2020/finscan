# Tab Product Requirements

This document defines what each top-level tab needs to be product-ready for the intraday scanner.

## Home

Purpose: morning command center.

Implemented:

- Candidate count, average score, top setup, modeled risk
- Market pulse for SPY, QQQ, IWM
- Signal boards
- Recent scanner runs
- Alert evaluation summary

## News

Purpose: catalyst and market-news triage.

Implemented:

- Macro headlines
- Confirmed ticker catalysts
- Rejected-mover news-risk explanations
- Confirmation/freshness indicators

Production data sources:

- Licensed financial news provider
- Analyst actions
- Earnings headlines
- FDA and regulatory feeds
- SEC filings

## Screener

Purpose: primary ranked scanner output.

Implemented:

- Scanner filters
- API health/status visibility
- Data-quality checks
- Reusable scanner presets
- Search
- Sorting
- Views: overview, technical, news, risk, quality
- TSV export
- Candidate detail panel
- Rejected mover audit trail

## Charts

Purpose: technical review.

Implemented:

- Selected ticker chart
- VWAP overlay
- Mini chart gallery
- Support, resistance, entry, stop, target readout

Production enhancement:

- TradingView Lightweight Charts
- Multi-timeframe charting
- Live bars/websocket updates

## Maps

Purpose: visual relative-strength and risk scanning.

Implemented:

- Sector performance heatmap
- Candidate quality map
- Risk/reward map

## Groups

Purpose: sector/group comparison.

Implemented:

- Sector-level candidate count
- Average score
- Average premarket gain
- Sector ETF movement
- Rejected movers by decision/reason

## Portfolio

Purpose: risk-managed watchlist planning.

Implemented:

- Total modeled trade risk
- Max daily loss utilization
- Saved watchlist items
- Add/remove candidate actions
- Entry/stop/target/shares/risk table
- Position-sizing guardrails

Important:

This is not order management and does not send trades.

## Insider

Purpose: insider transaction context.

Implemented:

- Insider activity table
- Buy/sale value summary
- Demo source disclosure

Production data sources:

- SEC Form 4 feed
- Licensed insider transaction provider

## Futures

Purpose: index and commodity context.

Implemented:

- Futures and commodity quote table
- Direction heatmap
- Average move and positive/negative breadth

## Forex

Purpose: currency and bond-market context.

Implemented:

- Forex and Treasury yield table
- Direction heatmap
- Average move and positive/negative breadth

## Crypto

Purpose: cross-asset risk appetite context.

Implemented:

- Crypto quote table
- Direction heatmap
- Average move and positive/negative breadth

## Calendar

Purpose: event-risk awareness.

Implemented:

- Full day agenda
- Economic calendar
- Earnings calendar
- Impact and expected/prior fields

Production data sources:

- Economic calendar API
- Earnings calendar provider
- Corporate actions provider
