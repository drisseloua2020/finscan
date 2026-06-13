from __future__ import annotations

from datetime import datetime, timedelta, timezone
from math import sin
from random import Random
from zoneinfo import ZoneInfo

from app.models.domain import (
    Bar,
    CalendarEvent,
    CatalystType,
    CrossAssetQuote,
    FreshnessBucket,
    IndexCandleSeries,
    InsiderActivity,
    MarketContext,
    NewsItem,
    StockSnapshot,
)


EASTERN = ZoneInfo("America/New_York")


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _et(hour: int, minute: int) -> datetime:
    today = datetime.now(EASTERN).date()
    return datetime(today.year, today.month, today.day, hour, minute, tzinfo=EASTERN).astimezone(timezone.utc)


def _bars(base: float, trend: float, seed: int) -> list[Bar]:
    rng = Random(seed)
    bars: list[Bar] = []
    price = base
    start = _et(7, 0)
    total_pv = 0.0
    total_volume = 0
    for index in range(24):
        drift = trend / 24 + rng.uniform(-0.08, 0.12)
        open_price = price
        close = max(1.0, price + drift)
        high = max(open_price, close) + rng.uniform(0.03, 0.18)
        low = min(open_price, close) - rng.uniform(0.02, 0.14)
        volume = int(rng.uniform(18_000, 95_000) * (1 + index / 36))
        typical = (high + low + close) / 3
        total_pv += typical * volume
        total_volume += volume
        price = close
        bars.append(
            Bar(
                timestamp=start + timedelta(minutes=index * 5),
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close, 2),
                volume=volume,
                vwap=round(total_pv / max(total_volume, 1), 2),
            )
        )
    return bars


def _index_bars(last: float, change_pct: float, seed: int) -> list[Bar]:
    rng = Random(seed)
    bars: list[Bar] = []
    start = _et(6, 0)
    previous = last / (1 + change_pct / 100) if change_pct != -100 else last
    price = previous
    total_pv = 0.0
    total_volume = 0
    for index in range(30):
        progress = (index + 1) / 30
        target = previous + (last - previous) * progress
        open_price = price
        close = target + rng.uniform(-0.0008, 0.0008) * last
        high = max(open_price, close) + rng.uniform(0.0005, 0.0017) * last
        low = min(open_price, close) - rng.uniform(0.0005, 0.0015) * last
        volume = int(rng.uniform(18_000, 72_000) * (1 + progress))
        typical = (high + low + close) / 3
        total_pv += typical * volume
        total_volume += volume
        price = close
        bars.append(
            Bar(
                timestamp=start + timedelta(minutes=index * 5),
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close, 2),
                volume=volume,
                vwap=round(total_pv / max(total_volume, 1), 2),
            )
        )
    bars[-1].close = round(last, 2)
    bars[-1].high = round(max(bars[-1].high, last), 2)
    bars[-1].low = round(min(bars[-1].low, last), 2)
    return bars


def _index_series(symbol: str, name: str, last: float, change_pct: float, seed: int, now: datetime) -> IndexCandleSeries:
    return IndexCandleSeries(
        symbol=symbol,
        name=name,
        change_pct=change_pct,
        last=last,
        source="synthetic-demo",
        data_timestamp=now,
        bars=_index_bars(last, change_pct, seed),
    )


