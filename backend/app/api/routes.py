from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response

from app.core.config import get_settings
from app.db.factory import build_scanner_run_repository, build_workspace_repository
from app.models.domain import (
    Alert,
    AlertCreate,
    AlertEvaluationResponse,
    AdvisorResponse,
    ExcludedScannerItem,
    MarketContext,
    PortfolioItem,
    PortfolioItemCreate,
    ScannerCandidate,
    ScannerPreset,
    ScannerPresetCreate,
    ScannerRunRequest,
    ScannerRunResponse,
    ScannerRunSummary,
)
from app.providers.factory import build_data_provider
from app.services.advisor import AdvisorService
from app.services.alerts import AlertService
from app.services.scanner import ScannerService


settings = get_settings()
scanner_repository = build_scanner_run_repository(settings)
workspace_repository = build_workspace_repository(settings)
scanner_service = ScannerService(build_data_provider(settings), scanner_repository)
alert_service = AlertService()
advisor_service = AdvisorService()

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "provider": settings.data_provider,
        "environment": settings.environment,
        "persistence": "ok" if not scanner_repository.disabled_reason else scanner_repository.disabled_reason,
        "workspace": "ok" if not workspace_repository.disabled_reason else workspace_repository.disabled_reason,
    }


@router.post("/scanner/run", response_model=ScannerRunResponse)
async def run_scanner(request: ScannerRunRequest) -> ScannerRunResponse:
    return await scanner_service.run(request)


@router.get("/scanner/results/latest", response_model=ScannerRunResponse)
async def latest_results(refresh: bool = False) -> ScannerRunResponse:
    return await scanner_service.latest(force_refresh=refresh)


@router.get("/scanner/results/latest/table")
async def latest_results_table() -> Response:
    latest = await scanner_service.latest()
    columns = [
        "Rank",
        "Ticker",
        "Price",
        "Premarket %",
        "Premarket Volume vs Avg",
        "Catalyst",
        "VWAP Status",
        "Setup",
        "Entry Zone",
        "Stop Loss",
        "Target 1",
        "Risk/Reward",
        "Confidence",
        "Why It Could Move Up",
        "Why It Could Fail",
    ]
    rows = [_tsv_row(columns)]
    for item in latest.results:
        rows.append(
            _tsv_row(
                [
                    str(item.rank),
                    item.ticker,
                    f"{item.current_premarket_price:.2f}",
                    f"{item.premarket_gain_pct:.2f}%",
                    f"{item.premarket_volume_vs_avg:.2f}x",
                    item.main_catalyst,
                    item.vwap_status,
                    item.technical_setup,
                    item.suggested_entry_zone,
                    f"{item.stop_loss_level:.2f}",
                    f"{item.first_profit_target:.2f}",
                    f"{item.risk_reward_ratio:.2f}",
                    f"{item.confidence_score}/10",
                    item.why_could_move_up,
                    item.why_could_fail,
                ]
            )
        )
    body = "\n".join(rows)
    return Response(content=body, media_type="text/tab-separated-values")


@router.get("/scanner/results/latest/excluded", response_model=list[ExcludedScannerItem])
async def latest_excluded() -> list[ExcludedScannerItem]:
    latest = await scanner_service.latest()
    return latest.excluded


@router.get("/scanner/runs", response_model=list[ScannerRunSummary])
async def scanner_run_history(limit: int = 25) -> list[ScannerRunSummary]:
    return scanner_service.history(max(1, min(limit, 100)))


@router.get("/scanner/runs/{scanner_run_id}", response_model=ScannerRunResponse)
async def scanner_run_detail(scanner_run_id: str) -> ScannerRunResponse:
    historical = scanner_service.get_historical_run(scanner_run_id)
    if not historical:
        raise HTTPException(status_code=404, detail="Scanner run not found.")
    return historical


@router.get("/symbols/{ticker}/scanner-detail", response_model=ScannerCandidate)
async def symbol_detail(ticker: str) -> ScannerCandidate:
    latest = await scanner_service.latest()
    for candidate in latest.results:
        if candidate.ticker.upper() == ticker.upper():
            return candidate
    raise HTTPException(status_code=404, detail="Ticker is not in the latest high-quality scanner results.")


@router.get("/market/context", response_model=MarketContext)
async def market_context() -> MarketContext:
    latest = await scanner_service.latest()
    return latest.market_context


@router.get("/advisor/market-moves", response_model=AdvisorResponse)
async def advisor_market_moves() -> AdvisorResponse:
    latest = await scanner_service.latest()
    return advisor_service.build(latest)


@router.post("/alerts", response_model=Alert)
async def create_alert(payload: AlertCreate) -> Alert:
    return alert_service.create(payload)


@router.get("/alerts", response_model=list[Alert])
async def list_alerts() -> list[Alert]:
    return alert_service.list()


@router.post("/alerts/evaluate", response_model=AlertEvaluationResponse)
async def evaluate_alerts() -> AlertEvaluationResponse:
    latest = await scanner_service.latest()
    return alert_service.evaluate(latest.results)


@router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str) -> dict[str, bool]:
    removed = alert_service.delete(alert_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return {"deleted": True}


@router.get("/portfolio", response_model=list[PortfolioItem])
async def list_portfolio() -> list[PortfolioItem]:
    return workspace_repository.list_portfolio()


@router.post("/portfolio", response_model=PortfolioItem)
async def add_portfolio_item(payload: PortfolioItemCreate) -> PortfolioItem:
    return workspace_repository.add_portfolio_item(payload)


@router.delete("/portfolio/{item_id}")
async def delete_portfolio_item(item_id: str) -> dict[str, bool]:
    removed = workspace_repository.delete_portfolio_item(item_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Portfolio item not found.")
    return {"deleted": True}


@router.get("/scanner/presets", response_model=list[ScannerPreset])
async def list_scanner_presets() -> list[ScannerPreset]:
    return workspace_repository.list_presets()


@router.post("/scanner/presets", response_model=ScannerPreset)
async def add_scanner_preset(payload: ScannerPresetCreate) -> ScannerPreset:
    return workspace_repository.add_preset(payload)


@router.delete("/scanner/presets/{preset_id}")
async def delete_scanner_preset(preset_id: str) -> dict[str, bool]:
    removed = workspace_repository.delete_preset(preset_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Preset not found or is a protected default preset.")
    return {"deleted": True}


def _clean_cell(value: str) -> str:
    return value.replace("\t", " ").replace("\r", " ").replace("\n", " ")


def _tsv_row(values: list[str]) -> str:
    return "\t".join(_clean_cell(value) for value in values)
