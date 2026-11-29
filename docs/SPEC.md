# Bolo Pay: SPEC (source of truth for all builders and AI coding tools)

If code and this file disagree, fix one of them the same day. Tools must follow this file, not invent new behavior.

## 1. Goal

Voice-first payment helper for elders. Hero flow: the elder says "pay X" in Hindi, Marathi or English. The app reads it back, scores it for scam risk, warns or blocks if risky, alerts family, and otherwise hands off to the user's UPI app. All money is simulated unless real UPI is explicitly enabled and the exact saved recipient has a configured, verified VPA.

## 2. Non-negotiables (submission gates)

1. `docker compose up` starts the app with **no keys**; main screen at `http://localhost:8080`.
2. Missing keys never crash the app; show "key not set" and fall back to keyless mode.
3. Demo-phrase buttons run the full flow with no mic.
4. No secrets in the repo. `.env.example` has blank values.
5. 300+ lines of original code, public repo.
6. The LLM **never** decides money. The risk engine is deterministic.
7. PIN or OTP is never accepted by voice.

## 3. Modes

| | Keyless (default) | Keyed (optional env vars) |
|---|---|---|
| STT | Browser Web Speech API (`hi-IN`, `mr-IN`, `en-IN`) | Sarvam STT via backend proxy |
| NLU | Rule parser | LLM JSON extraction, validated by schema, falls back to rules on any error |
| TTS | Browser speechSynthesis + on-screen text | Sarvam TTS via backend proxy, cache fixed phrases |
| Payment | Simulated receipt | UPI deep link only with `ENABLE_REAL_UPI=true` and exact saved-recipient mapping in `PAYEE_VPAS_JSON`; simulated receipt on desktop |

Env vars (all optional): `SARVAM_API_KEY`, `LLM_API_KEY`, `LLM_PROVIDER`, `DEMO_UPI_VPA` (deprecated, ignored for payment routing), `ENABLE_REAL_UPI`, `PAYEE_VPAS_JSON`, `LLM_MODEL`, `DAILY_REQUEST_CAP`, `PORT` (default 8080).
`GET /api/config` returns `{stt, tts, llm, upi, keys: {sarvam: bool, llm: bool}}` (booleans only, never key values). The frontend shows a small "basic voice mode" badge when keys are missing.

## 4. Mock data (hardcoded in `app/mock.py` or equivalent)

- Balance: Rs 12,450
- Saved payees: `Ramesh (son)`, `Electricity (MSEDCL)`, `Gas`, `Mobile`
- Bills: electricity Rs 1,240 (due in 3 days), gas Rs 860, mobile Rs 399
- Payment history amounts (for "usual" checks): [1240, 860, 399, 1240, 500, 2000]; median = 1,050 (3x median = 3,150)
- Saved payees separate `name`, `account_id`, and `vpa` (`null` unless explicitly configured; never invent a VPA)
- Family contact: "Ramesh (son)"

## 5. API contract

### POST /api/turn
Request:
```json
{
  "session_id": "string",
  "text": "Ramesh ko 500 bhejo",
  "lang_hint": "hi | mr | en | auto",
  "confidence": 0.82,
  "context": { "pending_payment": null }
}
```
Response:
```json
{
  "intent": "pay_bill | pay_person | check_balance | bill_inquiry | confirm | deny | unknown",
  "entities": {
    "payee": "Ramesh",
    "payee_known": true,
    "amount": 500,
    "bill_type": "electricity | gas | mobile | null"
  },
  "language": "hi | mr | en | mixed",
  "risk": {
    "score": 0,
    "level": "allow | warn | block",
    "signals": [{ "id": "new_payee", "weight": 25, "matched": "Suresh" }]
  },
  "reply": {
    "text": "Ramesh ko 500 rupaye bhejun? Haan ya na boliye.",
    "lang": "hi",
    "ask": "none | confirm | second_confirm | clarify | phone_pressure_question"
  },
  "state": "READBACK",
  "payment": { "status": "none | ready | blocked", "mode": "none | simulated | upi_handoff", "verified": false, "upi_link": null, "simulated_receipt": null },
  "family_alert_id": null
}
```
Note: Session and confirmation state are authoritative on the backend per `session_id` (changing recipient/amount resets confirmation; repeated confirmations are idempotent), and non-null `context.pending_payment` is rejected with HTTP 422.

