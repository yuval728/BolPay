"""Payment preparation: UPI deep link (if DEMO_UPI_VPA set) or simulated receipt."""

from __future__ import annotations

import structlog
import time
import uuid
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

from app.config import load_settings
from app.logging import payment_logger

upi_logger = structlog.get_logger("bolo_pay.payment.upi")


def create_simulated_receipt(
    payee: str,
    amount: int,
    bill_type: str | None = None,
) -> dict[str, Any]:
    """Create a clearly labelled simulated payment receipt."""
    start_time = time.monotonic()
    upi_logger.info(
        "simulated_receipt_start",
        payee=payee,
        amount=amount,
        bill_type=bill_type,
    )
    result = {
        "receipt_id": f"SIM-{uuid.uuid4().hex[:8].upper()}",
        "payee": payee,
        "amount": amount,
        "currency": "INR",
        "bill_type": bill_type,
        "status": "simulated_only",
        "verified": False,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "note": "Simulated receipt only. No real money moved.",
    }
    upi_logger.info(
        "simulated_receipt_end",
        payee=payee,
        amount=amount,
        receipt_id=result["receipt_id"],
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
    )
    return result


def prepare_payment(
    payee: str,
    amount: int,
    bill_type: str | None = None,
) -> dict[str, Any]:
    """Build a upi://pay link if DEMO_UPI_VPA is configured, otherwise simulated receipt."""
    start_time = time.monotonic()
    cfg = load_settings()

    upi_logger.info(
        "prepare_payment_start",
        payee=payee,
        amount=amount,
        bill_type=bill_type,
        demo_upi_vpa_present=bool(cfg.demo_upi_vpa),
    )

    if cfg.demo_upi_vpa:
        pn = quote(payee, safe="")
        tn = quote(f"BoloPay {bill_type or 'payment'}", safe="")
        upi_link = (
            f"upi://pay?pa={quote(cfg.demo_upi_vpa, safe='')}"
            f"&pn={pn}&am={amount}&cu=INR&tn={tn}"
        )
        result = {
            "status": "ready",
            "mode": "upi_handoff",
            "verified": False,
            "upi_link": upi_link,
            "simulated_receipt": None,
        }
        upi_logger.info(
            "prepare_payment_upi_handoff",
            payee=payee,
            amount=amount,
            upi_link=upi_link,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return result

    result = {
        "status": "ready",
        "mode": "simulated",
        "verified": False,
        "upi_link": None,
        "simulated_receipt": create_simulated_receipt(payee, amount, bill_type),
    }
    upi_logger.info(
        "prepare_payment_simulated",
        payee=payee,
        amount=amount,
        duration_ms=round((time.monotonic() - start_time) * 1000, 2),
    )
    return result