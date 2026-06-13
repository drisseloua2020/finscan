from __future__ import annotations

from functools import lru_cache
from os import getenv
from typing import List

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = "Intraday Bullish Scanner"
    environment: str = Field(default_factory=lambda: getenv("APP_ENV", "development"))
    cors_origins: List[str] = Field(
        default_factory=lambda: [
            origin.strip()
            for origin in getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174",
            ).split(",")
            if origin.strip()
        ]
    )
    data_provider: str = Field(default_factory=lambda: getenv("DATA_PROVIDER", "dynamic").lower())
    finnhub_api_key: str | None = Field(default_factory=lambda: getenv("FINNHUB_API_KEY"))
    polygon_api_key: str | None = Field(default_factory=lambda: getenv("POLYGON_API_KEY"))
    scanner_watchlist: List[str] = Field(
        default_factory=lambda: [
            ticker.strip().upper()
            for ticker in getenv("SCANNER_WATCHLIST", "IONQ,RKLB,SOFI,HIMS,PLTR,AVGO,MRVL").split(",")
            if ticker.strip()
        ]
    )
    database_url: str = Field(default_factory=lambda: getenv("DATABASE_URL", "sqlite:///./scanner.db"))
    redis_url: str | None = Field(default_factory=lambda: getenv("REDIS_URL"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
