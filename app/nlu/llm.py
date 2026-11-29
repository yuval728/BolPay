"""Optional schema-validated LLM NLU extraction with silent fallback to rule parser."""

from __future__ import annotations

import json
import structlog
import time
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from app.config import load_settings
from app.mock import find_saved_payee
from app.logging import nlu_logger
from app.nlu.parser import detect_pin_otp_digits, parse_utterance
from app.providers.llm_client import call_llm_json
from app.providers.rate_limit import limiter

llm_nlu_logger = structlog.get_logger("bolo_pay.nlu.llm")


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
    amount: int | None = Field(default=None, strict=True, gt=0)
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
    start_time = time.monotonic()
    llm_nlu_logger.info(
        "nlu_extract_start",
        client_ip=client_ip,
        text=text[:200],
        text_len=len(text),
    )

    rule_result = parse_utterance(text)
    llm_nlu_logger.debug(
        "nlu_rule_parse_result",
        intent=rule_result["intent"],
        entities=rule_result["entities"],
        language=rule_result["language"],
        pin_otp_detected=rule_result["pin_otp_detected"],
        fuzzy_uncertain=rule_result["fuzzy_uncertain"],
    )

    cfg = load_settings()
    if rule_result["intent"] in {"confirm", "deny"}:
        return rule_result

    if not cfg.llm_api_key:
        llm_nlu_logger.info(
            "nlu_llm_key_missing_using_rules",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return rule_result

    if detect_pin_otp_digits(text):
        llm_nlu_logger.info(
            "nlu_pin_otp_detected_skipping_llm",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return rule_result

    if not limiter.allow_request(client_ip):
        llm_nlu_logger.warning(
            "nlu_rate_limit_exceeded_using_rules",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return rule_result

    raw = await call_llm_json(_PROMPT_TEMPLATE.format(text=text))
    if not raw:
        llm_nlu_logger.warning(
            "nlu_llm_empty_response_using_rules",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return rule_result

    try:
        parsed_json = json.loads(raw)
        validated = LLMExtractionSchema.model_validate(parsed_json)
        if validated.intent in {"confirm", "deny"}:
            return rule_result
        saved = find_saved_payee(validated.payee)
        # The model may assist extraction, but cannot suppress a payment or
        # rewrite details already identified by the deterministic parser.
        if rule_result["intent"] in {"pay_bill", "pay_person"}:
            if validated.intent not in {"pay_bill", "pay_person"}:
                return rule_result
            for field in ("payee", "amount", "bill_type"):
                known = rule_result["entities"].get(field)
                proposed = getattr(validated, field)
                if known is not None and proposed != known:
                    return rule_result
        result = {
            "intent": validated.intent,
            "entities": {
                "payee": saved["display_name"] if saved else validated.payee,
                "payee_known": saved is not None,
                "amount": validated.amount,
                "bill_type": validated.bill_type,
            },
            "language": validated.language,
            "pin_otp_detected": rule_result["pin_otp_detected"],
            "fuzzy_uncertain": False,
        }
        llm_nlu_logger.info(
            "nlu_llm_success",
            client_ip=client_ip,
            intent=validated.intent,
            entities=validated.model_dump(),
            language=validated.language,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return result
    except (json.JSONDecodeError, ValidationError, TypeError) as exc:
        llm_nlu_logger.error(
            "nlu_llm_parse_error_using_rules",
            client_ip=client_ip,
            error_type=type(exc).__name__,
            raw_response=raw[:500] if raw else None,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return rule_result