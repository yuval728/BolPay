"""Per-IP rate limiting and DAILY_REQUEST_CAP enforcement for keyed endpoints."""

from __future__ import annotations

import time
import structlog
from collections import defaultdict, deque
from datetime import date

from app.config import load_settings

rate_limit_logger = structlog.get_logger("bolo_pay.rate_limit")


class ProviderLimiter:
    def __init__(self, per_ip_per_minute: int = 30) -> None:
        self._per_ip_per_minute = per_ip_per_minute
        self._ip_hits: dict[str, deque[float]] = defaultdict(deque)
        self._day: date = date.today()
        self._daily_count: int = 0

    def allow_request(self, client_ip: str) -> bool:
        start_time = time.monotonic()
        today = date.today()
        if today != self._day:
            rate_limit_logger.info(
                "rate_limit_new_day",
                old_day=str(self._day),
                new_day=str(today),
                previous_daily_count=self._daily_count,
            )
            self._day = today
            self._daily_count = 0

        cap = load_settings().daily_request_cap
        if self._daily_count >= cap:
            rate_limit_logger.warning(
                "rate_limit_daily_cap_exceeded",
                client_ip=client_ip,
                daily_cap=cap,
                current_count=self._daily_count,
                duration_ms=round((time.monotonic() - start_time) * 1000, 2),
            )
            return False

        now = time.monotonic()
        dq = self._ip_hits[client_ip]
        while dq and now - dq[0] > 60.0:
            dq.popleft()
        if len(dq) >= self._per_ip_per_minute:
            rate_limit_logger.warning(
                "rate_limit_per_ip_exceeded",
                client_ip=client_ip,
                per_ip_limit=self._per_ip_per_minute,
                current_hits=len(dq),
                duration_ms=round((time.monotonic() - start_time) * 1000, 2),
            )
            return False

        dq.append(now)
        self._daily_count += 1
        rate_limit_logger.debug(
            "rate_limit_allowed",
            client_ip=client_ip,
            ip_minute_hits=len(dq),
            daily_count=self._daily_count,
            daily_cap=cap,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return True

    def reset(self) -> None:
        rate_limit_logger.info("rate_limit_reset")
        self._ip_hits.clear()
        self._daily_count = 0


limiter = ProviderLimiter()