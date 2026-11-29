"""Configuration loader for Bolo Pay.

All API keys are optional. Missing keys never crash the app;
the backend exposes boolean availability flags only.
"""

from __future__ import annotations

import os
import json
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
import structlog
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

from app.logging import api_logger

config_logger = structlog.get_logger("bolo_pay.config")


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: str
    sarvam_http_proxy: str | None
    llm_api_key: str
    llm_provider: str
    llm_model: str
    demo_upi_vpa: str
    daily_request_cap: int
    port: int
    enable_real_upi: bool = False
    payee_vpas: dict[str, str] | None = None


def load_settings(override: Optional[Dict[str, str]] = None) -> Settings:
    """Load settings from environment variables with safe keyless defaults.

    Args:
        override: Optional dict of {env_var: value} to override environment values.
                  Used by tests and deployment scripts to simulate keyed/keyless mode.
    """
    start_time = time.monotonic()

    # Base environment values
    sarvam_key = os.getenv("SARVAM_API_KEY", "").strip()
    sarvam_http_proxy = os.getenv("SARVAM_HTTP_PROXY", "").strip() or None
    llm_key = os.getenv("LLM_API_KEY", "").strip()
    llm_provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    llm_model = os.getenv("LLM_MODEL", "").strip()
    demo_upi_vpa = os.getenv("DEMO_UPI_VPA", "").strip()
    cap_raw = os.getenv("DAILY_REQUEST_CAP", "200").strip()
    port_raw = os.getenv("PORT", "8080").strip()

    # Apply overrides if provided (for testing/deployment flexibility)
    if override:
        sarvam_key = override.get("SARVAM_API_KEY", sarvam_key)
        if "SARVAM_HTTP_PROXY" in override:
            proxy_override = override["SARVAM_HTTP_PROXY"].strip()
            sarvam_http_proxy = proxy_override or None
        llm_key = override.get("LLM_API_KEY", llm_key)
        llm_provider = override.get("LLM_PROVIDER", llm_provider).strip().lower()
        llm_model = override.get("LLM_MODEL", llm_model).strip()
        demo_upi_vpa = override.get("DEMO_UPI_VPA", demo_upi_vpa).strip()
        cap_raw = override.get("DAILY_REQUEST_CAP", cap_raw).strip()
        port_raw = override.get("PORT", port_raw).strip()

    try:
        daily_cap = max(1, int(cap_raw))
    except ValueError:
        daily_cap = 200
    try:
        port = int(port_raw)
    except ValueError:
        port = 8080

    env = {**os.environ, **(override or {})}
    try:
        payee_vpas = json.loads(env.get("PAYEE_VPAS_JSON", "{}") or "{}")
        if not isinstance(payee_vpas, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in payee_vpas.items()):
            payee_vpas = {}
    except (ValueError, TypeError):
        payee_vpas = {}

    settings = Settings(
        sarvam_api_key=sarvam_key,
        sarvam_http_proxy=sarvam_http_proxy,
        llm_api_key=llm_key,
        llm_provider=llm_provider,
        llm_model=llm_model,
        demo_upi_vpa=demo_upi_vpa,
        daily_request_cap=daily_cap,
        port=port,
        enable_real_upi=env.get("ENABLE_REAL_UPI", "").lower() == "true",
        payee_vpas=payee_vpas,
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
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        _override_used=bool(override),
    )
    return settings


def get_public_config(settings: Settings | None = None) -> dict:
    """Return public capability flags without ever exposing secret values."""
    cfg = settings or load_settings()
    has_sarvam = bool(cfg.sarvam_api_key)
    has_llm = bool(cfg.llm_api_key)
    has_upi = cfg.enable_real_upi and bool(cfg.payee_vpas)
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
