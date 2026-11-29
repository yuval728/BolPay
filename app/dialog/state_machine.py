"""Backend-authoritative dialog state machine for Bolo Pay.

This module is a thin orchestrator.  Delegated concerns live in:

* :mod:`app.dialog.session`        — SessionState, _SESSIONS, get_session, reset_sessions, clear_payment
* :mod:`app.dialog.cancellation`   — stop-command detection + cancel response
* :mod:`app.dialog.resolution`     — language resolution
* :mod:`app.dialog.prompts`        — multilingual prompt text helpers
* :mod:`app.dialog.risk_handler`   — risk evaluation, alerts, block/warn builders
* :mod:`app.dialog.confirmation`   — clarify_confirm / phone-pressure / standard confirm flows
* :mod:`app.dialog.payment_handler` — pay_bill / pay_person request handling
* :mod:`app.dialog.intents`        — balance check, bill inquiry, unknown fallback
"""

from __future__ import annotations

import structlog
import time
from typing import Any

from app.dialog.cancellation import cancel_response, is_stop_command
from app.dialog.confirmation import (
    handle_clarify_confirm,
    handle_phone_pressure,
    handle_standard_confirm,
)
from app.dialog.intents import handle_balance_check, handle_bill_inquiry, handle_unknown
from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnRequest,
    TurnResponse,
)
from app.dialog.payment_handler import handle_payment_request
from app.dialog.prompts import clarify_confirm_guess, pin_otp_warning
from app.dialog.resolution import resolve_lang
from app.dialog.risk_handler import evaluate_and_score, build_block_response
from app.dialog.session import (
    SessionState,
    clear_payment,
    get_session,
    reset_sessions,
)
from app.logging import dialog_logger
from app.nlu.parser import parse_utterance
from app.mock import find_saved_payee

dialog_state_logger = structlog.get_logger("bolo_pay.dialog.state")


