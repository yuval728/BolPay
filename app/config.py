"""Configuration loader for Bolo Pay.

All API keys are optional. Missing keys never crash the app;
the backend exposes boolean availability flags only.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load .env file at project root (one level above app/)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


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

    return Settings(
        sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip(),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_provider=os.getenv("LLM_PROVIDER", "gemini").strip().lower(),
        llm_model=os.getenv("LLM_MODEL", "").strip(),
        demo_upi_vpa=os.getenv("DEMO_UPI_VPA", "").strip(),
        daily_request_cap=daily_cap,
        port=port,
    )


def get_public_config(settings: Settings | None = None) -> dict:
    """Return public capability flags without ever exposing secret values."""
    cfg = settings or load_settings()
    has_sarvam = bool(cfg.sarvam_api_key)
    has_llm = bool(cfg.llm_api_key)
    has_upi = bool(cfg.demo_upi_vpa)
    return {
        "stt": "sarvam" if has_sarvam else "browser",
        "tts": "sarvam" if has_sarvam else "browser",
        "llm": cfg.llm_provider if has_llm else "rules",
        "upi": "deep_link" if has_upi else "simulated",
        "keys": {
            "sarvam": has_sarvam,
            "llm": has_llm,
        },
    }
