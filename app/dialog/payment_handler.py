"""Payment request handling (pay_bill / pay_person intents)."""

from __future__ import annotations

from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnResponse,
)
from app.dialog.prompts import clarify_missing, phone_pressure_question, readback_text
from app.dialog.risk_handler import build_block_response, build_warn_response, evaluate_and_score
from app.mock import BILLS


def handle_payment_request(
    *,
    session,
    intent: str,
    entities_dict: dict,
    parsed: dict,
    lang: str,
    req,
) -> TurnResponse | None:
    """Handle a new pay_bill / pay_person request.

    Returns a TurnResponse, or None if the intent is not a payment request.
    """
    if intent not in ("pay_bill", "pay_person"):
        return None

    session.completed_payment = None
    payee = entities_dict.get("payee")
    payee_known = entities_dict.get("payee_known", False)
    amount = entities_dict.get("amount")
    bill_type = entities_dict.get("bill_type")

    if bill_type and bill_type in BILLS and amount is None:
        amount = BILLS[bill_type]["amount"]
        entities_dict["amount"] = amount

    risk = evaluate_and_score(
        text=req.text,
        payee=payee,
        payee_known=payee_known,
        amount=amount,
        lang=lang,
    )
    session.last_risk = risk

    if risk["level"] == "block":
        return build_block_response(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=risk,
            session_id=req.session_id,
            session=session,
            original_text=req.text,
        )

    if not payee or amount is None or amount <= 0:
        session.state = "CLARIFY"
        session.ask = "clarify"
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=RiskModel(**risk),
            reply=ReplyModel(text=clarify_missing(lang), lang=lang, ask="clarify"),
            state="CLARIFY",
            payment=PaymentModel(),
        )

    session.pending_payment = {
        "payee": payee,
        "payee_known": payee_known,
        "amount": amount,
        "bill_type": bill_type,
        "original_text": req.text,
    }

    if risk["level"] == "warn":
        return build_warn_response(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=risk,
            session=session,
            reason=risk["reason_text"],
        )

    # ALLOW -> READBACK
    session.state = "READBACK"
    session.ask = "confirm"
    return TurnResponse(
        intent=intent,
        entities=EntitiesModel(**entities_dict),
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