def process_turn(req: TurnRequest, llm_parsed: dict[str, Any] | None = None) -> TurnResponse:
    """Process a single user turn through the authoritative backend state machine."""
    start_time = time.monotonic()
    session = get_session(req.session_id)
    parsed = llm_parsed or parse_utterance(req.text)
    parsed = {**parsed, "entities": dict(parsed["entities"])}
    saved = find_saved_payee(parsed["entities"].get("payee"))
    parsed["entities"]["payee_known"] = saved is not None
    if saved:
        parsed["entities"]["payee"] = saved["display_name"]
    lang = resolve_lang(parsed["language"], req.lang_hint)
    session.language = lang

    dialog_state_logger.info(
        "dialog_process_turn_start",
        session_id=req.session_id,
        text=req.text[:200],
        lang_hint=req.lang_hint,
        confidence=req.confidence,
        current_state=session.state,
        intent=parsed["intent"],
        entities=parsed["entities"],
        language=parsed["language"],
        detected_language=lang,
    )

    # Guard: explicit stop commands cancel even while answering the phone-pressure
    # question.  A plain "no" there still means "no caller is pressuring me".
    if is_stop_command(req.text):
        dialog_state_logger.info(
            "dialog_stop_command_detected",
            session_id=req.session_id,
            text=req.text,
            new_state="CANCEL",
        )
        return cancel_response(session, lang, parsed["language"])

    # Guard: never accept PIN or OTP digits by voice.
    if parsed.get("pin_otp_detected"):
        dialog_state_logger.warning(
            "dialog_pin_otp_detected",
            session_id=req.session_id,
            text=req.text,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        session.state = "IDLE"
        clear_payment(session)
        return TurnResponse(
            intent="unknown",
            entities=EntitiesModel(),
            language=parsed["language"],
            risk=RiskModel(score=50, level="warn", reason_text=pin_otp_warning(lang)),
            reply=ReplyModel(text=pin_otp_warning(lang), lang=lang, ask="none"),
            state="IDLE",
            payment=PaymentModel(status="blocked", mode="none"),
        )

    intent = parsed["intent"]
    entities_dict = parsed["entities"]

    # A new request (including an incomplete or unrecognized correction)
    # invalidates the previous question and receipt before any early return.
    if intent not in ("confirm", "deny"):
        clear_payment(session)

    # Low confidence (< 0.6) -> ask CLARIFY ("Did you say '...'?")
    if req.confidence < 0.6 and intent not in ("confirm", "deny"):
        dialog_state_logger.info(
            "dialog_low_confidence_clarify",
            session_id=req.session_id,
            confidence=req.confidence,
            new_state="CLARIFY",
        )
        session.state = "CLARIFY"
        session.ask = "clarify_confirm"
        session.pending_payment = {
            "payee": entities_dict.get("payee"),
            "payee_known": entities_dict.get("payee_known", False),
            "amount": entities_dict.get("amount"),
            "bill_type": entities_dict.get("bill_type"),
            "original_text": req.text,
        }
        guess = req.text.strip()
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=RiskModel(),
            reply=ReplyModel(
                text=clarify_confirm_guess(guess, lang),
                lang=lang,
                ask="clarify_confirm",
            ),
            state="CLARIFY",
            payment=PaymentModel(),
        )

    # An uncertain yes/no must not authorize a payment or assert phone pressure.
    if req.confidence < 0.6 and intent in ("confirm", "deny"):
        return TurnResponse(
            intent="unknown", entities=EntitiesModel(), language=parsed["language"],
            risk=RiskModel(**(session.last_risk or {})),
            reply=ReplyModel(text=clarify_confirm_guess(req.text, lang), lang=lang, ask=session.ask),
            state=session.state, payment=PaymentModel(),
        )

    # Follow-up responses (Yes / No) when awaiting confirmation or phone-pressure answer.
    if (
        intent in ("confirm", "deny")
        and session.pending_payment is not None
        and (
            session.ask in {"clarify_confirm", "phone_pressure_question", "confirm", "second_confirm"}
            or (session.state == "HANDOFF" and session.completed_payment is not None)
        )
    ):
        pending = session.pending_payment

        # 3a. Clarify confirmation -> risk check + READBACK / WARN / BLOCK (never skip readback)
        response = handle_clarify_confirm(
            session=session, pending=pending, intent=intent, parsed=parsed, lang=lang, req=req
        )
        if response is not None:
            dialog_state_logger.info(
                "dialog_clarify_confirm_response",
                session_id=req.session_id,
                state=response.state,
                ask=response.reply.ask,
            )
            return response

        # 3b. Phone-pressure follow-up on WARN
        response = handle_phone_pressure(
            session=session, pending=pending, intent=intent, parsed=parsed, lang=lang, req=req
        )
        if response is not None:
            dialog_state_logger.info(
                "dialog_phone_pressure_response",
                session_id=req.session_id,
                state=response.state,
                ask=response.reply.ask,
            )
            return response

        # 3c. Standard confirmation or second confirmation
        response = handle_standard_confirm(
            session=session, pending=pending, intent=intent, parsed=parsed, lang=lang, req=req
        )
        if response is not None:
            dialog_state_logger.info(
                "dialog_standard_confirm_response",
                session_id=req.session_id,
                state=response.state,
                ask=response.reply.ask,
                payment_status=response.payment.status,
            )
            return response

        # User denied / cancelled
        dialog_state_logger.info(
            "dialog_cancelled",
            session_id=req.session_id,
            text=req.text,
        )
        return cancel_response(session, lang, parsed["language"])

    # 4. Balance check
    if intent == "check_balance":
        return handle_balance_check(session=session, parsed=parsed, lang=lang)

    # 5. Bill inquiry
    if intent == "bill_inquiry":
        return handle_bill_inquiry(session=session, entities_dict=entities_dict, parsed=parsed, lang=lang)

    # 6. Payment request (pay_bill / pay_person)
    response = handle_payment_request(
        session=session, intent=intent, entities_dict=entities_dict, parsed=parsed, lang=lang, req=req
    )
    if response is not None:
        dialog_state_logger.info(
            "dialog_payment_response",
            session_id=req.session_id,
            state=response.state,
            payment_status=response.payment.status,
            payment_mode=response.payment.mode,
            risk_level=response.risk.level,
            risk_score=response.risk.score,
        )
        return response

    # Scam advice can lack a payment verb/amount (e.g. an OTP request).
    # Do not let parser uncertainty suppress deterministic scam signals.
    risk = evaluate_and_score(req.text, entities_dict.get("payee"), entities_dict.get("payee_known", False), entities_dict.get("amount"), lang)
    if risk["level"] == "block":
        session.last_risk = risk
        return build_block_response(intent=intent, entities=EntitiesModel(**entities_dict),
            language=lang, risk=risk, session_id=req.session_id, session=session, original_text=req.text)
    if risk["level"] == "warn":
        session.state = "WARN_SPEAK"
        return TurnResponse(intent="unknown", entities=EntitiesModel(**entities_dict), language=lang,
            risk=RiskModel(**risk), reply=ReplyModel(text=risk["reason_text"], lang=lang),
            state="WARN_SPEAK", payment=PaymentModel())

    # 7. Unknown fallback
    dialog_state_logger.info(
        "dialog_unknown_fallback",
        session_id=req.session_id,
        text=req.text,
    )
    return handle_unknown(session=session, entities_dict=entities_dict, parsed=parsed, lang=lang)
