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

# These exercise the real adapters with an HTTP mock transport, without paid calls.
import base64
import io
import json
import wave
import httpx
from app.providers import sarvam
from app.providers.llm_client import call_llm_json
from app.providers.rate_limit import limiter


def wav_base64():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(1); output.setsampwidth(2); output.setframerate(24000)
        output.writeframes(b"\0\0" * 100)
    return base64.b64encode(buffer.getvalue()).decode()

@pytest.fixture
def provider_transport(monkeypatch):
    real_client = httpx.AsyncClient
    limiter.reset(); sarvam._TTS_CACHE.clear()
    monkeypatch.setenv("SARVAM_API_KEY", "fake-sarvam-key")
    monkeypatch.setenv("LLM_API_KEY", "fake-llm-key")
    def install(handler):
        monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs))
    return install

@pytest.mark.anyio
async def test_sarvam_tts_contract_audio_chunks_and_cache(provider_transport):
    calls = []
    audio = wav_base64()
    def handler(request):
        calls.append(request)
        payload = json.loads(request.content)
        assert payload["language_code"] == "mr-IN"
        assert "target_language_code" not in payload
        assert payload["model"] == "bulbul:v4-flash"
        assert request.headers["api-subscription-key"] == "fake-sarvam-key"
        return httpx.Response(200, json={"audios": [audio, audio]})
    provider_transport(handler)
    result = await sarvam.synthesize_speech("नमस्कार", "mr", "tts-test")
    assert result["audios"] == [audio, audio]
    assert (await sarvam.synthesize_speech("नमस्कार", "mr", "tts-test"))["cached"] is True
    assert len(calls) == 1

@pytest.mark.anyio
async def test_sarvam_stt_multipart_autodetection(provider_transport):
    def handler(request):
        body = request.content.decode(errors="replace")
        assert 'name="file"' in body
        assert "unknown" in body
        assert "saaras:v4" in body
        assert "sample_rate" not in body  # don't mislabel browser Opus as 16 kHz PCM
        return httpx.Response(200, json={"transcript": "बिजली का बिल भर दो", "language_code": "hi-IN"})
    provider_transport(handler)
    result = await sarvam.transcribe_audio(b"encoded", "speech.webm", "audio/webm", "auto", "stt-test")
    assert result["text"] == "बिजली का बिल भर दो"
    assert result["confidence"] is None

@pytest.mark.anyio
@pytest.mark.parametrize("failure", ["timeout", "quota", "invalid_json", "empty", "invalid_audio"])
async def test_tts_provider_failures_are_safe(provider_transport, failure):
    def handler(request):
        if failure == "timeout": raise httpx.ReadTimeout("timeout", request=request)
        if failure == "quota": return httpx.Response(429, text="secret-provider-response")
        if failure == "invalid_json": return httpx.Response(200, content=b"binary stream")
        if failure == "empty": return httpx.Response(200, json={"audios": []})
        return httpx.Response(200, json={"audios": ["bad base64"]})
    provider_transport(handler)
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        await sarvam.synthesize_speech("Hello", "en", "fail-test")
    assert exc.value.status_code in (502, 504)
    assert "secret-provider-response" not in str(exc.value.detail)

@pytest.mark.anyio
@pytest.mark.parametrize("provider", ["gemini", "openai"])
async def test_live_llm_adapter_contract_with_mocked_http(provider_transport, monkeypatch, provider):
    monkeypatch.setenv("LLM_PROVIDER", provider)
    monkeypatch.setenv("LLM_MODEL", "configured-test-model")
    expected = '{"intent":"pay_person","payee":"Ramesh","amount":500}'
    def handler(request):
        assert "fake-llm-key" not in str(request.url)
        payload = json.loads(request.content)
        if provider == "gemini":
            assert request.headers["x-goog-api-key"] == "fake-llm-key"
            assert payload["generationConfig"]["responseMimeType"] == "application/json"
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": expected}]}}]})
        assert request.headers["Authorization"] == "Bearer fake-llm-key"
        return httpx.Response(200, json={"choices": [{"message": {"content": expected}}]})
    provider_transport(handler)
    assert await call_llm_json("test extraction") == expected

@pytest.mark.anyio
async def test_llm_timeout_and_quota_fall_back(provider_transport):
    def handler(request):
        raise httpx.ReadTimeout("provider timeout", request=request)
    provider_transport(handler)
    assert (await extract_utterance("Ramesh ko 500 bhejo"))["entities"]["amount"] == 500

@pytest.mark.anyio
async def test_provider_limit_blocks_before_network(provider_transport, monkeypatch):
    monkeypatch.setenv("DAILY_REQUEST_CAP", "1")
    def handler(_request): return httpx.Response(200, json={"audios": [wav_base64()]})
    provider_transport(handler)
    await sarvam.synthesize_speech("First", "en", "limited")
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        await sarvam.synthesize_speech("Second", "en", "limited")
    assert exc.value.status_code == 429
