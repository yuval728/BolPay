"""Explicit stop/cancel command detection and cancel response."""

from __future__ import annotations

import re

from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnResponse,
)
from app.dialog.session import clear_payment

STOP_WORDS = {"cancel", "stop", "ruko", "नको", "थांबा", "रद्द"}
_MAT_KARO_RE = re.compile(r"\bmat\s+karo\b")

_CANCEL_TEXTS = {
    "mr": "ठीक आहे, पेमेंट रद्द केले आहे.",
    "en": "Okay, the payment has been cancelled.",
    "hi": "Theek hai, payment cancel kar di gayi hai.",
}


def is_stop_command(text: str) -> bool:
    """Return True if ``text`` contains an explicit stop/cancel command."""
    words = set(re.findall(r"[\w\u0900-\u097F]+", text.casefold()))
    return bool(words & STOP_WORDS or _MAT_KARO_RE.search(text.casefold()))


def cancel_response(session, lang: str, language: str) -> TurnResponse:
    """Clear payment state and return a localized cancellation TurnResponse."""
    clear_payment(session)
    session.state = "CANCEL"
    text = _CANCEL_TEXTS.get(lang, _CANCEL_TEXTS["en"])
    return TurnResponse(
        intent="deny",
        entities=EntitiesModel(),
        language=language,
        risk=RiskModel(),
        reply=ReplyModel(text=text, lang=lang, ask="none"),
        state="CANCEL",
        payment=PaymentModel(),
    )
