# Builder Prompts (paste into your AI coding tool)

Put `SPEC.md` and `test_set.json` in the repo first. Every prompt below starts by telling the tool to read them. One owner per folder, small tasks, commit often.

---

## 0. Kickoff (one person, first, about 1 hour)

```
Read SPEC.md and tests/test_set.json in this repo. Create the project skeleton described in SPEC.md section 12:
- A single-container FastAPI app serving a static frontend from web/ and the API from app/.
- docker-compose.yml and Dockerfile so `docker compose up` serves http://localhost:8080 with NO environment variables set.
- .env.example (all keys blank), .gitignore (includes .env), README.md with one-command start.
- Stub endpoints for every route in SPEC.md section 5 returning valid, schema-correct placeholder JSON.
- GET /api/config returning key presence as booleans only.
- web/index.html showing a big mic button, a live transcript area, a reply text area and a "basic voice mode" badge when keys are missing.
Do not implement real logic yet. Do not add dependencies beyond FastAPI, uvicorn, pydantic and pytest. When done, tell me the exact commands to run and test it.
```

---

## A. Voice pipeline (frontend voice + providers)

```
Read SPEC.md and tests/test_set.json. You own web/ voice code and app/providers/. Do not edit app/risk or app/nlu.

Build:
1. Browser speech recognition using the Web Speech API with a language selector (hi-IN, mr-IN, en-IN, auto-cycle). Handle: 8 second silence, low confidence below 0.6 (repeat best guess with Yes/No buttons), mic denied, unsupported browser. Always send {text, confidence, lang_hint} to POST /api/turn.
2. Spoken replies using browser speechSynthesis, picking a hi-IN or mr-IN voice when available and always showing the reply text on screen. Tapping the mic interrupts speech immediately.
3. Providers in app/providers/: a Sarvam STT/TTS proxy behind POST /api/stt and /api/tts that returns 503 {"error":"key_not_set"} when SARVAM_API_KEY is empty. The frontend must automatically fall back to browser speech when it gets that error or any provider failure, and show the "basic voice mode" badge.
4. Cache fixed TTS phrases (greetings, confirmations, warnings) so they are not re-synthesized.
5. A demo panel with tappable phrases (Hindi, Marathi, English, one low-confidence) that call /api/turn exactly like speech does.

Constraints: the app must work with no keys. Never log or return key values. Measure and display end-of-speech to reply latency in the debug drawer. Explain anything you could not verify about Sarvam's API instead of guessing endpoints; read their docs for the exact request format.
```

---

## B. Brain (NLU, risk engine, payment, family)

```
Read SPEC.md and tests/test_set.json. You own app/nlu, app/risk, app/dialog, app/payment, app/family and tests/. Do not edit web/.

Build, tests first:
1. tests/test_risk.py that loads tests/test_set.json and asserts each case's expect_level and expect_signals. Print a summary: scam-catch rate (block+warn cases not allowed), false-block rate (allow cases not allowed), and per-language results.
2. app/risk: a deterministic engine driven by app/risk/risk_rules.json (signals, weights, keyword lists from SPEC.md section 7). Normalize text (lowercase, Devanagari digits to ASCII, strip punctuation). Return score, level and matched signals with the matched text.
3. app/nlu: a rule-based parser extracting intent, payee (fuzzy match against saved payees), amount (digits, Hindi/Marathi/English number words, Devanagari digits) and bill_type. Optional LLM extraction used only if LLM_API_KEY is set: strict JSON schema validation, and on any error fall back to the rule parser silently. The LLM must never influence the risk decision.
4. app/dialog: the state machine in SPEC.md section 6, including the phone-pressure question on warn and the follow-up answer that adds the third_party_pressure signal. Never accept PIN/OTP digits; discard them and warn.
5. app/payment: build a upi://pay link only when DEMO_UPI_VPA is set; otherwise return a simulated receipt. Never claim a payment succeeded because a link was generated.
6. app/family: store alerts in memory and expose GET /api/family/alerts and an SSE stream; create an alert on every block.

Iterate until tests/test_risk.py passes. If a case fails because the expectation looks wrong, do not silently change it: tell me and propose a weight or keyword change with the reason.
```

---

## C. Product (UI, family view, README, testing kit)

```
Read SPEC.md. You own web/ UI/CSS (not the voice code in web/js/voice*.js) and README.md.

Build:
1. A mobile-first elder UI: one large mic button (at least 120 px), font at least 22 px, high contrast, a live transcript, the app's reply text, and large Yes / No buttons that work as a fallback for every confirmation.
2. A clear risk presentation: green for allow, amber for warn, red for block, with a one-line plain-language reason in the user's language (for example "Yeh nayi payment hai aur turant bolne wala dabaav hai").
3. The /family page: alert cards (what was attempted, amount, risk reasons, time), updating live via the SSE stream, with a visible empty state.
4. A simulated receipt card and a "Open UPI app" button shown only when the API returns a upi_link.
5. A collapsible debug drawer showing heard text, confidence, intent, entities, risk score and reasons, plus latency.
6. README.md: one-command start, URL, how to use demo mode with no mic and no keys, optional env vars, and what happens when keys are missing.
7. A one-page tester sheet (docs/user_test_sheet.md) for logging: tester language, completed unaided (Y/N), time, failure, quote.

Constraints: no external CDN dependencies that would break offline or docker-only use; no real payment claims; keep the UI usable on a 360 px wide screen.
```

---

## D. Deliverables owner (whoever finishes first)

```
Using SPEC.md and the results printed by tests/test_risk.py, draft: (1) the pitch deck as plain text outline for a PDF with sections: problem and solution; who it is for and how many (leave a [CITE SOURCE] placeholder, do not invent a number); what it depends on (Chrome speech, Sarvam, LLM, UPI apps, hosting) with a "what if it gets costly or stops" row for each; launch plan; tested results. (2) A 3-minute demo video shot list with timestamps matching the three scenarios in SPEC.md section 8. Keep all deck content as real text, not images.
```

---

## Rules for all three

- Start every session with: "Read SPEC.md first and follow it."
- If the tool wants to change the API contract, stop and update SPEC.md with the whole team.
- Run the fresh-clone test after every major merge: clone to a new folder, no `.env`, `docker compose up`.
- Never paste a real key into a prompt, a file in the repo, or a commit.