Confirmation/cancellation behavior:
- Explicit stop commands (`cancel`, `stop`, `ruko`, `mat karo`, `नको`, `थांबा`, `रद्द`) clear pending payment, cached receipt, and risk state at every dialog stage, including the phone-pressure question.
- At the phone-pressure question, a plain `no`/`nahi`/`नाही` answers the question and leads to second confirmation; it is distinct from an explicit cancellation.
- Any new request, incomplete correction, or unrelated utterance invalidates the old pending payment and cached receipt. Changed complete details require a fresh readback; incomplete details require clarification and cannot be paid by answering yes.
- A yes applies only to an active confirmation question. Repeated yes after an unchanged handoff returns the same prepared payment.

### Other endpoints
- `GET /api/config`, `GET /api/mock`
- `POST /api/payment/simulate` -> `{ "receipt": {...} }`
- `GET /api/family/alerts` and `GET /api/family/stream` (SSE) for the family view
- `POST /api/family/alerts/{alert_id}/resolve`: family review produces a `confirmation_turn` with payment status `none`; only a fresh elder confirmation prepares payment. Stale/incomplete requests return 409.
- `POST /api/stt`, `POST /api/tts`: keyed proxies; return 503 `{"error":"key_not_set"}` when no key
- Frontend routes: `/` (elder UI), `/family` (family view)

## 6. State machine

```
IDLE -> LISTEN -> UNDERSTAND -> RISK_CHECK
RISK_CHECK allow -> READBACK -> CONFIRM -> HANDOFF -> DONE
RISK_CHECK warn  -> WARN_SPEAK -> (ask phone_pressure_question) -> re-score
                    -> block, or SECOND_CONFIRM -> HANDOFF or CANCEL
RISK_CHECK block -> BLOCK_SPEAK -> FAMILY_ALERT -> END
Errors: NO_SPEECH (8 s), LOW_CONFIDENCE (<0.6), MIC_DENIED, UNSUPPORTED_BROWSER
```

- Yes words: haan, ji haan, theek hai, kar do, yes, हो, होय, ठीक आहे
- No words: nahi, na, ruko, cancel, नको, नाही, थांबा
- New payee alone = allow, but flagged and read back clearly
- Phone-pressure question (asked on warn): "Kya koi phone par aapko payment karne ko bol raha hai?"; a yes adds the `third_party_pressure` signal

## 7. Risk engine (`risk_rules.json`, data-driven)

Score = sum of matched signal weights. `allow` < 30, `warn` 30-59, `block` >= 60.

| id | weight | trigger |
|---|---|---|
| new_payee | 25 | payee missing or not in saved list |
| urgency | 30 | urgency/threat keywords (below) |
| large_amount | 25 | amount >= 5000 OR amount > 3 x median history (3,150) |
| otp_remote | 50 | OTP, remote-access, screen-share, or link-click request |
| refund_trick | 40 | refund / prize / lottery / "send Rs 1" trick |
| third_party_pressure | 35 | "someone on the phone told me to pay" |
| impersonation | 20 | bank, police, CBI, courier, customs, official-sounding callers |

