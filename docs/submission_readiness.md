# Round 2 Submission Readiness

Deadline: 30 November, 11:59 pm. Confirm the event's timezone before submitting.

## Prepared in this checkout

- App starts without provider keys; `.env.example` contains placeholders and `.env` is ignored.
- `docker-compose.yml` maps port 8080 to the app and defaults optional keys to blank.
- More than 4,700 lines of application/frontend source are present.
- Backend: 111 tests pass. Frontend: 19 tests pass. Production frontend build succeeds.
- `BoloPay_Pitch_Deck.pdf` is a seven-page searchable text deck with no unresolved placeholders.
- `docs/video_shot_list.md` has a sub-three-minute recording plan.

## Must finish before submission

- Make `https://github.com/yuval728/BolPay` publicly readable and push the local submission commit. An unauthenticated GitHub API request currently returns 404; this environment has no GitHub CLI or authenticated GitHub session, so visibility and push could not be changed here.
- Verify `docker compose up --build` from a clean checkout without `.env`. Compose syntax is valid, but Docker Desktop's engine is stopped on this machine, so the image build has not been verified.
- Record the app working, upload the video to YouTube as Public or Unlisted, and test playback while signed out.

A live hosted link is optional under the brief and is not configured. Do not claim real user-study results, real bill fetching, utility settlement, or actual-phone UPI verification unless those checks are completed.
