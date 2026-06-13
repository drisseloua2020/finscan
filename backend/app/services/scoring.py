from __future__ import annotations

from app.models.domain import (
    MarketContext,
    NewsItem,
    RiskPlan,
    ScoreBreakdown,
    StockSnapshot,
    TechnicalSnapshot,
    TradeDecision,
)
from app.services.news_intelligence import NewsIntelligenceService


class RankingEngine:
    def __init__(self, news_service: NewsIntelligenceService):
        self.news_service = news_service

    def score(
        self,
        snapshot: StockSnapshot,
        technical: TechnicalSnapshot,
        risk: RiskPlan,
        catalyst: NewsItem | None,
        context: MarketContext,
    ) -> tuple[float, int, TradeDecision, ScoreBreakdown]:
        sector_change = context.sector_etf_changes.get(snapshot.sector, 0)
        spread_pct = self._spread_pct(snapshot)
        factors = {
            "catalyst_strength": self._weighted(self.news_service.catalyst_strength_score(catalyst), 18),
            "catalyst_freshness": self._weighted(self.news_service.catalyst_freshness_score(catalyst), 12),
            "premarket_gain_quality": self._weighted(self._gain_quality(technical.premarket_gain_pct), 8),
            "premarket_volume_vs_average": self._weighted(min(technical.premarket_volume_vs_avg / 6 * 10, 10), 10),
            "relative_volume": self._weighted(min(snapshot.relative_volume / 5 * 10, 10), 8),
            "liquidity": self._weighted(self._liquidity_score(snapshot), 8),
            "tight_spread": self._weighted(max(0, 10 - spread_pct * 8), 6),
            "vwap_strength": self._weighted(self._vwap_score(technical), 8),
            "support_resistance": self._weighted(self._structure_score(technical), 6),
            "sector_strength": self._weighted(self._sector_score(sector_change), 4),
            "index_direction": self._weighted(self._index_score(context), 3),
            "news_quality": self._weighted((catalyst.credibility_score * 10) if catalyst else 0, 5),
            "risk_reward": self._weighted(min(risk.risk_reward_ratio / 3 * 10, 10), 8),
            "market_cap_quality": self._weighted(self._market_cap_score(snapshot.market_cap), 4),
        }
        penalties = {
            "manipulation_risk": self._manipulation_penalty(snapshot, catalyst),
            "extension_risk": 4.0 if technical.distance_from_vwap_pct > 8 else 0.0,
            "stale_or_unclear_data": 5.0 if catalyst is None else 0.0,
            "weak_risk_reward": 4.0 if risk.risk_reward_ratio < 1.5 else 0.0,
        }
        raw = max(0, min(100, sum(factors.values()) - sum(penalties.values())))
        confidence = max(1, min(10, round(raw / 10)))
        decision = self._decision(raw, snapshot, risk, catalyst)
        return round(raw, 2), confidence, decision, ScoreBreakdown(factors=factors, penalties=penalties, raw_score=round(raw, 2))

    def _weighted(self, ten_point_score: float, weight: float) -> float:
        return max(0, min(10, ten_point_score)) / 10 * weight

    def _gain_quality(self, gain_pct: float) -> float:
        if gain_pct < 3:
            return 0
        if gain_pct <= 12:
            return min(10, 5 + (gain_pct - 3) * 0.55)
        if gain_pct <= 25:
            return 8
        return 4

    def _liquidity_score(self, snapshot: StockSnapshot) -> float:
        dollar_volume = snapshot.current_price * snapshot.premarket_volume
        quote_depth = snapshot.bid_size + snapshot.ask_size
        score = 0.0
        if dollar_volume >= 20_000_000:
            score += 5
        elif dollar_volume >= 5_000_000:
            score += 3
        if quote_depth >= 20_000:
            score += 3
        elif quote_depth >= 5_000:
            score += 1.5
        if snapshot.market_cap >= 500_000_000:
            score += 2
        return min(10, score)

    def _vwap_score(self, technical: TechnicalSnapshot) -> float:
        if technical.vwap_status == "Reclaiming VWAP":
            return 9
        if technical.vwap_status == "Above VWAP":
            return 8
        if technical.vwap_status == "Extended Above VWAP":
            return 5
        return 1

    def _structure_score(self, technical: TechnicalSnapshot) -> float:
        score = 7
        if technical.distance_to_resistance_pct < 1.5:
            score -= 3
        if technical.distance_to_support_pct > 4:
            score -= 2
        if technical.distance_to_resistance_pct > technical.distance_to_support_pct:
            score += 2
        return max(0, min(10, score))

    def _sector_score(self, sector_change: float) -> float:
        if sector_change >= 1:
            return 10
        if sector_change >= 0.25:
            return 7
        if sector_change >= 0:
            return 5
        if sector_change >= -0.5:
            return 3
        return 1

    def _index_score(self, context: MarketContext) -> float:
        composite = (context.spy_change_pct + context.qqq_change_pct + context.iwm_change_pct) / 3
        if composite >= 0.5:
            return 9
        if composite >= 0:
            return 6
        if composite >= -0.5:
            return 3
        return 1

    def _market_cap_score(self, market_cap: float) -> float:
        if market_cap >= 10_000_000_000:
            return 9
        if market_cap >= 2_000_000_000:
            return 8
        if market_cap >= 500_000_000:
            return 6
        if market_cap >= 100_000_000:
            return 2
        return 0

    def _manipulation_penalty(self, snapshot: StockSnapshot, catalyst: NewsItem | None) -> float:
        penalty = 0.0
        if snapshot.current_price < 2:
            penalty += 8
        if snapshot.market_cap < 500_000_000:
            penalty += 8
        if snapshot.float_shares is not None and snapshot.float_shares < 20_000_000:
            penalty += 5
        if snapshot.reverse_split_recent:
            penalty += 7
        if snapshot.social_hype_only:
            penalty += 7
        if catalyst and not catalyst.confirmed:
            penalty += 4
        return penalty

    def _decision(self, score: float, snapshot: StockSnapshot, risk: RiskPlan, catalyst: NewsItem | None) -> TradeDecision:
        if self._manipulation_penalty(snapshot, catalyst) >= 12:
            return TradeDecision.avoid
        if catalyst is None:
            return TradeDecision.no_trade
        if risk.risk_reward_ratio < 1.2:
            return TradeDecision.no_trade
        if score >= 80:
            return TradeDecision.strong_watch
        if score >= 65:
            return TradeDecision.watchlist
        if score >= 50:
            return TradeDecision.no_trade
        return TradeDecision.avoid

    def _spread_pct(self, snapshot: StockSnapshot) -> float:
        midpoint = (snapshot.bid + snapshot.ask) / 2
        return (snapshot.ask - snapshot.bid) / max(midpoint, 0.01) * 100
