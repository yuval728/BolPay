"""Optional schema-validated LLM NLU extraction with silent fallback to rule parser."""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from app.config import load_settings
from app.nlu.parser import detect_pin_otp_digits, parse_utterance
from app.providers.llm_client import call_llm_json
from app.providers.rate_limit import limiter


class LLMExtractionSchema(BaseModel):
    intent: Literal[
        "pay_bill",
        "pay_person",
        "check_balance",
        "bill_inquiry",
        "confirm",
        "deny",
        "unknown",
    ]
    payee: str | None = None
    payee_known: bool = False
    amount: int | None = None
    bill_type: Literal["electricity", "gas", "mobile"] | None = None
    language: Literal["hi", "mr", "en", "mixed"] = "hi"


_PROMPT_TEMPLATE = (
    "Extract payment intent and entities from this elder utterance in Hindi, Marathi, or English. "
    "Saved payees are: Ramesh, Electricity, Gas, Mobile. "
    "Return ONLY JSON matching: "
    '{{"intent":"pay_bill|pay_person|check_balance|bill_inquiry|confirm|deny|unknown",'
    '"payee":string|null,"payee_known":bool,"amount":int|null,'
    '"bill_type":"electricity|gas|mobile"|null,"language":"hi|mr|en|mixed"}}.\n'
    "Utterance: {text}"
)


async def extract_utterance(text: str, client_ip: str = "local") -> dict[str, Any]:
    """Use rule parser by default; optionally enhance with schema-validated LLM if keyed."""
    rule_result = parse_utterance(text)
    cfg = load_settings()
    if not cfg.llm_api_key or detect_pin_otp_digits(text):
        return rule_result

    if not limiter.allow_request(client_ip):
        return rule_result

    raw = await call_llm_json(_PROMPT_TEMPLATE.format(text=text))
    if not raw:
        return rule_result

    try:
        parsed_json = json.loads(raw)
        validated = LLMExtractionSchema.model_validate(parsed_json)
        return {
            "intent": validated.intent,
            "entities": {
                "payee": validated.payee,
                "payee_known": validated.payee_known,
                "amount": validated.amount,
                "bill_type": validated.bill_type,
            },
            "language": validated.language,
            "pin_otp_detected": rule_result["pin_otp_detected"],
            "fuzzy_uncertain": False,
        }
    except (json.JSONDecodeError, ValidationError, TypeError):
        return rule_result
