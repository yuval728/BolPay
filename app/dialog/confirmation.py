"""Follow-up confirmation flows: clarify_confirm, phone pressure, standard confirm."""

from __future__ import annotations

from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnResponse,
)
from app.dialog.prompts import (
    clarify_confirm_guess,
    clarify_missing,
    handoff_text,
    readback_text,
    handoff_text,
    second_confirm_text,
)
from app.dialog.risk_handler import build_block_response, build_warn_response, evaluate_and_score
from app.payment.upi import prepare_payment
from app.mock import find_saved_payee


def handle_clarify_confirm(
    *,
    session,
    pending: dict,
    intent: str,
    parsed: dict,
    lang: str,
    req,
) -> TurnResponse | None:
    """Handle 'yes' after a low-confidence clarification.

    Only active when ``session.ask == "clarify_confirm"``.
    Returns a TurnResponse, or None if the flow should fall through.
    """
    if session.ask != "clarify_confirm":
        return None
    if intent != "confirm":
        return None

    payee = pending.get("payee")
    payee_known = pending.get("payee_known", False)
    amount = pending.get("amount")
    bill_type = pending.get("bill_type")
    orig_text = pending.get("original_text", req.text)

    risk = evaluate_and_score(
        text=orig_text,
        payee=payee,
        payee_known=payee_known,
        amount=amount,
        lang=lang,
    )
    session.last_risk = risk

    if risk["level"] == "block":
        return build_block_response(
            intent=intent,
            entities=EntitiesModel(
                payee=payee,
                payee_known=payee_known,
                amount=amount,
                bill_type=bill_type,
            ),
            language=parsed["language"],
            risk=risk,
            session_id=req.session_id,
            session=session,
            original_text=orig_text,
        )

    if not payee or amount is None or amount <= 0:
        session.state = "CLARIFY"
        session.ask = "clarify"
        session.pending_payment = None
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(
                payee=payee,
                payee_known=payee_known,
                amount=amount,
                bill_type=bill_type,
            ),
            language=parsed["language"],
            risk=RiskModel(**risk),
            reply=ReplyModel(text=clarify_missing(lang), lang=lang, ask="clarify"),
            state="CLARIFY",
            payment=PaymentModel(),
        )

    if risk["level"] == "warn":
        return build_warn_response(
            intent=intent,
            entities=EntitiesModel(
                payee=payee,
                payee_known=payee_known,
                amount=amount,
                bill_type=bill_type,
            ),
            language=parsed["language"],
            risk=risk,
            session=session,
            reason=risk["reason_text"],
        )

    session.state = "READBACK"
    session.ask = "confirm"
    return TurnResponse(
        intent=intent,
        entities=EntitiesModel(
            payee=payee,
            payee_known=payee_known,
            amount=amount,
            bill_type=bill_type,
        ),
        language=parsed["language"],
        risk=RiskModel(**risk),
        reply=ReplyModel(
            text=readback_text(payee, amount, lang, bill_type),
            lang=lang,
            ask="confirm",
        ),
        state="READBACK",
        payment=PaymentModel(),
    )


