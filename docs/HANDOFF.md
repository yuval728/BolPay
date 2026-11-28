# Bolo Pay — Handoff Document

**Last Updated:** Phase 1 (Spec Alignment, Project Skeleton & Test Dataset)  
**Branch:** `docs/bolo-pay-plan`

---

## Current Status

| Phase | Scope | Status |
|---|---|---|
| Phase 1 | Spec alignment, `tests/test_set.json`, `requirements.txt`, `app/config.py`, `app/mock.py`, `app/main.py` skeleton | **Done** |
| Phase 2 | Deterministic risk engine (`app/risk/`) & rule-based NLU (`app/nlu/`) + `tests/test_risk.py`, `tests/test_parser.py` | **Next** |
| Phase 3 | Dialog state machine (`app/dialog/`), UPI/simulated payment (`app/payment/`), SSE family alerts (`app/family/`) | Pending |
| Phase 4 | Keyed Sarvam STT/TTS, Gemini/OpenAI LLM extraction, rate limiting (`app/providers/`) | Pending |
| Phase 5 | React + TypeScript + Vite frontend (`web/`) served via `web/dist` | Pending |
| Phase 6 | Docker (`Dockerfile`, `docker-compose.yml`), `README.md`, hackathon deliverables (`docs/`) | Pending |

---

## Completed in Phase 1

- **Spec Reconciliation ([SPEC.md](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/SPEC.md)):**
  - Corrected payment history median to `1050` (3× median = `3150`).
  - Documented separate `name`, `account_id`, and `vpa` (`null` unless configured).
  - Documented backend-authoritative session state, `payment.mode` (`none | simulated | upi_handoff`), and `verified: false`.
  - Updated layout to React + TypeScript + Vite (`web/dist`) and `tests/test_set.json`.
- **Test Dataset ([tests/test_set.json](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/tests/test_set.json)):** Moved from root and updated `mock.median_history` to `1050`.
- **Backend Skeleton:**
  - [pyproject.toml](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/pyproject.toml) (`uv sync`)
  - [app/config.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/config.py) — env var loader + boolean-only `get_public_config()`.
  - [app/mock.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/mock.py) — hardcoded demo balance (`12450`), saved payees, bills, payment history, and family contact.
  - [app/main.py](file:///c:/Users/Yuval/Desktop/SEM%20XII/BolPay/app/main.py) — FastAPI app with `GET /api/config` and `GET /api/mock`.

---

## How to Run & Verify Current State

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8080
```

Verify endpoints:
- `GET http://localhost:8080/api/config`
- `GET http://localhost:8080/api/mock`

---

## Next Steps (Phase 2)

1. Implement `app/risk/risk_rules.json` and `app/risk/engine.py` (text normalization, deterministic signal matching, plain-language reasons in `hi`, `mr`, `en`).
2. Implement `app/nlu/numbers.py` and `app/nlu/parser.py` (digit/word number parsing across `hi`/`mr`/`en`, fuzzy payee matching, PIN/OTP digit detection).
3. Write `tests/test_risk.py` (evaluating all 40 cases in `tests/test_set.json`) and `tests/test_parser.py`.
4. Verify `pytest tests/test_risk.py tests/test_parser.py -v -s` passes 100%, then update this handoff document.
