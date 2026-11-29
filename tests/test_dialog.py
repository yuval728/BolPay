"""End-to-end dialog state machine, payment handoff, and family alert tests."""

from __future__ import annotations

import pytest

from app.dialog.models import TurnRequest
from app.dialog.state_machine import get_session, process_turn, reset_sessions
from app.family.alerts import alert_store
from app.mock import SAVED_PAYEES, add_trusted_payee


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


def test_digital_arrest_and_qr_collect_scams_blocked() -> None:
    d_da = _turn("da1", "Cyber cell wale bol rahe hain digital arrest hoga, 5000 bhejo")
    assert d_da["risk"]["level"] == "block"
    assert d_da["family_alert_id"] is not None

    d_qr = _turn("qr1", "Priya ko 6000 bhejo, paise lene ke liye qr scan aur upi pin daalo")
    assert d_qr["risk"]["level"] == "block"
    assert d_qr["family_alert_id"] is not None


def test_warn_phone_pressure_yes_blocks_and_no_second_confirms() -> None:
    d1 = _turn("w1", "Suresh ko 8000 bhejo")
    assert d1["risk"]["level"] == "warn"
    assert d1["reply"]["ask"] == "phone_pressure_question"

    d2 = _turn("w1", "Haan")
    assert d2["risk"]["level"] == "block"
    assert d2["state"] == "BLOCK_SPEAK"
    assert d2["family_alert_id"] is not None

    _turn("w2", "Suresh ko 8000 bhejo")
    d3 = _turn("w2", "Nahi")
    assert d3["state"] == "SECOND_CONFIRM"
    assert d3["reply"]["ask"] == "second_confirm"

    d4 = _turn("w2", "Cancel")
    assert d4["state"] == "CANCEL"


def test_pin_otp_rejected_and_low_confidence_clarifies_then_reads_back() -> None:
    d_otp = _turn("p1", "Mera OTP 123456 hai")
    assert d_otp["payment"]["status"] == "blocked"
    assert "mat batayiye" in d_otp["reply"]["text"].lower()

    # Low confidence -> CLARIFY (must NOT skip READBACK)
    d_low = _turn("p2", "Ramesh ko 500 bhejo", confidence=0.45)
    assert d_low["state"] == "CLARIFY"
    assert d_low["reply"]["ask"] == "clarify_confirm"

    d_confirm_guess = _turn("p2", "Haan")
    assert d_confirm_guess["state"] == "READBACK"
    assert d_confirm_guess["reply"]["ask"] == "confirm"

    d_final = _turn("p2", "Haan")
    assert d_final["state"] == "HANDOFF"
    assert d_final["payment"]["status"] == "ready"


def test_two_way_family_resolve_and_trusted_payee() -> None:
    d_scam = _turn("f1", "Dr Kulkarni ko 6000 bhejo, urgent hai")
    assert d_scam["risk"]["level"] == "block"
    alert_id = d_scam["family_alert_id"]
    assert alert_id is not None

    resolved = alert_store.resolve_alert(alert_id, "approve")
    assert resolved is not None
    assert resolved["status"] == "approved_by_family"
    assert resolved["payment"] is None
    assert resolved["confirmation_turn"]["reply"]["ask"] == "confirm"
    confirmed = _turn("f1", "yes")
    assert confirmed["payment"]["status"] == "ready"

    orig_len = len(SAVED_PAYEES)
    try:
        add_trusted_payee("Dr. Kulkarni")
        d_trusted = _turn("f2", "Dr. Kulkarni ko 2000 bhejo")
        assert d_trusted["entities"]["payee_known"] is True
        assert d_trusted["risk"]["level"] == "allow"
    finally:
        del SAVED_PAYEES[orig_len:]


@pytest.mark.parametrize("cancel", ["Cancel", "please cancel payment", "stop", "ruko", "mat karo", "नको", "थांबा", "रद्द"])
@pytest.mark.parametrize("stage", ["readback", "pressure", "second_confirm", "low_confidence", "handoff"])
def test_explicit_cancel_clears_payment_at_every_stage(cancel: str, stage: str) -> None:
    if stage in {"pressure", "second_confirm"}:
        _turn("cancel", "Suresh ko 8000 bhejo")
        if stage == "second_confirm":
            _turn("cancel", "Nahi")
    else:
        _turn("cancel", "Ramesh ko 500 bhejo", confidence=0.45 if stage == "low_confidence" else 1.0)
        if stage == "handoff":
            _turn("cancel", "Haan")

    result = _turn("cancel", cancel)
    assert result["state"] == "CANCEL"
    assert result["payment"]["status"] == "none"
    session = get_session("cancel")
    assert session.pending_payment is None
    assert session.completed_payment is None
    assert session.last_risk is None
    assert session.ask == "none"
    assert _turn("cancel", "yes")["payment"]["status"] == "none"


@pytest.mark.parametrize("replacement", ["Send 900 to", "Pay Priya", "yes pay Priya", "yes Ramesh", "900", "What is my balance?", "hello"])
@pytest.mark.parametrize("completed", [False, True])
def test_incomplete_or_unrelated_request_cannot_confirm_previous_payment(replacement: str, completed: bool) -> None:
    _turn("replace", "Ramesh ko 500 bhejo")
    if completed:
        _turn("replace", "yes")
    result = _turn("replace", replacement)
    assert result["payment"]["status"] == "none"
    assert get_session("replace").completed_payment is None
    assert _turn("replace", "yes")["payment"]["status"] == "none"


@pytest.mark.parametrize("replacement,payee,amount", [
    ("Ramesh ko 900 bhejo", "Ramesh", 900),
    ("Send 900 to Priya", "Priya", 900),
])
def test_changed_payment_requires_new_readback_and_uses_new_details(replacement: str, payee: str, amount: int) -> None:
    _turn("change", "Ramesh ko 500 bhejo")
    old = _turn("change", "yes")["payment"]["simulated_receipt"]
    readback = _turn("change", replacement)
    assert readback["state"] == "READBACK"
    assert readback["reply"]["ask"] == "confirm"
    assert readback["payment"]["status"] == "none"
    receipt = _turn("change", "yes")["payment"]["simulated_receipt"]
    assert receipt["payee"] == payee
    assert receipt["amount"] == amount
    assert receipt["receipt_id"] != old["receipt_id"]


def test_low_confidence_replacement_does_not_reuse_completed_receipt() -> None:
    _turn("guess", "Ramesh ko 500 bhejo")
    old = _turn("guess", "yes")["payment"]["simulated_receipt"]
    assert _turn("guess", "Ramesh ko 900 bhejo", confidence=0.45)["state"] == "CLARIFY"
    assert _turn("guess", "yes")["state"] == "READBACK"
    receipt = _turn("guess", "yes")["payment"]["simulated_receipt"]
    assert receipt["amount"] == 900
    assert receipt["receipt_id"] != old["receipt_id"]
