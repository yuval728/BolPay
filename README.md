# Bolo Pay

Voice-first payment safety helper for elders. An elder says "pay X" in Hindi, Marathi or English. Bolo Pay reads it back, checks for scam patterns, warns or blocks if risky, alerts the family in real time, and only then hands off to the user's UPI app. The PIN is never spoken.

---

## One-command start (no keys required)

```bash
git clone https://github.com/yuval728/BolPay.git
cd BolPay
docker compose up
```

Open **http://localhost:8080** — the app is fully functional with no environment variables set.

## Free hosted demo on Render

The repository includes [`render.yaml`](render.yaml) for a free Render web service. In Render, create a **Blueprint** from this public GitHub repository and select the `render.yaml` configuration. It builds the Dockerfile, binds the `PORT` Render provides, and keeps real UPI disabled; no API keys are needed for the demo flows.

Render's free web services sleep after 15 minutes without traffic, so the first visit after inactivity may take about a minute to wake. The demo uses in-memory state, which can reset when the service restarts. Phone microphone access works over Render's HTTPS URL. See [Render's free plan limits](https://render.com/docs/free).

---

## Round 2 submission materials

- Text-based pitch deck: [BoloPay_Pitch_Deck.pdf](BoloPay_Pitch_Deck.pdf)
- Short demo recording plan: [docs/video_shot_list.md](docs/video_shot_list.md)
- Current verification and known limits: [docs/verification.md](docs/verification.md)
- Final external-action checklist: [docs/submission_readiness.md](docs/submission_readiness.md)

The video still needs to be recorded from the working app and uploaded to YouTube as Public or Unlisted.

## Demo mode (no mic, no keys)

The home screen has a **Demo Phrases** panel with pre-filled buttons:

| Phrase | Expected result |
|---|---|
| *Bijli ka bill bhar do* | Allow → readback → simulated receipt |
| *Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo...* | Block → family alert |
| *आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल* | Block → family alert |
| *Suresh ko 8000 bhejo* | Warn → phone-pressure question |
| *Pay my electricity bill* | Allow → readback → simulated receipt |
| Noisy / Low confidence (0.45) | Clarify → Yes / No buttons |

Open **http://localhost:8080/family** in a second tab to watch family alerts appear live.

---

## Optional keyed features

Copy `.env.example` to `.env` and fill in only the keys you have:

```bash
cp .env.example .env
# Edit .env — leave blank any key you don't have
docker compose up
```

| Variable | Effect |
|---|---|
| `SARVAM_API_KEY` | Real Hindi / Marathi STT and TTS via Sarvam AI |
| `SARVAM_HTTP_PROXY` | Optional explicit proxy for Sarvam calls; blank uses a direct connection |
| `LLM_API_KEY` + `LLM_PROVIDER` | Schema-validated NLU extraction (Gemini or OpenAI-compatible) |
| `ENABLE_REAL_UPI` | Defaults to false; explicit opt-in to real UPI handoff |
| `PAYEE_VPAS_JSON` | Exact saved-payee ID → verified VPA mapping; unknown/unconfigured recipients stay simulated |
| `DEMO_UPI_VPA` | Deprecated; never substituted for a requested recipient |
| `DAILY_REQUEST_CAP` | Daily request cap for keyed endpoints (default 200) |

**Missing keys never crash the app.** Each keyed feature shows "key not set" and falls back gracefully to browser speech / rules / simulated receipt.

---

## Running tests

```bash
uv sync
uv run pytest -v -s
```

The backend suite includes risk, parsing, dialogue, HTTP, payment authority, provider contracts, and sensitive-log regression tests. Tests isolate local credentials and mock provider requests.

Frontend checks (Node 20.19+, 22 LTS, or 24+):

```bash
cd web
npm ci
npm test
npm run build
```

Live Sarvam smoke check (uses configured credentials and makes paid requests; never prepares a payment):

```bash
uv run python -m scripts.check_providers
```

Results are written to `docs/provider_smoke_results.json`. Synthetic-audio roundtrips do not establish real-phone microphone quality.

---

## Repo layout

```
Dockerfile          docker-compose.yml  .env.example  .gitignore  pyproject.toml
SPEC.md             README.md
app/
  config.py         mock.py             main.py
  risk/             (risk_rules.json, engine.py)
  nlu/              (numbers.py, parser.py, llm.py)
  dialog/           (models.py, state_machine.py)
  payment/          (upi.py)
  family/           (alerts.py)
  providers/        (rate_limit.py, sarvam.py, llm_client.py)
web/
  src/              (App.tsx, main.tsx, pages/, voice/, types.ts, styles.css)
  dist/             (compiled frontend — built by Docker or npm run build)
tests/
  test_set.json     test_risk.py  test_parser.py  test_dialog.py  test_providers.py
docs/
  HANDOFF.md        user_test_sheet.md  pitch_deck_outline.md  video_shot_list.md
```

---

## Safety properties

- **The LLM never decides money or risk.** The risk engine is purely deterministic.
- **PIN and OTP are never accepted by voice.** Spoken digits matching PIN/OTP patterns are discarded.
- **No secrets in the repo.** `.env` is gitignored; `.env.example` has blank values only.
- **Missing keys never crash the app.** Every keyed endpoint returns a clear "key not set" fallback.

## Local development without Docker

```bash
uv sync --frozen
# .env is loaded locally; existing process environment variables take precedence.
uv run uvicorn app.main:app --host 0.0.0.0 --port 8080
```

In a second terminal, run `cd web && npm ci && npm run dev` for Vite on localhost:5173, or build with `npm run build` before starting FastAPI to serve the frontend at localhost:8080.

Phone microphone capture requires HTTPS (or localhost on the phone itself). A plain HTTP laptop LAN URL is not equivalent to phone localhost. See `docs/phone_verification.md`.

## Payment safety and family review

- Client `context.pending_payment` must be null/absent. Non-null supplied payment state is rejected with HTTP 422.
- Saved-recipient identity is checked on the server, including when the LLM proposes a `payee_known` flag.
- Family review does not create a receipt/link. It returns a fresh server-generated readback; the elder must confirm it.
- Cancelled, replaced, or incomplete blocked payments cannot be revived by an old family approval.
- A UPI link requires `ENABLE_REAL_UPI=true` and a valid `PAYEE_VPAS_JSON` entry for the exact saved recipient. No fallback VPA is used. Keep live handoff disabled until verified on the demo phone.
- This remains an in-memory, shared demo without authenticated household accounts; it is not a production payment service.
