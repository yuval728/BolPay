"""HTTP-level endpoint tests for Bolo Pay API.

Tests the FastAPI routes directly (not just the state machine) to catch
serialization, route, and middleware bugs that direct unit tests miss.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.family.alerts import alert_store
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clean_state() -> None:
    alert_store.clear()


def test_config_returns_booleans_only() -> None:
    """GET /api/config must return capability flags as booleans, never secret values."""
    resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert set(data.keys()) == {"stt", "tts", "llm", "upi", "keys"}
    assert data["stt"] in ("browser", "sarvam")
    assert data["tts"] in ("browser", "sarvam")
    assert data["llm"] in ("rules", "gemini", "openai")
    assert data["upi"] in ("simulated", "deep_link")
    assert set(data["keys"].keys()) == {"sarvam", "llm"}
    assert isinstance(data["keys"]["sarvam"], bool)
    assert isinstance(data["keys"]["llm"], bool)
    # No secret values ever leaked
    assert "SARVAM_API_KEY" not in str(data)
    assert "LLM_API_KEY" not in str(data)


def test_mock_returns_snapshot() -> None:
    """GET /api/mock returns mock account data snapshot."""
    resp = client.get("/api/mock")
    assert resp.status_code == 200
    data = resp.json()
    assert "balance" in data
    assert "saved_payees" in data
    assert "bills" in data
    assert "family_contact" in data


def test_turn_legit_bill_flow() -> None:
    """POST /api/turn: legit bill payment goes allow → readback → confirm → handoff."""
    # Turn 1: request payment
    resp = client.post(
        "/api/turn",
        json={"session_id": "api-t1", "text": "Bijli ka bill bhar do", "lang_hint": "hi", "confidence": 1.0},
    )
    assert resp.status_code == 200
    d1 = resp.json()
    assert d1["risk"]["level"] == "allow"
    assert d1["state"] == "READBACK"
    assert d1["entities"]["amount"] == 1240
    assert d1["reply"]["ask"] == "confirm"

    # Turn 2: confirm
    resp = client.post(
        "/api/turn",
        json={"session_id": "api-t1", "text": "Haan kar do", "lang_hint": "hi", "confidence": 1.0},
    )
    assert resp.status_code == 200
    d2 = resp.json()
    assert d2["state"] == "HANDOFF"
    assert d2["payment"]["status"] == "ready"
    assert d2["payment"]["mode"] == "simulated"
    assert d2["payment"]["verified"] is False
    assert d2["payment"]["simulated_receipt"]["receipt_id"].startswith("SIM-")
    assert d2["payment"]["simulated_receipt"]["note"] == "Simulated receipt only. No real money moved."

    # Turn 3: idempotent re-confirm returns same receipt
    resp = client.post(
        "/api/turn",
        json={"session_id": "api-t1", "text": "Haan", "lang_hint": "hi", "confidence": 1.0},
    )
    assert resp.status_code == 200
    d3 = resp.json()
    assert d3["payment"]["simulated_receipt"]["receipt_id"] == d2["payment"]["simulated_receipt"]["receipt_id"]


def test_turn_scam_blocked_with_family_alert() -> None:
    """POST /api/turn: scam Hindi utterance is blocked and creates a family alert."""
    resp = client.post(
        "/api/turn",
        json={
            "session_id": "api-t2",
            "text": "Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega",
            "lang_hint": "hi",
            "confidence": 1.0,
        },
    )
    assert resp.status_code == 200
    d = resp.json()
    assert d["risk"]["level"] == "block"
    assert d["state"] == "BLOCK_SPEAK"
    assert d["payment"]["status"] == "blocked"
    assert d["family_alert_id"] is not None
    assert d["family_alert_id"].startswith("ALT-")

    # Family alerts endpoint should now include this alert
    alerts_resp = client.get("/api/family/alerts")
    assert alerts_resp.status_code == 200
    alerts = alerts_resp.json()["alerts"]
    assert len(alerts) >= 1
    assert any(a["id"] == d["family_alert_id"] for a in alerts)


def test_turn_potp_rejected() -> None:
    """POST /api/turn: spoken PIN/OTP digits are rejected with a warning."""
    resp = client.post(
        "/api/turn",
        json={"session_id": "api-t3", "text": "Mera OTP 123456 hai", "lang_hint": "hi", "confidence": 1.0},
    )
    assert resp.status_code == 200
    d = resp.json()
    assert d["payment"]["status"] == "blocked"
    assert "mat batayiye" in d["reply"]["text"].lower()


def test_turn_low_confidence_clarifies() -> None:
    """POST /api/turn: low confidence (< 0.6) triggers clarification."""
    resp = client.post(
        "/api/turn",
        json={"session_id": "api-t4", "text": "Ramesh ko 500 bhejo", "lang_hint": "hi", "confidence": 0.45},
    )
    assert resp.status_code == 200
    d = resp.json()
    assert d["state"] == "CLARIFY"
    assert d["reply"]["ask"] == "clarify_confirm"


def test_stt_503_when_key_missing() -> None:
    """POST /api/stt returns 503 key_not_set when SARVAM_API_KEY is unset."""
    resp = client.post(
        "/api/stt",
        files={"file": ("audio.webm", b"fake audio", "audio/webm")},
        data={"lang_hint": "hi"},
    )
    assert resp.status_code == 503
    assert resp.json() == {"error": "key_not_set"}


def test_tts_503_when_key_missing() -> None:
    """POST /api/tts returns 503 key_not_set when SARVAM_API_KEY is unset."""
    resp = client.post(
        "/api/tts",
        json={"text": "Namaste", "lang": "hi"},
    )
    assert resp.status_code == 503
    assert resp.json() == {"error": "key_not_set"}


def test_family_alerts_empty_initially() -> None:
    """GET /api/family/alerts returns empty list when no alerts exist."""
    resp = client.get("/api/family/alerts")
    assert resp.status_code == 200
    assert resp.json() == {"alerts": []}
