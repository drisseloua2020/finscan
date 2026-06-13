from __future__ import annotations

from app.models.domain import MarketContext, NewsItem, RiskPlan, StockSnapshot, TechnicalSnapshot


class ExplainabilityEngine:
    def why_move_up(
        self,
        snapshot: StockSnapshot,
        technical: TechnicalSnapshot,
        catalyst: NewsItem,
        context: MarketContext,
    ) -> str:
        sector_change = context.sector_etf_changes.get(snapshot.sector, 0)
        return (
            f"{snapshot.ticker} has a {catalyst.freshness_bucket.value.lower()} "
            f"{catalyst.catalyst_type.value.lower()} catalyst, is up {technical.premarket_gain_pct:.1f}% "
            f"premarket on {technical.premarket_volume_vs_avg:.1f}x normal premarket volume, "
            f"and is {technical.vwap_status.lower()}. Sector context is {sector_change:+.2f}%."
        )

    def why_fail(self, snapshot: StockSnapshot, technical: TechnicalSnapshot, risk: RiskPlan) -> str:
        reasons = [
            f"The setup can fail if price loses VWAP near ${technical.vwap:.2f} or support near ${technical.support_level:.2f}.",
            "A broad market reversal, fading catalyst, or profit-taking after the premarket gap could pressure the trade.",
        ]
        if risk.warnings:
            reasons.append(f"Current risk warnings: {'; '.join(risk.warnings)}")
        if snapshot.float_shares and snapshot.float_shares < 30_000_000:
            reasons.append("Smaller float can increase volatility and false-breakout risk.")
        return " ".join(reasons)

    def risk_notes(self, risk: RiskPlan, catalyst: NewsItem | None) -> str:
        notes = []
        if catalyst and not catalyst.confirmed:
            notes.append("Catalyst is unconfirmed.")
        if risk.warnings:
            notes.extend(risk.warnings)
        if not notes:
            notes.append("No major scanner-level risk warnings, but intraday trading remains high risk.")
        return " ".join(notes)
