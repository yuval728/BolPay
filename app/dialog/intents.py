"""Non-payment intent handlers: balance check, bill inquiry, unknown fallback."""

from __future__ import annotations

from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnResponse,
)
from app.dialog.prompts import balance_message, bill_inquiry_message, unknown_message
from app.mock import BALANCE_INR, BILLS


def handle_balance_check(
    *,
    session,
    parsed: dict,
    lang: str,
) -> TurnResponse:
    """Handle a check_balance intent."""
    session.state = "IDLE"
    session.ask = "none"
    return TurnResponse(
        intent="check_balance",
        entities=EntitiesModel(),
        language=parsed["language"],
        risk=RiskModel(),
        reply=ReplyModel(text=balance_message(BALANCE_INR, lang), lang=lang, ask="none"),
        state="IDLE",
        payment=PaymentModel(),
    )


def handle_bill_inquiry(
    *,
    session,
    entities_dict: dict,
    parsed: dict,
    lang: str,
) -> TurnResponse:
    """Handle a bill_inquiry intent."""
    btype = entities_dict.get("bill_type") or "electricity"
    bill = BILLS.get(btype, BILLS["electricity"])
    session.state = "IDLE"
    session.ask = "none"
    return TurnResponse(
        intent="bill_inquiry",
        entities=EntitiesModel(**entities_dict),
        language=parsed["language"],
        risk=RiskModel(),
        reply=ReplyModel(
            text=bill_inquiry_message(bill["biller"], bill["amount"], bill["due_in_days"], lang),
            lang=lang,
            ask="none",
        ),
        state="IDLE",
        payment=PaymentModel(),
    )


def handle_unknown(
    *,
    session,
    entities_dict: dict,
    parsed: dict,
    lang: str,
) -> TurnResponse:
    """Handle an unknown/fallback intent."""
    session.state = "IDLE"
    session.ask = "none"
    return TurnResponse(
        intent="unknown",
        entities=EntitiesModel(**entities_dict),
        language=parsed["language"],
        risk=RiskModel(),
        reply=ReplyModel(text=unknown_message(lang), lang=lang, ask="none"),
        state="IDLE",
        payment=PaymentModel(),
    )
