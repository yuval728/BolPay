"""Pydantic models for /api/turn and dialog state."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class TurnContext(BaseModel):
    pending_payment: None = None


class TurnRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=2000)
    lang_hint: str = "auto"
    confidence: float = Field(default=1.0, ge=0, le=1)
    context: TurnContext | None = None


class EntitiesModel(BaseModel):
    payee: str | None = None
    payee_known: bool = False
    amount: int | None = None
    bill_type: str | None = None


class RiskSignalModel(BaseModel):
    id: str
    weight: int
    matched: str


class RiskModel(BaseModel):
    score: int = 0
    level: Literal["allow", "warn", "block"] = "allow"
    signals: list[RiskSignalModel] = Field(default_factory=list)
    reason_text: str = ""


class ReplyModel(BaseModel):
    text: str
    lang: str = "hi"
    ask: Literal[
        "none",
        "confirm",
        "second_confirm",
        "clarify",
        "clarify_confirm",
        "phone_pressure_question",
    ] = "none"


class PaymentModel(BaseModel):
    status: Literal["none", "ready", "blocked"] = "none"
    mode: Literal["none", "simulated", "upi_handoff"] = "none"
    verified: bool = False
    upi_link: str | None = None
    simulated_receipt: dict[str, Any] | None = None


class TurnResponse(BaseModel):
    intent: str
    entities: EntitiesModel
    language: str
    risk: RiskModel
    reply: ReplyModel
    state: str
    payment: PaymentModel
    family_alert_id: str | None = None
