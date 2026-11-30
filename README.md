<div align="center">

# Bolo Pay

### Everyday payments. At your own pace.

**A voice-first payment companion for older adults, with clear readbacks, explainable scam checks, and family support.**

Hindi · Marathi · English

[The problem](#the-problem) · [How it works](#how-it-works) · [Quick start](#quick-start) · [Development](#local-development) · [Configuration](#configuration)

</div>

---

> **“Bijli ka bill bhar do.”**
>
> Paying an electricity bill should begin with something this familiar.

Bolo Pay helps an older adult ask for a payment in their own language, hear the recipient and amount, and confirm the next step. If the request contains suspicious signals, the app explains the concern, warns or blocks its own payment flow, and brings a family member into the conversation.

**Prototype status:** bills and account balances use mock data. Payments are simulated by default. Optional UPI handoff prepares a request for approval inside the user's UPI app; it does not verify that a payment succeeded or a utility bill was settled.

## The problem

An older adult may know exactly what they want to do: pay the electricity bill, check a balance, or send money to someone familiar. The difficulty comes from navigating the steps: finding the right account, reading small text, entering an amount, and deciding whether an unexpected instruction is genuine.

Now add a caller saying, “Pay immediately or your connection will be cut.” A routine task becomes a decision made under pressure. The family member who could help may only learn about it later.

Bolo Pay focuses on that moment **before a payment leaves the app**: understand the request, say the details back, check for warning signs, and give the user time to decide.

## Why this matters now

| Evidence | What it means for Bolo Pay |
|---|---|
| **149 million Indians were aged 60+ in 2022.** UNFPA projects **347 million by 2050**. | Payment experiences need to account for a large and growing older population. These are demographic figures, not a claim about our reachable customer base. [UNFPA, India Ageing Report 2023, p. 2](https://india.unfpa.org/sites/default/files/pub-pdf/2023.10.03_iar_2023_rgb_web_revised__0.pdf) |
| **85.5% of Indian households possessed at least one smartphone** in the January–March 2025 telecom survey. | Household access creates an opportunity for family-assisted adoption. It does not establish that an older person can independently use digital payments. [MoSPI, CMS: Telecom 2025](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2132330) |
| **RBI describes phone scams that use urgency to obtain confidential credentials.** | A payment helper should pay attention to pressure and credential requests as well as the amount. [RBI, BE(A)WARE](https://www.rbi.org.in/commonman/Upload/english/Content/PDFs/English%20BEAWARE.pdf) |

The urgency is practical: people need help while they are making the decision. Our hypothesis is that familiar speech, explicit confirmation, and timely family review can support greater independence. Real-world usability and scam-prevention outcomes still need user testing.

## The solution

### A familiar request, followed by a clear conversation

An illustrative interaction:

```text
User:      “Pay my electricity bill.”
Bolo Pay:  “Your electricity bill is ₹1,240, due in three days.
            Shall I prepare the payment?”
User:      “Yes.”
Bolo Pay:  Prepares a simulated receipt, or a configured UPI handoff.
```

The elder does not need to photograph or upload a bill in this flow. The prototype already has a saved electricity account and sample bill. A real deployment would require account setup and a bill-provider integration to retrieve current dues.

### A suspicious request gets a different response

```text
“Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo
 nahi toh account band ho jayega.”
```

The rules identify a new recipient, a large amount, urgency, and bank impersonation. Together they produce a score of **100**, above the block threshold of **60**. Bolo Pay stops its payment flow, explains the reasons, and creates a family alert.

The app evaluates the user's words and answers to a phone-pressure question. It does not monitor phone calls or stop payments made separately in another app.

## How it works

### 1. Ask in your own words

Tap the microphone and say **“Pay my electricity bill”** in Hindi, Marathi, or English. Example buttons provide the same flow without a microphone.

### 2. Understand the request

Bolo Pay extracts the intent, recipient, and amount. For a saved bill, it uses the account context and mock bill data. If the request is incomplete or unclear, it asks for clarification.

### 3. Check the request before preparing payment

| Decision | What Bolo Pay does next |
|---|---|
| **Allow** — score below 30 | Reads the recipient and amount back and asks for confirmation. |
| **Warn** — score 30–59 | Explains the concern and asks whether someone on the phone is directing the payment. A yes adds pressure risk and leads to a block; a no leads to a separate payment confirmation. |
| **Block** — score 60 or above | Stops its payment flow, explains the reasons, and alerts the family. No receipt or UPI link is prepared. |

### 4. Keep the decision with the user

An explicit confirmation prepares the payment. **Cancel** clears it. Changing the recipient or amount requires a fresh readback and confirmation.

Family review can return an active, complete blocked request for a fresh elder confirmation. Family approval alone does not prepare a payment.

### 5. Show a demo receipt or hand off to UPI

By default, Bolo Pay creates a **clearly labelled simulated receipt**. If real UPI is explicitly enabled and the saved recipient has a configured VPA, it offers an **Open UPI App** button on Android. The user reviews and authorizes the payment inside UPI.

**Opening UPI does not mean the payment succeeded.**

### What the prototype includes

| Capability | Current behavior |
|---|---|
| Multilingual voice | Hindi, Marathi, English, and supported mixed-language requests. Sarvam is optional; browser speech is the keyless fallback. |
| Clear readback | Shows and speaks the recipient and amount before confirmation. |
| Explainable checks | Seven data-driven signals determine whether to allow, warn, or block. |
| Family circle | Live alerts, risk reasons, and family review. Review triggers a fresh elder confirmation, not a payment. |
| Accessible controls | Large microphone, visible conversation, Yes/No buttons, and explicit cancellation. |
| Usable without a microphone | Example phrases exercise the same backend flow. |
| Payment preparation | Simulated receipts by default. Real handoff requires explicit opt-in and the exact saved recipient's configured VPA. |

### The safety boundary

The backend owns pending-payment and confirmation state. A changed or cancelled request cannot reuse an old confirmation, and the browser cannot supply its own approved payment state.

The optional LLM helps extract intent and entities. **Deterministic rules decide risk and the conversation controls payment preparation.** The user authorizes any real payment inside UPI. Bolo Pay never requests a spoken PIN or OTP and rejects detected credential patterns.

## Quick start

### With Docker

Requires Docker with Compose. Initial builds need internet access to download dependencies.

```bash
git clone https://github.com/yuval728/BolPay.git
cd BolPay
docker compose up --build
```

No `.env` file or paid API keys are required.

- **Voice companion:** http://localhost:8080
- **Family circle:** http://localhost:8080/family
- **API documentation:** http://localhost:8080/docs

### Try the complete demo

Open the family screen in a second tab, then choose an example on the home screen:

| Example | Expected flow |
|---|---|
| `Bijli ka bill bhar do` | Readback, confirmation, simulated receipt. |
| `Pay my electricity bill` | The same bill flow in English. |
| Hindi bank/KYC scam example | Block, spoken explanation, family alert. |
| `आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल` | Marathi scam block and family alert. |
| `Suresh ko 8000 bhejo` | Warning, phone-pressure question, then rescore or second confirmation. |
| Low-confidence example | Clarify what was heard before proceeding to payment readback. |

Say **cancel** to clear a pending payment. At the phone-pressure question, a plain **no** means nobody is pressuring you; use **cancel** to stop the payment itself.

## Local development

Requirements: **Python 3.11+**, [uv](https://docs.astral.sh/uv/), and **Node.js 20.19+, 22 LTS, or 24+**.

**Terminal 1 — backend, from the repository root:**

```bash
uv sync --frozen
uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

**Terminal 2 — frontend:**

```bash
cd web
npm ci
npm run dev
```

Open **http://localhost:5173**. Vite forwards `/api` requests to the backend on port 8080.

For a local production build, run `npm run build` inside `web/`, then start FastAPI from the repository root. It serves the built frontend at port 8080.

**Phone microphone access:** use HTTPS, or localhost on the phone itself. A phone opening an ordinary HTTP URL on your laptop's LAN address may not receive microphone access. Browser speech and available voices also vary by device. Example phrases remain available when voice cannot start.

## Configuration

```bash
cp .env.example .env
```

Edit `.env` locally. It is Git-ignored. Local startup loads it without overriding existing process environment variables; Compose forwards the configured optional values.

| Variable | Purpose |
|---|---|
| `SARVAM_API_KEY` | Enables Sarvam speech recognition and synthesis through backend proxies. |
| `SARVAM_HTTP_PROXY` | Optional explicit outbound proxy for Sarvam. Blank uses a direct connection. |
| `LLM_API_KEY` | Enables optional schema-validated extraction. |
| `LLM_PROVIDER` | `gemini` or `openai`; defaults to `gemini`. |
| `LLM_MODEL` | Overrides the provider's configured default model. |
| `DAILY_REQUEST_CAP` | Keyed-provider request cap; defaults to `200`. |
| `ENABLE_REAL_UPI` | Explicit real-handoff opt-in. Defaults to `false`. |
| `PAYEE_VPAS_JSON` | Exact saved-recipient ID to verified VPA mapping. Unknown or unconfigured recipients stay simulated. |
| `DEMO_UPI_VPA` | Deprecated compatibility value. Never used as a fallback recipient. |
| `PORT` | Runtime port. Local Compose uses `8080`; hosted Docker startup respects the supplied port. |

A VPA is an address such as `recipient@bank`, not an entire `upi://pay?...` URL. Never relabel a personal demo address as an electricity provider. A handoff link does not confirm payment or utility settlement.

Keep keys on the backend. Leave real UPI disabled while testing the default demo.

## Dependencies and resilience

| Dependency | If unavailable or too costly |
|---|---|
| Sarvam STT/TTS | Fall back to browser speech, visible text, and on-screen controls. Cache repeated speech and limit provider requests. |
| Optional LLM | Fall back to the rule parser on provider errors or invalid output. |
| Browser speech | Use example phrases and confirmation buttons when unsupported or denied. Keyless does not mean offline. |
| UPI app or recipient address | Keep unconfigured recipients simulated. Desktop uses a simulated receipt rather than opening a payment app. |
| Backend hosting | Stop progression when the API cannot respond. Sessions and alerts currently live in memory. |

### Hosting on Render

[`render.yaml`](render.yaml) defines a Docker web service with real UPI disabled. Create a Render Blueprint from this repository to use it. Configure optional credentials in the hosting environment.

Render's free service can sleep after 15 minutes without traffic, with startup taking about a minute on the next request. Restarting this app resets its in-memory sessions and alerts. See [Render's current free-service limits](https://render.com/docs/free).

## Validation

```bash
# Backend tests, from the repository root
uv run pytest -q

# Frontend tests and production build
cd web
npm ci
npm test
npm run build
```

The fixed risk dataset contains **40 labelled utterances**. Recorded results flag **24/24 risky cases**, with **0/16 legitimate cases falsely blocked or warned**. These results describe a small, known dataset, not a real-world scam detection rate.

Regression coverage includes cancellation, stale confirmations, family review, recipient routing, provider errors, and frontend voice handling. The [keyless-container workflow](.github/workflows/keyless-container.yml) checks Docker startup and application routes without provider keys.

For an opt-in live provider smoke check:

```bash
uv run python -m scripts.check_providers
```

This uses configured credentials, can incur provider charges, and never prepares a payment. Recorded Sarvam checks synthesized and retranscribed one bill request in each supported language. Synthetic speech does not replace real-phone testing.

## Project structure

```text
app/
  dialog/       Server-owned conversation, confirmation, and cancellation
  nlu/          Rule parser, number/payee extraction, optional LLM
  risk/         Deterministic engine and configurable signal weights
  payment/      Simulated receipts and recipient-specific UPI links
  family/       Alerts, family review, and live event stream
  providers/    Speech/LLM adapters and request limiting
  main.py       FastAPI routes and built-frontend serving
web/
  src/          React screens, voice hooks, translations, and styling
  public/       Static assets
  dist/         Generated production frontend
tests/         Backend regression tests and labelled utterances
scripts/       Provider checks and development helpers
docs/          Product specifications and engineering notes
Dockerfile      Frontend build and Python runtime
render.yaml     Optional hosted deployment configuration
```

See [the product specification](docs/SPEC.md) for the detailed API and dialogue contract.

## What comes next

The next step is a supervised pilot with older adults and their families, starting with Hindi- and Marathi-speaking households. We plan to recruit through housing societies, senior groups, and family introductions, then measure unaided task completion and use at the next bill cycle.

Before a public pilot, the product needs authenticated household access, durable storage, actual-phone accessibility checks, and a verified bill-fetching and settlement integration. The current app is a shared prototype. It does not claim production banking access, real bill retrieval, always-on wake words, or proven fraud prevention.

**The goal is simple: help someone handle an everyday payment with more understanding and less dependence.**
