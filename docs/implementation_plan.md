# Bolo Pay — Phased Implementation Plan

## Goal Description

Build **Bolo Pay**, a voice-first, mobile-friendly payment safety helper for elders supporting Hindi, Marathi, and English (including code-mixed utterances). Rather than a single big-bang change, implementation is structured into **6 incremental phases**, each with a clear verification gate and an update to [`docs/HANDOFF.md`](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md) so anyone can pick up the project seamlessly at any point.

---

## User Review Required

> [!IMPORTANT]
> **Phased Delivery & Handoff Protocol:**
> - After each phase completes and passes its verification gate, **`docs/HANDOFF.md`** will be updated with: completed files, current API/test status, known limitations, and exact next-phase instructions.
> - We will pause or proceed cleanly phase-by-phase so any spec or priority change can be absorbed without rework.

---

## Proposed Changes (By Phase)

### Phase 1: Spec Alignment, Project Skeleton & Test Dataset
- **[MODIFY] [SPEC.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/SPEC.md)**: Reconcile with `idea.md` (true median ₹1,050 / 3× = ₹3,150, backend-authoritative session state, `payment.mode` distinguishing `"simulated"` vs `"upi_handoff"`, React + TypeScript `web/` served from `web/dist`, `tests/test_set.json` path).
- **[NEW] [tests/test_set.json](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/tests/test_set.json)** & **[DELETE] [test_set.json](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/test_set.json)**: Move dataset into `tests/` and set `mock.median_history = 1050`.
- **[NEW] [requirements.txt](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/requirements.txt)**: `fastapi`, `uvicorn[standard]`, `pydantic`, `httpx`, `pytest`.
- **[NEW] [app/config.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/config.py)**: Optional env vars (`SARVAM_API_KEY`, `LLM_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, `DEMO_UPI_VPA`, `DAILY_REQUEST_CAP`, `PORT`) + boolean-only `get_public_config()`.
- **[NEW] [app/mock.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/mock.py)**: Hardcoded balance (`12450`), saved payees (`Ramesh`, `Electricity`, `Gas`, `Mobile` with separate `account_id` and `vpa: None`), bills, history (`median = 1050`), and family contact.
- **[NEW] [app/main.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/main.py)**: Initial FastAPI skeleton with `/api/config` and `/api/mock`.
- **[NEW] [docs/HANDOFF.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md)**: Initial handoff state after Phase 1.
- **Gate:** `GET /api/config` and `GET /api/mock` return valid schema-correct JSON.

---

### Phase 2: Deterministic Risk Engine & Rule-Based NLU (Test-Driven)
- **[NEW] [app/risk/risk_rules.json](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/risk/risk_rules.json)**: 7 signals (`new_payee`, `urgency`, `large_amount`, `otp_remote`, `refund_trick`, `third_party_pressure`, `impersonation`), weights, thresholds (`allow < 30`, `warn 30–59`, `block >= 60`), and normalized keyword lists (`hi`, `mr`, `en`).
- **[NEW] [app/risk/engine.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/risk/engine.py)**: Text normalizer (lowercase, Devanagari `०–९` -> `0–9`, strip punctuation), deterministic scorer, and plain-language reason generator (`hi`, `mr`, `en`).
- **[NEW] [app/nlu/numbers.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/nlu/numbers.py)**: Number parser for ASCII/Devanagari digits and Hindi/Marathi/English number words.
- **[NEW] [app/nlu/parser.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/nlu/parser.py)**: Rule parser for intent, `bill_type`, fuzzy payee matching, unknown payee extraction, language detection, and PIN/OTP digit detection.
- **[NEW] [tests/test_risk.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/tests/test_risk.py)** & **[NEW] [tests/test_parser.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/tests/test_parser.py)**: Runs all 40 cases in `tests/test_set.json` and prints scam-catch rate, warning rate, false-block rate, and per-language breakdown.
- **[MODIFY] [docs/HANDOFF.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md)**: Record Phase 2 completion and exact test metrics.
- **Gate:** `pytest tests/test_risk.py tests/test_parser.py -v -s` passes 100%.

---

### Phase 3: Dialog State Machine, Payment & Family Alerts
- **[NEW] [app/dialog/models.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/dialog/models.py)**: Pydantic schemas for `/api/turn`, `PaymentInfo`, `RiskInfo`, `ReplyInfo`.
- **[NEW] [app/dialog/state_machine.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/dialog/state_machine.py)**: Backend-authoritative session state (`IDLE`, `READBACK`, `WARN_SPEAK`, `SECOND_CONFIRM`, `CLARIFY`, `HANDOFF`, `DONE`, `BLOCK_SPEAK`, `CANCEL`), phone-pressure follow-up, PIN/OTP discard warning, low-confidence clarify, detail-change reset, and idempotent confirmation.
- **[NEW] [app/payment/upi.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/payment/upi.py)**: Builds `upi://pay?...` only if `DEMO_UPI_VPA` is set; otherwise simulated receipt (`verified: false`).
- **[NEW] [app/family/alerts.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/family/alerts.py)**: In-memory alert store + `asyncio.Queue` SSE fan-out.
- **[MODIFY] [app/main.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/main.py)**: Wire `/api/turn`, `/api/payment/simulate`, `/api/family/alerts`, `/api/family/stream`.
- **[NEW] [tests/test_dialog.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/tests/test_dialog.py)**: End-to-end tests for all 3 demo scenarios, warn -> phone-pressure flow, cancel/reset, idempotency, and PIN/OTP guard.
- **[MODIFY] [docs/HANDOFF.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md)**: Record Phase 3 completion.
- **Gate:** `pytest -v -s` passes 100%.

---

### Phase 4: Keyed Providers (Sarvam STT/TTS, LLM Extraction & Rate Limiting)
- **[NEW] [app/providers/rate_limit.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/providers/rate_limit.py)**: Per-IP rate limit and `DAILY_REQUEST_CAP` tracker.
- **[NEW] [app/providers/sarvam.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/providers/sarvam.py)**: Sarvam STT/TTS proxy with fixed-phrase TTS cache; returns `503 {"error": "key_not_set"}` when unkeyed.
- **[NEW] [app/providers/llm_client.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/providers/llm_client.py)** & **[NEW] [app/nlu/llm.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/nlu/llm.py)**: Gemini & OpenAI-compatible extractor with strict Pydantic validation and silent fallback to rule parser.
- **[MODIFY] [app/main.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/main.py)** & **[MODIFY] [app/dialog/state_machine.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/dialog/state_machine.py)**: Wire `/api/stt`, `/api/tts`, and optional LLM extraction.
- **[NEW] [tests/test_providers.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/tests/test_providers.py)**: Verify `503 key_not_set`, rate-limit fallback, and silent LLM fallback on invalid JSON/timeout.
- **[MODIFY] [docs/HANDOFF.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md)**: Record Phase 4 completion.
- **Gate:** `pytest -v -s` passes 100%.

---

### Phase 5: React + TypeScript Frontend (`web/`)
- **[NEW] [web/package.json](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/web/package.json)** & **[NEW] [web/vite.config.ts](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/web/vite.config.ts)**: React 18 + TypeScript + Vite config (no external CDNs).
- **[NEW] [web/src/voice/useVoicePipeline.ts](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/web/src/voice/useVoicePipeline.ts)**: Sarvam STT/TTS with automatic Web Speech API / `speechSynthesis` fallback, 8s silence handling, `< 0.6` confidence handling, TTS phrase cache, mic-interrupt, and latency measurement.
- **[NEW] [web/src/pages/ElderPage.tsx](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/web/src/pages/ElderPage.tsx)**: Mobile-first (`>= 360px`), `>= 120px` mic button, `>= 22px` font, "Basic voice mode" badge, Yes/No fallback buttons, risk banner, demo phrase panel, simulated receipt / UPI handoff card, collapsible debug drawer.
- **[NEW] [web/src/pages/FamilyPage.tsx](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/web/src/pages/FamilyPage.tsx)**: Live SSE `/api/family/stream` alert cards with polling fallback and empty state.
- **[MODIFY] [app/main.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/main.py)**: Serve `web/dist/` static assets and SPA routes `/` and `/family`.
- **[MODIFY] [docs/HANDOFF.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md)**: Record Phase 5 completion.
- **Gate:** `cd web && npm run build` succeeds cleanly; UI loads and runs demo flows on `/` and `/family`.

---

### Phase 6: Docker Packaging, README & Hackathon Deliverables
- **[NEW] [Dockerfile](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/Dockerfile)** & **[NEW] [docker-compose.yml](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docker-compose.yml)**: Single-container build serving `http://localhost:8080` with zero env vars.
- **[NEW] [.env.example](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/.env.example)** & **[MODIFY] [README.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/README.md)**: Blank env template and one-command start + demo-mode guide.
- **[NEW] [docs/user_test_sheet.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/user_test_sheet.md)**, **[NEW] [docs/pitch_deck_outline.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/pitch_deck_outline.md)**, **[NEW] [docs/video_shot_list.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/video_shot_list.md)**.
- **[MODIFY] [docs/HANDOFF.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/docs/HANDOFF.md)**: Final submission-ready handoff summary.
- **Gate:** `docker compose up --build` starts cleanly with no `.env` and passes all 3 demo scenarios + keyless checks.

---

## Verification Plan

### Automated Tests
- Run `pytest -v -s` after Phases 2, 3, 4, and 6.
- Run `cd web && npm run build` after Phase 5.

### Manual & Docker Verification
- Run `docker compose up --build -d` and probe `http://localhost:8080/`, `/family`, `/api/config`, `/api/turn`, and `/api/stt`.
- Verify 360px mobile viewport, demo-phrase flow, Yes/No fallback, debug drawer, and live `/family` SSE updates.