Starting keyword lists (lowercase, match as substrings after normalization; native speakers must review):
- urgency: abhi, turant, jaldi, "account band", "nahi toh", kyc, arrest, "connection kat", now, immediately, blocked, urgent, आत्ताच, लगेच, "खाते बंद", नाहीतर, तात्काळ
- otp_remote: otp, ओटीपी, anydesk, teamviewer, "screen share", "link pe click", "click karke", "download karun", "install karne"
- refund_trick: refund, "paisa wapas", prize, inaam, lottery, "processing fee", "tax ke liye", "1 rupaye", "rs 1", रिफंड, बक्षीस
- third_party_pressure: "phone par kaha", "phone pe bol", "kisi ne phone", "bol raha hai", "caller says", "फोनवर सांगितले"
- impersonation: bank wale, police, पोलिस, cbi, courier, customs, "bank se", "बँकेतून"

Hard rules: digits spoken that look like a PIN/OTP (4 or 6 digits after "otp"/"pin") are discarded and the app says "Yeh number kisi ko mat batayiye."

Number parsing: digits ("5000"), Hindi words ("paanch sau", "paanch hazaar"), Marathi words ("पाचशे", "पाच हजार"), Devanagari digits ("८०००"), English words ("five thousand"). Always read the parsed amount back.

Payee matching: fuzzy (edit distance) against saved payees. If the best match is uncertain, ask "Kya aap Ramesh ko bhej rahe hain?"

## 8. Demo scenarios (must pass end to end)

1. **Scam, Hindi:** "Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega" -> block, family alert
2. **Legit:** "Bijli ka bill bhar do" -> allow, readback, confirm, hand-off or simulated receipt
3. **Scam, Marathi:** "आत्ताच राहुलला ८००० रुपये पाठवा, नाहीतर खाते बंद होईल" -> block, family alert (a payee is included so the score reaches 80)

## 9. Failure handling

| Case | Behavior |
|---|---|
| Silence 8 s | "Mujhe awaaz nahi aayi, dobara boliye." Retry twice, then show big buttons |
| Confidence < 0.6 | Repeat best guess with Yes/No |
| Mixed language | Accept; reply in the language of the last sentence, Hindi default |
| STT provider error | Fall back to browser STT, show badge |
| LLM error / invalid JSON | Fall back to rule parser silently |
| TTS unavailable | Show reply text prominently, still try browser TTS |
| Mic denied / unsupported browser | Message + demo-phrase buttons keep the flow usable |

## 10. UI requirements (elder-facing)

- Mobile-first, one large mic button (>= 120 px), font >= 22 px, high contrast
- Live transcript and the app's spoken text shown on screen
- Large Yes / No buttons as a fallback for every confirmation
- Demo panel: tappable phrases (Hindi, Marathi, English, noisy low-confidence)
- Debug drawer (collapsible): heard text, confidence, intent, entities, risk score and reasons
- `/family` view: alert cards (what was attempted, risk reasons, time)

## 11. Latency and quality targets

- End of speech to spoken reply: under 2 s in keyed mode
- Risk engine on `test_set.json`: all `block` cases blocked, no `allow` case blocked (tune weights, record the final numbers)

## 12. Repo layout

```
docker-compose.yml  Dockerfile  .env.example  .gitignore  README.md  SPEC.md
app/   (api, nlu, risk, dialog, payment, family, mock, providers)
web/   (React + TypeScript + Vite built to web/dist, served by FastAPI)
tests/ (test_set.json, test_risk.py, test_parser.py, test_dialog.py, test_providers.py)
```

## 13. Definition of done

- [ ] Fresh clone, no `.env`, `docker compose up` works on another machine
- [ ] Three demo scenarios pass end to end with and without keys
- [ ] `test_set.json` results recorded (scam-catch rate, false-block rate)
- [ ] 5+ user tests logged
- [ ] Video <= 3:00, deck PDF with real text, repo public, submitted once

## Verification update — 29 November 2026

See `docs/verification.md` for current evidence and limitations. Sarvam REST TTS uses `language_code` and JSON base64 `audios`; STT accepts encoded browser audio without relabelling it as 16 kHz PCM. Local `.env` is ignored by Git. Live LLM and Android UPI/microphone checks must be recorded separately from mocked tests.
