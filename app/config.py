"""Configuration loader for Bolo Pay.

All API keys are optional. Missing keys never crash the app;
the backend exposes boolean availability flags only.
"""

from __future__ import annotations

import os
import structlog
import time
from dataclasses import dataclass

from app.logging import api_logger

config_logger = structlog.get_logger("bolo_pay.config")


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: str
    llm_api_key: str
    llm_provider: str
    llm_model: str
    demo_upi_vpa: str
    daily_request_cap: int
    port: int


def load_settings() -> Settings:
    """Load settings from environment variables with safe keyless defaults."""
    start_time = time.monotonic()
    cap_raw = os.getenv("DAILY_REQUEST_CAP", "200").strip()
    port_raw = os.getenv("PORT", "8080").strip()
    try:
        daily_cap = max(1, int(cap_raw))
    except ValueError:
        daily_cap = 200
    try:
        port = int(port_raw)
    except ValueError:
        port = 8080

    settings = Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip(),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_provider=os.getenv("LLM_PROVIDER", "gemini").strip().lower(),
        llm_model=os.getenv("LLM_MODEL", "").strip(),
        demo_upi_vpa=os.getenv("DEMO_UPI_VPA", "").strip(),
        daily_request_cap=daily_cap,
        port=port,
    )

    config_logger.info(
        "settings_loaded",
        sarvam_key_present=bool(settings.sarvam_api_key),
        llm_key_present=bool(settings.llm_api_key),
        llm_provider=settings.llm_provider,
        llm_model=settings.llm_model,
        demo_upi_vpa_present=bool(settings.demo_upi_vpa),
        daily_request_cap=settings.daily_request_cap,
        port=settings.port,
        duration_ms=round((__import__("time").monotonic() - start_time) * 1000, 2),
    )
    return settings


def get_public_config(settings: Settings | None = None) -> dict:
    """Return public capability flags without ever exposing secret values."""
    cfg = settings or load_settings()
    has_sarvam = bool(cfg.sarvam_api_key)
    has_llm = bool(cfg.llm_api_key)
    has_upi = bool(cfg.demo_upi_vpa)
    result = {
        "stt": "sarvam" if has_sarvam else "browser",
        "tts": "sarvam" if has_sarvam else "browser",
        "llm": cfg.llm_provider if has_llm else "rules",
        "upi": "deep_link" if has_upi else "simulated",
        "keys": {
            "sarvam": has_sarvam,
            "llm": has_llm,
        },
    }
    api_logger.debug("public_config_returned", stt=result["stt"], tts=result["tts"], llm=result["llm"], upi=result["upi"], keys=result["keys"])
    return result