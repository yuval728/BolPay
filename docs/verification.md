# Verification — 29 November 2026

Branch: `build/bol-pay-idea`. Changes are local until committed.

## Passed

- Backend: 111 tests, including 40 risk dataset cases and payment authority, family-review, cancellation, recipient routing, amount validation, provider timeout/quota/response, and log redaction regressions.
- Risk dataset: 24/24 warn/block cases caught; 0/16 false blocks; 0/16 false warnings. This small fixed dataset is not a real-world accuracy estimate.
- Frontend: 17 automated DOM/hook tests covering browser transcripts, Sarvam recording/upload, permission denial, STT/TTS fallback, chunk playback, interrupted and late audio, callback updates, family review, API failure, silence, and desktop simulation.
- React/TypeScript production build succeeds with Node 20.19.1 and Vite 7.3.8.
- Patched frontend dependency lockfile installation reports zero audit vulnerabilities.
- Real localhost server startup succeeds; `/` and `/family` each return HTTP 200.
- Built frontend `/`, `/family`, API config/mock, and referenced JS/CSS assets return 200 through FastAPI HTTP tests.
- Live Sarvam: synthesized and retranscribed a Hindi, Marathi, and English bill request successfully. See `provider_smoke_results.json`. These are synthetic-audio roundtrips, not actual-phone tests.
- Local `.env` created with configured Sarvam credentials, ignored by Git; no credentials found in changed/new source files. Real UPI remains disabled.

## Fixed behavior

- Non-null browser-supplied pending payment state returns 422.
- Server-owned saved-recipient lookup replaces model-provided trust flags. LLM cannot turn unrelated speech into a confirmation or override details already parsed by rules.
- Family review creates no payment. It returns a fresh readback; elder confirmation is required. Stale/incomplete requests cannot be revived; duplicate reviews do not create receipts.
- UPI uses only the exact saved recipient's explicitly configured address and an explicit enable flag. The legacy demo VPA is never substituted. Unknown or unconfigured recipients stay simulated.
- Frontend microphone transcripts reach the turn API; keyed input records encoded audio and calls Sarvam STT. Playback supports all returned chunks and cancels late audio/callbacks on interruption.
- Sarvam payloads match the current documented REST contract; failures fall back without exposing provider errors or credentials.
- Docker installs locked Python dependencies including structlog/dotenv; Compose passes optional settings without requiring a .env file.
- Sensitive utterances/model outputs/entities and credentials are redacted from logs.

## Still unverified

- Live LLM: no LLM key configured. Gemini and OpenAI adapters are covered with HTTP mocks; no live inference is claimed.
- Actual Android microphone, noisy speech, voice availability, UPI acceptance, and utility settlement: require the demo phone. Follow `phone_verification.md`.
- Docker build/start: Docker is not installed on this machine. Teammate must run a fresh keyless image.
- Visual browser smoke: browser automation host was unavailable and native Chrome automation timed out; no visual/browser-device verification is claimed.

The family screen remains a shared in-memory demo without authenticated households. Real bill fetching/settlement remains mocked. No real payment was initiated or authorized during these checks.
