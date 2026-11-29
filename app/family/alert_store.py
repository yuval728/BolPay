"""In-memory family alert store with SSE broadcast fan-out."""

from __future__ import annotations

import asyncio
import json
import structlog
import time
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Literal

from app.logging import family_logger
from app.payment.upi import prepare_payment

family_store_logger = structlog.get_logger("bolo_pay.family.alert_store")


class FamilyAlertStore:
    """Holds blocked-payment alerts in memory and fans them out over SSE."""

    def __init__(self) -> None:
        self._alerts: list[dict[str, Any]] = []
        self._subscribers: set[asyncio.Queue[tuple[str, dict[str, Any]]]] = set()

    def create_alert(
        self,
        *,
        attempted_text: str,
        payee: str | None,
        amount: int | None,
        risk_score: int,
        signals: list[dict[str, Any]],
        reason_text: str,
        language: str,
        session_id: str = "default",
    ) -> dict[str, Any]:
        """Create a new blocked alert, insert at front, and notify subscribers."""
        start_time = time.monotonic()
        alert_id = f"ALT-{uuid.uuid4().hex[:8].upper()}"
        alert = {
            "id": alert_id,
            "session_id": session_id,
            "attempted_text": attempted_text,
            "payee": payee or "Unknown",
            "amount": amount,
            "risk_score": risk_score,
            "signals": signals,
            "reason_text": reason_text,
            "language": language,
            "status": "blocked",
            "resolved_at": None,
            "payment": None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._alerts.insert(0, alert)
        self._notify("alert", alert)
        family_store_logger.info(
            "family_alert_created",
            alert_id=alert_id,
            session_id=session_id,
            payee=payee or "Unknown",
            amount=amount,
            risk_score=risk_score,
            reason_text=reason_text,
            language=language,
            signals=[s["id"] for s in signals],
            total_signals=len(signals),
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return alert

    def _find_alert(self, alert_id: str) -> dict[str, Any] | None:
        for alert in self._alerts:
            if alert["id"] == alert_id:
                return alert
        return None

    def _notify(self, event_name: str, payload: dict[str, Any]) -> None:
        family_logger.debug(
            "family_sse_notify",
            event_name=event_name,
            subscriber_count=len(self._subscribers),
        )
        for q in list(self._subscribers):
            q.put_nowait((event_name, payload))

    def resolve_alert(
        self,
        alert_id: str,
        decision: Literal["approve", "confirm_block"],
    ) -> dict[str, Any] | None:
        """Resolve a blocked alert as family-approved or confirmed scam."""
        start_time = time.monotonic()
        alert = self._find_alert(alert_id)
        if alert is None:
            family_logger.warning(
                "family_alert_resolve_not_found",
                alert_id=alert_id,
                decision=decision,
            )
            return None

        family_logger.info(
            "family_alert_resolve_start",
            alert_id=alert_id,
            decision=decision,
            current_status=alert.get("status"),
        )

        alert["resolved_at"] = datetime.now(timezone.utc).isoformat()
        if decision == "approve":
            alert["status"] = "approved_by_family"
            alert["payment"] = prepare_payment(
                alert.get("payee") or "Payee",
                int(alert.get("amount") or 0),
            )
        else:
            alert["status"] = "confirmed_scam"
            alert["payment"] = None

        self._notify("alert_update", alert)
        family_logger.info(
            "family_alert_resolved",
            alert_id=alert_id,
            decision=decision,
            new_status=alert["status"],
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return alert

    def list_alerts(self) -> list[dict[str, Any]]:
        return list(self._alerts)

    def clear(self) -> None:
        family_logger.info("family_alert_store_clear")
        self._alerts.clear()

    async def stream(self) -> AsyncGenerator[str, None]:
        """SSE event stream: snapshot + live alert / alert_update events."""
        q: asyncio.Queue[tuple[str, dict[str, Any]]] = asyncio.Queue()
        self._subscribers.add(q)
        try:
            yield f"event: snapshot\ndata: {json.dumps(self._alerts)}\n\n"
            while True:
                try:
                    event_name, payload = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"event: {event_name}\ndata: {json.dumps(payload)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            self._subscribers.discard(q)