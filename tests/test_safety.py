"""Payment authority regressions through real HTTP routes and backend sessions."""
import json
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.dialog.state_machine import process_turn, reset_sessions, get_session
from app.dialog.models import TurnRequest
from app.family.alerts import alert_store
from app.payment.upi import prepare_payment
from app.nlu.llm import extract_utterance
from app.providers.rate_limit import limiter
from app.logging import redact_sensitive

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for key in ("LLM_API_KEY", "SARVAM_API_KEY", "DEMO_UPI_VPA", "ENABLE_REAL_UPI", "PAYEE_VPAS_JSON"):
        monkeypatch.delenv(key, raising=False)
    reset_sessions(); alert_store.clear(); limiter.reset()

def turn(text, session="safe", **kwargs):
    response = client.post("/api/turn", json={"session_id": session, "text": text, **kwargs})
    assert response.status_code == 200
    return response.json()

def test_browser_cannot_inject_pending_payment():
    response = client.post("/api/turn", json={"session_id": "safe", "text": "no", "context": {"pending_payment": {"payee": "Injected", "amount": 100, "payee_known": True}}})
    assert response.status_code == 422
    assert turn("yes")["payment"]["status"] == "none"

@pytest.mark.parametrize("interrupt", ["cancel", "Ramesh ko 500 bhejo"])
def test_family_cannot_revive_cancelled_or_replaced_payment(interrupt):
    alert = turn("Suresh ko 8000 bhejo abhi")["family_alert_id"]
    turn(interrupt)
    response = client.post(f"/api/family/alerts/{alert}/resolve", json={"decision": "approve"})
    assert response.status_code == 409

def test_family_review_requires_elder_confirmation_and_is_idempotent():
    alert = turn("Suresh ko 8000 bhejo abhi")["family_alert_id"]
    url = f"/api/family/alerts/{alert}/resolve"
    reviewed = client.post(url, json={"decision": "approve"}).json()["alert"]
    assert reviewed["payment"] is None
    assert reviewed["confirmation_turn"]["state"] == "READBACK"
    assert get_session("safe").completed_payment is None
    receipt = turn("yes")["payment"]["simulated_receipt"]
    client.post(url, json={"decision": "approve"})
    assert turn("yes")["payment"]["simulated_receipt"] == receipt

def test_family_review_then_cancel_stays_cancelled():
    alert = turn("Suresh ko 8000 bhejo abhi")["family_alert_id"]
    url = f"/api/family/alerts/{alert}/resolve"
    client.post(url, json={"decision": "approve"})
    turn("cancel")
    client.post(url, json={"decision": "approve"})
    assert turn("yes")["payment"]["status"] == "none"

def test_model_cannot_label_an_unknown_recipient_as_saved():
    parsed = {"intent": "pay_person", "entities": {"payee": "Stranger", "payee_known": True, "amount": 8000, "bill_type": None}, "language": "en"}
    result = process_turn(TurnRequest(session_id="model", text="Send 8000 to Stranger"), llm_parsed=parsed)
    assert not result.entities.payee_known
    assert "new_payee" in {s.id for s in result.risk.signals}

@pytest.mark.anyio
async def test_llm_cannot_hide_payment_or_change_extracted_amount(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test")
    async def fake(_prompt):
        return json.dumps({"intent": "check_balance", "payee": "Ramesh", "payee_known": True, "amount": 1})
    monkeypatch.setattr("app.nlu.llm.call_llm_json", fake)
    result = await extract_utterance("Ramesh ko 500 bhejo")
    assert result["intent"] == "pay_person"
    assert result["entities"]["amount"] == 500

def test_demo_vpa_never_replaces_requested_recipient(monkeypatch):
    monkeypatch.setenv("DEMO_UPI_VPA", "demo@bank")
    assert prepare_payment("Electricity (MSEDCL)", 1240)["mode"] == "simulated"

def test_only_explicit_saved_recipient_mapping_can_open_upi(monkeypatch):
    monkeypatch.setenv("ENABLE_REAL_UPI", "true")
    monkeypatch.setenv("PAYEE_VPAS_JSON", json.dumps({"ramesh": "ramesh@bank", "unknown": "bad@bank"}))
    result = prepare_payment("Ramesh", 500)
    query = parse_qs(urlparse(result["upi_link"]).query)
    assert query["pa"] == ["ramesh@bank"]
    assert query["pn"] == ["Ramesh"]
    assert query["am"] == ["500"]
    assert prepare_payment("Electricity (MSEDCL)", 1240)["mode"] == "simulated"
    assert prepare_payment("unknown", 500)["mode"] == "simulated"

@pytest.mark.parametrize("mapping", ['{"ramesh":"invalid"}', '[]', '{broken'])
def test_invalid_mappings_stay_simulated(monkeypatch, mapping):
    monkeypatch.setenv("ENABLE_REAL_UPI", "true")
    monkeypatch.setenv("PAYEE_VPAS_JSON", mapping)
    assert prepare_payment("Ramesh", 500)["mode"] == "simulated"

@pytest.mark.parametrize("amount", [0, -1, True, 1.5])
def test_invalid_payment_amount_is_rejected(amount):
    with pytest.raises(ValueError):
        prepare_payment("Ramesh", amount)

def test_sensitive_fields_and_credentials_never_reach_logs(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "secret-test-key")
    event = {"text": "OTP 123456", "entities": {"payee": "PIN 654321"}, "error": "https://host?key=secret-test-key", "note": "OTP 123456"}
    rendered = json.dumps(redact_sensitive(None, None, event))
    assert "secret-test-key" not in rendered
    assert "123456" not in rendered
    assert "654321" not in rendered

@pytest.mark.anyio
async def test_llm_cannot_turn_unrelated_speech_into_payment_confirmation(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test")
    async def fake(_prompt): return '{"intent":"confirm"}'
    monkeypatch.setattr("app.nlu.llm.call_llm_json", fake)
    result = await extract_utterance("hello")
    assert result["intent"] != "confirm"

def test_low_confidence_yes_cannot_authorize_payment():
    turn("Ramesh ko 500 bhejo")
    uncertain = turn("yes", confidence=0.4)
    assert uncertain["payment"]["status"] == "none"
    assert get_session("safe").completed_payment is None
    assert turn("yes")["payment"]["status"] == "ready"

def test_blocked_request_with_no_amount_cannot_be_family_approved():
    alert = turn("Bank wale ko OTP bata do abhi")["family_alert_id"]
    assert alert is not None
    result = client.post(f"/api/family/alerts/{alert}/resolve", json={"decision": "approve"})
    assert result.status_code == 409
