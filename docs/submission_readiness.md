# Round 2 Submission Readiness

Deadline: 30 November, 11:59 pm. Confirm the event's timezone before submitting.

## Prepared and published

- App starts without provider keys; `.env.example` contains placeholders and `.env` is ignored.
- `docker-compose.yml` maps port 8080 to the app and defaults optional keys to blank.
- More than 4,700 lines of application/frontend source are present.
- Backend: 111 tests pass. Frontend: 19 tests pass. Production frontend build succeeds.
- `BoloPay_Pitch_Deck.pdf` is a seven-page searchable text deck with no unresolved placeholders.
- `docs/video_shot_list.md` has a sub-three-minute recording plan.
- GitHub repository is public; the default `main` branch points at the prepared submission commit: https://github.com/yuval728/BolPay
- GitHub Actions built and started the app from a clean checkout using `.env.example`; `/`, `/family`, and keyless `/api/config` checks all passed ([run](https://github.com/yuval728/BolPay/actions/runs/46271552270)).

## Must finish before submission

- Record the app working, upload the video to YouTube as Public or Unlisted, and test playback while signed out.

A live hosted link is optional under the brief and is not configured. Do not claim real user-study results, real bill fetching, utility settlement, or actual-phone UPI verification unless those checks are completed.
