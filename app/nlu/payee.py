"""Payee name extraction and validation for the NLU parser.

Contains the non-payee stopword set, the payee cleaner/validator, and the
regex-based unknown-payee extractors.  Saved-payee fuzzy matching lives here
too so the parser stays focused on intent/entity classification.
"""

from __future__ import annotations

import difflib
import re
from typing import Any

from app.mock import SAVED_PAYEES

_NON_PAYEE_WORDS = {
    "bank", "bank wale", "wale", "waale", "police", "courier", "courier wale", "caller",
    "ek", "kisi", "kisiko", "phone", "mujhe", "mere", "mera", "aap", "aapko",
    "bill", "paise", "rupaye", "rupees", "account", "otp", "pin", "link",
    "number", "aadmi", "ghar", "unka", "uska", "unko", "my", "the", "a", "an",
    "anyone", "someone", "pay", "send", "make", "receive", "get", "confirm",
    "cancel", "verify", "update", "complete", "electricity", "bijli", "gas",
    "mobile", "rs", "isko", "usko", "inhe", "unhe", "install", "download",
    "karne", "kar", "karo", "bhejo", "bhejna", "dena", "lena", "lene",
    "click", "anydesk", "teamviewer", "screen", "share", "kyc", "refund",
    "cyber", "cell", "trai", "digital", "arrest", "video", "call",
}


def _clean_latin_payee(cand: str) -> str | None:
    """Validate non-stopword payee name."""
    parts = cand.strip().split()
    if not parts:
        return None
    if any(part.lower().rstrip(".") in _NON_PAYEE_WORDS for part in parts):
        return None
    joined = " ".join(parts)
    if joined.lower() in _NON_PAYEE_WORDS or len(joined) < 2:
        return None
    if any(ch.isupper() for ch in joined):
        return joined
    return joined.title()


def _fuzzy_match_saved_payee(candidate: str) -> dict[str, Any] | None:
    """Fuzzy-match a candidate against saved payees (>= 0.78 similarity)."""
    cand = candidate.strip().lower()
    if not cand or len(cand) < 3:
        return None
    best_payee = None
    best_score = 0.0
    for p in SAVED_PAYEES:
        for alias in p["aliases"]:
            score = difflib.SequenceMatcher(None, cand, alias.lower()).ratio()
            if score > best_score:
                best_score = score
                best_payee = p
    if best_score >= 0.78:
        return best_payee
    return None


def _extract_unknown_payee(text: str) -> str | None:
    """Extract an unsaved recipient name or phrase from Hindi/Marathi/English patterns (case-insensitive)."""
    # Pattern 1: "<Name> ko" (Hindi/Hinglish) e.g. "Rahul K. ko", "suresh ko", "amit ko"
    for m_ko in re.finditer(
        r"\b([A-Za-z]+(?:\s+[A-Za-z.]+)?)\s+ko\b",
        text,
        re.IGNORECASE,
    ):
        cand = _clean_latin_payee(m_ko.group(1))
        if cand:
            return cand

    # Pattern 2: "to <Name>" (English) e.g. "to Priya", "to priya", "to Mr Sharma"
    for m_to in re.finditer(
        r"\bto\s+([A-Za-z]+(?:\s+[A-Za-z.]+)?)\b",
        text,
        re.IGNORECASE,
    ):
        cand = _clean_latin_payee(m_to.group(1))
        if cand:
            return cand

    # Pattern 3: "pay <Name> <amount>" e.g. "Pay Priya 7000" or "pay priya 7000"
    m_pay = re.search(r"\bpay\s+([A-Za-z]+(?:\s+[A-Za-z.]+)?)\s+(?:\d|rs\b|rupees\b)", text, re.IGNORECASE)
    if m_pay:
        cand = _clean_latin_payee(m_pay.group(1))
        if cand:
            return cand

    # Pattern 4: "bhejo <Name> ko"
    m_after = re.search(r"\bbhejo\s+([A-Za-z]+(?:\s+[A-Za-z.]+)?)\s+ko\b", text, re.IGNORECASE)
    if m_after:
        cand = _clean_latin_payee(m_after.group(1))
        if cand:
            return cand

    # Pattern 5: "ek number pe" / "ek aadmi"
    if re.search(r"\bek\s+number\b", text, re.IGNORECASE):
        return "ek number"
    if re.search(r"\bek\s+aadmi\b", text, re.IGNORECASE):
        return "ek aadmi"

    # Pattern 6: Marathi "<Name>ला" e.g. "राहुलला", "रमेशला"
    m_mr = re.search(r"(?:^|\s)([\u0900-\u097F]{2,})ला(?=\s|$)", text)
    if m_mr:
        return m_mr.group(1).strip()

    return None