def _session_seed(now: datetime, salt: int = 0) -> int:
    return int(now.timestamp() // 5) + now.astimezone(EASTERN).toordinal() * 37 + salt


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _pct_change(current: float, previous: float) -> float:
    if previous == 0:
        return 0
    return (current - previous) / previous * 100


def _dynamic_bars(previous_close: float, current_price: float, seed: int, now: datetime, volatility: float = 1.0) -> list[Bar]:
    rng = Random(seed)
    bars: list[Bar] = []
    now_et = now.astimezone(EASTERN)
    market_anchor = datetime(now_et.year, now_et.month, now_et.day, 4, 0, tzinfo=EASTERN)
    if now_et < market_anchor:
        end_et = datetime(now_et.year, now_et.month, now_et.day, 9, 25, tzinfo=EASTERN)
    elif now_et.hour >= 16:
        end_et = datetime(now_et.year, now_et.month, now_et.day, 15, 55, tzinfo=EASTERN)
    else:
        end_et = now_et.replace(second=0, microsecond=0)
    end = end_et.astimezone(timezone.utc)
    count = 30
    start = end - timedelta(minutes=(count - 1) * 5)
    start_price = previous_close * (1 + rng.uniform(-0.012, 0.018))
    price = start_price
    total_pv = 0.0
    total_volume = 0
    unit_noise = max(current_price * 0.0025 * volatility, 0.015)
    for index in range(count):
        progress = (index + 1) / count
        target = start_price + (current_price - start_price) * progress
        open_price = price
        close = target + rng.uniform(-unit_noise, unit_noise)
        if index == count - 1:
            close = current_price
        high = max(open_price, close) + rng.uniform(unit_noise * 0.25, unit_noise * 1.8)
        low = min(open_price, close) - rng.uniform(unit_noise * 0.25, unit_noise * 1.5)
        volume = int(rng.uniform(18_000, 105_000) * (1 + abs(current_price - previous_close) / max(previous_close, 0.01)) * (1 + index / 38))
        typical = (high + low + close) / 3
        total_pv += typical * volume
        total_volume += volume
        price = max(0.01, close)
        bars.append(
            Bar(
                timestamp=start + timedelta(minutes=index * 5),
                open=round(max(0.01, open_price), 2 if current_price >= 1 else 4),
                high=round(max(0.01, high), 2 if current_price >= 1 else 4),
                low=round(max(0.01, low), 2 if current_price >= 1 else 4),
                close=round(max(0.01, close), 2 if current_price >= 1 else 4),
                volume=volume,
                vwap=round(total_pv / max(total_volume, 1), 2 if current_price >= 1 else 4),
            )
        )
    return bars


def _news(
    ticker: str,
    headline: str,
    summary: str,
    catalyst_type: CatalystType,
    freshness: FreshnessBucket,
    confirmed: bool = True,
    credibility: float = 0.86,
) -> list[NewsItem]:
    if freshness == FreshnessBucket.today:
        published = _et(7, 42)
    elif freshness == FreshnessBucket.yesterday_after_close:
        published = _et(16, 45) - timedelta(days=1)
    elif freshness == FreshnessBucket.last_week:
        published = _now() - timedelta(days=4, hours=3)
    else:
        published = _now() - timedelta(days=18)
    return [
        NewsItem(
            headline=headline,
            summary=summary,
            source="Synthetic demo feed",
            url=f"demo://news/{ticker.lower()}",
            published_at=published,
            catalyst_type=catalyst_type,
            freshness_bucket=freshness,
            confirmed=confirmed,
            credibility_score=credibility,
        )
    ]


class DemoDataProvider:
    """Dynamic synthetic data for local product evaluation.

    The provider changes each refresh using the current market clock, synthetic
    index tone, sector bias, and ticker-specific noise. It is intentionally
    labeled as synthetic. Use a licensed market-data provider in production for
    tradable data.
    """

    async def load_snapshots(self) -> tuple[list[StockSnapshot], MarketContext]:
        now = _now()
        snapshots = [
            StockSnapshot(
                ticker="RKLB",
                company_name="Rocket Lab USA, Inc.",
                exchange="NASDAQ",
                sector="Industrials",
                industry="Aerospace & Defense",
                current_price=18.24,
                previous_close=16.92,
                premarket_high=18.58,
                premarket_low=17.12,
                premarket_volume=6_450_000,
                avg_premarket_volume=1_380_000,
                avg_daily_volume=11_800_000,
                relative_volume=4.4,
                market_cap=9_250_000_000,
                float_shares=418_000_000,
                bid=18.22,
                ask=18.25,
                bid_size=18_000,
                ask_size=16_200,
                bars=_bars(17.18, 1.03, 11),
                news=_news(
                    "RKLB",
                    "Rocket Lab announces additional launch-services award from a named defense customer",
                    "The company disclosed a new launch-services agreement with a named counterparty. The release is confirmed in the demo feed and has a direct revenue narrative.",
                    CatalystType.contract,
                    FreshnessBucket.today,
                    True,
                    0.9,
                ),
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
            ),
            StockSnapshot(
                ticker="IONQ",
                company_name="IonQ, Inc.",
                exchange="NYSE",
                sector="Technology",
                industry="Computer Hardware",
                current_price=32.18,
                previous_close=29.74,
                premarket_high=32.82,
                premarket_low=30.4,
                premarket_volume=8_050_000,
                avg_premarket_volume=1_950_000,
                avg_daily_volume=18_700_000,
                relative_volume=4.1,
                market_cap=7_900_000_000,
                float_shares=205_000_000,
                bid=32.16,
                ask=32.21,
                bid_size=14_500,
                ask_size=13_700,
                bars=_bars(30.6, 1.51, 23),
                news=_news(
                    "IONQ",
                    "IonQ expands quantum-computing partnership with a major cloud platform",
                    "The catalyst references a named partner and a commercial expansion. It is treated as confirmed in the demo feed, but still requires live-source validation in production.",
                    CatalystType.ai_deal,
                    FreshnessBucket.yesterday_after_close,
                    True,
                    0.84,
                ),
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
            ),
            StockSnapshot(
                ticker="HIMS",
                company_name="Hims & Hers Health, Inc.",
                exchange="NYSE",
                sector="Healthcare",
                industry="Health Information Services",
                current_price=43.86,
                previous_close=41.28,
                premarket_high=44.35,
                premarket_low=41.74,
                premarket_volume=5_900_000,
                avg_premarket_volume=1_620_000,
                avg_daily_volume=13_400_000,
                relative_volume=3.7,
                market_cap=9_800_000_000,
                float_shares=163_000_000,
                bid=43.82,
                ask=43.88,
                bid_size=9_800,
                ask_size=10_400,
                bars=_bars(41.88, 1.76, 31),
                news=_news(
                    "HIMS",
                    "Hims & Hers raises annual revenue outlook after stronger subscription trends",
                    "The guidance catalyst is fresh and fundamental. The move is not treated as certain continuation because healthcare headlines can reverse quickly.",
                    CatalystType.guidance,
                    FreshnessBucket.today,
                    True,
                    0.88,
                ),
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
            ),
            StockSnapshot(
                ticker="SOFI",
                company_name="SoFi Technologies, Inc.",
                exchange="NASDAQ",
                sector="Financial Services",
                industry="Credit Services",
                current_price=10.64,
                previous_close=10.08,
                premarket_high=10.81,
                premarket_low=10.18,
                premarket_volume=14_800_000,
                avg_premarket_volume=5_100_000,
                avg_daily_volume=45_000_000,
                relative_volume=2.8,
                market_cap=11_400_000_000,
                float_shares=955_000_000,
                bid=10.63,
                ask=10.65,
                bid_size=74_000,
                ask_size=69_000,
                bars=_bars(10.2, 0.42, 43),
                news=_news(
                    "SOFI",
                    "Major bank upgrades SoFi on improving deposit growth and credit trends",
                    "The analyst-action catalyst is fresh and confirmed in the demo feed. It is lower strength than earnings or a contract catalyst, but liquidity is strong.",
                    CatalystType.analyst,
                    FreshnessBucket.today,
                    True,
                    0.78,
                ),
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
            ),
            StockSnapshot(
                ticker="PLTR",
                company_name="Palantir Technologies Inc.",
                exchange="NYSE",
                sector="Technology",
                industry="Software - Infrastructure",
                current_price=48.72,
                previous_close=46.92,
                premarket_high=49.18,
                premarket_low=47.15,
                premarket_volume=12_300_000,
                avg_premarket_volume=5_900_000,
                avg_daily_volume=61_000_000,
                relative_volume=2.1,
                market_cap=112_000_000_000,
                float_shares=1_980_000_000,
                bid=48.68,
                ask=48.75,
                bid_size=28_000,
                ask_size=31_000,
                bars=_bars(47.22, 1.38, 55),
                news=_news(
                    "PLTR",
                    "Palantir announces expanded AI platform work with a large commercial customer",
                    "The catalyst is AI-related and fresh, but the setup receives an extension warning when price runs too far above VWAP.",
                    CatalystType.ai_deal,
                    FreshnessBucket.today,
                    True,
                    0.76,
                ),
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
            ),
            StockSnapshot(
                ticker="NOTV",
                company_name="Inotiv, Inc.",
                exchange="NASDAQ",
                sector="Healthcare",
                industry="Diagnostics & Research",
                current_price=0.17,
                previous_close=0.09,
                premarket_high=0.19,
                premarket_low=0.11,
                premarket_volume=1_040_000_000,
                avg_premarket_volume=38_000_000,
                avg_daily_volume=210_000_000,
                relative_volume=12.0,
                market_cap=21_000_000,
                float_shares=11_000_000,
                bid=0.16,
                ask=0.18,
                bid_size=8_000,
                ask_size=9_000,
                bars=_bars(0.12, 0.05, 81),
                news=[],
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
                reverse_split_recent=True,
                social_hype_only=True,
                low_float_risk=True,
            ),
            StockSnapshot(
                ticker="CMND",
                company_name="Clearmind Medicine Inc.",
                exchange="NASDAQ",
                sector="Healthcare",
                industry="Biotechnology",
                current_price=3.98,
                previous_close=2.91,
                premarket_high=4.25,
                premarket_low=3.01,
                premarket_volume=41_740_000,
                avg_premarket_volume=2_000_000,
                avg_daily_volume=9_000_000,
                relative_volume=7.8,
                market_cap=38_000_000,
                float_shares=8_500_000,
                bid=3.9,
                ask=4.08,
                bid_size=1_100,
                ask_size=1_300,
                bars=_bars(3.1, 0.82, 99),
                news=_news(
                    "CMND",
                    "Small-cap biotech trends on unconfirmed social-media chatter",
                    "The catalyst is unconfirmed in the demo feed and the liquidity profile is poor.",
                    CatalystType.other,
                    FreshnessBucket.today,
                    False,
                    0.28,
                ),
                quote_timestamp=now,
                last_trade_timestamp=now,
                data_source="synthetic-demo",
                social_hype_only=True,
                low_float_risk=True,
            ),
        ]
        macro_news = [
            NewsItem(
                headline="Index futures mixed as traders monitor yields and upcoming inflation data",
                summary="Broad market context is neutral-to-cautious in the synthetic demo feed.",
                source="Synthetic demo feed",
                url="demo://macro/futures",
                published_at=_et(8, 15),
                catalyst_type=CatalystType.macro,
                freshness_bucket=FreshnessBucket.today,
                confirmed=True,
                credibility_score=0.78,
            ),
            NewsItem(
                headline="Treasury yields edge higher as traders price a slower rate-cut path",
                summary="Rates context can pressure long-duration growth stocks and favor selective liquidity screens.",
                source="Synthetic demo feed",
                url="demo://macro/rates",
                published_at=_et(8, 35),
                catalyst_type=CatalystType.rates,
                freshness_bucket=FreshnessBucket.today,
                confirmed=True,
                credibility_score=0.74,
            ),
            NewsItem(
                headline="Oil extends gains after renewed geopolitical tension near key shipping routes",
                summary="Energy and transport-sensitive names may see sector rotation if crude strength persists.",
                source="Synthetic demo feed",
                url="demo://macro/oil",
                published_at=_et(8, 48),
                catalyst_type=CatalystType.oil_energy,
                freshness_bucket=FreshnessBucket.today,
                confirmed=True,
                credibility_score=0.76,
            ),
        ]
        context = MarketContext(
            as_of=now,
            spy_change_pct=0.18,
            qqq_change_pct=0.31,
            iwm_change_pct=0.12,
            index_futures={"S&P 500": 0.16, "Nasdaq 100": 0.29, "Russell 2000": 0.1, "Dow": 0.05},
            sector_etf_changes={
                "Technology": 0.42,
                "Healthcare": 0.22,
                "Industrials": 0.36,
                "Financial Services": 0.18,
                "Energy": -0.28,
                "Consumer Cyclical": 0.08,
            },
            macro_headlines=macro_news,
            market_breadth={
                "advancing_pct": 57.8,
                "declining_pct": 38.6,
                "new_highs": 142,
                "new_lows": 91,
                "above_sma50_pct": 52.4,
                "above_sma200_pct": 55.1,
                "up_volume_pct": 61.7,
            },
            economic_calendar=[
                CalendarEvent(
                    label="Consumer inflation expectations",
                    event_type="Economic Release",
                    scheduled_for=_et(10, 0),
                    impact="Medium",
                    expected="3.1%",
                    prior="3.2%",
                    source="synthetic-demo",
                ),
                CalendarEvent(
                    label="Treasury auction",
                    event_type="Rates",
                    scheduled_for=_et(13, 0),
                    impact="Medium",
                    expected="$58B",
                    prior="$58B",
                    source="synthetic-demo",
                ),
            ],
            earnings_calendar=[
                CalendarEvent(
                    label="VFS before open",
                    event_type="Earnings",
                    scheduled_for=_et(7, 0),
                    impact="Low",
                    source="synthetic-demo",
                ),
                CalendarEvent(
                    label="CPB before open",
                    event_type="Earnings",
                    scheduled_for=_et(7, 0),
                    impact="Medium",
                    source="synthetic-demo",
                ),
                CalendarEvent(
                    label="GHM after close",
                    event_type="Earnings",
                    scheduled_for=_et(16, 5),
                    impact="Low",
                    source="synthetic-demo",
                ),
            ],
            cross_asset_quotes=[
                CrossAssetQuote(
                    symbol="ES",
                    name="S&P 500 Futures",
                    asset_class="Futures",
                    last=6428.25,
                    change=10.25,
                    change_pct=0.16,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="NQ",
                    name="Nasdaq 100 Futures",
                    asset_class="Futures",
                    last=22148.5,
                    change=64.0,
                    change_pct=0.29,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="RTY",
                    name="Russell 2000 Futures",
                    asset_class="Futures",
                    last=2118.6,
                    change=2.1,
                    change_pct=0.1,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="YM",
                    name="Dow Futures",
                    asset_class="Futures",
                    last=38920.0,
                    change=19.0,
                    change_pct=0.05,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="CL",
                    name="Crude Oil",
                    asset_class="Commodities",
                    last=74.82,
                    change=-0.31,
                    change_pct=-0.41,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="NG",
                    name="Natural Gas",
                    asset_class="Commodities",
                    last=2.84,
                    change=-0.04,
                    change_pct=-1.39,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="GC",
                    name="Gold",
                    asset_class="Commodities",
                    last=2389.4,
                    change=8.8,
                    change_pct=0.37,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="EUR/USD",
                    name="Euro / U.S. Dollar",
                    asset_class="Forex",
                    last=1.0842,
                    change=0.0018,
                    change_pct=0.17,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="USD/JPY",
                    name="U.S. Dollar / Japanese Yen",
                    asset_class="Forex",
                    last=157.82,
                    change=0.18,
                    change_pct=0.11,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="GBP/USD",
                    name="British Pound / U.S. Dollar",
                    asset_class="Forex",
                    last=1.2741,
                    change=-0.0009,
                    change_pct=-0.07,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="BTC/USD",
                    name="Bitcoin",
                    asset_class="Crypto",
                    last=68320.0,
                    change=412.0,
                    change_pct=0.61,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="ETH/USD",
                    name="Ethereum",
                    asset_class="Crypto",
                    last=3628.4,
                    change=24.8,
                    change_pct=0.69,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="SOL/USD",
                    name="Solana",
                    asset_class="Crypto",
                    last=157.5,
                    change=-1.9,
                    change_pct=-1.19,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="US10Y",
                    name="10-Year Treasury",
                    asset_class="Bonds",
                    last=4.31,
                    change=0.03,
                    change_pct=0.7,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
                CrossAssetQuote(
                    symbol="US2Y",
                    name="2-Year Treasury",
                    asset_class="Bonds",
                    last=4.68,
                    change=0.02,
                    change_pct=0.43,
                    source="synthetic-demo",
                    data_timestamp=now,
                ),
            ],
            index_candles=[
                _index_series("ES", "S&P 500 Futures", 6428.25, 0.16, 701, now),
                _index_series("NQ", "Nasdaq 100 Futures", 22148.5, 0.29, 703, now),
                _index_series("YM", "Dow Futures", 38920.0, 0.05, 709, now),
                _index_series("RTY", "Russell 2000 Futures", 2118.6, 0.1, 719, now),
            ],
            insider_activity=[
                InsiderActivity(
                    ticker="RKLB",
                    insider_name="Synthetic Officer A",
                    relationship="Director",
                    transaction_date=_et(9, 15) - timedelta(days=2),
                    transaction_type="Buy",
                    cost=17.84,
                    shares=12_500,
                    value=223_000,
                    source="synthetic-demo",
                ),
                InsiderActivity(
                    ticker="HIMS",
                    insider_name="Synthetic Executive B",
                    relationship="Officer",
                    transaction_date=_et(9, 15) - timedelta(days=4),
                    transaction_type="Option Exercise",
                    cost=22.1,
                    shares=18_000,
                    value=397_800,
                    source="synthetic-demo",
                ),
                InsiderActivity(
                    ticker="PLTR",
                    insider_name="Synthetic 10% Holder",
                    relationship="Beneficial Owner",
                    transaction_date=_et(9, 15) - timedelta(days=5),
                    transaction_type="Sale",
                    cost=46.2,
                    shares=40_000,
                    value=1_848_000,
                    source="synthetic-demo",
                ),
            ],
            risk_regime="Constructive but selective",
            data_sources=["synthetic-demo"],
        )
        return self._apply_dynamic_market(snapshots, context, now)

    def _apply_dynamic_market(self, snapshots: list[StockSnapshot], context: MarketContext, now: datetime) -> tuple[list[StockSnapshot], MarketContext]:
        seed = _session_seed(now, 10_000)
        rng = Random(seed)
        minutes = now.astimezone(EASTERN).hour * 60 + now.astimezone(EASTERN).minute
        pulse = sin((minutes / 390) * 3.14159) * 0.18
        drift = rng.uniform(-0.24, 0.24)
        spy = round(_clamp(0.14 + pulse + drift, -1.15, 1.25), 2)
        qqq = round(_clamp(spy * 1.25 + rng.uniform(-0.18, 0.24), -1.45, 1.65), 2)
        iwm = round(_clamp(spy * 0.88 + rng.uniform(-0.25, 0.2), -1.35, 1.3), 2)
        dow = round(_clamp(spy * 0.72 + rng.uniform(-0.14, 0.16), -0.95, 1.05), 2)
        crude = round(_clamp(-0.1 + rng.uniform(-1.1, 1.2), -2.2, 2.2), 2)
        ten_year = round(_clamp(0.08 + rng.uniform(-0.42, 0.54), -0.8, 0.95), 2)
        breadth = _clamp(50 + spy * 16 + rng.uniform(-5, 6), 24, 78)
        risk_regime = self._risk_regime(spy, qqq, breadth, ten_year)
        sector_changes = {
            "Technology": round(_clamp(qqq * 1.12 - max(ten_year, 0) * 0.18 + rng.uniform(-0.12, 0.16), -1.8, 2.1), 2),
            "Healthcare": round(_clamp(spy * 0.55 + rng.uniform(-0.14, 0.18), -1.0, 1.2), 2),
            "Industrials": round(_clamp((spy + dow) / 2 + rng.uniform(-0.12, 0.14), -1.2, 1.35), 2),
            "Financial Services": round(_clamp(spy * 0.65 + max(ten_year, 0) * 0.18 + rng.uniform(-0.11, 0.13), -1.05, 1.25), 2),
            "Energy": round(_clamp(crude * 0.52 + rng.uniform(-0.12, 0.12), -1.4, 1.5), 2),
            "Consumer Cyclical": round(_clamp((spy + qqq) / 2 - max(ten_year, 0) * 0.16 + rng.uniform(-0.14, 0.14), -1.35, 1.45), 2),
            "Consumer Defensive": round(_clamp(spy * 0.38 + rng.uniform(-0.08, 0.1), -0.7, 0.85), 2),
            "Communication Services": round(_clamp(qqq * 0.9 + rng.uniform(-0.12, 0.16), -1.4, 1.6), 2),
        }

        dynamic_snapshots = [self._dynamic_snapshot(snapshot, sector_changes, spy, qqq, now) for snapshot in snapshots]
        index_values = {
            "ES": ("S&P 500 Futures", 6428.25, spy, 701),
            "NQ": ("Nasdaq 100 Futures", 22148.5, qqq, 703),
            "YM": ("Dow Futures", 38920.0, dow, 709),
            "RTY": ("Russell 2000 Futures", 2118.6, iwm, 719),
        }
        context.spy_change_pct = spy
        context.qqq_change_pct = qqq
        context.iwm_change_pct = iwm
        context.index_futures = {"S&P 500": spy, "Nasdaq 100": qqq, "Russell 2000": iwm, "Dow": dow}
        context.sector_etf_changes = sector_changes
        context.market_breadth = {
            "advancing_pct": round(breadth, 1),
            "declining_pct": round(_clamp(96 - breadth + rng.uniform(-2, 2), 18, 72), 1),
            "new_highs": int(_clamp(110 + spy * 85 + rng.uniform(-25, 40), 35, 265)),
            "new_lows": int(_clamp(110 - spy * 60 + rng.uniform(-22, 34), 35, 245)),
            "above_sma50_pct": round(_clamp(50 + spy * 11 + rng.uniform(-3, 4), 34, 68), 1),
            "above_sma200_pct": round(_clamp(54 + spy * 7 + rng.uniform(-2, 3), 39, 70), 1),
            "up_volume_pct": round(_clamp(50 + spy * 17 + rng.uniform(-5, 6), 22, 80), 1),
        }
        context.cross_asset_quotes = self._dynamic_cross_assets(context.cross_asset_quotes, index_values, crude, ten_year, now)
        context.index_candles = [
            _index_series(symbol, name, self._index_last(base_last, change_pct), change_pct, _session_seed(now, salt), now)
            for symbol, (name, base_last, change_pct, salt) in index_values.items()
        ]
        context.risk_regime = risk_regime
        context.as_of = now
        context.data_sources = ["dynamic-synthetic-demo"]
        for headline in context.macro_headlines:
            headline.source = "Dynamic synthetic feed"
            headline.summary = self._dynamic_macro_summary(headline.catalyst_type.value, spy, qqq, ten_year, crude, risk_regime)
        return dynamic_snapshots, context

    def _dynamic_snapshot(
        self,
        snapshot: StockSnapshot,
        sector_changes: dict[str, float],
        spy_change: float,
        qqq_change: float,
        now: datetime,
    ) -> StockSnapshot:
        seed = _session_seed(now, sum(ord(char) for char in snapshot.ticker))
        rng = Random(seed)
        base_gain = _pct_change(snapshot.current_price, snapshot.previous_close)
        sector_bias = sector_changes.get(snapshot.sector, spy_change)
        index_bias = qqq_change if snapshot.sector == "Technology" else spy_change
        noise = rng.uniform(-0.5, 0.65)
        dynamic_gain = base_gain + sector_bias * 0.38 + index_bias * 0.18 + noise
        if snapshot.ticker in {"RKLB", "IONQ", "HIMS", "SOFI", "PLTR"}:
            dynamic_gain = max(dynamic_gain, 3.05)
        if snapshot.low_float_risk or snapshot.social_hype_only:
            dynamic_gain = max(dynamic_gain + rng.uniform(0.4, 2.6), base_gain)
        current_price = max(0.01, snapshot.previous_close * (1 + dynamic_gain / 100))
        bars = _dynamic_bars(snapshot.previous_close, current_price, seed + 1_337, now, volatility=1.6 if snapshot.low_float_risk else 1.0)
        premarket_high = max(bar.high for bar in bars)
        premarket_low = min(bar.low for bar in bars)
        base_volume_vs_avg = snapshot.premarket_volume / max(snapshot.avg_premarket_volume, 1)
        volume_vs_avg = _clamp(base_volume_vs_avg * (1 + abs(noise) * 0.06 + rng.uniform(-0.12, 0.18)), 0.2, 24)
        if snapshot.ticker in {"RKLB", "IONQ", "HIMS", "SOFI", "PLTR"}:
            volume_vs_avg = max(volume_vs_avg, 2.05)
        relative_volume = _clamp(snapshot.relative_volume * (1 + rng.uniform(-0.1, 0.15) + abs(dynamic_gain - base_gain) * 0.015), 0.1, 18)
        original_mid = max((snapshot.bid + snapshot.ask) / 2, 0.01)
        original_spread_pct = (snapshot.ask - snapshot.bid) / original_mid
        spread_pct = _clamp(original_spread_pct * (1 + rng.uniform(-0.18, 0.24)), 0.0008, 0.08)
        spread = max(current_price * spread_pct, 0.01 if current_price >= 1 else 0.002)
        precision = 2 if current_price >= 1 else 4
        snapshot.current_price = round(current_price, precision)
        snapshot.premarket_high = round(premarket_high, precision)
        snapshot.premarket_low = round(premarket_low, precision)
        snapshot.premarket_volume = int(snapshot.avg_premarket_volume * volume_vs_avg)
        snapshot.relative_volume = round(relative_volume, 2)
        snapshot.bid = round(max(0.01, current_price - spread / 2), precision)
        snapshot.ask = round(max(snapshot.bid + 0.0001, current_price + spread / 2), precision)
        snapshot.bid_size = int(max(100, snapshot.bid_size * (1 + rng.uniform(-0.2, 0.25))))
        snapshot.ask_size = int(max(100, snapshot.ask_size * (1 + rng.uniform(-0.2, 0.25))))
        snapshot.bars = bars
        snapshot.quote_timestamp = now
        snapshot.last_trade_timestamp = now
        snapshot.data_source = "dynamic-synthetic-demo"
        for item in snapshot.news:
            item.source = "Dynamic synthetic feed"
        return snapshot

    def _dynamic_cross_assets(
        self,
        quotes: list[CrossAssetQuote],
        index_values: dict[str, tuple[str, float, float, int]],
        crude_change: float,
        ten_year_change: float,
        now: datetime,
    ) -> list[CrossAssetQuote]:
        rng = Random(_session_seed(now, 22_000))
        dynamic: list[CrossAssetQuote] = []
        for quote in quotes:
            if quote.symbol in index_values:
                _, base_last, change_pct, _ = index_values[quote.symbol]
                last = self._index_last(base_last, change_pct)
                change = last - base_last
            elif quote.symbol == "CL":
                change_pct = crude_change
                last = round(74.82 * (1 + change_pct / 100), 2)
                change = last - 74.82
            elif quote.symbol == "US10Y":
                change_pct = ten_year_change
                last = round(4.31 + change_pct / 100, 3)
                change = last - 4.31
            elif quote.symbol == "US2Y":
                change_pct = round(_clamp(ten_year_change * 0.8 + rng.uniform(-0.12, 0.12), -0.7, 0.8), 2)
                last = round(4.68 + change_pct / 100, 3)
                change = last - 4.68
            elif quote.asset_class == "Crypto":
                change_pct = round(_clamp(quote.change_pct + rng.uniform(-1.4, 1.6), -4.5, 4.8), 2)
                last = round(quote.last * (1 + change_pct / 100), 2)
                change = last - quote.last
            elif quote.asset_class == "Forex":
                change_pct = round(_clamp(quote.change_pct + rng.uniform(-0.24, 0.24), -0.8, 0.8), 2)
                last = round(quote.last * (1 + change_pct / 100), 4)
                change = last - quote.last
            else:
                change_pct = round(_clamp(quote.change_pct + rng.uniform(-0.65, 0.65), -2.0, 2.0), 2)
                last = round(quote.last * (1 + change_pct / 100), 2)
                change = last - quote.last
            dynamic.append(
                CrossAssetQuote(
                    symbol=quote.symbol,
                    name=quote.name,
                    asset_class=quote.asset_class,
                    last=last,
                    change=round(change, 4),
                    change_pct=change_pct,
                    source="dynamic-synthetic-demo",
                    data_timestamp=now,
                )
            )
        return dynamic

    def _index_last(self, base_last: float, change_pct: float) -> float:
        return round(base_last * (1 + change_pct / 100), 2)

    def _risk_regime(self, spy: float, qqq: float, breadth: float, ten_year: float) -> str:
        composite = (spy + qqq) / 2 + (breadth - 50) / 80 - max(ten_year, 0) * 0.12
        if composite >= 0.45:
            return "Constructive momentum"
        if composite >= 0.12:
            return "Constructive but selective"
        if composite > -0.18:
            return "Mixed and confirmation-dependent"
        return "Risk-off / fade-prone"

    def _dynamic_macro_summary(self, catalyst_type: str, spy: float, qqq: float, ten_year: float, crude: float, risk_regime: str) -> str:
        if "Interest" in catalyst_type:
            return f"Yields are modeled {ten_year:+.2f}% from the prior mark; this can affect growth-stock multiples and bank rotation."
        if "Oil" in catalyst_type:
            return f"Crude is modeled {crude:+.2f}% premarket; energy and transport-sensitive names may diverge."
        return f"Premarket model shows S&P 500 {spy:+.2f}% and Nasdaq {qqq:+.2f}% with a {risk_regime.lower()} tape."
