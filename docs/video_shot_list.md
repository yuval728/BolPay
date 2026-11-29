# Round 2 Demo Video Script

**Target runtime:** 2:30, always under 3:00. Record the working app, not a mockup. Use the keyless Docker build or local keyless server. Do not show `.env` or real credentials.

## Shot plan and narration

| Time | Picture | Narration / action |
|---|---|---|
| 0:00–0:15 | Presenter and phone | “Older adults should be able to check a payment request without navigating a complicated flow or trusting an urgent caller. We built Bolo Pay as a voice-led readback and pause before payment.” |
| 0:15–0:30 | App home screen; show language selector, large microphone, and demo phrases | “The prototype supports Hindi, Marathi, and English. It starts without API keys; browser speech is optional, and demo phrases work without a microphone.” |
| 0:30–1:05 | Tap the legitimate electricity demo phrase. Show transcript, bill readback, and confirmation buttons. Select Yes. Show simulated receipt. | “This is mock bill data. Bolo Pay reads back the recipient and amount, then waits for confirmation. The receipt is simulated; no money moves.” |
| 1:05–1:40 | Select the urgent KYC scam demo phrase. Show block and then the family page alert. | “This request includes pressure and an unknown recipient. The deterministic risk rules block it and send an alert to the family view.” |
| 1:40–2:00 | Show the warning demo phrase and Yes/No controls; choose No or Cancel. | “A warning flow gives the elder a clear way to stop. A changed or cancelled request cannot reuse an old confirmation.” |
| 2:00–2:20 | Show the Basic voice mode badge and `/api/config` only if useful; otherwise show demo phrase panel. | “The app runs with no secrets. Optional speech and language-model keys can be added later; the rule parser and simulated demo remain available.” |
| 2:20–2:30 | Closing card with repo URL | “Bolo Pay: a voice-led readback and pause before payment. The code and one-command Docker setup are at github.com/yuval728/BolPay.” |

## Recording checklist

- [ ] Capture a real run from the final deployed or Docker-built app; keep the browser address visible briefly.
- [ ] Keep the video at or below 2:30 where possible and never over 3:00.
- [ ] Show both the legitimate flow and a blocked scam flow, including the family alert.
- [ ] Label the bill and payment as mock/simulated; do not imply that a utility was paid.
- [ ] If demonstrating microphone input, show the actual transcript. If browser speech is unreliable, use the built-in demo phrase button and say so.
- [ ] Do not claim user-test results or Android/UPI validation that has not been completed.
- [ ] Upload as Public or Unlisted, then test the playback link in a signed-out/private browser window.
