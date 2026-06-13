from __future__ import annotations

from typing import Protocol

from app.models.domain import MarketContext, StockSnapshot


class DataProvider(Protocol):
    async def load_snapshots(self) -> tuple[list[StockSnapshot], MarketContext]:
        """Return scan-ready stock snapshots and broad market context."""
