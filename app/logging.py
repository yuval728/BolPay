"""Structlog-configured logger for the entire Bolo Pay application."""

import structlog

# Structlog processors to add timestamp and JSON rendering
structlog.configure(
    processors=[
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