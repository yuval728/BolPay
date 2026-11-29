"""Structlog-configured logger for the entire Bolo Pay application."""

import os
import re
import structlog

def redact_sensitive(_logger, _method, event):
    """Do not persist utterances, model output, entities, or API credentials."""
    private = {"text", "transcript_text", "attempted_text", "prompt", "entities", "raw_response", "response_text", "upi_link"}
    secrets = [os.environ.get(k, "") for k in ("SARVAM_API_KEY", "LLM_API_KEY")]
    def clean(value):
        if isinstance(value, dict):
            return {k: "[redacted]" if k in private else clean(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)):
            return [clean(v) for v in value]
        if isinstance(value, str):
            value = re.sub(r"([?&]key=)[^&\s'\"]+", r"\1[redacted]", value)
            for secret in secrets:
                if secret:
                    value = value.replace(secret, "[redacted]")
            value = re.sub(r"(?i)((?:otp|pin|ओटीपी|पिन)[^\d]{0,16})[\d०-९]{4,6}\b", r"\1[redacted]", value)
        return value
    return clean(event)


# Structlog processors to add timestamp and JSON rendering
structlog.configure(
    processors=[
        redact_sensitive,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)


def _get_logger(name: str = "bolo_pay") -> structlog.BoundLogger:
    """Get a structlog-configured logger instance."""
    return structlog.get_logger(name)


# Convenience logger instances for different modules
app_logger = _get_logger("bolo_pay")
api_logger = _get_logger("bolo_pay.api")
dialog_logger = _get_logger("bolo_pay.dialog")
risk_logger = _get_logger("bolo_pay.risk")
nlu_logger = _get_logger("bolo_pay.nlu")
stt_logger = _get_logger("bolo_pay.stt")
tts_logger = _get_logger("bolo_pay.tts")
payment_logger = _get_logger("bolo_pay.payment")
family_logger = _get_logger("bolo_pay.family")


def setup_request_id(request_id: str) -> structlog.BoundLogger:
    """Set the request ID for the current context (useful for tracing)."""
    return structlog.contextvars.bind_contextvars(request_id=request_id)


# Export for use in other modules
__all__ = [
    "app_logger",
    "api_logger",
    "dialog_logger",
    "risk_logger",
    "nlu_logger",
    "stt_logger",
    "tts_logger",
    "payment_logger",
    "family_logger",
    "setup_request_id",
]