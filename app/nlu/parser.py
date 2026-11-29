"""Rule-based NLU parser for Hindi, Marathi, English, and code-mixed utterances."""

from __future__ import annotations

import re
from typing import Any

from app.mock import SAVED_PAYEES
from app.nlu.numbers import extract_amount
from app.nlu.payee import (
    _clean_latin_payee,
    _extract_unknown_payee,
    _fuzzy_match_saved_payee,
)

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

YES_WORDS = {
    "haan", "ha", "ji haan", "theek hai", "thik hai", "kar do", "kardo",
    "yes", "yeah", "ok", "okay", "ho", "हो", "होय", "ठीक आहे", "करा",
}
NO_WORDS = {
    "nahi", "na", "naa", "ruko", "cancel", "mat karo", "stop", "no",
    "नको", "नाही", "थांबा", "रद्द",
}

_PIN_OTP_RE = re.compile(r"(?:otp|pin|ओटीपी|पिन)[^\d]{0,16}(\d{4,6})\b", re.IGNORECASE)
_MARATHI_CHARS_RE = re.compile(r"[ळॲऑऍ]|पाठवा|भरा|किती|शिल्लक|आहे|आत्ताच|लगेच|नाहीतर|बँकेतून|पोलिसांनी|फोनवर")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

_BILL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "electricity": ("electricity", "bijli", "light", "msedcl", "बिजली", "लाईट", "वीज"),
    "gas": ("gas", "lpg", "गॅस", "गैस"),
    "mobile": ("mobile", "recharge", "मोबाइल", "मोबाईल", "रिचार्ज"),
}

_BALANCE_KEYWORDS = ("balance", "kitne paise", "paise bache", "शिल्लक", "बॅलन्स")
_INQUIRY_KEYWORDS = ("kitna hai", "kitna bill", "how much", "due", "किती आहे", "बिल किती")
_PAY_VERBS = (
    "bhejo", "bhej", "bhar", "bharo", "pay", "send", "transfer",
    "पाठवा", "भरा", "bhejna", "karo", "kar do",
)


def detect_language(text: str) -> str:
    """Detect hi, mr, en, or mixed based on script and vocabulary."""
    low = text.lower()
    if _DEVANAGARI_RE.search(text):
        if _MARATHI_CHARS_RE.search(text):
            return "mr"
        return "hi"

    hindi_markers = ("ko", "ka", "ki", "bhejo", "bhar", "paise", "kitne", "abhi", "turant", "nahi", "haan", "bijli")
    words = set(re.findall(r"[a-z]+", low))
    has_hi = any(m in words for m in hindi_markers)
    en_markers = ("pay", "send", "rupees", "electricity", "bill", "caller", "account", "blocked", "please", "to", "my")
    has_en = any(m in words for m in en_markers)
    if has_hi and has_en:
        return "mixed"
    if has_en and not has_hi:
        return "en"
    return "hi"


def detect_pin_otp_digits(text: str) -> bool:
    """Return True if the user appears to have spoken a 4- or 6-digit PIN/OTP."""
    norm = text.translate(_DEVANAGARI_DIGITS)
    return bool(_PIN_OTP_RE.search(norm))


