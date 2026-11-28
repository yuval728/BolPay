"""Tests for keyed provider proxies, keyless 503 behavior, and silent LLM fallback."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.nlu.llm import extract_utterance


def test_stt_and_tts_return_503_when_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    client = TestClient(app)

    r_stt = client.post(
        "/api/stt",
        files={"file": ("test.webm", b"dummy", "audio/webm")},
        data={"lang_hint": "hi"},
    )
    assert r_stt.status_code == 503
    assert r_stt.json() == {"error": "key_not_set"}

    r_tts = client.post("/api/tts", json={"text": "Namaste", "lang": "hi"})
    assert r_tts.status_code == 503
    assert r_tts.json() == {"error": "key_not_set"}


@pytest.mark.anyio
async def test_llm_invalid_json_falls_back_silently_to_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "dummy-key")

    async def _fake_bad_llm(_prompt: str) -> str:
        return "{not valid json"

    monkeypatch.setattr("app.nlu.llm.call_llm_json", _fake_bad_llm)
    res = await extract_utterance("Ramesh ko 500 bhejo")
    assert res["intent"] == "pay_person"
    assert res["entities"]["payee"] == "Ramesh"
    assert res["entities"]["amount"] == 500
