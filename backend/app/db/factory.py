from __future__ import annotations

from app.core.config import Settings
from app.db.repository import ScannerRunRepository
from app.db.workspace_repository import WorkspaceRepository


def build_scanner_run_repository(settings: Settings) -> ScannerRunRepository:
    return ScannerRunRepository(settings.database_url)


def build_workspace_repository(settings: Settings) -> WorkspaceRepository:
    return WorkspaceRepository(settings.database_url)
