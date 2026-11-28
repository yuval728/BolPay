# Bolo Pay — Handoff Document

**Last Updated:** Phase 6 (Docker, README, hackathon deliverables — complete)  
**Branch:** `main`

---

## Current Status

| Phase | Scope | Status |
|---|---|---|
| Phase 1 | Spec alignment, `tests/test_set.json`, `pyproject.toml`, `app/config.py`, `app/mock.py` | **Done** |
| Phase 2 | Deterministic risk engine (`app/risk/`) & rule-based NLU (`app/nlu/`) + `tests/test_risk.py`, `tests/test_parser.py` | **Done** |
| Phase 3 | Dialog state machine (`app/dialog/`), UPI/simulated payment (`app/payment/`), SSE family alerts (`app/family/`) + `tests/test_dialog.py` | **Done** |
| Phase 4 | Keyed Sarvam STT/TTS, Gemini/OpenAI LLM extraction, rate limiting (`app/providers/`) + `tests/test_providers.py` | **Done** |
| Phase 5 | React + TypeScript + Vite frontend (`web/`) served via `web/dist` | **Done** |
| Phase 6 | Docker (`Dockerfile`, `docker-compose.yml`), `README.md`, hackathon deliverables (`docs/`) | **Done** |

---

## Completed Through Phase 6

- **Keyed Providers (`app/providers/`, `app/nlu/llm.py`):**
  - `app/providers/sarvam.py`: Proxies `POST /api/stt` and `POST /api/tts` with in-memory TTS phrase cache; returns `503 {"error": "key_not_set"}` when `SARVAM_API_KEY` is unset.
  - `app/providers/llm_client.py` & `app/nlu/llm.py`: Supports Gemini and OpenAI-compatible extraction with strict Pydantic schema validation and silent fallback to the deterministic rule parser.
  - `app/providers/rate_limit.py`: Per-IP sliding window + `DAILY_REQUEST_CAP` protection.

- **Frontend (`web/`):**
  - React 18 + TypeScript + Vite, zero external CDNs.
  - `useVoicePipeline.ts`: Web Speech API STT/TTS with Sarvam proxy fallback, 8s silence, `< 0.6` confidence handling, TTS cache, mic-interrupt, latency tracking.
  - `ElderPage.tsx`: Mobile-first UI, demo phrase panel, Yes/No fallback buttons, risk banners, simulated receipt / UPI handoff card, collapsible debug drawer.
  - `FamilyPage.tsx`: Live SSE `/api/family/stream` alert cards with polling fallback and empty state.
  - Served from `web/dist/` via FastAPI static files at `/` and `/family`.

- **Docker (`Dockerfile`, `docker-compose.yml`):**
  - Single container, `http://localhost:8080`, zero env vars required.
  - `docker compose up` starts cleanly from a fresh clone with no `.env` file.

- **Tests:** All 11 tests pass across 5 test files (risk engine 40 cases, parser, dialog flow, providers).

---

## Completed Through Phase 4

- **Keyed Providers (`app/providers/`, `app/nlu/llm.py`):**
  - [app/providers/sarvam.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/providers/sarvam.py): Proxies `POST /api/stt` and `POST /api/tts` with an in-memory TTS phrase cache; returns `503 {"error": "key_not_set"}` when `SARVAM_API_KEY` is unset.
  - [app/providers/llm_client.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/providers/llm_client.py) & [app/nlu/llm.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/nlu/llm.py): Supports Gemini and OpenAI-compatible extraction with strict Pydantic schema validation and silent fallback to the deterministic rule parser.
  - [app/providers/rate_limit.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/providers/rate_limit.py): Per-IP sliding window + `DAILY_REQUEST_CAP` protection.

---

## How to Run & Verify Current State

```bash
uv sync
uv run pytest -v -s
```

---

## Next Steps (Phase 5)

1. Scaffold React + TypeScript + Vite in `web/` (zero external CDNs).
2. Implement `web/src/voice/useVoicePipeline.ts` (Sarvam proxy -> Web Speech API / `speechSynthesis` fallback, 8s silence, `< 0.6` confidence, TTS cache, mic interrupt, latency tracking).
3. Build `ElderPage.tsx` (`/`), `FamilyPage.tsx` (`/family`), demo phrase panel, collapsible debug drawer, simulated receipt / UPI handoff card.
4. Serve `web/dist/` from `app/main.py` and verify `npm run build` + UI routes.
