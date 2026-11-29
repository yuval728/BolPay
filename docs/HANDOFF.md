# Bolo Pay — Handoff

Updated 29 November 2026. Current branch: `build/bol-pay-idea`.

The core React/FastAPI demo, voice integration, deterministic risk engine, confirmation/cancellation, family alerts, and safety fixes are implemented. See [verification.md](verification.md) for exact evidence, checks, and limitations.

## Current verification

- 111 backend tests pass; 40/40 fixed risk cases pass.
- 17 frontend regression tests pass; production build passes.
- Live Sarvam TTS → STT roundtrips pass for Hindi, Marathi, and English.
- Live LLM, actual-phone voice/UPI, visual browser validation, and Docker startup remain unverified here.

## Run locally

```bash
uv sync --frozen
uv run pytest -q
cd web
npm ci
npm test
npm run build
cd ..
uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

Use Node 20.19+, 22 LTS, or 24+. .env is loaded locally without overriding process environment values. Do not commit it.

## Important API/safety changes

- context.pending_payment must be null/absent; injected state returns 422.
- Family review produces confirmation_turn, not a ready payment. Frontend renders the server readback and awaits elder confirmation. Old/cancelled requests cannot be revived.
- ENABLE_REAL_UPI defaults false. PAYEE_VPAS_JSON maps exact saved IDs to verified VPAs. DEMO_UPI_VPA is deprecated and never used as a recipient fallback.
- Real Android UPI handoff is not utility settlement verification. Desktop uses simulated receipts.

## Next verification work

1. Configure LLM_API_KEY and the provider/model, then run the live provider smoke script.
2. Teammate: fresh clone without .env, docker compose up --build, verify keyless demos; then test optional key passthrough.
3. Run docs/phone_verification.md on the actual demo phone, log tester results, and finish video/deck evidence.