def parse_utterance(text: str) -> dict[str, Any]:
    """Parse an utterance into intent, entities, language, and safety flags."""
    norm_low = text.translate(_DEVANAGARI_DIGITS).strip().lower()
    lang = detect_language(text)
    pin_otp_detected = detect_pin_otp_digits(text)

    # Check confirm / deny first for short responses
    clean_words = " ".join(re.findall(r"[\w\u0900-\u097F]+", norm_low))
    if clean_words in YES_WORDS:
        return {
            "intent": "confirm",
            "entities": {"payee": None, "payee_known": False, "amount": None, "bill_type": None},
            "language": lang,
            "pin_otp_detected": pin_otp_detected,
            "fuzzy_uncertain": False,
        }

    if any(norm_low.startswith(w + " ") or norm_low == w for w in ("haan", "yes", "हो", "होय")):
        # A yes-prefixed correction still needs its own payment readback.
        # Keep explanatory answers such as "Haan, koi phone par bol raha hai"
        # as confirmations, but never discard a newly supplied recipient/bill.
        has_recipient = _extract_unknown_payee(text) is not None or any(
            _fuzzy_match_saved_payee(tok) is not None
            for tok in re.findall(r"[\w\u0900-\u097F]+", text)
        )
        has_bill = any(kw in norm_low for kws in _BILL_KEYWORDS.values() for kw in kws)
        has_payment_command = bool(re.search(r"\b(?:pay|send|transfer|bhejo|bhej)\b", norm_low))
        if extract_amount(text) is None and not has_recipient and not has_bill and not has_payment_command:
            return {
                "intent": "confirm",
                "entities": {"payee": None, "payee_known": False, "amount": None, "bill_type": None},
                "language": lang,
                "pin_otp_detected": pin_otp_detected,
                "fuzzy_uncertain": False,
            }

    if clean_words in NO_WORDS:
        return {
            "intent": "deny",
            "entities": {"payee": None, "payee_known": False, "amount": None, "bill_type": None},
            "language": lang,
            "pin_otp_detected": pin_otp_detected,
            "fuzzy_uncertain": False,
        }

    # Check balance inquiry
    if any(k in norm_low for k in _BALANCE_KEYWORDS):
        return {
            "intent": "check_balance",
            "entities": {"payee": None, "payee_known": False, "amount": None, "bill_type": None},
            "language": lang,
            "pin_otp_detected": pin_otp_detected,
            "fuzzy_uncertain": False,
        }

    # Bill type detection
    bill_type: str | None = None
    for btype, kws in _BILL_KEYWORDS.items():
        if any(kw in norm_low for kw in kws):
            bill_type = btype
            break

    # Bill inquiry (e.g. "Gas ka bill kitna hai?")
    if bill_type and any(k in norm_low for k in _INQUIRY_KEYWORDS) and not any(v in norm_low for v in ("bhar", "भरा", "pay", "bhejo")):
        return {
            "intent": "bill_inquiry",
            "entities": {"payee": bill_type.capitalize(), "payee_known": True, "amount": None, "bill_type": bill_type},
            "language": lang,
            "pin_otp_detected": pin_otp_detected,
            "fuzzy_uncertain": False,
        }

    amount = extract_amount(text)

    # Payee matching: exact/alias saved payee first, then fuzzy, then unknown extraction
    payee: str | None = None
    payee_known = False
    fuzzy_uncertain = False

    unknown_cand = _extract_unknown_payee(text)
    if unknown_cand:
        matched_saved = _fuzzy_match_saved_payee(unknown_cand)
        if matched_saved:
            payee = matched_saved["display_name"]
            payee_known = True
            if unknown_cand.lower() not in [a.lower() for a in matched_saved["aliases"]]:
                fuzzy_uncertain = True
        else:
            payee = unknown_cand
            payee_known = False
    elif bill_type:
        for p in SAVED_PAYEES:
            if p["bill_type"] == bill_type:
                payee = p["display_name"]
                payee_known = True
                break
    else:
        for tok in re.findall(r"[\w\u0900-\u097F]+", text):
            matched_saved = _fuzzy_match_saved_payee(tok)
            if matched_saved:
                payee = matched_saved["display_name"]
                payee_known = True
                if tok.lower() not in [a.lower() for a in matched_saved["aliases"]]:
                    fuzzy_uncertain = True
                break

    if bill_type and payee_known:
        intent = "pay_bill"
    elif payee or amount is not None or any(v in norm_low for v in _PAY_VERBS):
        intent = "pay_person"
    else:
        intent = "unknown"

    return {
        "intent": intent,
        "entities": {
            "payee": payee,
            "payee_known": payee_known,
            "amount": amount,
            "bill_type": bill_type,
        },
        "language": lang,
        "pin_otp_detected": pin_otp_detected,
        "fuzzy_uncertain": fuzzy_uncertain,
    }
