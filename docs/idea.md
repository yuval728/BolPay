# Bolo Pay: Agreed Idea and Implementation Plan

Updated: 27 November 2026

## Product idea

Bolo Pay is a voice-first, mobile-friendly React website for elders. A person should be able to say **“Pay my electricity bill”** without uploading a photo, finding a document, or entering bill details.

A family member sets up the electricity provider and customer account beforehand. Bolo Pay uses that saved context to find the bill, read back the details, check scam signals, and prepare a payment after confirmation.

No installation is required. For the hackathon, the user opens the website and taps one large microphone button. Activation while the website is closed or the phone is locked is outside this build.

## Elder's experience

1. Open Bolo Pay and tap the microphone.
2. Say “Pay my electricity bill” in Hindi, Marathi, or English.
3. Bolo Pay retrieves the bill for the saved account.
4. It reads back the biller, amount, and due date: “Your electricity bill is ₹1,240, due in three days. Shall I prepare the payment?”
5. Deterministic rules check for scam signals. Suspicious requests trigger a warning or block; blocked requests create a family alert.
6. The elder explicitly confirms the current payment details.
7. Bolo Pay prepares a clearly labelled simulated payment, or presents a large **Open UPI** button for a configured, tested handoff.
8. The elder reviews and authorizes any actual payment inside the UPI app. Bolo Pay never asks for a spoken PIN or OTP.

The browser flow must retain the handoff button rather than depend on a spoken confirmation automatically opening another app. Generating a link or opening UPI does not prove payment succeeded.

## Hackathon scope

- Saved electricity account and mock bill: ₹1,240, due in three days.
- Family-assisted setup represented by preconfigured demo data; a full onboarding system is not required for the first demo.
- Voice requests, readback, explicit confirmation, cancellation, and clarification.
- Deterministic scam rules, warning follow-ups, and family alerts.
- Separate family screen with live alert updates.
- Large, high-contrast controls, visible transcripts, and Yes/No buttons.
- Demo phrase buttons that complete the flow without a microphone or API keys.
- Optional tested UPI handoff; simulated payments remain the default.

Mock bill retrieval must be labelled honestly. Real bill fetching and settlement require a provider integration using the saved customer account. Sending money to a VPA alone does not establish that a utility has credited the correct account.

## Technology decisions

| Layer | Decision |
|---|---|
| Frontend | React + TypeScript |
| Backend | Python + FastAPI |
| Voice | Sarvam STT/TTS through backend proxies, with browser speech fallback |
| Understanding | Rule parser first; optional schema-validated LLM extraction |
| Safety | Deterministic risk engine and server-owned confirmation state |
| Family view | Separate React screen with server-sent events or polling fallback |
| Demo storage | In-memory sessions, saved accounts, bills, and alerts |
| Verification | Parser/risk tests, conversation-flow checks, browser and actual Android-phone testing |

An LLM is not required for the core saved-bill flow. It may help interpret varied requests, but must not decide risk thresholds, authorize payments, or bypass confirmation. Document extraction is outside the agreed elder flow.

Wispr Flow is not a required embedded dependency. Public speech API access has not been verified; optional dictation into a command field can be considered separately.

## Outside this build

- Installed Android application or system-wide assistant integration.
- Always-on “Hey Bolo Pay” activation while closed or locked.
- Elder-facing bill photography or document upload requirements.
- Document extraction pipeline.
- Real bill-fetching or bill-settlement integration until provider access is verified.
- Automatic payment authorization or unverified payment-success claims.

## Specification cleanup before implementation

1. Correct the supplied history median to ₹1,050, making three times the median ₹3,150; review affected test expectations deliberately.
2. Distinguish a missing recipient in a payment request from balance inquiries and general scam questions. Clarify incomplete payment requests.
3. Define saved recipient addresses separately from names and customer-account identifiers. Never invent a VPA.
4. Separate simulated payments from configured real demo payments. Always read back the actual recipient and amount; never silently substitute a demo VPA.
5. Bind confirmation to the current question and payment details. Changing the recipient or amount resets confirmation; cancellation clears the pending payment.
6. Specify the full warning flow: warning, phone-pressure question, rescore, then block, cancel, or explicit payment confirmation.
7. Keep authoritative state on the backend and prevent duplicate actions from repeated confirmations.
8. Distinguish simulated receipt, UPI handoff, and verified payment completion in API/UI statuses.
9. Report warning rate separately from false-block rate. Keyless operation does not imply offline speech support.
10. Align `SPEC.md`, `bolo-pay-build-plan.md`, test expectations, and `builder-prompts.md`, including the test-set path and React frontend structure.

This document records the agreed direction. The existing specification and builder prompts still need these changes reconciled before implementation agents use them.

## Implementation sequence

### First: align documents and prompts

Resolve the specification gaps above, finalize the API contract and conversation states, and prepare bounded agent tasks with shared acceptance checks. Do not start application implementation as part of this documentation step.

### Day one: complete the core flow

Build demo command → saved bill → parser → risk check → readback → confirmation → simulated payment. Add the elder interface and live family alerts. Verify normal requests, scam blocks, cancellations, changed details, and phone-pressure follow-ups.

### Day two: voice, phone testing, and submission

Integrate speech and provider fallbacks, test on the actual Android phone, verify any configured UPI handoff, fix failures, and prepare the README, demo video, and deck. Conduct user tests and report their actual results.

Docker packaging is owned by the teammate with Docker available. Keep the keyless Docker submission requirement, but local container work is not this machine's immediate task.

## First acceptance milestone

One legitimate electricity-bill request completes a confirmed simulated payment, and one scam request is blocked with a live family alert. Both work through demo phrases without keys or a microphone. Voice is then connected to the same flow.
