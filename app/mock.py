"""Hardcoded mock data for Bolo Pay hackathon demo."""

from __future__ import annotations

from statistics import median
from typing import Any

BALANCE_INR: int = 12450

SAVED_PAYEES: list[dict[str, Any]] = [
    {
        "id": "ramesh",
        "name": "Ramesh (son)",
        "display_name": "Ramesh",
        "aliases": ["ramesh", "rameesh", "रमेश", "बेटा", "son"],
        "account_id": "FAM-RAMESH-01",
        "vpa": None,
        "bill_type": None,
    },
    {
        "id": "electricity",
        "name": "Electricity (MSEDCL)",
        "display_name": "Electricity (MSEDCL)",
        "aliases": ["electricity", "msedcl", "bijli", "light", "बिजली", "लाईट", "वीज"],
        "account_id": "MSEDCL-49201844",
        "vpa": None,
        "bill_type": "electricity",
    },
    {
        "id": "gas",
        "name": "Gas",
        "display_name": "Gas",
        "aliases": ["gas", "गॅस", "गैस", "lpg"],
        "account_id": "MGL-88120419",
        "vpa": None,
        "bill_type": "gas",
    },
    {
        "id": "mobile",
        "name": "Mobile",
        "display_name": "Mobile",
        "aliases": ["mobile", "phone", "recharge", "मोबाइल", "मोबाईल", "रिचार्ज"],
        "account_id": "MOB-9820012345",
        "vpa": None,
        "bill_type": "mobile",
    },
]

BILLS: dict[str, dict[str, Any]] = {
    "electricity": {
        "bill_type": "electricity",
        "biller": "Electricity (MSEDCL)",
        "account_id": "MSEDCL-49201844",
        "amount": 1240,
        "due_in_days": 3,
    },
    "gas": {
        "bill_type": "gas",
        "biller": "Gas",
        "account_id": "MGL-88120419",
        "amount": 860,
        "due_in_days": 7,
    },
    "mobile": {
        "bill_type": "mobile",
        "biller": "Mobile",
        "account_id": "MOB-9820012345",
        "amount": 399,
        "due_in_days": 5,
    },
}

PAYMENT_HISTORY_AMOUNTS: list[int] = [1240, 860, 399, 1240, 500, 2000]
MEDIAN_HISTORY_AMOUNT: int = int(median(PAYMENT_HISTORY_AMOUNTS))  # 1050
THREE_X_MEDIAN_AMOUNT: int = MEDIAN_HISTORY_AMOUNT * 3  # 3150

FAMILY_CONTACT: str = "Ramesh (son)"


def get_mock_snapshot() -> dict[str, Any]:
    """Return a JSON-serializable snapshot of mock user account data."""
    return {
        "balance": BALANCE_INR,
        "saved_payees": SAVED_PAYEES,
        "bills": BILLS,
        "payment_history_amounts": PAYMENT_HISTORY_AMOUNTS,
        "median_history": MEDIAN_HISTORY_AMOUNT,
        "three_x_median": THREE_X_MEDIAN_AMOUNT,
        "family_contact": FAMILY_CONTACT,
    }
