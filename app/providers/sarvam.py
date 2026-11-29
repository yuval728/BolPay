"""Sarvam REST adapters. Browser-compatible encoded audio, bounded requests, safe errors."""
from __future__ import annotations

import base64
import hashlib
import time
from typing import Any

import httpx
from fastapi import HTTPException

from app.config import load_settings
from app.logging import stt_logger, tts_logger
from app.providers.rate_limit import limiter

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"
_TTS_CACHE: dict[str, dict[str, Any]] = {}


def _cache_key(text: str, lang: str) -> str:
    digest = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]
    return f"{lang}:{digest}"


async def transcribe_audio(audio_bytes: bytes, filename: str, content_type: str,
                           lang_hint: str, client_ip: str) -> dict[str, Any]:
    """Proxy audio to Sarvam STT. Raises 503 key_not_set when unkeyed."""
    start_time = time.monotonic()
    cfg = load_settings()

    # --- Audio size check ---
    if not audio_bytes or len(audio_bytes) > 5 * 1024 * 1024:
        raise HTTPException(400, detail={"error": "invalid_audio_size"})

    # --- Entry log ---
    stt_logger.info(
        "stt_request_start",
        client_ip=client_ip,
        lang_hint=lang_hint,
        file_size=len(audio_bytes),
        filename=filename,
        content_type=content_type,
        sarvam_key_present=bool(cfg.sarvam_api_key),
        sarvam_stt_url=SARVAM_STT_URL,
    )

    # --- Key check ---
    if not cfg.sarvam_api_key:
        stt_logger.error(
            "stt_key_missing",
            client_ip=client_ip,
            error="SARVAM_API_KEY not configured",
            error_type="configuration_error",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=503, detail={"error": "key_not_set"})

    # --- Rate limit check ---
    if not limiter.allow_request(client_ip):
        stt_logger.warning(
            "stt_rate_limit_exceeded",
            client_ip=client_ip,
            error="Rate limit exceeded",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=429, detail={"error": "rate_limit_exceeded"})

    lang_code = {"hi": "hi-IN", "mr": "mr-IN", "en": "en-IN"}.get(lang_hint, "unknown")
    is_wav = (filename or "").lower().endswith(".wav") or (content_type or "").lower().startswith("audio/wav")

    stt_logger.info(
        "stt_sending_to_sarvam",
        client_ip=client_ip,
        lang_code=lang_code,
        model="saaras:v4",
        mode="transcribe",
        sample_rate=16000 if is_wav else None,
        audio_size=len(audio_bytes),
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
    )

    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            trust_env=False,
            proxy=cfg.sarvam_http_proxy,
        ) as client:
            resp = await client.post(
                SARVAM_STT_URL,
                headers={"api-subscription-key": cfg.sarvam_api_key},
                files={"file": (filename or "audio.webm", audio_bytes, content_type or "audio/webm")},
                data={
                    "language_code": lang_code,
                    "model": "saaras:v4",
                    "mode": "transcribe",
                    **({"sample_rate": "16000"} if is_wav else {}),
                },
            )
            resp.raise_for_status()
            data = resp.json()
            stt_logger.info(
                "stt_success",
                client_ip=client_ip,
                status_code=resp.status_code,
                duration_ms=round((time.monotonic() - start_time) * 1000, 2),
                response_size=len(str(data)),
                transcript_text=data.get("transcript", ""),
                language_code=data.get("language_code", lang_hint),
            )
            return {
                "text": data.get("transcript", ""),
                "language": data.get("language_code", lang_hint),
                "confidence": data.get("confidence"),
                "provider": "sarvam",
            }
    except HTTPException:
        # Re-raise HTTPException but log it
        stt_logger.error(
            "stt_http_exception",
            client_ip=client_ip,
            error_type="HTTPException",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise
    except httpx.HTTPStatusError as exc:
        stt_logger.error(
            "stt_http_status_error",
            client_ip=client_ip,
            status_code=exc.response.status_code,
            response_text=exc.response.text[:500],
            error=str(exc),
            error_type="httpx.HTTPStatusError",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})
    except httpx.ConnectError as exc:
        stt_logger.error(
            "stt_connect_error",
            client_ip=client_ip,
            error=str(exc),
            error_type="httpx.ConnectError",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_unreachable", "message": str(exc)})
    except httpx.TimeoutException as exc:
        stt_logger.error(
            "stt_timeout",
            client_ip=client_ip,
            error=str(exc),
            error_type="httpx.TimeoutException",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=504, detail={"error": "provider_timeout", "message": str(exc)})
    except Exception as exc:
        stt_logger.error(
            "stt_unexpected_error",
            client_ip=client_ip,
            error=str(exc),
            error_type=type(exc).__name__,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})


