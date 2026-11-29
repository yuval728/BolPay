# Android phone verification — still pending

Use the actual demo phone and its installed UPI app. Synthetic-audio and desktop tests do not replace this check.

1. Serve the website over HTTPS. A phone opening `http://<laptop-ip>` is not using localhost and may be denied microphone access.
2. Start with `ENABLE_REAL_UPI=false`. Open `/family` in a second browser tab/device.
3. Select Hindi, tap the mic, and say “Bijli ka bill bhar do.” Confirm that the app reads Electricity (MSEDCL), ₹1,240 and the due date. Speak yes; verify a clearly simulated receipt.
4. Repeat in Marathi (“माझे वीज बिल भरा”) and English (“Pay my electricity bill”). Check automatic return to listening after readback, Repeat, and mic interruption during speech.
5. Speak the Hindi and Marathi scam demo phrases. Verify block, spoken warning, and a live family alert. No UPI link should appear.
6. Request “Suresh ko 8000 bhejo.” Say no to phone pressure; verify a separate payment confirmation. Repeat and say cancel at the pressure question; verify that later yes does nothing.
7. Block a request, review it from `/family`, and verify the elder gets a fresh readback, with no payment prepared until the elder explicitly confirms. Cancel or replace the request before review; the old alert must not revive it.
8. Test denied mic permission, silence, noisy input, provider failure/keyless mode, network failure, and 360px layout.
9. If testing real UPI, use a clearly named saved test recipient with their actual verified VPA in `PAYEE_VPAS_JSON` and a deliberately small amount. Enable `ENABLE_REAL_UPI=true` only for that test. Check the recipient and amount inside UPI; stop before authorizing unless the owner intends the transfer. Do not label a personal recipient as a utility or claim the bill was credited.
10. Record phone model, browser, UPI app, language, observed failures, and results in the user test sheet. Disable real UPI afterward.

Status: not performed by the coding agent. Device access is required.
