from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.models.domain import (
    DataQualityCheck,
    ExcludedScannerItem,
    MarketContext,
    ScannerCandidate,
    ScannerRunRequest,
    ScannerRunResponse,
    ScannerRunSummary,
    StockSnapshot,
    TradeDecision,
)
from app.providers.base import DataProvider
from app.db.repository import ScannerRunRepository
from app.services.explainability import ExplainabilityEngine
from app.services.news_intelligence import NewsIntelligenceService
from app.services.risk_engine import RiskEngine
from app.services.scoring import RankingEngine
from app.services.technical_analysis import TechnicalAnalysisService


DISCLAIMER = (
    "This scanner is for informational and educational purposes only. It is not financial advice, "
    "a recommendation to buy or sell, or a guarantee of future performance. Intraday trading involves "
    "substantial risk. Validate all market data, liquidity, spreads, news sources, and risk levels before "
    "making any trading decision."
)


class ScannerService:
    def __init__(self, provider: DataProvider, repository: ScannerRunRepository | None = None):
        self.provider = provider
        self.repository = repository
        self.news = NewsIntelligenceService()
        self.technicals = TechnicalAnalysisService()
        self.risk = RiskEngine()
        self.ranking = RankingEngine(self.news)
        self.explainability = ExplainabilityEngine()
        self._latest_response: ScannerRunResponse | None = None
        self._latest_request: ScannerRunRequest | None = None
        self._latest_ttl_seconds = 15

    async def run(self, request: ScannerRunRequest) -> ScannerRunResponse:
        snapshots, context = await self.provider.load_snapshots()
        candidates: list[ScannerCandidate] = []
        excluded: list[ExcludedScannerItem] = []
        for snapshot in snapshots:
            technical = self.technicals.analyze(snapshot)
            catalyst = self.news.select_main_catalyst(
                snapshot.news,
                require_confirmed=request.exclude_unconfirmed_catalysts,
            )
            risk = self.risk.build_plan(snapshot, technical, request)
            score, confidence, decision, breakdown = self.ranking.score(snapshot, technical, risk, catalyst, context)
            hard_filter_failures = self._hard_filter_failures(snapshot, technical, catalyst, request)
            if hard_filter_failures:
                excluded.append(self._build_excluded_item(snapshot, technical, catalyst, decision, score, hard_filter_failures))
                continue
            if decision not in {TradeDecision.strong_watch, TradeDecision.watchlist}:
                excluded.append(
                    self._build_excluded_item(
                        snapshot,
                        technical,
                        catalyst,
                        decision,
                        score,
                        [f"Final decision was {decision.value}, below the main-table quality threshold."],
                    )
                )
                continue
            assert catalyst is not None
            news_timestamp = max((item.published_at for item in snapshot.news), default=None)
            spread = snapshot.ask - snapshot.bid
            spread_pct = spread / max((snapshot.ask + snapshot.bid) / 2, 0.01) * 100
            sector_change = context.sector_etf_changes.get(snapshot.sector, 0)
            candidate = ScannerCandidate(
                rank=0,
                ticker=snapshot.ticker,
                company_name=snapshot.company_name,
                current_premarket_price=round(snapshot.current_price, 2),
                premarket_gain_pct=technical.premarket_gain_pct,
                premarket_volume=snapshot.premarket_volume,
                premarket_volume_vs_avg=technical.premarket_volume_vs_avg,
                relative_volume=round(snapshot.relative_volume, 2),
                market_cap=round(snapshot.market_cap, 2),
                float_shares=snapshot.float_shares,
                bid_ask_spread=round(spread, 4),
                spread_pct=round(spread_pct, 3),
                main_catalyst=catalyst.headline,
                news_summary=self.news.summarize(catalyst),
                catalyst_freshness=catalyst.freshness_bucket,
                catalyst_type=catalyst.catalyst_type,
                catalyst_confirmed=catalyst.confirmed,
                sector_momentum=f"{snapshot.sector}: {sector_change:+.2f}% ({context.risk_regime})",
                technical_setup=technical.setup_label,
                vwap_status=technical.vwap_status,
                key_support_level=technical.support_level,
                key_resistance_level=technical.resistance_level,
                suggested_entry_zone=f"${risk.suggested_entry_low:.2f} - ${risk.suggested_entry_high:.2f}",
                stop_loss_level=risk.stop_loss,
                first_profit_target=risk.target_1,
                second_profit_target=risk.target_2,
                risk_reward_ratio=risk.risk_reward_ratio,
                confidence_score=confidence,
                why_could_move_up=self.explainability.why_move_up(snapshot, technical, catalyst, context),
                why_could_fail=self.explainability.why_fail(snapshot, technical, risk),
                risk_notes=self.explainability.risk_notes(risk, catalyst),
                final_trade_decision=decision,
                score=score,
                score_breakdown=breakdown,
                risk=risk,
                market_data_timestamp=snapshot.quote_timestamp,
                news_data_timestamp=news_timestamp,
                source_references=[catalyst.url, snapshot.data_source],
                chart_bars=snapshot.bars,
            )
            candidates.append(candidate)

        candidates = sorted(candidates, key=lambda candidate: candidate.score, reverse=True)[: request.max_candidates]
        excluded = sorted(excluded, key=lambda item: item.score, reverse=True)[:50]
        for rank, candidate in enumerate(candidates, start=1):
            candidate.rank = rank

        market_timestamp = max((snapshot.quote_timestamp for snapshot in snapshots), default=datetime.now(timezone.utc))
        news_timestamp = self._latest_news_timestamp(snapshots)
        message = (
            "No strong bullish intraday setups found right now."
            if not candidates
            else f"{len(candidates)} realistic bullish intraday setup(s) found."
        )
        response = ScannerRunResponse(
            scanner_run_id=str(uuid4()),
            mode=request.mode,
            market_data_timestamp=market_timestamp,
            news_data_timestamp=news_timestamp,
            generated_at=datetime.now(timezone.utc),
            message=message,
            results=candidates,
            excluded=excluded,
            market_context=context,
            data_quality_checks=self._data_quality_checks(snapshots, context),
            disclaimer=DISCLAIMER,
        )
        self._latest_response = response
        self._latest_request = request
        if self.repository:
            self.repository.save(request, response)
        return response

    async def latest(self, force_refresh: bool = False) -> ScannerRunResponse:
        if self._latest_response is None:
            return await self.run(ScannerRunRequest())
        age_seconds = (datetime.now(timezone.utc) - self._latest_response.generated_at).total_seconds()
        if force_refresh or age_seconds > self._latest_ttl_seconds:
            return await self.run(self._latest_request or ScannerRunRequest())
        return self._latest_response

    def history(self, limit: int = 25) -> list[ScannerRunSummary]:
        if not self.repository:
            return []
        return self.repository.list_runs(limit)

    def get_historical_run(self, scanner_run_id: str) -> ScannerRunResponse | None:
        if not self.repository:
            return None
        return self.repository.get_run(scanner_run_id)

    def _passes_hard_filters(self, snapshot: StockSnapshot, technical, catalyst, request: ScannerRunRequest) -> bool:
        return not self._hard_filter_failures(snapshot, technical, catalyst, request)

    def _hard_filter_failures(self, snapshot: StockSnapshot, technical, catalyst, request: ScannerRunRequest) -> list[str]:
        failures: list[str] = []
        spread_pct = (snapshot.ask - snapshot.bid) / max((snapshot.ask + snapshot.bid) / 2, 0.01) * 100
        if snapshot.current_price < request.min_price:
            failures.append(f"Price ${snapshot.current_price:.2f} is below the configured minimum ${request.min_price:.2f}.")
        if technical.premarket_gain_pct < request.min_premarket_gain_pct:
            failures.append(f"Premarket gain {technical.premarket_gain_pct:.2f}% is below {request.min_premarket_gain_pct:.2f}%.")
        if technical.premarket_volume_vs_avg < request.min_volume_vs_avg:
            failures.append(f"Premarket volume {technical.premarket_volume_vs_avg:.2f}x normal is below {request.min_volume_vs_avg:.2f}x.")
        if snapshot.relative_volume < request.min_relative_volume:
            failures.append(f"Relative volume {snapshot.relative_volume:.2f}x is below {request.min_relative_volume:.2f}x.")
        if snapshot.market_cap < request.min_market_cap:
            failures.append(f"Market cap ${snapshot.market_cap:,.0f} is below ${request.min_market_cap:,.0f}.")
        if spread_pct > request.max_spread_pct:
            failures.append(f"Bid/ask spread {spread_pct:.2f}% is wider than {request.max_spread_pct:.2f}%.")
        if request.exclude_reverse_split and snapshot.reverse_split_recent:
            failures.append("Recent reverse-split profile is excluded.")
        if request.exclude_low_float and (snapshot.low_float_risk or (snapshot.float_shares is not None and snapshot.float_shares < 20_000_000)):
            failures.append("Low-float or float-risk profile is excluded.")
        if snapshot.social_hype_only:
            failures.append("Move appears social-media driven without a credible primary catalyst.")
        if catalyst is None:
            failures.append("No credible ticker-specific catalyst was found.")
        else:
            if request.exclude_unconfirmed_catalysts and not catalyst.confirmed:
                failures.append("Catalyst is unconfirmed and confirmed-only mode is enabled.")
            if catalyst.credibility_score < 0.55:
                failures.append(f"Catalyst credibility score {catalyst.credibility_score:.2f} is below the minimum quality threshold.")
        if technical.vwap_status == "Below VWAP":
            failures.append("Price is below VWAP, so the setup does not meet bullish morning structure criteria.")
        return failures

    def _build_excluded_item(
        self,
        snapshot: StockSnapshot,
        technical,
        catalyst,
        decision: TradeDecision,
        score: float,
        reasons: list[str],
    ) -> ExcludedScannerItem:
        spread_pct = (snapshot.ask - snapshot.bid) / max((snapshot.ask + snapshot.bid) / 2, 0.01) * 100
        news_timestamp = max((item.published_at for item in snapshot.news), default=None)
        return ExcludedScannerItem(
            ticker=snapshot.ticker,
            company_name=snapshot.company_name,
            price=round(snapshot.current_price, 2),
            premarket_gain_pct=technical.premarket_gain_pct,
            premarket_volume_vs_avg=technical.premarket_volume_vs_avg,
            relative_volume=round(snapshot.relative_volume, 2),
            market_cap=round(snapshot.market_cap, 2),
            spread_pct=round(spread_pct, 3),
            vwap_status=technical.vwap_status,
            main_catalyst=catalyst.headline if catalyst else None,
            catalyst_confirmed=catalyst.confirmed if catalyst else None,
            decision=decision,
            score=score,
            reasons=reasons,
            market_data_timestamp=snapshot.quote_timestamp,
            news_data_timestamp=news_timestamp,
        )

    def _latest_news_timestamp(self, snapshots: list[StockSnapshot]) -> datetime | None:
        timestamps = [item.published_at for snapshot in snapshots for item in snapshot.news]
        if not timestamps:
            return None
        return max(timestamps)

    def _data_quality_checks(self, snapshots: list[StockSnapshot], context: MarketContext) -> list[DataQualityCheck]:
        now = datetime.now(timezone.utc)
        latest_quote = max((snapshot.quote_timestamp for snapshot in snapshots), default=now)
        latest_news = self._latest_news_timestamp(snapshots)
        stale_quote_seconds = (now - latest_quote).total_seconds()
        checks = [
            DataQualityCheck(
                label="Market data freshness",
                status="Pass" if stale_quote_seconds <= 90 else "Warn",
                severity="Low" if stale_quote_seconds <= 90 else "High",
                message=f"Latest quote timestamp is {int(stale_quote_seconds)} seconds old.",
                checked_at=now,
            ),
            DataQualityCheck(
                label="News coverage",
                status="Pass" if latest_news else "Warn",
                severity="Low" if latest_news else "Medium",
                message="Ticker and macro catalyst feed available." if latest_news else "No news timestamp available.",
                checked_at=now,
            ),
            DataQualityCheck(
                label="Provider mode",
                status="Warn" if any("synthetic" in source for source in context.data_sources) else "Pass",
                severity="Medium" if any("synthetic" in source for source in context.data_sources) else "Low",
                message="Dynamic synthetic data is active; connect live feeds before using for trading decisions." if any("synthetic" in source for source in context.data_sources) else "Configured live provider mode is active.",
                checked_at=now,
            ),
            DataQualityCheck(
                label="Float coverage",
                status="Pass" if all(snapshot.float_shares is not None for snapshot in snapshots) else "Warn",
                severity="Low" if all(snapshot.float_shares is not None for snapshot in snapshots) else "Medium",
                message="Float data is available for all scanned demo symbols." if all(snapshot.float_shares is not None for snapshot in snapshots) else "Some scanned symbols are missing float data.",
                checked_at=now,
            ),
        ]
        return checks
