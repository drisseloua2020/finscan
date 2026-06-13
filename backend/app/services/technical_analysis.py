from __future__ import annotations

from statistics import mean

from app.models.domain import Bar, StockSnapshot, TechnicalSnapshot


class TechnicalAnalysisService:
    def analyze(self, snapshot: StockSnapshot) -> TechnicalSnapshot:
        price = snapshot.current_price
        previous_close = snapshot.previous_close
        vwap = self.calculate_vwap(snapshot.bars) or self._fallback_vwap(snapshot)
        premarket_gain_pct = self._pct(price - previous_close, previous_close)
        gap_pct = self._pct(snapshot.premarket_low - previous_close, previous_close)
        premarket_volume_vs_avg = snapshot.premarket_volume / max(snapshot.avg_premarket_volume, 1)
        support = self._nearest_support(snapshot, vwap)
        resistance = self._nearest_resistance(snapshot, price)
        distance_from_vwap = self._pct(price - vwap, vwap)
        distance_to_resistance = self._pct(resistance - price, price)
        distance_to_support = self._pct(price - support, price)
        vwap_status = self._vwap_status(snapshot.bars, price, vwap, distance_from_vwap)
        momentum_score = self._momentum_score(snapshot.bars, price, vwap)
        setup_label = self._setup_label(vwap_status, distance_to_resistance, distance_to_support)
        return TechnicalSnapshot(
            vwap=round(vwap, 2),
            vwap_status=vwap_status,
            premarket_gain_pct=round(premarket_gain_pct, 2),
            premarket_volume_vs_avg=round(premarket_volume_vs_avg, 2),
            gap_pct=round(gap_pct, 2),
            momentum_score=round(momentum_score, 2),
            support_level=round(support, 2),
            resistance_level=round(resistance, 2),
            distance_from_vwap_pct=round(distance_from_vwap, 2),
            distance_to_resistance_pct=round(distance_to_resistance, 2),
            distance_to_support_pct=round(distance_to_support, 2),
            setup_label=setup_label,
        )

    def calculate_vwap(self, bars: list[Bar]) -> float | None:
        total_pv = 0.0
        total_volume = 0
        for bar in bars:
            typical = (bar.high + bar.low + bar.close) / 3
            total_pv += typical * bar.volume
            total_volume += bar.volume
        if total_volume <= 0:
            return None
        return total_pv / total_volume

    def _fallback_vwap(self, snapshot: StockSnapshot) -> float:
        return mean([snapshot.premarket_high, snapshot.premarket_low, snapshot.current_price])

    def _nearest_support(self, snapshot: StockSnapshot, vwap: float) -> float:
        recent_lows = [bar.low for bar in snapshot.bars[-8:]]
        levels = [snapshot.premarket_low, snapshot.previous_close, vwap, *recent_lows]
        below_price = [level for level in levels if level < snapshot.current_price]
        if not below_price:
            return min(levels)
        return max(below_price)

    def _nearest_resistance(self, snapshot: StockSnapshot, price: float) -> float:
        recent_highs = [bar.high for bar in snapshot.bars[-8:]]
        measured_move = price + max(price - snapshot.premarket_low, 0.25)
        levels = [snapshot.premarket_high, measured_move, *recent_highs]
        above_price = [level for level in levels if level > price * 1.015]
        if not above_price:
            return max(snapshot.premarket_high, measured_move)
        return min(above_price)

    def _vwap_status(self, bars: list[Bar], price: float, vwap: float, distance_from_vwap: float) -> str:
        if price < vwap:
            return "Below VWAP"
        previous_close = bars[-2].close if len(bars) >= 2 else price
        previous_vwap = bars[-2].vwap if len(bars) >= 2 and bars[-2].vwap else vwap
        if previous_close < previous_vwap <= price:
            return "Reclaiming VWAP"
        if distance_from_vwap >= 6:
            return "Extended Above VWAP"
        return "Above VWAP"

    def _momentum_score(self, bars: list[Bar], price: float, vwap: float) -> float:
        if len(bars) < 4:
            return 5.0 if price >= vwap else 2.5
        closes = [bar.close for bar in bars[-6:]]
        rising_count = sum(1 for prior, current in zip(closes, closes[1:]) if current >= prior)
        vwap_bonus = 2 if price >= vwap else -2
        return max(0, min(10, 4 + rising_count + vwap_bonus))

    def _setup_label(self, vwap_status: str, distance_to_resistance: float, distance_to_support: float) -> str:
        if vwap_status == "Reclaiming VWAP":
            return "VWAP reclaim with continuation watch"
        if vwap_status == "Extended Above VWAP":
            return "Extended momentum; wait for pullback or consolidation"
        if distance_to_resistance < 1.5:
            return "Bullish but close to resistance"
        if distance_to_support > 4:
            return "Bullish but support is stretched"
        return "Above VWAP with constructive premarket structure"

    def _pct(self, numerator: float, denominator: float) -> float:
        if denominator == 0:
            return 0
        return numerator / denominator * 100
