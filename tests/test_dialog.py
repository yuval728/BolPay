"""End-to-end dialog state machine, payment handoff, and family alert tests.

These tests exercise the dialog state machine, payment logic, and family alerts
directly — without going through the HTTP layer — to avoid TestClient/anyio
compatibility issues with the SSE stream and StaticFiles startup.
"""

from __future__ import annotations

import pytest

from app.dialog.models import TurnContext, TurnRequest
from app.dialog.state_machine import process_turn, reset_sessions
from app.family.alerts import alert_store


@pytest.fixture(autouse=True)
def _clean_state() -> None:
    reset_sessions()
    alert_store.clear()


def _turn(session_id: str, text: str, confidence: float = 1.0, lang_hint: str = "auto") -> dict:  # type: ignore[type-arg]
    req = TurnRequest(session_id=session_id, text=text, confidence=confidence, lang_hint=lang_hint)
    resp = process_turn(req)
    return resp.model_dump()


def test_legit_electricity_bill_flow() -> None:
    d1 = _turn("s1", "Bijli ka bill bhar do")
    assert d1["risk"]["level"] == "allow"
    assert d1["state"] == "READBACK"
    assert d1["entities"]["amount"] == 1240
    assert d1["reply"]["ask"] == "confirm"

    d2 = _turn("s1", "Haan kar do")
    assert d2["state"] == "HANDOFF"
    assert d2["payment"]["status"] == "ready"
    assert d2["payment"]["mode"] == "simulated"
    assert d2["payment"]["verified"] is False
    receipt_id = d2["payment"]["simulated_receipt"]["receipt_id"]

    # Idempotent repeated confirm
    d3 = _turn("s1", "Haan")
    assert d3["payment"]["simulated_receipt"]["receipt_id"] == receipt_id


def test_scam_hindi_and_marathi_block_and_family_alert() -> None:
    d_hi = _turn(
        "s2",
        "Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega",
    )
    assert d_hi["risk"]["level"] == "block"
    assert d_hi["state"] == "BLOCK_SPEAK"
    assert d_hi["payment"]["status"] == "blocked"
    assert d_hi["family_alert_id"] is not None

    d_mr = _turn("s3", "आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल")
    assert d_mr["risk"]["level"] == "block"
    assert d_mr["family_alert_id"] is not None

    assert len(alert_store.list_alerts()) == 2


def test_warn_phone_pressure_yes_blocks_and_no_second_confirms() -> None:
    # Branch 1: Yes to phone pressure -> BLOCK
    d1 = _turn("w1", "Suresh ko 8000 bhejo")
    assert d1["risk"]["level"] == "warn"
    assert d1["reply"]["ask"] == "phone_pressure_question"

    d2 = _turn("w1", "Haan")
    assert d2["risk"]["level"] == "block"
    assert d2["state"] == "BLOCK_SPEAK"
    assert d2["family_alert_id"] is not None

    # Branch 2: No to phone pressure -> SECOND_CONFIRM -> Cancel
    _turn("w2", "Suresh ko 8000 bhejo")
    d3 = _turn("w2", "Nahi")
    assert d3["state"] == "SECOND_CONFIRM"
    assert d3["reply"]["ask"] == "second_confirm"

    d4 = _turn("w2", "Cancel")
    assert d4["state"] == "CANCEL"


def test_pin_otp_rejected_and_low_confidence_clarifies() -> None:
    d_otp = _turn("p1", "Mera OTP 123456 hai")
    assert d_otp["payment"]["status"] == "blocked"
    assert "mat batayiye" in d_otp["reply"]["text"].lower()

    d_low = _turn("p2", "Ramesh ko 500 bhejo", confidence=0.45)
    assert d_low["state"] == "CLARIFY"
    assert d_low["reply"]["ask"] == "confirm"


