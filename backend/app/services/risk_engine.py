from __future__ import annotations

from app.models.domain import RiskPlan, ScannerRunRequest, StockSnapshot, TechnicalSnapshot


class RiskEngine:
    def build_plan(
        self,
        snapshot: StockSnapshot,
        technical: TechnicalSnapshot,
        request: ScannerRunRequest,
    ) -> RiskPlan:
        price = snapshot.current_price
        spread = max(snapshot.ask - snapshot.bid, 0.01)
        entry_low = max(technical.support_level, technical.vwap) if technical.vwap_status != "Below VWAP" else technical.vwap
        entry_low = min(entry_low * 1.002, price)
        entry_high = min(price, max(entry_low + spread * 2, price * 1.006))
        stop_buffer = max(spread * 2, price * 0.006)
        stop_candidate = max(technical.support_level - stop_buffer, technical.vwap - stop_buffer)
        stop_loss = min(stop_candidate, entry_low - 0.01)
        stop_loss = max(stop_loss, 0.01)
        entry_mid = (entry_low + entry_high) / 2
        risk_per_share = max(entry_mid - stop_loss, 0.01)
        target_1 = technical.resistance_level
        if target_1 <= entry_mid:
            target_1 = entry_mid + risk_per_share * 2
        reward_per_share = max(target_1 - entry_mid, 0.01)
        risk_reward = reward_per_share / risk_per_share
        target_2 = target_1 + reward_per_share * 0.75

        account_risk = request.account_size * (request.max_risk_per_trade_pct / 100)
        position_size = int(account_risk // risk_per_share)
        total_trade_risk = position_size * risk_per_share
        max_daily_loss = request.account_size * (request.max_daily_loss_pct / 100)
        warnings = self._warnings(snapshot, technical, risk_reward, risk_per_share, entry_mid)

        return RiskPlan(
            suggested_entry_low=round(entry_low, 2),
            suggested_entry_high=round(entry_high, 2),
            stop_loss=round(stop_loss, 2),
            target_1=round(target_1, 2),
            target_2=round(target_2, 2),
            risk_per_share=round(risk_per_share, 2),
            reward_per_share=round(reward_per_share, 2),
            risk_reward_ratio=round(risk_reward, 2),
            suggested_position_size=max(position_size, 0),
            total_trade_risk=round(total_trade_risk, 2),
            max_daily_loss_dollars=round(max_daily_loss, 2),
            warnings=warnings,
        )

    def _warnings(
        self,
        snapshot: StockSnapshot,
        technical: TechnicalSnapshot,
        risk_reward: float,
        risk_per_share: float,
        entry_mid: float,
    ) -> list[str]:
        warnings: list[str] = []
        spread_pct = self._spread_pct(snapshot)
        volume_vs_avg = technical.premarket_volume_vs_avg
        if spread_pct > 0.5:
            warnings.append("Bid/ask spread is wide for a morning momentum setup.")
        if volume_vs_avg < 2.5:
            warnings.append("Premarket volume is only modestly above normal.")
        if technical.vwap_status == "Extended Above VWAP" or technical.distance_from_vwap_pct > 6:
            warnings.append("Price is extended above VWAP; chasing can increase pullback risk.")
        if technical.distance_to_support_pct > 4:
            warnings.append("Nearest support is far from the proposed entry zone.")
        if technical.distance_to_resistance_pct < 1.5:
            warnings.append("Price is near a major resistance level.")
        if risk_reward < 1.5:
            warnings.append("Risk/reward is below the preferred 1.5x threshold.")
        if risk_per_share / max(entry_mid, 0.01) > 0.05:
            warnings.append("Stop distance is large relative to entry.")
        if snapshot.low_float_risk:
            warnings.append("Float profile increases manipulation risk.")
        if snapshot.social_hype_only:
            warnings.append("Move appears social-media driven without a strong confirmed catalyst.")
        return warnings

    def _spread_pct(self, snapshot: StockSnapshot) -> float:
        midpoint = (snapshot.bid + snapshot.ask) / 2
        return (snapshot.ask - snapshot.bid) / max(midpoint, 0.01) * 100
