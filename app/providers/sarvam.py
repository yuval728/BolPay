"""Sarvam STT and TTS backend proxies with fixed-phrase caching and keyless 503."""

from __future__ import annotations

import hashlib
from typing import Any

import httpx
from fastapi import HTTPException

from app.config import load_settings
from app.providers.rate_limit import limiter

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech/stream"

# In-memory cache for TTS audio base64 keyed by (lang, text_hash)
_TTS_CACHE: dict[str, dict[str, Any]] = {}


def _cache_key(text: str, lang: str) -> str:
    digest = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]
    return f"{lang}:{digest}"


async def transcribe_audio(
    audio_bytes: bytes,
    filename: str,
    content_type: str,
    lang_hint: str,
    client_ip: str,
) -> dict[str, Any]:
    """Proxy audio to Sarvam STT. Raises 503 key_not_set when unkeyed."""
    cfg = load_settings()
    if not cfg.sarvam_api_key:
        raise HTTPException(status_code=503, detail={"error": "key_not_set"})

    if not limiter.allow_request(client_ip):
        raise HTTPException(status_code=429, detail={"error": "rate_limit_exceeded"})

    lang_code = {"hi": "hi-IN", "mr": "mr-IN", "en": "en-IN"}.get(lang_hint, "en-IN")
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.post(
                SARVAM_STT_URL,
                headers={"api-subscription-key": cfg.sarvam_api_key},
                files={"file": (filename or "audio.webm", audio_bytes, content_type or "audio/webm")},
                data={
                    "language_code": lang_code,
                    "model": "saaras:v4",
                    "mode": "transcribe",
                    "sample_rate": 16000,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "text": data.get("transcript", ""),
                "language": data.get("language_code", lang_hint),
                "confidence": 0.9,
                "provider": "sarvam",
            }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})


async def synthesize_speech(
    text: str,
    lang: str,
    client_ip: str,
) -> dict[str, Any]:
    """Proxy text to Sarvam TTS with caching. Raises 503 key_not_set when unkeyed."""
    cfg = load_settings()
    if not cfg.sarvam_api_key:
        raise HTTPException(status_code=503, detail={"error": "key_not_set"})

    key = _cache_key(text, lang)
    if key in _TTS_CACHE:
        return {**_TTS_CACHE[key], "cached": True}

    if not limiter.allow_request(client_ip):
        raise HTTPException(status_code=429, detail={"error": "rate_limit_exceeded"})

    target_lang = {"hi": "hi-IN", "mr": "mr-IN", "en": "en-IN"}.get(lang, "hi-IN")
    payload = {
        "text": text[:500],
        "target_language_code": target_lang,
        "speaker": "shubh_enhi_ads",
        "model": "bulbul:v4-flash",
        "pace": 1,
        "speech_sample_rate": 24000,
    }
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.post(
                SARVAM_TTS_URL,
                headers={
                    "api-subscription-key": cfg.sarvam_api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            audios = data.get("audios") or []
            if not audios:
                raise ValueError("Empty audio response from Sarvam TTS")
            result = {
                "audio_base64": audios[0],
                "mime_type": "audio/wav",
                "provider": "sarvam",
                "cached": False,
            }
            if len(_TTS_CACHE) < 256:
                _TTS_CACHE[key] = result
            return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})
