from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.models.domain import Alert, AlertCreate, AlertEvaluationResponse, AlertEvent, AlertType, ScannerCandidate


class AlertService:
    def __init__(self) -> None:
        self._alerts: dict[str, Alert] = {}

    def create(self, payload: AlertCreate) -> Alert:
        alert = Alert(
            id=str(uuid4()),
            created_at=datetime.now(timezone.utc),
            ticker=payload.ticker.upper(),
            alert_type=payload.alert_type,
            threshold=payload.threshold,
            notes=payload.notes,
            active=True,
        )
        self._alerts[alert.id] = alert
        return alert

    def list(self) -> list[Alert]:
        return sorted(self._alerts.values(), key=lambda alert: alert.created_at, reverse=True)

    def delete(self, alert_id: str) -> bool:
        return self._alerts.pop(alert_id, None) is not None

    def evaluate(self, candidates: list[ScannerCandidate]) -> AlertEvaluationResponse:
        generated_at = datetime.now(timezone.utc)
        by_ticker = {candidate.ticker.upper(): candidate for candidate in candidates}
        events: list[AlertEvent] = []
        for alert in self._alerts.values():
            if not alert.active:
                continue
            candidate = by_ticker.get(alert.ticker.upper())
            if not candidate:
                events.append(
                    AlertEvent(
                        alert_id=alert.id,
                        ticker=alert.ticker,
                        alert_type=alert.alert_type,
                        triggered=False,
                        message="Ticker is not in the latest high-quality scanner output.",
                        threshold=alert.threshold,
                        generated_at=generated_at,
                    )
                )
                continue
            triggered, message = self._evaluate_alert(alert, candidate)
            events.append(
                AlertEvent(
                    alert_id=alert.id,
                    ticker=alert.ticker,
                    alert_type=alert.alert_type,
                    triggered=triggered,
                    message=message,
                    price=candidate.current_premarket_price,
                    threshold=alert.threshold,
                    generated_at=generated_at,
                    data_timestamp=candidate.market_data_timestamp,
                )
            )
        return AlertEvaluationResponse(
            generated_at=generated_at,
            active_alert_count=sum(1 for alert in self._alerts.values() if alert.active),
            triggered_count=sum(1 for event in events if event.triggered),
            events=events,
        )

    def _evaluate_alert(self, alert: Alert, candidate: ScannerCandidate) -> tuple[bool, str]:
        threshold = alert.threshold
        if alert.alert_type == AlertType.vwap_reclaim:
            triggered = candidate.vwap_status in {"Reclaiming VWAP", "Above VWAP"}
            return triggered, f"{candidate.ticker} VWAP status is {candidate.vwap_status}."
        if alert.alert_type == AlertType.premarket_high_break:
            effective_threshold = threshold or candidate.key_resistance_level
            triggered = candidate.current_premarket_price >= effective_threshold
            return triggered, f"{candidate.ticker} price ${candidate.current_premarket_price:.2f} vs breakout level ${effective_threshold:.2f}."
        if alert.alert_type == AlertType.support_loss:
            effective_threshold = threshold or candidate.key_support_level
            triggered = candidate.current_premarket_price <= effective_threshold
            return triggered, f"{candidate.ticker} price ${candidate.current_premarket_price:.2f} vs support ${effective_threshold:.2f}."
        if alert.alert_type == AlertType.spread_warning:
            effective_threshold = threshold or 0.75
            triggered = candidate.spread_pct >= effective_threshold
            return triggered, f"{candidate.ticker} spread {candidate.spread_pct:.2f}% vs warning threshold {effective_threshold:.2f}%."
        if alert.alert_type == AlertType.catalyst_detected:
            triggered = bool(candidate.main_catalyst) and candidate.catalyst_confirmed
            return triggered, f"{candidate.ticker} catalyst is {'confirmed' if candidate.catalyst_confirmed else 'unconfirmed'}: {candidate.main_catalyst}"
        if alert.alert_type == AlertType.score_threshold:
            effective_threshold = threshold or 80
            triggered = candidate.score >= effective_threshold
            return triggered, f"{candidate.ticker} score {candidate.score:.2f} vs threshold {effective_threshold:.2f}."
        return False, "Unknown alert type."
