"""In-memory family alert store and SSE broadcast fan-out."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator


class FamilyAlertStore:
    def __init__(self) -> None:
        self._alerts: list[dict[str, Any]] = []
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()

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
    ) -> dict[str, Any]:
        alert = {
            "id": f"ALT-{uuid.uuid4().hex[:8].upper()}",
            "attempted_text": attempted_text,
            "payee": payee or "Unknown",
            "amount": amount,
            "risk_score": risk_score,
            "signals": signals,
            "reason_text": reason_text,
            "language": language,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._alerts.insert(0, alert)
        for q in list(self._subscribers):
            q.put_nowait(alert)
        return alert

    def list_alerts(self) -> list[dict[str, Any]]:
        return list(self._alerts)

    def clear(self) -> None:
        self._alerts.clear()

    async def stream(self) -> AsyncGenerator[str, None]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers.add(q)
        try:
            # Send initial snapshot event
            yield f"event: snapshot\ndata: {json.dumps(self._alerts)}\n\n"
            while True:
                try:
                    alert = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"event: alert\ndata: {json.dumps(alert)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            self._subscribers.discard(q)


alert_store = FamilyAlertStore()
