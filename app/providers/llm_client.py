"""Async LLM client supporting Gemini and OpenAI-compatible endpoints."""

from __future__ import annotations

import httpx
import structlog
import time

from app.config import load_settings
from app.logging import nlu_logger

llm_logger = structlog.get_logger("bolo_pay.llm_client")


async def call_llm_json(prompt: str) -> str | None:
    """Call configured LLM provider with a strict short timeout; return raw text or None."""
    start_time = time.monotonic()
    cfg = load_settings()
    llm_logger.info(
        "llm_call_start",
        llm_provider=cfg.llm_provider,
        llm_model=cfg.llm_model,
        llm_key_present=bool(cfg.llm_api_key),
        prompt_len=len(prompt),
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
    )
    if not cfg.llm_api_key:
        llm_logger.warning(
            "llm_key_missing",
            error="LLM_API_KEY not configured",
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return None

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            if cfg.llm_provider == "openai":
                model = cfg.llm_model or "gpt-4o-mini"
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {cfg.llm_api_key}"},
                    json={
                        "model": model,
                        "response_format": {"type": "json_object"},
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0,
                    },
                )
                resp.raise_for_status()
                result = resp.json()["choices"][0]["message"]["content"]
            elif cfg.llm_provider == "gemini":
                # Default: Gemini REST API
                model = cfg.llm_model or "gemini-3.5-flash-lite"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                resp = await client.post(
                    url,
                    headers={"x-goog-api-key": cfg.llm_api_key},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
                    },
                )
                resp.raise_for_status()
                result = resp.json()["candidates"][0]["content"]["parts"][0]["text"]

            else:
                return None

            llm_logger.info(
                "llm_call_success",
                llm_provider=cfg.llm_provider,
                llm_model=model,
                duration_ms=round((time.monotonic() - start_time) * 1000, 2),
                response_len=len(result),
            )
            return result
    except httpx.HTTPStatusError as exc:
        llm_logger.error(
            "llm_http_status_error",
            llm_provider=cfg.llm_provider,
            status_code=exc.response.status_code,
            response_text=exc.response.text[:500],
            error=str(exc),
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return None
    except httpx.ConnectError as exc:
        llm_logger.error(
            "llm_connect_error",
            llm_provider=cfg.llm_provider,
            error=str(exc),
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return None
    except httpx.TimeoutException as exc:
        llm_logger.error(
            "llm_timeout",
            llm_provider=cfg.llm_provider,
            error=str(exc),
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return None
    except Exception as exc:
        llm_logger.error(
            "llm_unexpected_error",
            llm_provider=cfg.llm_provider,
            error=str(exc),
            error_type=type(exc).__name__,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return None