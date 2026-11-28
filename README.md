# Bolo Pay

Voice-first payment safety helper for elders. An elder says "pay X" in Hindi, Marathi or English. Bolo Pay reads it back, checks for scam patterns, warns or blocks if risky, alerts the family in real time, and only then hands off to the user's UPI app. The PIN is never spoken.

---

## One-command start (no keys required)

```bash
git clone <repo-url>
cd bolo-pay
docker compose up
```

Open **http://localhost:8080** — the app is fully functional with no environment variables set.

---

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
| `LLM_API_KEY` + `LLM_PROVIDER` | Schema-validated NLU extraction (Gemini or OpenAI-compatible) |
| `DEMO_UPI_VPA` | Opens a `upi://pay` deep link on Android |
| `DAILY_REQUEST_CAP` | Daily request cap for keyed endpoints (default 200) |

**Missing keys never crash the app.** Each keyed feature shows "key not set" and falls back gracefully to browser speech / rules / simulated receipt.

---

## Running tests

```bash
uv sync
uv run pytest -v -s
```

Expected output:
- **11/11 tests pass** across 5 test files:
  - **Risk engine**: 40/40 cases pass — scam-catch 100 %, false-block 0 %, false-warn 0 %
  - **Parser**: 4 tests pass (number parsing, fuzzy payee match, PIN/OTP detection, intent/amount)
  - **Dialog flow**: 4 tests pass (legit bill flow, scam block + family alert, warn phone-pressure flow, OTP reject + low confidence)
  - **Providers**: 2 tests pass (Sarvam 503 when key missing, LLM invalid JSON fallback)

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
