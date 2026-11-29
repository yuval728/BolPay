# Bolo Pay - Handoff

Updated 29 November 2026. Branch: `build/bol-pay-idea`.

The React/FastAPI prototype includes a deterministic risk engine, server-owned confirmation/cancellation, family alerts, and keyless demo flows. See [verification.md](verification.md) for current checks and limits.

## Current verification

- 111 backend tests pass; 19 frontend tests pass.
- Frontend production build passes.
- Keyless runtime returns browser speech/rule modes and serves the mock data endpoint.
- Compose configuration validates. Docker image build/start remains unverified because Docker Desktop's engine is stopped.
- No fresh live Sarvam STT audio request or live LLM request was made in this readiness pass.
- Public GitHub access, YouTube video upload, actual-phone voice/UPI, and user-study results remain outstanding.

## Run locally

```bash
uv sync --frozen
uv run pytest -q
cd web
npm ci
npm test
npm run build
cd ..
uv run uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Use Node 20.19+, 22 LTS, or 24+. `.env` is optional and must not be committed. Without a `.env` file, the app starts with keys absent and enables the browser/rule fallbacks.

## Important safety behavior

- Client-supplied pending-payment state is rejected. The backend owns payment confirmation state.
- Family review returns a fresh readback and never creates a payment. The elder must confirm it.
- `ENABLE_REAL_UPI` defaults false. `PAYEE_VPAS_JSON` only maps exact saved IDs to configured recipients. `DEMO_UPI_VPA` is deprecated and never used as a recipient fallback.
- A UPI link is an app handoff, not utility settlement verification. The desktop demo uses simulated receipts.

## Submission items still requiring external action

1. Make the GitHub repository public and push the local submission commit.
2. Start Docker Desktop and verify `docker compose up --build` from a clean checkout without `.env`.
3. Record the plan in `video_shot_list.md` and upload the video as Public or Unlisted.
4. Run supervised phone/user checks if claiming those results.
