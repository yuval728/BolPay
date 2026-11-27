# Bolo Pay: Build Plan

Scaler x Wispr Flow "India Runs on Voice" | Round 2 | Team of 3 builders | Draft v1, 27 Nov 2026

## 0. One-line pitch

An elder says "pay X" in Hindi, Marathi or English. Bolo Pay reads the payment back, checks it against common scam patterns, warns or blocks when it looks risky, alerts a family member, and only then hands off to the user's own UPI app. The PIN is never spoken.

---

## 1. Hard gates (miss any one and the build does not move ahead)

- [ ] GitHub repo is **public**
- [ ] `docker-compose.yml` at repo root; `docker compose up` starts everything with one command
- [ ] App shows its main screen with **no secret keys set**. Missing key = visible "key not set" message, never a crash
- [ ] At least ~300 lines of code written by the team during the hackathon (not a template)
- [ ] YouTube demo video, public or unlisted, **3:00 or less**
- [ ] Pitch deck as **PDF with real text** (judges read the words, not the pictures)
- [ ] **One submission only.** No resubmitting. Do the final checks below before pressing submit
- [ ] No secrets in git history (public repo). Rotate any key that was ever committed

**Deadline:** the build requirements say 30 Nov 11:59 pm; the dashboard said 29 Nov. The two conflict. **Target: submitted by Sunday 29 Nov, 6 pm.** Treat 30 Nov as emergency buffer only.

**Final pre-submit check (do it on a different machine, from a fresh clone, with no `.env`):**
1. `git clone <repo> && cd <repo> && docker compose up`
2. Main screen loads at the documented URL
3. Demo-phrase buttons work with no mic and no keys
4. Keyed features show "key not set" instead of crashing
5. Video plays logged-out; deck PDF text is selectable

---

## 2. Scope: one core flow, done well

**In scope**
- Voice payment request in Hindi, Marathi, English (and mixed)
- Read-back and spoken confirmation
- Scam risk engine (3 demo scenarios, 5+ signals)
- Family alert (second browser tab)
- UPI deep-link hand-off (Android) with automatic simulated fallback
- Demo mode (tappable phrases) so it works with no mic and no keys

**Out of scope (do not build)**
- Real bill fetching / BBPS, real money movement, login, accounts
- Voice shopping, dashboards, extra languages, native app

---

## 3. Architecture

**Principle: keyless by default, keys as an upgrade.** Judges start the app with no keys, so the default experience must be fully working.

| Layer | Keyless default (judges) | Keyed upgrade (your demo / live link) |
|---|---|---|
| Speech in | Browser Web Speech API (Chrome) | Sarvam speech-to-text (Hindi, Marathi, code-mixed) |
| Understanding | Rule-based parser (keywords, number words, fuzzy match) | LLM extracts JSON: intent, payee, amount, language |
| Risk decision | Deterministic rules engine | **Same engine.** The LLM never decides money |
| Speech out | Browser speechSynthesis + always-visible text | Sarvam text-to-speech (cache fixed phrases) |
| Payment | Simulated receipt | UPI deep link on Android, simulated fallback |
| Family alert | In-app `/family` view | Same (optional stretch: Telegram bot) |

**Stack suggestion (simple, one container):** Python FastAPI serving a static frontend plus `/api`. One service in compose, one port. Use whatever your AI coding tool handles best, but keep it to one container.

**Notes to verify on your actual demo phone (I could not verify these):**
- Chrome's browser speech recognition needs internet and a secure context (localhost is fine). Check that `mr-IN` and `hi-IN` recognition work on your device.
- Browser Hindi/Marathi voices vary by device. Always show the spoken text on screen.

---

## 4. Voice flow (state machine)

```
IDLE -> LISTEN -> UNDERSTAND -> RISK_CHECK
  RISK_CHECK = ALLOW -> READBACK -> CONFIRM -> HANDOFF (UPI app, PIN there) -> DONE
  RISK_CHECK = WARN  -> WARN_SPEAK -> SECOND_CONFIRM -> HANDOFF or CANCEL
  RISK_CHECK = BLOCK -> BLOCK_SPEAK -> FAMILY_ALERT -> offer "call family" -> END
Error states: NO_SPEECH, LOW_CONFIDENCE, UNSUPPORTED_BROWSER, MIC_DENIED
```

**Confirmation vocabulary** (starting lists; have native speakers review)
- Yes: haan, ji haan, theek hai, kar do, yes, ho, हो, होय, ठीक आहे
- No: nahi, na, ruko, cancel, नको, नाही, थांबा

**Hard rules**
- Never ask for or accept a PIN or OTP by voice. If digits sound like one, discard them and say "Yeh number kisi ko mat batayiye."
- Always read back payee and amount before any payment.
- Never pay without an explicit yes.
- Reply in the language of the user's last sentence; Hindi by default.

