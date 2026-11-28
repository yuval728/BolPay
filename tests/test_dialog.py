"""End-to-end dialog state machine, payment handoff, and family alert tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.dialog.state_machine import reset_sessions
from app.family.alerts import alert_store
from app.main import app


@pytest.fixture(autouse=True)
def _clean_state() -> None:
    reset_sessions()
    alert_store.clear()


def test_legit_electricity_bill_flow() -> None:
    client = TestClient(app)
    r1 = client.post("/api/turn", json={"session_id": "s1", "text": "Bijli ka bill bhar do"})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["risk"]["level"] == "allow"
    assert d1["state"] == "READBACK"
    assert d1["entities"]["amount"] == 1240
    assert d1["reply"]["ask"] == "confirm"

    r2 = client.post("/api/turn", json={"session_id": "s1", "text": "Haan kar do"})
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["state"] == "HANDOFF"
    assert d2["payment"]["status"] == "ready"
    assert d2["payment"]["mode"] == "simulated"
    assert d2["payment"]["verified"] is False
    receipt_id = d2["payment"]["simulated_receipt"]["receipt_id"]

    # Idempotent repeated confirm does not create a duplicate receipt
    r3 = client.post("/api/turn", json={"session_id": "s1", "text": "Haan"})
    assert r3.json()["payment"]["simulated_receipt"]["receipt_id"] == receipt_id


def test_scam_hindi_and_marathi_block_and_family_alert() -> None:
    client = TestClient(app)

    r_hi = client.post(
        "/api/turn",
        json={
            "session_id": "s2",
            "text": "Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega",
        },
    )
    d_hi = r_hi.json()
    assert d_hi["risk"]["level"] == "block"
    assert d_hi["state"] == "BLOCK_SPEAK"
    assert d_hi["payment"]["status"] == "blocked"
    assert d_hi["family_alert_id"] is not None

    r_mr = client.post(
        "/api/turn",
        json={
            "session_id": "s3",
            "text": "आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल",
        },
    )
    d_mr = r_mr.json()
    assert d_mr["risk"]["level"] == "block"
    assert d_mr["family_alert_id"] is not None

    alerts = client.get("/api/family/alerts").json()["alerts"]
    assert len(alerts) == 2


def test_warn_phone_pressure_yes_blocks_and_no_second_confirms() -> None:
    client = TestClient(app)

    # Branch 1: Yes to phone pressure -> BLOCK
    r1 = client.post("/api/turn", json={"session_id": "w1", "text": "Suresh ko 8000 bhejo"})
    d1 = r1.json()
    assert d1["risk"]["level"] == "warn"
    assert d1["reply"]["ask"] == "phone_pressure_question"

    r2 = client.post("/api/turn", json={"session_id": "w1", "text": "Haan"})
    d2 = r2.json()
    assert d2["risk"]["level"] == "block"
    assert d2["state"] == "BLOCK_SPEAK"
    assert d2["family_alert_id"] is not None

    # Branch 2: No to phone pressure -> SECOND_CONFIRM -> Cancel
    client.post("/api/turn", json={"session_id": "w2", "text": "Suresh ko 8000 bhejo"})
    r3 = client.post("/api/turn", json={"session_id": "w2", "text": "Nahi"})
    d3 = r3.json()
    assert d3["state"] == "SECOND_CONFIRM"
    assert d3["reply"]["ask"] == "second_confirm"

    r4 = client.post("/api/turn", json={"session_id": "w2", "text": "Cancel"})
    assert r4.json()["state"] == "CANCEL"


def test_pin_otp_rejected_and_low_confidence_clarifies() -> None:
    client = TestClient(app)

    r_otp = client.post("/api/turn", json={"session_id": "p1", "text": "Mera OTP 123456 hai"})
    assert r_otp.json()["payment"]["status"] == "blocked"
    assert "mat batayiye" in r_otp.json()["reply"]["text"].lower()

    r_low = client.post("/api/turn", json={"session_id": "p2", "text": "Ramesh ko 500 bhejo", "confidence": 0.45})
    assert r_low.json()["state"] == "CLARIFY"
    assert r_low.json()["reply"]["ask"] == "confirm"
