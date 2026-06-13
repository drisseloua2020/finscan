from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.models.domain import ScannerRunRequest, ScannerRunResponse, ScannerRunSummary


class ScannerRunRepository:
    """Stores complete scanner snapshots for audit and replay.

    The JSON snapshot table is intentionally small and portable. Production
    systems can also decompose the same response into the normalized schema.
    """

    def __init__(self, database_url: str):
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine: Engine = create_engine(database_url, future=True, connect_args=connect_args)
        self._schema_ready = False
        self._disabled_reason: Optional[str] = None

    @property
    def disabled_reason(self) -> Optional[str]:
        return self._disabled_reason

    def save(self, request: ScannerRunRequest, response: ScannerRunResponse) -> None:
        if not self._ensure_schema():
            return
        try:
            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO scanner_run_snapshots (
                            scanner_run_id,
                            generated_at,
                            mode,
                            market_data_timestamp,
                            news_data_timestamp,
                            message,
                            result_count,
                            excluded_count,
                            request_json,
                            response_json
                        )
                        VALUES (
                            :scanner_run_id,
                            :generated_at,
                            :mode,
                            :market_data_timestamp,
                            :news_data_timestamp,
                            :message,
                            :result_count,
                            :excluded_count,
                            :request_json,
                            :response_json
                        )
                        """
                    ),
                    {
                        "scanner_run_id": response.scanner_run_id,
                        "generated_at": response.generated_at.isoformat(),
                        "mode": response.mode,
                        "market_data_timestamp": response.market_data_timestamp.isoformat(),
                        "news_data_timestamp": response.news_data_timestamp.isoformat() if response.news_data_timestamp else None,
                        "message": response.message,
                        "result_count": len(response.results),
                        "excluded_count": len(response.excluded),
                        "request_json": request.model_dump_json(),
                        "response_json": response.model_dump_json(),
                    },
                )
        except SQLAlchemyError as exc:
            self._disabled_reason = f"Persistence save failed: {exc}"

    def list_runs(self, limit: int = 25) -> list[ScannerRunSummary]:
        if not self._ensure_schema():
            return []
        try:
            with self.engine.begin() as conn:
                rows = conn.execute(
                    text(
                        """
                        SELECT scanner_run_id,
                               generated_at,
                               mode,
                               market_data_timestamp,
                               news_data_timestamp,
                               message,
                               result_count,
                               excluded_count
                        FROM scanner_run_snapshots
                        ORDER BY generated_at DESC
                        LIMIT :limit
                        """
                    ),
                    {"limit": limit},
                ).mappings()
                return [
                    ScannerRunSummary(
                        scanner_run_id=row["scanner_run_id"],
                        generated_at=self._parse_dt(row["generated_at"]),
                        mode=row["mode"],
                        market_data_timestamp=self._parse_dt(row["market_data_timestamp"]),
                        news_data_timestamp=self._parse_dt(row["news_data_timestamp"]) if row["news_data_timestamp"] else None,
                        message=row["message"],
                        result_count=int(row["result_count"]),
                        excluded_count=int(row["excluded_count"]),
                    )
                    for row in rows
                ]
        except SQLAlchemyError as exc:
            self._disabled_reason = f"Persistence list failed: {exc}"
            return []

    def get_run(self, scanner_run_id: str) -> ScannerRunResponse | None:
        if not self._ensure_schema():
            return None
        try:
            with self.engine.begin() as conn:
                row = conn.execute(
                    text(
                        """
                        SELECT response_json
                        FROM scanner_run_snapshots
                        WHERE scanner_run_id = :scanner_run_id
                        """
                    ),
                    {"scanner_run_id": scanner_run_id},
                ).scalar_one_or_none()
                if not row:
                    return None
                return ScannerRunResponse.model_validate_json(row)
        except SQLAlchemyError as exc:
            self._disabled_reason = f"Persistence get failed: {exc}"
            return None

    def _ensure_schema(self) -> bool:
        if self._schema_ready:
            return True
        try:
            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        """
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
                        )
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        CREATE INDEX IF NOT EXISTS idx_scanner_run_snapshots_generated
                        ON scanner_run_snapshots(generated_at DESC)
                        """
                    )
                )
            self._schema_ready = True
            self._disabled_reason = None
            return True
        except SQLAlchemyError as exc:
            self._disabled_reason = f"Persistence unavailable: {exc}"
            return False

    def _parse_dt(self, value: str) -> datetime:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
