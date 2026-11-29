"""Keep automated tests deterministic even when local .env has live credentials."""
import pytest
from app.config import load_settings  # Load .env once before per-test isolation.

@pytest.fixture(autouse=True)
def isolate_provider_settings(monkeypatch):
    for key in ("SARVAM_API_KEY", "LLM_API_KEY", "DEMO_UPI_VPA", "ENABLE_REAL_UPI", "PAYEE_VPAS_JSON"):
        monkeypatch.delenv(key, raising=False)
