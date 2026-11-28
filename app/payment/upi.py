"""Payment preparation: UPI deep link (if DEMO_UPI_VPA set) or simulated receipt."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

from app.config import load_settings


def create_simulated_receipt(
    payee: str,
    amount: int,
    bill_type: str | None = None,
) -> dict[str, Any]:
    """Create a clearly labelled simulated payment receipt."""
    return {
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


def prepare_payment(
    payee: str,
    amount: int,
    bill_type: str | None = None,
) -> dict[str, Any]:
    """Build a upi://pay link if DEMO_UPI_VPA is configured, otherwise simulated receipt."""
    cfg = load_settings()
    if cfg.demo_upi_vpa:
        pn = quote(payee, safe="")
        tn = quote(f"BoloPay {bill_type or 'payment'}", safe="")
        upi_link = (
            f"upi://pay?pa={quote(cfg.demo_upi_vpa, safe='')}"
            f"&pn={pn}&am={amount}&cu=INR&tn={tn}"
        )
        return {
            "status": "ready",
            "mode": "upi_handoff",
            "verified": False,
            "upi_link": upi_link,
            "simulated_receipt": None,
        }

    return {
        "status": "ready",
        "mode": "simulated",
        "verified": False,
        "upi_link": None,
        "simulated_receipt": create_simulated_receipt(payee, amount, bill_type),
    }
