# Verification - 29 November 2026

Branch: `build/bol-pay-idea`. The submission commit is published to the public GitHub repository's default `main` branch.

## Passed in this readiness pass

- Backend: 111 tests pass.
- Frontend: 19 tests pass, including multi-result browser speech capture and detected-language follow-up recognition.
- Frontend production build succeeds with Node 22 and Vite 7.3.8.
- `npm ci` completed with zero reported dependency vulnerabilities.
- `docker compose config --quiet` validates the Compose configuration.
- GitHub Actions built the container from a clean checkout with `.env.example`, started it, and verified `/`, `/family`, and keyless `/api/config` (all workflow steps passed: [run 46271552270](https://github.com/yuval728/BolPay/actions/runs/46271552270)).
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

- Local Docker Desktop engine is unavailable on this machine; the required clean keyless build/start was verified on GitHub Actions instead.
- GitHub visibility and default branch: verified public; unauthenticated GitHub API reports `private: false`, and `main` points at the submission commit.
- Demo video: a truthful under-three-minute recording plan is ready at `docs/video_shot_list.md`; the video still needs to be recorded and uploaded to YouTube.
- Live hosting is optional and has not been configured.
- Actual Android microphone behavior, accessibility with older adults, and UPI handoff need device testing. No user-study results are claimed.
- No fresh Sarvam STT audio request was made in this readiness pass. The adapter has mocked contract coverage; a real recording should be verified after deployment if keys are used.

Automated risk results are limited to the fixed 40-case dataset: 24/24 labelled risky cases were flagged and 0/16 legitimate cases were blocked. This is not a real-world accuracy estimate.