---

## 5. Scam risk engine

Score each request; thresholds decide the action. **Weights below are starting values to tune on your test set.**

| Signal | Example | Weight |
|---|---|---|
| New / unsaved payee | "Rahul K." not in saved list | +25 |
| Urgency words | abhi, turant, jaldi, "account band", KYC, लगेच, आत्ताच, खाते बंद | +30 |
| Large amount | above Rs 5,000 or 3x the user's usual payment (use mock history) | +25 |
| OTP / remote-access ask | OTP, AnyDesk, TeamViewer, screen share, "link pe click" | +50 |
| Refund / prize / "send Rs 1" trick | refund, inaam, lottery, paisa wapas, Rs 1 test | +40 |
| Third-party pressure | user answers yes to "Is someone telling you to pay right now?" | +35 |
| Impersonation words | bank, police, CBI, courier, "light bill katenge" | +20 |

**Thresholds:** 0-29 ALLOW | 30-59 WARN (second confirmation) | 60+ BLOCK + family alert

**Phone-pressure honesty:** you cannot detect a phone call from audio. The app asks the question and uses the answer. Do not claim it "detects phone scams."

**Three demo scenarios (script exactly these in the video)**
1. **Scam, Hindi:** "Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega" -> new payee + urgency + impersonation + large -> BLOCK, family alert
2. **Legit, Hindi or English:** "Bijli ka bill bhar do" / "pay electricity bill" -> ALLOW -> readback -> UPI hand-off
3. **Scam, Marathi:** "आत्ताच ८००० रुपये पाठवा, नाहीतर खाते बंद होईल" -> urgency + large -> BLOCK or WARN. (Native speaker must check the phrasing before you record.)

**Test set:** 40+ utterances, written down before tuning. Suggested mix: 12 safe, 28 scam variants, spread across Hindi, Marathi, English and Hinglish. Report scam-catch rate and false-block rate, and state the small sample size honestly.

---

## 6. Failure handling (judges will probe this)

| Situation | Behavior |
|---|---|
| Silence (8 s) | "Mujhe awaaz nahi aayi, dobara boliye." Retry twice, then show big buttons |
| Noise / low confidence | Repeat best guess with Yes/No: "Kya aapne kaha ...?" |
| Mixed language | Never force one language; accept both in one sentence |
| Number words | Parse "paanch hazaar", "पाच हजार", "5000", "5 hazaar"; always read amount back |
| Misheard payee | Fuzzy match against saved payees; if unsure, ask |
| Mic denied / unsupported browser | Clear message; demo-phrase buttons still complete the full flow |
| Provider down / key missing | Auto-fall back to keyless mode, show a small "basic voice mode" badge |

**Latency target:** under 2 s from end of speech to spoken reply. Cache fixed phrases; keep the LLM call small.

---

## 7. UPI hand-off

- Link format: `upi://pay?pa=<vpa>&pn=<name>&am=<amount>&cu=INR&tn=<note>`
- Demo with your own VPA and Rs 1. The user enters the PIN **inside their UPI app**, never in Bolo Pay.
- It works on Android phones; desktop judges cannot open a UPI app, so show the simulated receipt automatically there.
- You cannot reliably confirm completion from the link alone. Say so in the deck instead of faking a success screen.
- Behavior varies by UPI app. Test with the app you will use in the video before recording.

---

## 8. Repo layout and Docker

```
bolo-pay/
  docker-compose.yml
  Dockerfile
  .env.example          # all keys blank, documented
  .gitignore            # includes .env
  README.md             # one-command start, URL, demo-mode instructions
  SPEC.md               # flow, schemas, test utterances (for AI coding tools)
  app/                  # backend: stt, nlu, risk, dialog, payment, family
  web/                  # frontend: mic UI, demo panel, family view
  tests/                # risk engine + parser tests (test_set.json)
```

- `docker compose up` -> main screen at `http://localhost:8080`
- Every key-dependent feature checks for its key and shows "key not set" if absent
- Include a collapsible debug drawer (heard text, confidence, intent, risk score and reasons). It also helps in the demo

---

## 9. Family view

- Second tab at `/family` showing alert cards: what was attempted, risk reasons, time
- Real-time via polling or SSE. Keep it simple
- Stretch only if everything else is done: Telegram bot message

---

## 10. Roles (3 builders + shared deliverables)

| Person | Owns | Key outputs |
|---|---|---|
| **A: Voice** | Speech in/out, 3 languages, noise handling, latency, provider fallbacks | Working mic flow on a real phone by tonight |
| **B: Brain** | Parser/LLM extraction, risk engine, UPI link, family view, test set | `test_set.json`, passing tests, tuned weights |
| **C: Product** | Mobile UI, demo mode, user testing, README | UI + 5+ user tests logged |
| **All** | Video, deck, final checklist | Whoever finishes first leads the deliverables |

