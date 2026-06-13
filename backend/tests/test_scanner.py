from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient

from app.main import app
from app.models.domain import ScannerRunRequest, TradeDecision
from app.providers.demo_provider import DemoDataProvider
from app.services.scanner import ScannerService


def test_demo_scanner_returns_only_watchlist_quality_candidates():
    service = ScannerService(DemoDataProvider())
    response = asyncio.run(service.run(ScannerRunRequest()))
    assert response.message.endswith("setup(s) found.")
    assert response.results
    assert all(candidate.final_trade_decision in {TradeDecision.strong_watch, TradeDecision.watchlist} for candidate in response.results)
    assert all(candidate.premarket_gain_pct >= 3 for candidate in response.results)
    assert all(candidate.market_cap >= 500_000_000 for candidate in response.results)
    assert "NOTV" not in {candidate.ticker for candidate in response.results}
    assert "CMND" not in {candidate.ticker for candidate in response.results}
    assert response.excluded
    assert "CMND" in {item.ticker for item in response.excluded}
    assert response.market_context.cross_asset_quotes
    assert response.market_context.insider_activity
    assert response.data_quality_checks


def test_strict_filter_can_return_no_setups_message():
    service = ScannerService(DemoDataProvider())
    response = asyncio.run(service.run(ScannerRunRequest(min_volume_vs_avg=100)))
    assert response.results == []
    assert response.message == "No strong bullish intraday setups found right now."


def test_latest_table_export_uses_required_columns():
    client = TestClient(app)
    response = client.get("/api/scanner/results/latest/table")
    assert response.status_code == 200
    first_line = response.text.splitlines()[0]
    assert first_line == (
        "Rank\tTicker\tPrice\tPremarket %\tPremarket Volume vs Avg\tCatalyst\tVWAP Status\t"
        "Setup\tEntry Zone\tStop Loss\tTarget 1\tRisk/Reward\tConfidence\tWhy It Could Move Up\tWhy It Could Fail"
    )


def test_scanner_history_and_alert_evaluation_endpoints():
    client = TestClient(app)
    latest = client.get("/api/scanner/results/latest")
    assert latest.status_code == 200
    refreshed = client.get("/api/scanner/results/latest?refresh=true")
    assert refreshed.status_code == 200
    assert refreshed.json()["scanner_run_id"] != latest.json()["scanner_run_id"]
    history = client.get("/api/scanner/runs?limit=5")
    assert history.status_code == 200
    assert history.json()

    alert = client.post(
        "/api/alerts",
        json={
            "ticker": "RKLB",
            "alert_type": "SCANNER_SCORE_ABOVE_THRESHOLD",
            "threshold": 80,
            "notes": "test alert",
        },
    )
    assert alert.status_code == 200
    evaluated = client.post("/api/alerts/evaluate")
    assert evaluated.status_code == 200
    payload = evaluated.json()
    assert payload["active_alert_count"] >= 1
    assert any(event["ticker"] == "RKLB" for event in payload["events"])


def test_portfolio_and_presets_endpoints():
    client = TestClient(app)
    presets = client.get("/api/scanner/presets")
    assert presets.status_code == 200
    assert len(presets.json()) >= 3

    portfolio = client.post(
        "/api/portfolio",
        json={
            "ticker": "RKLB",
            "company_name": "Rocket Lab USA, Inc.",
            "planned_entry": 18.2,
            "stop_loss": 17.9,
            "target_1": 18.8,
            "quantity": 100,
            "thesis": "test candidate",
            "risk_notes": "test risk",
        },
    )
    assert portfolio.status_code == 200
    item = portfolio.json()
    listed = client.get("/api/portfolio")
    assert listed.status_code == 200
    assert any(row["id"] == item["id"] for row in listed.json())
    removed = client.delete(f"/api/portfolio/{item['id']}")
    assert removed.status_code == 200


def test_advisor_market_moves_endpoint_returns_index_candles_and_signal_groups():
    client = TestClient(app)
    response = client.get("/api/advisor/market-moves")
    assert response.status_code == 200
    payload = response.json()
    assert payload["index_candles"]
    assert {"ES", "NQ", "YM", "RTY"}.issubset({item["symbol"] for item in payload["index_candles"]})
    assert all(item["bars"] for item in payload["index_candles"])
    assert payload["mega_cap_signals"]
    assert payload["secondary_signals"]
    assert payload["possible_upside_movers"] or payload["possible_downside_movers"]
    assert "not financial advice" in payload["disclaimer"].lower()
