# Bolo Pay — Pitch Deck Outline (Real Text, PDF-Ready)

All text below goes into the actual slides. No "image of text" slides — judges read the words.

---

## Slide 1 — Problem

**Who is affected:** 230 million+ Indians aged 60 and above [CITE SOURCE: Census 2021 / UNFPA India data]. Many handle household payments — electricity, gas, mobile recharges — with growing reliance on digital UPI transactions.

**The risk:** UPI scams targeting elders cost victims an estimated ₹X,XXX crore annually [CITE SOURCE: TRAI / RBI cybercrime report]. Common vectors: fake bank calls demanding KYC, refund tricks, lottery scams, remote-access requests.

**The gap:** Existing UPI apps are designed for tech-comfortable users. Elders who struggle with English interfaces, small buttons, or multi-step flows are most exposed.

---

## Slide 2 — Solution (the hero flow, 3 lines)

1. Elder says **"bijli ka bill bhar do"** (pay the electricity bill) — in Hindi, Marathi, or English.
2. Bolo Pay reads back the bill details, checks for scam signals, and warns or blocks suspicious requests.
3. Only after the elder explicitly confirms, Bolo Pay hands off to their own UPI app. **The PIN is always entered inside the UPI app — never spoken aloud.**

---

## Slide 3 — Who It Is For

**Primary user:** Adults 60+ in Indian metro and tier-2 cities, managing household bills, comfortable with voice but not with multi-step app flows.

**Secondary user:** Adult children (the buyers / enablers) who want their parents to be safe and independent.

**Market size:** [CITE SOURCE: insert accurate number and date — e.g. UNFPA India Ageing Report 2023, MeitY Digital Payments data]. State the number and the source; do not round or estimate without a citation.

---

## Slide 4 — What Bolo Pay Depends On

| Dependency | Current reliance | What if it gets costly or stops? |
|---|---|---|
| Chrome Web Speech API | Browser STT / TTS (default, free) | Built-in; always works in Chrome |
| Sarvam AI STT / TTS | Optional keyed upgrade | Keyless fallback works; swap provider in `app/providers/` |
| LLM API (Gemini / OpenAI) | Optional NLU extraction | Deterministic rule parser always active; LLM is additive only |
| UPI apps | Android deep link | Simulated receipt shown on desktop; no dependency on a single app |
| Cloud hosting | Render / Railway free tier | App can self-host; Docker runs on any server |

---

## Slide 5 — Launch Plan

**Reach adult children first** (they set up and recommend the tool for their parents):
- WhatsApp family groups, housing society newsletters, senior-citizen WhatsApp networks
- Facebook groups for NRI families with parents in India

**Reach elders directly:**
- Senior-citizen community centres, residential societies (RWAs)
- Pilot with 2–3 housing societies in Pune / Mumbai (Marathi-first)

**First 100 users:**
1. Direct outreach to 20 housing societies (5 users each)
2. 3 user tests per society, logged and iterated on
3. Referral via "help your neighbour" framing (elder refers a friend)

**What to measure:** task completion rate, scam-block rate, session length, false-block rate, repeat usage.

---

## Slide 6 — Traction and Honest Results

**Test set (automated):**
- 40 labelled utterances (Hindi, Marathi, English, Hinglish)
- Scam-catch rate: 24/24 = **100 %**
- False-block rate (legit payments blocked): 0/16 = **0 %**
- Sample size is small; real-world accuracy will differ — we report it honestly

**User tests:**
- Number of testers: [fill from docs/user_test_sheet.md]
- Task 1 completion rate: [fill]
- Scam identified by testers: [fill]
- Top failure causes: [fill]

**Limitations (stated honestly):**
- Payments are simulated; no real money moves in this build
- Speech accuracy varies by accent, background noise, and device
- UPI deep link confirmed on Android Chrome only
- Sarvam and LLM keys required for best voice experience

**Next steps:**
- Native Android PWA for better mic reliability
- BBPS integration for real bill fetching
- Telegram family alert stretch feature