def handle_phone_pressure(
    *,
    session,
    pending: dict,
    intent: str,
    parsed: dict,
    lang: str,
    req,
) -> TurnResponse | None:
    """Handle follow-up when awaiting the phone-pressure answer.

    Only active when ``session.ask == "phone_pressure_question"``.
    Returns a TurnResponse, or None if the flow should fall through.
    """
    if session.ask != "phone_pressure_question":
        return None

    if intent == "confirm":
        risk = evaluate_and_score(
            text=pending.get("original_text", "") + " " + req.text,
            payee=pending.get("payee"),
            payee_known=pending.get("payee_known", False),
            amount=pending.get("amount"),
            lang=lang,
            third_party_pressure=True,
        )
        return build_block_response(
            intent=intent,
            entities=EntitiesModel(
                payee=pending.get("payee"),
                payee_known=pending.get("payee_known", False),
                amount=pending.get("amount"),
                bill_type=pending.get("bill_type"),
            ),
            language=parsed["language"],
            risk=risk,
            session_id=req.session_id,
            session=session,
            original_text=pending.get("original_text", req.text),
        )

    # Denied pressure → second confirmation
    session.state = "SECOND_CONFIRM"
    session.ask = "second_confirm"
    payee = pending.get("payee") or "Unknown"
    amount = pending.get("amount") or 0
    return TurnResponse(
        intent=intent,
        entities=EntitiesModel(
            payee=pending.get("payee"),
            payee_known=pending.get("payee_known", False),
            amount=pending.get("amount"),
            bill_type=pending.get("bill_type"),
        ),
        language=parsed["language"],
        risk=RiskModel(**(session.last_risk or {})),
        reply=ReplyModel(
            text=second_confirm_text(payee, amount, lang),
            lang=lang,
            ask="second_confirm",
        ),
        state="SECOND_CONFIRM",
        payment=PaymentModel(),
    )


def handle_standard_confirm(
    *,
    session,
    pending: dict,
    intent: str,
    parsed: dict,
    lang: str,
    req,
) -> TurnResponse | None:
    """Handle standard or second confirmation (intent == 'confirm').

    Only active when ``session.ask`` is ``"confirm"`` or ``"second_confirm"``,
    or when the session is in HANDOFF with a completed payment (idempotent re-confirm).
    Returns a TurnResponse, or None if the flow should fall through.
    """
    if intent != "confirm":
        return None
    if session.ask not in {"confirm", "second_confirm"} and not (
        session.state == "HANDOFF" and session.completed_payment is not None
    ):
        return None

    pending["payee_known"] = find_saved_payee(pending.get("payee")) is not None
    risk = evaluate_and_score(
        text=pending.get("original_text", req.text),
        payee=pending.get("payee"),
        payee_known=pending.get("payee_known", False),
        amount=pending.get("amount"),
        lang=lang,
        third_party_pressure=False,
    )
    session.last_risk = risk

    if risk["level"] == "block" and not pending.get("family_reviewed"):
        return build_block_response(
            intent=intent,
            entities=EntitiesModel(
                payee=pending.get("payee"),
                payee_known=pending.get("payee_known", False),
                amount=pending.get("amount"),
                bill_type=pending.get("bill_type"),
            ),
            language=parsed["language"],
            risk=risk,
            session_id=req.session_id,
            session=session,
            original_text=pending.get("original_text", req.text),
        )

    if session.completed_payment is not None:
        pay_info = session.completed_payment
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(
                payee=pending.get("payee"),
                payee_known=pending.get("payee_known", False),
                amount=pending.get("amount"),
                bill_type=pending.get("bill_type"),
            ),
            language=parsed["language"],
            risk=RiskModel(**risk),
            reply=ReplyModel(
                text=handoff_text(
                    pending.get("payee") or "Payee",
                    pending.get("amount") or 0,
                    pay_info["mode"],
                    lang,
                ),
                lang=lang,
                ask="none",
            ),
            state="HANDOFF",
            payment=PaymentModel(**pay_info),
        )

    payee = pending.get("payee") or "Payee"
    amount = pending.get("amount") or 0
    bill_type = pending.get("bill_type")
    pay_info = prepare_payment(payee, amount, bill_type)
    session.completed_payment = pay_info
    session.state = "HANDOFF"
    session.ask = "none"
    session.pending_payment = pending
    return TurnResponse(
        intent=intent,
        entities=EntitiesModel(
            payee=payee,
            payee_known=pending.get("payee_known", False),
            amount=amount,
            bill_type=bill_type,
        ),
        language=parsed["language"],
        risk=RiskModel(**risk),
        reply=ReplyModel(
            text=handoff_text(payee, amount, pay_info["mode"], lang),
            lang=lang,
            ask="none",
        ),
        state="HANDOFF",
        payment=PaymentModel(**pay_info),
    )
