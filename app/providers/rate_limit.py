"""Per-IP rate limiting and DAILY_REQUEST_CAP enforcement for keyed endpoints."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import date

from app.config import load_settings


class ProviderLimiter:
    def __init__(self, per_ip_per_minute: int = 30) -> None:
        self._per_ip_per_minute = per_ip_per_minute
        self._ip_hits: dict[str, deque[float]] = defaultdict(deque)
        self._day: date = date.today()
        self._daily_count: int = 0

    def allow_request(self, client_ip: str) -> bool:
        today = date.today()
        if today != self._day:
            self._day = today
            self._daily_count = 0

        cap = load_settings().daily_request_cap
        if self._daily_count >= cap:
            return False

        now = time.monotonic()
        dq = self._ip_hits[client_ip]
        while dq and now - dq[0] > 60.0:
            dq.popleft()
        if len(dq) >= self._per_ip_per_minute:
            return False

        dq.append(now)
        self._daily_count += 1
        return True

    def reset(self) -> None:
        self._ip_hits.clear()
        self._daily_count = 0


limiter = ProviderLimiter()
