from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.models.domain import PortfolioItem, PortfolioItemCreate, ScannerPreset, ScannerPresetCreate, ScannerRunRequest


class WorkspaceRepository:
    def __init__(self, database_url: str):
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine: Engine = create_engine(database_url, future=True, connect_args=connect_args)
        self._schema_ready = False
        self._disabled_reason: str | None = None

    @property
    def disabled_reason(self) -> str | None:
        return self._disabled_reason

    def list_portfolio(self) -> list[PortfolioItem]:
        if not self._ensure_schema():
            return []
        with self.engine.begin() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT id, ticker, company_name, planned_entry, stop_loss, target_1, quantity,
                           thesis, risk_notes, source_scanner_run_id, active, created_at, updated_at
                    FROM portfolio_items
                    WHERE active = 1
                    ORDER BY updated_at DESC
                    """
                )
            ).mappings()
            return [self._portfolio_from_row(row) for row in rows]

    def add_portfolio_item(self, payload: PortfolioItemCreate) -> PortfolioItem:
        self._ensure_schema()
        now = datetime.now(timezone.utc).isoformat()
        item_id = str(uuid4())
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO portfolio_items (
                        id, ticker, company_name, planned_entry, stop_loss, target_1, quantity,
                        thesis, risk_notes, source_scanner_run_id, active, created_at, updated_at
                    )
                    VALUES (
                        :id, :ticker, :company_name, :planned_entry, :stop_loss, :target_1, :quantity,
                        :thesis, :risk_notes, :source_scanner_run_id, 1, :created_at, :updated_at
                    )
                    """
                ),
                {
                    "id": item_id,
                    "ticker": payload.ticker.upper(),
                    "company_name": payload.company_name,
                    "planned_entry": payload.planned_entry,
                    "stop_loss": payload.stop_loss,
                    "target_1": payload.target_1,
                    "quantity": payload.quantity,
                    "thesis": payload.thesis,
                    "risk_notes": payload.risk_notes,
                    "source_scanner_run_id": payload.source_scanner_run_id,
                    "created_at": now,
                    "updated_at": now,
                },
            )
        return self.get_portfolio_item(item_id)  # type: ignore[return-value]

    def get_portfolio_item(self, item_id: str) -> PortfolioItem | None:
        if not self._ensure_schema():
            return None
        with self.engine.begin() as conn:
            row = conn.execute(
                text(
                    """
                    SELECT id, ticker, company_name, planned_entry, stop_loss, target_1, quantity,
                           thesis, risk_notes, source_scanner_run_id, active, created_at, updated_at
                    FROM portfolio_items
                    WHERE id = :id
                    """
                ),
                {"id": item_id},
            ).mappings().first()
            return self._portfolio_from_row(row) if row else None

    def delete_portfolio_item(self, item_id: str) -> bool:
        if not self._ensure_schema():
            return False
        with self.engine.begin() as conn:
            result = conn.execute(
                text("UPDATE portfolio_items SET active = 0, updated_at = :updated_at WHERE id = :id"),
                {"id": item_id, "updated_at": datetime.now(timezone.utc).isoformat()},
            )
            return result.rowcount > 0

    def list_presets(self) -> list[ScannerPreset]:
        if not self._ensure_schema():
            return self._default_presets()
        self._seed_presets_if_empty()
        with self.engine.begin() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT id, name, description, request_json, is_default, created_at, updated_at
                    FROM scanner_presets
                    ORDER BY is_default DESC, name ASC
                    """
                )
            ).mappings()
            return [self._preset_from_row(row) for row in rows]

    def add_preset(self, payload: ScannerPresetCreate) -> ScannerPreset:
        self._ensure_schema()
        now = datetime.now(timezone.utc).isoformat()
        preset_id = str(uuid4())
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO scanner_presets (
                        id, name, description, request_json, is_default, created_at, updated_at
                    )
                    VALUES (:id, :name, :description, :request_json, 0, :created_at, :updated_at)
                    """
                ),
                {
                    "id": preset_id,
                    "name": payload.name,
                    "description": payload.description,
                    "request_json": payload.request.model_dump_json(),
                    "created_at": now,
                    "updated_at": now,
                },
            )
        return self.get_preset(preset_id)  # type: ignore[return-value]

    def get_preset(self, preset_id: str) -> ScannerPreset | None:
        if not self._ensure_schema():
            return None
        with self.engine.begin() as conn:
            row = conn.execute(
                text(
                    """
                    SELECT id, name, description, request_json, is_default, created_at, updated_at
                    FROM scanner_presets
                    WHERE id = :id
                    """
                ),
                {"id": preset_id},
            ).mappings().first()
            return self._preset_from_row(row) if row else None

    def delete_preset(self, preset_id: str) -> bool:
        if not self._ensure_schema():
            return False
        with self.engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM scanner_presets WHERE id = :id AND is_default = 0"),
                {"id": preset_id},
            )
            return result.rowcount > 0

    def _ensure_schema(self) -> bool:
        if self._schema_ready:
            return True
        try:
            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        CREATE TABLE IF NOT EXISTS portfolio_items (
                            id TEXT PRIMARY KEY,
                            ticker TEXT NOT NULL,
                            company_name TEXT,
                            planned_entry REAL,
                            stop_loss REAL,
                            target_1 REAL,
                            quantity INTEGER,
                            thesis TEXT,
                            risk_notes TEXT,
                            source_scanner_run_id TEXT,
                            active INTEGER NOT NULL DEFAULT 1,
                            created_at TEXT NOT NULL,
                            updated_at TEXT NOT NULL
                        )
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        CREATE TABLE IF NOT EXISTS scanner_presets (
                            id TEXT PRIMARY KEY,
                            name TEXT NOT NULL,
                            description TEXT,
                            request_json TEXT NOT NULL,
                            is_default INTEGER NOT NULL DEFAULT 0,
                            created_at TEXT NOT NULL,
                            updated_at TEXT NOT NULL
                        )
                        """
                    )
                )
            self._schema_ready = True
            self._disabled_reason = None
            return True
        except SQLAlchemyError as exc:
            self._disabled_reason = f"Workspace persistence unavailable: {exc}"
            return False

    def _seed_presets_if_empty(self) -> None:
        with self.engine.begin() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM scanner_presets")).scalar_one()
            if count:
                return
            now = datetime.now(timezone.utc).isoformat()
            for preset in self._default_presets():
                conn.execute(
                    text(
                        """
                        INSERT INTO scanner_presets (
                            id, name, description, request_json, is_default, created_at, updated_at
                        )
                        VALUES (:id, :name, :description, :request_json, 1, :created_at, :updated_at)
                        """
                    ),
                    {
                        "id": preset.id,
                        "name": preset.name,
                        "description": preset.description,
                        "request_json": preset.request.model_dump_json(),
                        "created_at": now,
                        "updated_at": now,
                    },
                )

    def _default_presets(self) -> list[ScannerPreset]:
        now = datetime.now(timezone.utc)
        base = ScannerRunRequest()
        strict = ScannerRunRequest(min_volume_vs_avg=3, min_relative_volume=3, max_spread_pct=0.45, exclude_unconfirmed_catalysts=True)
        vwap = ScannerRunRequest(min_premarket_gain_pct=2.5, min_volume_vs_avg=2, min_relative_volume=2, max_spread_pct=0.65)
        return [
            ScannerPreset(id="default-balanced", name="Balanced Morning", description="Default quality filters for realistic bullish intraday setups.", request=base, is_default=True, created_at=now, updated_at=now),
            ScannerPreset(id="default-strict", name="Strict Quality", description="Higher volume, tighter spread, confirmed catalysts only.", request=strict, is_default=True, created_at=now, updated_at=now),
            ScannerPreset(id="default-vwap", name="VWAP Continuation", description="Slightly wider setup for VWAP reclaim or continuation watch.", request=vwap, is_default=True, created_at=now, updated_at=now),
        ]

    def _portfolio_from_row(self, row) -> PortfolioItem:
        return PortfolioItem(
            id=row["id"],
            ticker=row["ticker"],
            company_name=row["company_name"] or "",
            planned_entry=row["planned_entry"],
            stop_loss=row["stop_loss"],
            target_1=row["target_1"],
            quantity=row["quantity"],
            thesis=row["thesis"] or "",
            risk_notes=row["risk_notes"] or "",
            source_scanner_run_id=row["source_scanner_run_id"],
            active=bool(row["active"]),
            created_at=self._parse_dt(row["created_at"]),
            updated_at=self._parse_dt(row["updated_at"]),
        )

    def _preset_from_row(self, row) -> ScannerPreset:
        return ScannerPreset(
            id=row["id"],
            name=row["name"],
            description=row["description"] or "",
            request=ScannerRunRequest.model_validate_json(row["request_json"]),
            is_default=bool(row["is_default"]),
            created_at=self._parse_dt(row["created_at"]),
            updated_at=self._parse_dt(row["updated_at"]),
        )

    def _parse_dt(self, value: str) -> datetime:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
