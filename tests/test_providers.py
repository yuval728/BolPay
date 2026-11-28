"""Tests for keyed provider proxies, keyless 503 behavior, and silent LLM fallback."""

from __future__ import annotations

import pytest

from app.nlu.llm import extract_utterance


@pytest.mark.anyio
async def test_stt_503_when_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify 503 HTTPException from Sarvam provider when SARVAM_API_KEY is unset."""
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    from fastapi import HTTPException
    from app.providers.sarvam import synthesize_speech

    with pytest.raises(HTTPException) as exc_info:
        await synthesize_speech("Namaste", "hi", "test-ip")
    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == {"error": "key_not_set"}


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
