from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from random import Random

from app.models.domain import (
    AdvisorProjection,
    AdvisorResponse,
    AdvisorSignal,
    Bar,
    IndexCandleSeries,
    MarketContext,
    ScannerCandidate,
    ScannerRunResponse,
)


ADVISOR_DISCLAIMER = (
    "Advisor output is informational scenario analysis only. It is not financial advice, "
    "a buy or sell recommendation, or a guarantee of intraday or long-term performance. "
    "Validate live quotes, spreads, catalysts, filings, liquidity, and your own risk limits before making any decision."
)


@dataclass(frozen=True)
class AdvisorSeed:
    ticker: str
    company_name: str
    category: str
    sector: str
    price: float
    market_cap: float
    beta: float
    trend_quality: float
    catalyst_score: float
    rate_sensitivity: float
    catalyst_summary: str
    macro_sensitivity: str


MEGA_CAP_UNIVERSE = [
    AdvisorSeed("AAPL", "Apple Inc.", "Mega Cap FAANG+", "Technology", 195.4, 3_050_000_000_000, 1.05, 6.8, 4.8, 0.65, "Services, device cycle, AI feature adoption, and capital-return narrative.", "Sensitive to rates, dollar strength, China demand, and hardware cycle revisions."),
    AdvisorSeed("MSFT", "Microsoft Corporation", "Mega Cap FAANG+", "Technology", 442.2, 3_290_000_000_000, 0.95, 8.2, 7.2, 0.55, "Cloud and AI infrastructure demand remain the dominant narrative.", "Sensitive to Azure growth expectations, AI capex scrutiny, and rate moves."),
    AdvisorSeed("NVDA", "NVIDIA Corporation", "Mega Cap FAANG+", "Technology", 124.6, 3_060_000_000_000, 1.65, 9.1, 8.4, 0.85, "AI accelerator demand, data-center order flow, and semiconductor momentum.", "High-beta AI leader; vulnerable to valuation compression, export controls, and crowded positioning."),
    AdvisorSeed("GOOGL", "Alphabet Inc.", "Mega Cap FAANG+", "Communication Services", 178.3, 2_180_000_000_000, 1.08, 7.1, 5.9, 0.48, "Search, cloud, AI product rollouts, and ad-spending resilience.", "Sensitive to antitrust headlines, ad checks, and AI monetization skepticism."),
    AdvisorSeed("AMZN", "Amazon.com, Inc.", "Mega Cap FAANG+", "Consumer Cyclical", 189.5, 1_980_000_000_000, 1.22, 7.6, 6.3, 0.55, "AWS acceleration, retail margin leverage, and ad business strength.", "Sensitive to consumer data, cloud growth, labor cost, and broad risk appetite."),
    AdvisorSeed("META", "Meta Platforms, Inc.", "Mega Cap FAANG+", "Communication Services", 506.8, 1_280_000_000_000, 1.2, 7.9, 6.7, 0.5, "Ad demand, AI ranking tools, and operating discipline.", "Sensitive to ad checks, regulatory headlines, and AI spending concerns."),
    AdvisorSeed("NFLX", "Netflix, Inc.", "Mega Cap FAANG+", "Communication Services", 682.4, 295_000_000_000, 1.1, 7.0, 5.8, 0.4, "Subscriber monetization, ad-tier traction, and content execution.", "Sensitive to subscriber metrics, content costs, and consumer-spending data."),
    AdvisorSeed("TSLA", "Tesla, Inc.", "Mega Cap FAANG+", "Consumer Cyclical", 182.7, 582_000_000_000, 1.9, 4.9, 5.1, 0.9, "EV demand, margin stabilization, autonomy narrative, and delivery revisions.", "High headline risk from pricing, margins, delivery pace, rates, and CEO-related news."),
    AdvisorSeed("AVGO", "Broadcom Inc.", "Mega Cap FAANG+", "Technology", 173.1, 805_000_000_000, 1.32, 8.0, 7.0, 0.72, "AI networking, custom silicon, and software margin expansion.", "Sensitive to AI order timing, integration risk, and semiconductor valuation."),
    AdvisorSeed("AMD", "Advanced Micro Devices, Inc.", "Mega Cap FAANG+", "Technology", 156.9, 253_000_000_000, 1.72, 6.4, 6.1, 0.8, "AI GPU share narrative and data-center CPU demand.", "Sensitive to AI revenue proof points, NVDA comparisons, and chip-sector reversals."),
]


