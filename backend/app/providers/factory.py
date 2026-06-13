from __future__ import annotations

from app.core.config import Settings
from app.providers.base import DataProvider
from app.providers.demo_provider import DemoDataProvider
from app.providers.finnhub_provider import FinnhubProvider


def build_data_provider(settings: Settings) -> DataProvider:
    if settings.data_provider == "finnhub":
        if not settings.finnhub_api_key:
            raise RuntimeError("DATA_PROVIDER=finnhub requires FINNHUB_API_KEY")
        return FinnhubProvider(settings.finnhub_api_key, settings.scanner_watchlist)
    if settings.data_provider in {"dynamic", "demo", "synthetic"}:
        return DemoDataProvider()
    return DemoDataProvider()