Decide who is team lead for submission today, since only the lead can submit.

---

## 11. Timeline

**Fri 27 Nov (today)**
- Keys, repo, Docker skeleton, SPEC.md
- Keyless end-to-end flow working (demo phrases -> risk -> readback -> simulated receipt)
- Fresh-clone test #1 by tonight

**Sat 28 Nov**
- Morning: real Hindi + Marathi voice (keyed upgrade), risk engine tuned on test set, UPI hand-off, family view
- Afternoon: user tests (5+, remote counts), log failures, fix top three
- Evening: fresh-clone test #2, freeze features

**Sun 29 Nov**
- Morning: record demo video, write deck, final fresh-clone check
- By 6 pm: submit
- Rest of day and 30 Nov: buffer only

---

## 12. User testing

- Aim for 8+ testers; you expect 3-5, so add remote testers (a call or a shared link to relatives elsewhere)
- Same task for everyone: pay a bill, then one scam scenario
- Log per tester: language, completed unaided (Y/N), time, failures, quote
- Report: completion rate, median time, scam-catch rate on test set, failure causes
- **Honesty rule:** state the sample size on the slide. A small honest number beats an inflated one

---

## 13. Demo video (3:00 max, YouTube public or unlisted)

| Time | Shot |
|---|---|
| 0:00-0:20 | Problem: elders, bills, scams (one real tester quote if you have one) |
| 0:20-1:05 | Legit payment by voice, Hindi: speak, readback, confirm, UPI app opens |
| 1:05-1:50 | Scam attempt: block, spoken warning, family alert appearing on second screen |
| 1:50-2:20 | Marathi demo + noisy environment |
| 2:20-2:45 | Fallback: no keys, basic mode still works |
| 2:45-3:00 | Results (tested numbers) and close |

Record on a real phone screen. Mention it was built with Wispr Flow if you did use it.

---

## 14. Pitch deck (PDF, key points as text)

1. **Problem and solution:** who has the problem, how Bolo Pay solves it, the hero flow in 3 lines
2. **Who it is for:** elders (60+) and the adult children who pay their bills; give a **conservative user-count estimate and cite the source** (look it up; do not rely on memory)
3. **What it depends on:** table of Chrome speech, Sarvam, LLM, UPI apps, hosting. For each: what if it gets costly or stops? (Answer: keyless fallback, cached phrases, swappable providers)
4. **Launch plan:** reach adult children (the buyers) and elders via family channels, senior-citizen groups and housing societies; first 100 users; what you would measure
5. **Traction and honesty:** tester numbers, limitations (simulated payments, speech accuracy), next steps

---

## 15. Optional live link (small bonus; never counts against you)

You plan to host it with keys. **Obscurity is not protection:** the link will be in your submission, and public links get scanned. Protect it:
- Keys stay **server-side only**, never in browser code
- Per-IP rate limit and a daily request cap
- A **hard spend limit** at the provider, plus a kill switch
- When the cap is hit, auto-fall back to keyless mode
- Host on a free tier (Render, Railway, Fly) and test the link logged-out

---

## 16. Cut list (cut in this order if behind)

1. Telegram stretch
2. LLM extraction (rules-only still passes)
3. Third language polish
4. Live link
5. Keyed speech upgrade (browser speech only)

**Never cut:** Docker keyless start, demo mode, the scam-block moment, the video, the deck.

---

## 17. Working with AI coding tools

- Put the flow, JSON schemas and test utterances in `SPEC.md` first and tell the tool to follow it
- Write risk-engine tests before the engine
- One small task per prompt, one owner per folder, commit often, avoid whole-repo rewrites
- Run the fresh-clone test after every major merge, not only at the end

---

## 18. Open items

- [ ] Evaluation criteria: find them (dashboard submission screen, email, Discord) and re-check this plan against them
- [x] Demo phone: Android + Chrome (confirmed). Test `hi-IN`, `mr-IN` and `en-IN` recognition on this exact phone today
- [x] Native Marathi speaker on the team: owns review of Marathi keyword lists, number words and demo phrasing. Note: a teammate testing their own product is weak evidence, so still get non-team Marathi testers
- [x] Hosting: Render / Railway / Fly free tier. Verify current free-tier terms today (some have moved to trial credits or sleep after inactivity, so the first load can be slow). Put a note in the README, deploy early, and test the link logged-out and from mobile data
- [ ] Hosting safety: provider spend cap, per-IP rate limit and kill switch set before the link is submitted (see section 15)
- [ ] Team lead identified, and all three members confirmed in the team
- [ ] Source for the user-count estimate in the deck
