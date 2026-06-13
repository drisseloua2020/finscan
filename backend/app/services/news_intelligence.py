from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.domain import CatalystType, FreshnessBucket, NewsItem


CATALYST_STRENGTH = {
    CatalystType.earnings: 9.0,
    CatalystType.guidance: 9.0,
    CatalystType.fda: 9.0,
    CatalystType.contract: 8.0,
    CatalystType.ma: 8.0,
    CatalystType.ai_deal: 7.0,
    CatalystType.analyst: 6.0,
    CatalystType.sector: 4.0,
    CatalystType.geopolitical: 4.0,
    CatalystType.macro: 4.0,
    CatalystType.rates: 4.0,
    CatalystType.inflation: 4.0,
    CatalystType.oil_energy: 4.0,
    CatalystType.currency_bonds: 4.0,
    CatalystType.other: 2.0,
}

FRESHNESS_SCORE = {
    FreshnessBucket.today: 10.0,
    FreshnessBucket.yesterday_after_close: 9.0,
    FreshnessBucket.last_week: 5.0,
    FreshnessBucket.last_month: 2.0,
    FreshnessBucket.stale: 0.0,
}


class NewsIntelligenceService:
    def select_main_catalyst(
        self,
        news_items: list[NewsItem],
        require_confirmed: bool = False,
    ) -> NewsItem | None:
        eligible = [item for item in news_items if not require_confirmed or item.confirmed]
        if not eligible:
            return None
        return sorted(eligible, key=self._quality_key, reverse=True)[0]

    def summarize(self, item: NewsItem | None) -> str:
        if not item:
            return "No credible, ticker-specific catalyst was found."
        confirmation = "confirmed" if item.confirmed else "unconfirmed"
        return (
            f"{item.summary} Catalyst is classified as {item.catalyst_type.value}, "
            f"{item.freshness_bucket.value.lower()}, and {confirmation} by the available feed."
        )

    def infer_freshness(self, published_at: datetime) -> FreshnessBucket:
        now = datetime.now(timezone.utc)
        age = now - published_at
        if age <= timedelta(hours=18):
            return FreshnessBucket.today
        if age <= timedelta(days=1, hours=8):
            return FreshnessBucket.yesterday_after_close
        if age <= timedelta(days=7):
            return FreshnessBucket.last_week
        if age <= timedelta(days=31):
            return FreshnessBucket.last_month
        return FreshnessBucket.stale

    def catalyst_strength_score(self, item: NewsItem | None) -> float:
        if not item:
            return 0
        return CATALYST_STRENGTH.get(item.catalyst_type, 2.0) * item.credibility_score

    def catalyst_freshness_score(self, item: NewsItem | None) -> float:
        if not item:
            return 0
        return FRESHNESS_SCORE.get(item.freshness_bucket, 0.0)

    def _quality_key(self, item: NewsItem) -> tuple[float, float, float, int]:
        return (
            self.catalyst_strength_score(item),
            self.catalyst_freshness_score(item),
            item.credibility_score,
            1 if item.confirmed else 0,
        )
