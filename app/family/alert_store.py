"""In-memory family alert store with SSE broadcast fan-out."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Literal

from app.payment.upi import prepare_payment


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
        alert = {
            "id": f"ALT-{uuid.uuid4().hex[:8].upper()}",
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
        return alert

    def _find_alert(self, alert_id: str) -> dict[str, Any] | None:
        for alert in self._alerts:
            if alert["id"] == alert_id:
                return alert
        return None

    def _notify(self, event_name: str, payload: dict[str, Any]) -> None:
        for q in list(self._subscribers):
            q.put_nowait((event_name, payload))

    def resolve_alert(
        self,
        alert_id: str,
        decision: Literal["approve", "confirm_block"],
    ) -> dict[str, Any] | None:
        """Resolve a blocked alert as family-approved or confirmed scam."""
        alert = self._find_alert(alert_id)
        if alert is None:
            return None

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
        return alert

    def list_alerts(self) -> list[dict[str, Any]]:
        return list(self._alerts)

    def clear(self) -> None:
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
