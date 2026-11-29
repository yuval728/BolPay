"""Sarvam REST adapters. Browser-compatible encoded audio, bounded requests, safe errors."""
from __future__ import annotations

import base64
import hashlib
from typing import Any

import httpx
from fastapi import HTTPException

from app.config import load_settings
from app.providers.rate_limit import limiter

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"
_TTS_CACHE: dict[str, dict[str, Any]] = {}


def _check(client_ip: str):
    cfg = load_settings()
    if not cfg.sarvam_api_key:
        raise HTTPException(503, detail={"error": "key_not_set"})
    if not limiter.allow_request(client_ip):
        raise HTTPException(429, detail={"error": "rate_limit_exceeded"})
    return cfg


async def transcribe_audio(audio_bytes: bytes, filename: str, content_type: str,
                           lang_hint: str, client_ip: str) -> dict[str, Any]:
    cfg = _check(client_ip)
    if not audio_bytes or len(audio_bytes) > 5 * 1024 * 1024:
        raise HTTPException(400, detail={"error": "invalid_audio_size"})
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                SARVAM_STT_URL,
                headers={"api-subscription-key": cfg.sarvam_api_key},
                files={"file": (filename or "audio.webm", audio_bytes, content_type or "audio/webm")},
                data={"language_code": {"hi": "hi-IN", "mr": "mr-IN", "en": "en-IN"}.get(lang_hint, "unknown"),
                      "model": "saaras:v4", "mode": "transcribe"},
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("transcript")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("empty transcript")
            return {"text": text, "language": data.get("language_code", lang_hint),
                    "confidence": None, "provider": "sarvam"}
    except httpx.TimeoutException as exc:
        raise HTTPException(504, detail={"error": "provider_timeout"}) from exc
    except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(502, detail={"error": "provider_error"}) from exc


async def synthesize_speech(text: str, lang: str, client_ip: str) -> dict[str, Any]:
    cfg = load_settings()
    if not cfg.sarvam_api_key:
        raise HTTPException(503, detail={"error": "key_not_set"})
    if not text.strip() or len(text) > 2500:
        raise HTTPException(400, detail={"error": "invalid_text_length"})
    key = hashlib.sha256(f"{cfg.sarvam_api_key}:{lang}:{text}".encode()).hexdigest()
    if key in _TTS_CACHE:
        return {**_TTS_CACHE[key], "cached": True}
    _check(client_ip)
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                SARVAM_TTS_URL,
                headers={"api-subscription-key": cfg.sarvam_api_key},
                json={"text": text, "language_code": {"hi": "hi-IN", "mr": "mr-IN", "en": "en-IN"}.get(lang, "hi-IN"),
                      "model": "bulbul:v4-flash", "speaker": "shubh_enhi_ads",
                      "speech_sample_rate": 24000, "output_audio_codec": "wav"},
            )
            resp.raise_for_status()
            audios = resp.json().get("audios")
            if not isinstance(audios, list) or not audios:
                raise ValueError("missing audio")
            decoded = [base64.b64decode(item, validate=True) for item in audios]
            if any(not audio.startswith(b"RIFF") or audio[8:12] != b"WAVE" for audio in decoded):
                raise ValueError("invalid WAV")
            result = {"audio_base64": audios[0], "audios": audios, "mime_type": "audio/wav",
                      "provider": "sarvam", "cached": False}
            if len(_TTS_CACHE) < 256:
                _TTS_CACHE[key] = result
            return result
    except httpx.TimeoutException as exc:
        raise HTTPException(504, detail={"error": "provider_timeout"}) from exc
    except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(502, detail={"error": "provider_error"}) from exc