SECONDARY_UNIVERSE = [
    AdvisorSeed("JPM", "JPMorgan Chase & Co.", "Secondary Large Cap", "Financial Services", 204.8, 588_000_000_000, 0.8, 7.2, 4.2, -0.25, "Net interest income, credit quality, and capital-return expectations.", "More tied to yield curve, credit spreads, and bank-sector tone."),
    AdvisorSeed("BAC", "Bank of America Corporation", "Secondary Large Cap", "Financial Services", 39.7, 306_000_000_000, 0.9, 5.8, 3.9, -0.2, "Deposit beta, net interest income, and rate-curve sensitivity.", "Sensitive to credit risk, funding cost, and macro slowdown signals."),
    AdvisorSeed("LLY", "Eli Lilly and Company", "Secondary Large Cap", "Healthcare", 876.1, 832_000_000_000, 0.55, 8.7, 7.8, 0.25, "GLP-1 demand, pipeline execution, and defensive growth profile.", "Sensitive to trial updates, supply constraints, pricing, and policy headlines."),
    AdvisorSeed("UNH", "UnitedHealth Group Incorporated", "Secondary Large Cap", "Healthcare", 501.6, 462_000_000_000, 0.62, 5.7, 3.6, 0.2, "Managed-care utilization and defensive healthcare rotation.", "Sensitive to medical cost trends, regulation, and reimbursement headlines."),
    AdvisorSeed("COST", "Costco Wholesale Corporation", "Secondary Large Cap", "Consumer Defensive", 862.4, 382_000_000_000, 0.65, 7.4, 4.4, 0.35, "Traffic durability, membership-fee narrative, and defensive consumer demand.", "Sensitive to valuation, consumer data, and margin expectations."),
    AdvisorSeed("WMT", "Walmart Inc.", "Secondary Large Cap", "Consumer Defensive", 68.9, 554_000_000_000, 0.48, 7.1, 4.6, 0.25, "Defensive retail flows, grocery share, and margin execution.", "Sensitive to consumer slowdown, wage cost, and fuel-cost pressure."),
    AdvisorSeed("HD", "The Home Depot, Inc.", "Secondary Large Cap", "Consumer Cyclical", 344.7, 342_000_000_000, 0.95, 5.4, 3.4, 0.45, "Housing turnover, renovation demand, and rate sensitivity.", "Sensitive to mortgage rates, housing data, and discretionary-ticket pressure."),
    AdvisorSeed("XOM", "Exxon Mobil Corporation", "Secondary Large Cap", "Energy", 112.8, 502_000_000_000, 0.75, 5.9, 4.2, -0.1, "Oil price, refining spreads, and energy-sector rotation.", "Sensitive to crude reversals, geopolitical de-escalation, and broad commodity risk."),
    AdvisorSeed("CVX", "Chevron Corporation", "Secondary Large Cap", "Energy", 158.2, 289_000_000_000, 0.72, 5.5, 3.9, -0.1, "Integrated energy cash flow and dividend support.", "Sensitive to crude price, deal risk, and energy-sector outflows."),
    AdvisorSeed("ORCL", "Oracle Corporation", "Secondary Large Cap", "Technology", 138.4, 381_000_000_000, 1.05, 6.6, 5.8, 0.6, "Cloud infrastructure backlog and AI database demand.", "Sensitive to cloud-growth expectations and enterprise spending."),
    AdvisorSeed("CRM", "Salesforce, Inc.", "Secondary Large Cap", "Technology", 254.6, 246_000_000_000, 1.18, 5.8, 4.8, 0.55, "Software margin discipline and AI product packaging.", "Sensitive to enterprise budget checks and software multiple compression."),
    AdvisorSeed("ADBE", "Adobe Inc.", "Secondary Large Cap", "Technology", 475.9, 212_000_000_000, 1.1, 5.1, 4.1, 0.52, "Creative AI monetization and subscription retention.", "Sensitive to competition, AI monetization proof, and guidance risk."),
    AdvisorSeed("SMCI", "Super Micro Computer, Inc.", "Secondary Large Cap", "Technology", 84.1, 49_000_000_000, 2.25, 4.7, 5.6, 1.0, "AI-server demand and high-beta semiconductor infrastructure flows.", "Very high volatility; sensitive to margins, accounting trust, and AI-order reversals."),
    AdvisorSeed("PANW", "Palo Alto Networks, Inc.", "Secondary Large Cap", "Technology", 318.2, 103_000_000_000, 1.05, 6.3, 4.9, 0.42, "Cybersecurity demand and platformization narrative.", "Sensitive to billings, federal demand, and software-sector rotations."),
    AdvisorSeed("NOW", "ServiceNow, Inc.", "Secondary Large Cap", "Technology", 746.5, 153_000_000_000, 1.02, 7.0, 5.2, 0.48, "Enterprise workflow durability and AI-assisted automation.", "Sensitive to enterprise spending, billings, and long-duration rate pressure."),
]