async def synthesize_speech(text: str, lang: str, client_ip: str) -> dict[str, Any]:
    """Proxy text to Sarvam TTS with caching. Raises 503 key_not_set when unkeyed."""
    start_time = time.monotonic()
    cfg = load_settings()
    key = _cache_key(text, lang)

    # --- Entry log ---
    tts_logger.info(
        "tts_request_start",
        client_ip=client_ip,
        text=text[:100],
        text_len=len(text),
        lang=lang,
        sarvam_key_present=bool(cfg.sarvam_api_key),
        sarvam_tts_url=SARVAM_TTS_URL,
        cache_key=key,
    )

    # --- Key check ---
    if not cfg.sarvam_api_key:
        tts_logger.error(
            "tts_key_missing",
            client_ip=client_ip,
            error="SARVAM_API_KEY not configured",
            error_type="configuration_error",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=503, detail={"error": "key_not_set"})

    # --- Cache check ---
    if key in _TTS_CACHE:
        tts_logger.info(
            "tts_cache_hit",
            client_ip=client_ip,
            cache_key=key,
            text=text[:50],
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return {**_TTS_CACHE[key], "cached": True}

    tts_logger.info(
        "tts_cache_miss",
        client_ip=client_ip,
        cache_key=key,
        text=text[:50],
        cache_size=len(_TTS_CACHE),
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
    )

    # --- Rate limit check ---
    if not limiter.allow_request(client_ip):
        tts_logger.warning(
            "tts_rate_limit_exceeded",
            client_ip=client_ip,
            error="Rate limit exceeded",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=429, detail={"error": "rate_limit_exceeded"})

    target_lang = {"hi": "hi-IN", "mr": "mr-IN", "en": "en-IN"}.get(lang, "hi-IN")
    payload = {
        "text": text[:500],
        "language_code": target_lang,
        "speaker": "shubh_enhi_ads",
        "model": "bulbul:v4-flash",
        "pace": 1,
        "speech_sample_rate": 24000,
    }

    tts_logger.info(
        "tts_sending_to_sarvam",
        client_ip=client_ip,
        target_lang=target_lang,
        speaker=payload["speaker"],
        model=payload["model"],
        pace=payload["pace"],
        speech_sample_rate=payload["speech_sample_rate"],
        text_len=len(text),
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
    )

    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            trust_env=False,
            proxy=cfg.sarvam_http_proxy,
        ) as client:
            resp = await client.post(
                SARVAM_TTS_URL,
                headers={
                    "api-subscription-key": cfg.sarvam_api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            resp.raise_for_status()
            # Sarvam TTS stream endpoint returns JSON with "audios" field;
            # if response is not JSON (binary stream), treat as provider error
            # and fall back to browser TTS.
            try:
                data = resp.json()
            except ValueError:
                tts_logger.error(
                    "tts_non_json_response",
                    client_ip=client_ip,
                    error="Sarvam TTS returned non-JSON response (binary stream)",
                    error_type="non_json_response",
                    duration_ms=round((time.monotonic() - start_time) * 1000, 2),
                )
                raise HTTPException(status_code=502, detail={"error": "provider_error", "message": "Sarvam TTS returned non-JSON response"})

            audios = data.get("audios") if isinstance(data, dict) else None
            if not isinstance(audios, list) or not audios:
                tts_logger.error(
                    "tts_empty_audio_response",
                    client_ip=client_ip,
                    error="Empty audio response from Sarvam TTS",
                    error_type="empty_response",
                    sarvam_response_keys=list(data.keys()) if data else [],
                    duration_ms=round((time.monotonic() - start_time) * 1000, 2),
                )
                raise ValueError("Empty audio response from Sarvam TTS")

            decoded = [base64.b64decode(item, validate=True) for item in audios]
            if any(not audio.startswith(b"RIFF") or audio[8:12] != b"WAVE" for audio in decoded):
                raise ValueError("invalid WAV")
            result = {
                "audio_base64": audios[0],
                "audios": audios,
                "mime_type": "audio/wav",
                "provider": "sarvam",
                "cached": False,
            }
            if len(_TTS_CACHE) < 256:
                _TTS_CACHE[key] = result

            tts_logger.info(
                "tts_success",
                client_ip=client_ip,
                status_code=resp.status_code,
                duration_ms=round((time.monotonic() - start_time) * 1000, 2),
                response_size=len(str(data)),
                cached=False,
            )
            return result
    except HTTPException:
        tts_logger.error(
            "tts_http_exception",
            client_ip=client_ip,
            error_type="HTTPException",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise
    except httpx.HTTPStatusError as exc:
        tts_logger.error(
            "tts_http_status_error",
            client_ip=client_ip,
            status_code=exc.response.status_code,
            response_text=exc.response.text[:500],
            error=str(exc),
            error_type="httpx.HTTPStatusError",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})
    except httpx.ConnectError as exc:
        tts_logger.error(
            "tts_connect_error",
            client_ip=client_ip,
            error=str(exc),
            error_type="httpx.ConnectError",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_unreachable", "message": str(exc)})
    except httpx.TimeoutException as exc:
        tts_logger.error(
            "tts_timeout",
            client_ip=client_ip,
            error=str(exc),
            error_type="httpx.TimeoutException",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=504, detail={"error": "provider_timeout", "message": str(exc)})
    except ValueError as exc:
        tts_logger.error(
            "tts_value_error",
            client_ip=client_ip,
            error=str(exc),
            error_type="ValueError",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})
    except Exception as exc:
        tts_logger.error(
            "tts_unexpected_error",
            client_ip=client_ip,
            error=str(exc),
            error_type=type(exc).__name__,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise HTTPException(status_code=502, detail={"error": "provider_error", "message": str(exc)})
