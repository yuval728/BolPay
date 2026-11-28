"""Async LLM client supporting Gemini and OpenAI-compatible endpoints."""

from __future__ import annotations

import httpx

from app.config import load_settings


async def call_llm_json(prompt: str) -> str | None:
    """Call configured LLM provider with a strict short timeout; return raw text or None."""
    cfg = load_settings()
    if not cfg.llm_api_key:
        return None

    try:
        async with httpx.AsyncClient(timeout=1.4) as client:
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
                return resp.json()["choices"][0]["message"]["content"]

            # Default: Gemini REST API
            model = cfg.llm_model or "gemini-2.0-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={cfg.llm_api_key}"
            resp = await client.post(
                url,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
                },
            )
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None
