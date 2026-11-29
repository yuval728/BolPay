"""Hardcoded mock data and in-memory trusted payee helpers for Bolo Pay."""

from __future__ import annotations

import re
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
FAMILY_PHONE: str = "+919820012345"


def add_trusted_payee(name: str, aliases: list[str] | None = None) -> dict[str, Any]:
    """Add a family-approved trusted payee in-memory."""
    clean = " ".join(name.strip().split())
    slug = re.sub(r"[^a-z0-9]+", "_", clean.lower()).strip("_") or "trusted"
    for existing in SAVED_PAYEES:
        if existing["display_name"].lower() == clean.lower():
            return existing

    alias_list = [clean.lower()]
    first_tok = clean.lower().split()[0]
    if first_tok and first_tok not in alias_list:
        alias_list.append(first_tok)
    for a in aliases or []:
        a_clean = a.strip().lower()
        if a_clean and a_clean not in alias_list:
            alias_list.append(a_clean)

    entry = {
        "id": f"trusted-{slug}",
        "name": f"{clean} (Family Trusted)",
        "display_name": clean,
        "aliases": alias_list,
        "account_id": f"FAM-{slug.upper()[:10]}",
        "vpa": None,
        "bill_type": None,
    }
    SAVED_PAYEES.append(entry)
    return entry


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
        "family_phone": FAMILY_PHONE,
    }


def find_saved_payee(name: str | None) -> dict[str, Any] | None:
    """Resolve only server-owned exact names/aliases; never trust model flags."""
    if not name:
        return None
    key = " ".join(name.casefold().split())
    for payee in SAVED_PAYEES:
        names = [payee["id"], payee["name"], payee["display_name"], *payee["aliases"]]
        if key in {" ".join(n.casefold().split()) for n in names}:
            return payee
    return None