class AdvisorService:
    def build(self, latest: ScannerRunResponse) -> AdvisorResponse:
        context = latest.market_context
        seen = set()
        mega = [self._from_seed(seed, context) for seed in MEGA_CAP_UNIVERSE]
        for item in mega:
            seen.add(item.ticker)

        secondary = [self._from_seed(seed, context) for seed in SECONDARY_UNIVERSE]
        for candidate in latest.results:
            if candidate.ticker not in seen and candidate.ticker not in {item.ticker for item in secondary}:
                secondary.append(self._from_candidate(candidate, context))

        mega = self._rank(mega)
        secondary = self._rank(secondary)
        all_signals = mega + secondary
        possible_upside = [item for item in sorted(all_signals, key=lambda row: row.direction_score, reverse=True) if item.direction_score >= 58][:12]
        possible_downside = [item for item in sorted(all_signals, key=lambda row: row.direction_score) if item.direction_score <= 46][:12]
        now = datetime.now(timezone.utc)
        warnings = [
            "Intraday direction is modeled from premarket, sector, index, volume, and catalyst inputs; it is not a certainty.",
            "6-month and 1-year projections are scenario ranges, not price targets or return guarantees.",
        ]
        if any("synthetic" in source for source in context.data_sources):
            warnings.append("Synthetic demo data is active. Connect licensed live market and news feeds before using this operationally.")
        return AdvisorResponse(
            as_of=now,
            market_data_timestamp=latest.market_data_timestamp,
            risk_regime=context.risk_regime,
            market_summary=self._market_summary(context, possible_upside, possible_downside),
            index_candles=context.index_candles or self._fallback_index_candles(context),
            mega_cap_signals=mega,
            secondary_signals=secondary,
            possible_upside_movers=possible_upside,
            possible_downside_movers=possible_downside,
            assumptions=[
                "Mega-cap watchlist covers FAANG+, NVIDIA, Microsoft, Tesla, Broadcom, and AMD.",
                "Secondary watchlist emphasizes liquid large-cap technology, banks, healthcare, defensive retail, energy, and scanner-confirmed momentum names.",
                "Premarket move estimates use index futures, sector ETF direction, rate/oil context, catalyst quality, and deterministic idiosyncratic noise for demo mode.",
                "Projection scenarios assume no major earnings shock, regulatory shock, liquidity event, or broad-market regime break.",
            ],
            warnings=warnings,
            disclaimer=ADVISOR_DISCLAIMER,
        )

    def _from_seed(self, seed: AdvisorSeed, context: MarketContext) -> AdvisorSignal:
        sector_change = context.sector_etf_changes.get(seed.sector, self._sector_fallback(seed.sector, context))
        index_bias = self._index_bias(seed.sector, context)
        rates = self._quote_change(context, "US10Y")
        oil = self._quote_change(context, "CL")
        idiosyncratic = self._idiosyncratic(seed.ticker, context.as_of)
        rate_effect = rates * seed.rate_sensitivity * 0.22
        oil_effect = oil * 0.55 if seed.sector == "Energy" else 0
        financial_rate_effect = max(rates, 0) * 0.18 if seed.sector == "Financial Services" else 0
        premarket_change = self._clamp(
            index_bias * seed.beta * 1.05 + sector_change * 0.72 - rate_effect + oil_effect + financial_rate_effect + seed.catalyst_score * 0.11 + idiosyncratic,
            -4.8,
            5.8,
        )
        current_price = seed.price * (1 + premarket_change / 100)
        volume_vs_avg = self._clamp(0.85 + abs(premarket_change) * 0.38 + seed.catalyst_score * 0.08, 0.75, 4.6)
        relative_volume = self._clamp(0.9 + abs(premarket_change) * 0.32 + seed.catalyst_score * 0.07, 0.7, 4.5)
        direction_score = self._clamp(
            50 + premarket_change * 5.4 + sector_change * 2.6 + index_bias * 2.2 + seed.catalyst_score * 1.7 + seed.trend_quality * 0.9 - max(rates, 0) * seed.rate_sensitivity,
            1,
            99,
        )
        vwap_status = self._vwap_status(premarket_change)
        signal = self._signal_label(direction_score)
        confidence = int(self._clamp(round(4 + abs(direction_score - 50) / 11 + volume_vs_avg / 2 + seed.catalyst_score / 8), 1, 9))
        six_month = self._projection(seed, context, direction_score, 6)
        one_year = self._projection(seed, context, direction_score, 12)
        key_level = current_price * (0.992 if direction_score >= 50 else 1.008)
        return AdvisorSignal(
            rank=0,
            ticker=seed.ticker,
            company_name=seed.company_name,
            category=seed.category,
            sector=seed.sector,
            current_price=round(current_price, 2),
            premarket_change_pct=round(premarket_change, 2),
            premarket_volume_vs_avg=round(volume_vs_avg, 2),
            relative_volume=round(relative_volume, 2),
            market_cap=seed.market_cap,
            vwap_status=vwap_status,
            signal=signal,
            direction_score=round(direction_score, 1),
            intraday_confidence=confidence,
            catalyst_summary=f"{seed.catalyst_summary} Demo-mode catalyst state; confirm live news before action.",
            technical_context=self._technical_context(premarket_change, vwap_status, direction_score),
            macro_sensitivity=seed.macro_sensitivity,
            key_level=round(key_level, 2),
            risk_notes=self._risk_notes(seed, premarket_change, direction_score, rates),
            projected_six_month=six_month,
            projected_one_year=one_year,
            data_timestamp=context.as_of,
            source=", ".join(context.data_sources) or "model-assumption",
        )

    def _from_candidate(self, candidate: ScannerCandidate, context: MarketContext) -> AdvisorSignal:
        sector = candidate.sector_momentum.split(":")[0] or "Scanner Momentum"
        sector_change = context.sector_etf_changes.get(sector, 0)
        direction_score = self._clamp(candidate.score * 0.72 + candidate.confidence_score * 2.2 + sector_change * 2.0, 1, 99)
        six_month_base = self._clamp((candidate.score - 70) * 0.42 + candidate.risk_reward_ratio * 1.6 + sector_change * 1.8, -14, 24)
        six_month = AdvisorProjection(
            horizon="6 months",
            base_case_pct=round(six_month_base, 1),
            bull_case_pct=round(six_month_base + 12, 1),
            bear_case_pct=round(six_month_base - 13, 1),
            confidence=int(self._clamp(candidate.confidence_score - 1, 3, 8)),
            thesis=f"{candidate.ticker} has a scanner-confirmed catalyst and relative-volume profile, but longer-term follow-through requires real revenue or estimate impact.",
            failure_conditions="Catalyst fades, VWAP support fails, liquidity weakens, or the market stops rewarding the theme.",
        )
        one_year = AdvisorProjection(
            horizon="1 year",
            base_case_pct=round(six_month_base * 1.55, 1),
            bull_case_pct=round(six_month_base * 1.55 + 18, 1),
            bear_case_pct=round(six_month_base * 1.55 - 20, 1),
            confidence=int(self._clamp(candidate.confidence_score - 2, 2, 7)),
            thesis=f"{candidate.company_name} could sustain a constructive scenario if the catalyst converts into fundamentals and the sector remains supportive.",
            failure_conditions="Theme reverses, valuation compresses, earnings disappoint, or risk appetite deteriorates.",
        )
        return AdvisorSignal(
            rank=0,
            ticker=candidate.ticker,
            company_name=candidate.company_name,
            category="Scanner Secondary Momentum",
            sector=sector,
            current_price=candidate.current_premarket_price,
            premarket_change_pct=candidate.premarket_gain_pct,
            premarket_volume_vs_avg=candidate.premarket_volume_vs_avg,
            relative_volume=candidate.relative_volume,
            market_cap=candidate.market_cap,
            vwap_status=candidate.vwap_status,
            signal=self._signal_label(direction_score),
            direction_score=round(direction_score, 1),
            intraday_confidence=candidate.confidence_score,
            catalyst_summary=f"{candidate.main_catalyst} Confirmed: {'yes' if candidate.catalyst_confirmed else 'no'}.",
            technical_context=candidate.technical_setup,
            macro_sensitivity=f"Sector context: {candidate.sector_momentum}.",
            key_level=candidate.key_support_level if direction_score >= 50 else candidate.key_resistance_level,
            risk_notes=candidate.why_could_fail,
            projected_six_month=six_month,
            projected_one_year=one_year,
            data_timestamp=candidate.market_data_timestamp,
            source=", ".join(candidate.source_references),
        )

    def _projection(self, seed: AdvisorSeed, context: MarketContext, direction_score: float, months: int) -> AdvisorProjection:
        sector_change = context.sector_etf_changes.get(seed.sector, self._sector_fallback(seed.sector, context))
        index_bias = self._index_bias(seed.sector, context)
        rates = self._quote_change(context, "US10Y")
        scale = 1 if months == 6 else 1.65
        base = (
            seed.trend_quality * 1.55
            + seed.catalyst_score * 1.15
            + sector_change * 2.1
            + index_bias * 2.4
            - max(rates, 0) * seed.rate_sensitivity * 1.7
            + (direction_score - 50) * 0.11
        ) * scale
        base = self._clamp(base, -25 if months == 12 else -18, 42 if months == 12 else 28)
        bull = base + (12 if months == 6 else 22) + seed.catalyst_score * 0.8
        bear = base - (12 if months == 6 else 23) - seed.rate_sensitivity * 3.0
        confidence = int(self._clamp(round(6 + seed.trend_quality / 5 - months / 12 - abs(base) / 35), 3, 8))
        horizon = "6 months" if months == 6 else "1 year"
        return AdvisorProjection(
            horizon=horizon,
            base_case_pct=round(base, 1),
            bull_case_pct=round(bull, 1),
            bear_case_pct=round(bear, 1),
            confidence=confidence,
            thesis=f"{seed.ticker} {horizon} scenario is driven by trend quality, catalyst durability, sector tone, and macro conditions.",
            failure_conditions="Projection can fail if earnings estimates reset lower, rates pressure valuation, liquidity contracts, or the catalyst narrative breaks.",
        )

    def _market_summary(self, context: MarketContext, upside: list[AdvisorSignal], downside: list[AdvisorSignal]) -> str:
        futures = context.index_futures
        qqq = futures.get("Nasdaq 100", context.qqq_change_pct)
        spy = futures.get("S&P 500", context.spy_change_pct)
        dow = futures.get("Dow", 0)
        top_up = ", ".join(item.ticker for item in upside[:4]) or "none"
        top_down = ", ".join(item.ticker for item in downside[:4]) or "none"
        return (
            f"Premarket tone is {context.risk_regime.lower()} with S&P 500 futures {spy:+.2f}%, "
            f"Nasdaq futures {qqq:+.2f}%, and Dow futures {dow:+.2f}%. "
            f"Possible upside watches: {top_up}. Possible downside-risk watches: {top_down}."
        )

    def _rank(self, signals: list[AdvisorSignal]) -> list[AdvisorSignal]:
        ranked = sorted(signals, key=lambda item: (item.direction_score, item.premarket_volume_vs_avg), reverse=True)
        for index, item in enumerate(ranked, start=1):
            item.rank = index
        return ranked

    def _index_bias(self, sector: str, context: MarketContext) -> float:
        if sector in {"Technology", "Communication Services"}:
            return context.qqq_change_pct
        if sector in {"Financial Services", "Industrials", "Consumer Defensive"}:
            return (context.spy_change_pct + context.index_futures.get("Dow", 0)) / 2
        if sector == "Consumer Cyclical":
            return (context.qqq_change_pct + context.spy_change_pct) / 2
        return context.spy_change_pct

    def _sector_fallback(self, sector: str, context: MarketContext) -> float:
        if sector == "Communication Services":
            return context.qqq_change_pct * 0.8
        if sector == "Consumer Defensive":
            return context.spy_change_pct * 0.45
        return context.spy_change_pct

    def _quote_change(self, context: MarketContext, symbol: str) -> float:
        for quote in context.cross_asset_quotes:
            if quote.symbol == symbol:
                return quote.change_pct
        return 0

    def _idiosyncratic(self, ticker: str, as_of: datetime) -> float:
        bucket = int(as_of.timestamp() // 60)
        rng = Random(sum(ord(char) for char in ticker) * 97 + bucket)
        return rng.uniform(-0.85, 0.95)

    def _vwap_status(self, premarket_change: float) -> str:
        if premarket_change >= 1.25:
            return "Above VWAP"
        if premarket_change <= -1.1:
            return "Below VWAP"
        if premarket_change >= 0:
            return "Testing VWAP from above"
        return "Testing VWAP from below"

    def _signal_label(self, score: float) -> str:
        if score >= 66:
            return "Possible Upside Mover"
        if score >= 56:
            return "Constructive Watch"
        if score <= 38:
            return "Possible Downside Mover"
        if score <= 46:
            return "Downside-Risk Watch"
        return "Neutral Watch"

    def _technical_context(self, premarket_change: float, vwap_status: str, direction_score: float) -> str:
        if direction_score >= 66:
            return f"{vwap_status}; constructive premarket impulse of {premarket_change:+.2f}% with modeled continuation potential."
        if direction_score <= 42:
            return f"{vwap_status}; weak premarket impulse of {premarket_change:+.2f}% with modeled fade risk."
        return f"{vwap_status}; mixed premarket structure, best treated as a wait-for-confirmation setup."

    def _risk_notes(self, seed: AdvisorSeed, premarket_change: float, direction_score: float, rates: float) -> str:
        notes = []
        if abs(premarket_change) >= 3:
            notes.append("Premarket move may already be extended.")
        if direction_score <= 46:
            notes.append("Model flags downside risk; avoid assuming a bounce without reclaiming key levels.")
        if seed.rate_sensitivity > 0.75 and rates > 0:
            notes.append("Rising yields can pressure this valuation-sensitive name.")
        if not notes:
            notes.append("Use confirmation, liquidity checks, and stops; scenario is not a recommendation.")
        return " ".join(notes)

    def _fallback_index_candles(self, context: MarketContext) -> list[IndexCandleSeries]:
        values = [
            ("ES", "S&P 500 Futures", 6425.0, context.index_futures.get("S&P 500", context.spy_change_pct), 101),
            ("NQ", "Nasdaq 100 Futures", 22140.0, context.index_futures.get("Nasdaq 100", context.qqq_change_pct), 103),
            ("YM", "Dow Futures", 38900.0, context.index_futures.get("Dow", 0), 107),
            ("RTY", "Russell 2000 Futures", 2118.0, context.index_futures.get("Russell 2000", context.iwm_change_pct), 109),
        ]
        return [self._make_index_series(symbol, name, last, change_pct, seed, context.as_of) for symbol, name, last, change_pct, seed in values]

    def _make_index_series(self, symbol: str, name: str, last: float, change_pct: float, seed: int, timestamp: datetime) -> IndexCandleSeries:
        rng = Random(seed)
        previous = last / (1 + change_pct / 100) if change_pct != -100 else last
        price = previous
        bars: list[Bar] = []
        total_pv = 0.0
        total_volume = 0
        start = timestamp - timedelta(minutes=150)
        for index in range(30):
            progress = (index + 1) / 30
            target = previous + (last - previous) * progress
            open_price = price
            close = target + rng.uniform(-0.001, 0.001) * last
            high = max(open_price, close) + rng.uniform(0.0004, 0.0014) * last
            low = min(open_price, close) - rng.uniform(0.0004, 0.0014) * last
            volume = int(rng.uniform(16_000, 68_000) * (1 + progress))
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
        return IndexCandleSeries(symbol=symbol, name=name, last=last, change_pct=change_pct, source="model-fallback", data_timestamp=timestamp, bars=bars)

    def _clamp(self, value: float, lower: float, upper: float) -> float:
        return max(lower, min(upper, value))
