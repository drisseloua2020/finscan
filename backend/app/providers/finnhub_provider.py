from __future__ import annotations

import ssl
from datetime import datetime, timedelta, timezone
from typing import Iterable
from zoneinfo import ZoneInfo

import certifi
import httpx
import truststore

from app.models.domain import (
    Bar,
    CatalystType,
    CrossAssetQuote,
    FreshnessBucket,
    IndexCandleSeries,
    MarketContext,
    NewsItem,
    StockSnapshot,
)

EASTERN = ZoneInfo("America/New_York")

INDEX_PROXIES = {
    "SPY": ("S&P 500 ETF", "S&P 500"),
    "QQQ": ("Nasdaq 100 ETF", "Nasdaq 100"),
    "IWM": ("Russell 2000 ETF", "Russell 2000"),
    "DIA": ("Dow ETF", "Dow"),
}

SECTOR_ETFS = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Industrials": "XLI",
    "Financial Services": "XLF",
    "Energy": "XLE",
    "Consumer Cyclical": "XLY",
    "Consumer Defensive": "XLP",
    "Communication Services": "XLC",
}


class FinnhubProvider:
    """Best-effort Finnhub adapter for configured watchlists.

    Finnhub's free endpoints are useful for quotes, profiles, and company news,
    but broad premarket universe scanning usually requires a licensed market-data
    plan. This adapter scans SCANNER_WATCHLIST symbols and computes a conservative
    snapshot when enough data is available.
    """

    def __init__(self, api_key: str, watchlist: Iterable[str]):
        self.api_key = api_key
        self.watchlist = [symbol.upper() for symbol in watchlist]
        self.base_url = "https://finnhub.io/api/v1"

    async def _get(self, client: httpx.AsyncClient, path: str, **params):
        params["token"] = self.api_key
        response = await client.get(f"{self.base_url}{path}", params=params, timeout=12)
        response.raise_for_status()
        return response.json()

    async def _get_with_params(self, client: httpx.AsyncClient, path: str, params: dict):
        params["token"] = self.api_key
        response = await client.get(f"{self.base_url}{path}", params=params, timeout=12)
        response.raise_for_status()
        return response.json()

    async def load_snapshots(self) -> tuple[list[StockSnapshot], MarketContext]:
        now = datetime.now(timezone.utc)
        snapshots: list[StockSnapshot] = []
        async with httpx.AsyncClient(verify=self._ssl_context()) as client:
            for symbol in self.watchlist:
                try:
                    quote = await self._get(client, "/quote", symbol=symbol)
                    profile = await self._get(client, "/stock/profile2", symbol=symbol)
                except httpx.HTTPError:
                    continue
                candles = await self._get_candles(client, symbol, now)
                today = now.date().isoformat()
                month_ago = (now - timedelta(days=30)).date().isoformat()
                try:
                    company_news = await self._get_with_params(
                        client,
                        "/company-news",
                        {"symbol": symbol, "from": month_ago, "to": today},
                    )
                except httpx.HTTPError:
                    company_news = []

                previous_close = float(quote.get("pc") or 0)
                price = float(quote.get("c") or 0)
                if previous_close <= 0 or price <= 0:
                    continue

                news_items = [self._map_news(item) for item in company_news[:8]]
                bars = self._map_candles(candles) or self._fallback_bars(previous_close, price, now)
                premarket_bars = self._premarket_bars(bars)
                session_volume = sum(bar.volume for bar in bars)
                premarket_volume = sum(bar.volume for bar in premarket_bars) or session_volume
                avg_daily_volume = max(int(session_volume * 4), premarket_volume, 1)
                avg_premarket_volume = max(int(avg_daily_volume * 0.08), 1)
                relative_volume = premarket_volume / max(avg_premarket_volume, 1)
                spread = max(price * 0.0025, 0.01)
                market_cap = float(profile.get("marketCapitalization") or 0) * 1_000_000
                float_shares = self._shares_to_absolute(profile.get("shareOutstanding"))
                company_name = profile.get("name") or symbol
                sector = self._normalize_sector(profile.get("finnhubIndustry") or "Unknown")
                snapshots.append(
                    StockSnapshot(
                        ticker=symbol,
                        company_name=company_name,
                        exchange=profile.get("exchange") or "US",
                        sector=sector,
                        industry=profile.get("finnhubIndustry") or "",
                        current_price=price,
                        previous_close=previous_close,
                        premarket_high=max((bar.high for bar in premarket_bars), default=max(previous_close, price)),
                        premarket_low=min((bar.low for bar in premarket_bars), default=min(previous_close, price)),
                        premarket_volume=premarket_volume,
                        avg_premarket_volume=avg_premarket_volume,
                        avg_daily_volume=avg_daily_volume,
                        relative_volume=relative_volume,
                        market_cap=market_cap,
                        float_shares=float_shares,
                        bid=round(price - spread / 2, 2),
                        ask=round(price + spread / 2, 2),
                        bid_size=0,
                        ask_size=0,
                        bars=bars,
                        news=news_items,
                        quote_timestamp=self._quote_timestamp(quote, now),
                        last_trade_timestamp=self._quote_timestamp(quote, now),
                        data_source="finnhub",
                    )
                )

            context = await self._market_context(client, now)
        return snapshots, context

    async def _market_context(self, client: httpx.AsyncClient, now: datetime) -> MarketContext:
        quotes: dict[str, dict] = {}
        for symbol in [*INDEX_PROXIES.keys(), *SECTOR_ETFS.values()]:
            try:
                quotes[symbol] = await self._get(client, "/quote", symbol=symbol)
            except httpx.HTTPError:
                quotes[symbol] = {}

        spy = self._quote_change_pct(quotes.get("SPY", {}))
        qqq = self._quote_change_pct(quotes.get("QQQ", {}))
        iwm = self._quote_change_pct(quotes.get("IWM", {}))
        dow = self._quote_change_pct(quotes.get("DIA", {}))
        index_candles: list[IndexCandleSeries] = []
        cross_asset_quotes: list[CrossAssetQuote] = []
        for symbol, (name, display_symbol) in INDEX_PROXIES.items():
            quote = quotes.get(symbol, {})
            last = float(quote.get("c") or 0)
            change_pct = self._quote_change_pct(quote)
            candles = await self._get_candles(client, symbol, now)
            bars = self._map_candles(candles)
            if last > 0:
                cross_asset_quotes.append(
                    CrossAssetQuote(
                        symbol=display_symbol,
                        name=name,
                        asset_class="Futures",
                        last=last,
                        change=float(quote.get("d") or 0),
                        change_pct=change_pct,
                        source="finnhub",
                        data_timestamp=self._quote_timestamp(quote, now),
                    )
                )
                index_candles.append(
                    IndexCandleSeries(
                        symbol=display_symbol,
                        name=name,
                        change_pct=change_pct,
                        last=last,
                        source="finnhub",
                        data_timestamp=self._quote_timestamp(quote, now),
                        bars=bars,
                    )
                )

        sector_changes = {
            sector: self._quote_change_pct(quotes.get(symbol, {}))
            for sector, symbol in SECTOR_ETFS.items()
            if quotes.get(symbol)
        }
        breadth_positive = sum(1 for value in sector_changes.values() if value >= 0)
        breadth_total = max(len(sector_changes), 1)
        advancing = breadth_positive / breadth_total * 100
        return MarketContext(
            as_of=now,
            spy_change_pct=spy,
            qqq_change_pct=qqq,
            iwm_change_pct=iwm,
            index_futures={"S&P 500": spy, "Nasdaq 100": qqq, "Russell 2000": iwm, "Dow": dow},
            sector_etf_changes=sector_changes,
            market_breadth={
                "advancing_pct": round(advancing, 1),
                "declining_pct": round(100 - advancing, 1),
                "up_volume_pct": round(advancing, 1),
            },
            cross_asset_quotes=cross_asset_quotes,
            index_candles=index_candles,
            risk_regime=self._risk_regime(spy, qqq, advancing),
            data_sources=["finnhub"],
        )

    async def _get_candles(self, client: httpx.AsyncClient, symbol: str, now: datetime) -> dict:
        start, end = self._market_window(now)
        try:
            return await self._get(
                client,
                "/stock/candle",
                symbol=symbol,
                resolution="5",
                **{"from": int(start.timestamp()), "to": int(end.timestamp())},
            )
        except httpx.HTTPError:
            return {}

    def _market_window(self, now: datetime) -> tuple[datetime, datetime]:
        now_et = now.astimezone(EASTERN)
        trading_day = now_et.date()
        while trading_day.weekday() >= 5:
            trading_day -= timedelta(days=1)
        if now_et.date() != trading_day or now_et.hour < 4:
            end_et = datetime(trading_day.year, trading_day.month, trading_day.day, 20, 0, tzinfo=EASTERN)
        else:
            end_et = now_et
        start_et = datetime(trading_day.year, trading_day.month, trading_day.day, 4, 0, tzinfo=EASTERN)
        return start_et.astimezone(timezone.utc), end_et.astimezone(timezone.utc)

    def _map_candles(self, candles: dict) -> list[Bar]:
        if candles.get("s") != "ok":
            return []
        opens = candles.get("o") or []
        highs = candles.get("h") or []
        lows = candles.get("l") or []
        closes = candles.get("c") or []
        volumes = candles.get("v") or []
        timestamps = candles.get("t") or []
        bars: list[Bar] = []
        total_pv = 0.0
        total_volume = 0
        for open_, high, low, close, volume, timestamp in zip(opens, highs, lows, closes, volumes, timestamps):
            volume_int = int(volume or 0)
            typical = (float(high) + float(low) + float(close)) / 3
            total_pv += typical * volume_int
            total_volume += volume_int
            bars.append(
                Bar(
                    timestamp=datetime.fromtimestamp(int(timestamp), tz=timezone.utc),
                    open=float(open_),
                    high=float(high),
                    low=float(low),
                    close=float(close),
                    volume=volume_int,
                    vwap=(total_pv / total_volume) if total_volume else float(close),
                )
            )
        return bars[-90:]

    def _fallback_bars(self, previous_close: float, price: float, now: datetime) -> list[Bar]:
        return [
            Bar(
                timestamp=now - timedelta(minutes=10),
                open=previous_close,
                high=max(previous_close, price),
                low=min(previous_close, price),
                close=price,
                volume=1,
                vwap=(previous_close + price) / 2,
            )
        ]

    def _premarket_bars(self, bars: list[Bar]) -> list[Bar]:
        selected = []
        for bar in bars:
            bar_et = bar.timestamp.astimezone(EASTERN)
            if bar_et.hour < 9 or (bar_et.hour == 9 and bar_et.minute < 30):
                selected.append(bar)
        return selected

    def _quote_timestamp(self, quote: dict, fallback: datetime) -> datetime:
        timestamp = quote.get("t")
        if not timestamp:
            return fallback
        return datetime.fromtimestamp(int(timestamp), tz=timezone.utc)

    def _quote_change_pct(self, quote: dict) -> float:
        if quote.get("dp") is not None:
            return round(float(quote.get("dp") or 0), 2)
        close = float(quote.get("c") or 0)
        previous = float(quote.get("pc") or 0)
        if close <= 0 or previous <= 0:
            return 0.0
        return round((close - previous) / previous * 100, 2)

    def _shares_to_absolute(self, shares):
        if shares is None:
            return None
        value = float(shares or 0)
        if value <= 0:
            return None
        return value * 1_000_000

    def _normalize_sector(self, industry: str) -> str:
        text = industry.lower()
        if any(word in text for word in ["software", "semiconductor", "technology", "computer", "electronic"]):
            return "Technology"
        if any(word in text for word in ["bank", "financial", "credit", "capital markets", "insurance"]):
            return "Financial Services"
        if any(word in text for word in ["health", "biotech", "pharma", "medical"]):
            return "Healthcare"
        if any(word in text for word in ["oil", "gas", "energy"]):
            return "Energy"
        if any(word in text for word in ["retail", "auto", "travel", "restaurant"]):
            return "Consumer Cyclical"
        if any(word in text for word in ["defensive", "food", "beverage", "household"]):
            return "Consumer Defensive"
        if any(word in text for word in ["communication", "media", "internet content", "entertainment"]):
            return "Communication Services"
        if any(word in text for word in ["industrial", "aerospace", "machinery", "transport"]):
            return "Industrials"
        return industry or "Unknown"

    def _risk_regime(self, spy: float, qqq: float, advancing: float) -> str:
        score = (spy + qqq) / 2 + (advancing - 50) / 70
        if score >= 0.45:
            return "Constructive momentum"
        if score >= 0.1:
            return "Constructive but selective"
        if score > -0.25:
            return "Mixed and confirmation-dependent"
        return "Risk-off / fade-prone"

    def _ssl_context(self) -> ssl.SSLContext:
        try:
            return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except Exception:
            return ssl.create_default_context(cafile=certifi.where())

    def _map_news(self, item: dict) -> NewsItem:
        published = datetime.fromtimestamp(item.get("datetime") or 0, tz=timezone.utc)
        headline = item.get("headline") or "Company news"
        summary = item.get("summary") or headline
        catalyst_type = self._classify(headline, summary)
        freshness = self._freshness(published)
        return NewsItem(
            headline=headline,
            summary=summary,
            source=item.get("source") or "Finnhub",
            url=item.get("url") or "",
            published_at=published,
            catalyst_type=catalyst_type,
            freshness_bucket=freshness,
            confirmed=bool(item.get("url")),
            credibility_score=0.68 if item.get("url") else 0.45,
        )

    def _classify(self, headline: str, summary: str) -> CatalystType:
        text = f"{headline} {summary}".lower()
        if "earnings" in text or "eps" in text or "revenue" in text:
            return CatalystType.earnings
        if "guidance" in text or "outlook" in text:
            return CatalystType.guidance
        if "fda" in text or "approval" in text or "clinical" in text:
            return CatalystType.fda
        if "contract" in text or "award" in text or "customer" in text:
            return CatalystType.contract
        if "upgrade" in text or "downgrade" in text or "price target" in text:
            return CatalystType.analyst
        if "acquire" in text or "merger" in text or "takeover" in text:
            return CatalystType.ma
        if "ai" in text or "artificial intelligence" in text:
            return CatalystType.ai_deal
        return CatalystType.other

    def _freshness(self, published: datetime) -> FreshnessBucket:
        now = datetime.now(timezone.utc)
        age = now - published
        if age <= timedelta(hours=18):
            return FreshnessBucket.today
        if age <= timedelta(days=1, hours=8):
            return FreshnessBucket.yesterday_after_close
        if age <= timedelta(days=7):
            return FreshnessBucket.last_week
        if age <= timedelta(days=31):
            return FreshnessBucket.last_month
        return FreshnessBucket.stale
