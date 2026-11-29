# Verification - 29 November 2026

Branch: `build/bol-pay-idea`. Local submission changes still need to be pushed to GitHub.

## Passed in this readiness pass

- Backend: 111 tests pass.
- Frontend: 19 tests pass, including multi-result browser speech capture and detected-language follow-up recognition.
- Frontend production build succeeds with Node 22 and Vite 7.3.8.
- `npm ci` completed with zero reported dependency vulnerabilities.
- `docker compose config --quiet` validates the Compose configuration.
- Keyless local server returns `/` and `/api/config`; config reports browser speech, rule-based parsing, and no provider keys. `/api/mock` also responds.
- Pitch deck generation succeeds. PDF text extraction finds seven pages, all required sections, and no unresolved citation or user-test placeholders.
- Source tree contains more than 3,000 lines of application and frontend code, above the 300-line requirement.

## Product and safety behavior

- Keyless mode uses browser speech when supported, demo phrases, and on-screen Yes/No controls. Speech support depends on the browser and device.
- Optional Sarvam requests use direct HTTPS by default; an explicit `SARVAM_HTTP_PROXY` can be configured when a real outbound proxy is required.
- Optional LLM extraction falls back to deterministic parsing and risk rules.
- Payment confirmation is server-owned; client-supplied pending payment state is rejected. A changed or cancelled request cannot reuse an old confirmation.
- Family review does not create a receipt or payment handoff; the elder must confirm the fresh readback.
- UPI handoff is disabled by default. Demo receipts are simulated, and bill retrieval/settlement are mocked.
- Sensitive utterances, model output, entities, and provider credentials are redacted from logs.

## Still outstanding

- Docker image build/start: Docker Desktop's engine is stopped on this machine. Compose syntax passes, but a container build could not be verified.
- GitHub visibility: the repository URL returns 404 to an unauthenticated public API request; it is not confirmed publicly accessible. No GitHub CLI or authenticated GitHub session is available here to change visibility or push.
- Demo video: a truthful under-three-minute recording plan is ready at `docs/video_shot_list.md`; the video still needs to be recorded and uploaded to YouTube.
- Live hosting is optional and has not been configured.
- Actual Android microphone behavior, accessibility with older adults, and UPI handoff need device testing. No user-study results are claimed.
- No fresh Sarvam STT audio request was made in this readiness pass. The adapter has mocked contract coverage; a real recording should be verified after deployment if keys are used.

Automated risk results are limited to the fixed 40-case dataset: 24/24 labelled risky cases were flagged and 0/16 legitimate cases were blocked. This is not a real-world accuracy estimate.
