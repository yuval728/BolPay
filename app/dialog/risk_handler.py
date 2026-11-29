"""Risk evaluation, alert creation, and block/warn response builders."""

from __future__ import annotations

from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnResponse,
)
from app.dialog.prompts import block_text, phone_pressure_question
from app.family.alerts import alert_store
from app.risk.engine import evaluate_risk


def evaluate_and_score(
    text: str,
    payee: str | None,
    payee_known: bool,
    amount: int | float | None,
    lang: str,
    third_party_pressure: bool = False,
) -> dict:
    """Deterministically score a payment turn via the risk engine."""
    return evaluate_risk(
        text=text,
        payee=payee,
        payee_known=payee_known,
        amount=amount,
        lang=lang,
        third_party_pressure=third_party_pressure,
    )


def create_alert(
    *,
    attempted_text: str,
    payee: str | None,
    amount: int | None,
    risk_score: int,
    signals: list[dict],
    reason_text: str,
    language: str,
    session_id: str,
) -> dict:
    """Create a family alert and return the alert dict."""
    return alert_store.create_alert(
        attempted_text=attempted_text,
        payee=payee,
        amount=amount,
        risk_score=risk_score,
        signals=signals,
        reason_text=reason_text,
        language=language,
        session_id=session_id,
    )


def build_block_response(
    *,
    intent: str,
    entities: EntitiesModel,
    language: str,
    risk: dict,
    session_id: str,
    session,
    original_text: str,
) -> TurnResponse:
    """Build a BLOCK_SPEAK TurnResponse and clear pending payment."""
    alert = create_alert(
        attempted_text=original_text,
        payee=entities.payee,
        amount=entities.amount,
        risk_score=risk["score"],
        signals=risk["signals"],
        reason_text=risk["reason_text"],
        language=language,
        session_id=session_id,
    )
    session.state = "BLOCK_SPEAK"
    session.ask = "none"
    session.completed_payment = None
    session.active_alert_id = alert["id"]
    session.pending_payment = {
        **entities.model_dump(), "original_text": original_text,
    }
    return TurnResponse(
        intent=intent,
        entities=entities,
        language=language,
        risk=RiskModel(**risk),
        reply=ReplyModel(text=block_text(risk["reason_text"], language), lang=language, ask="none"),
        state="BLOCK_SPEAK",
        payment=PaymentModel(status="blocked", mode="none"),
        family_alert_id=alert["id"],
    )


def build_warn_response(
    *,
    intent: str,
    entities: EntitiesModel,
    language: str,
    risk: dict,
    session,
    reason: str,
) -> TurnResponse:
    """Build a WARN_SPEAK TurnResponse asking the phone-pressure question."""
    session.state = "WARN_SPEAK"
    session.ask = "phone_pressure_question"
    return TurnResponse(
        intent=intent,
        entities=entities,
        language=language,
        risk=RiskModel(**risk),
        reply=ReplyModel(
            text=phone_pressure_question(reason, language),
            lang=language,
            ask="phone_pressure_question",
        ),
        state="WARN_SPEAK",
        payment=PaymentModel(),
    )
