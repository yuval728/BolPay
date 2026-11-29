"""Rule-based NLU parser for Hindi, Marathi, English, and code-mixed utterances."""

from __future__ import annotations

import difflib
import re
from typing import Any

from app.mock import SAVED_PAYEES
from app.nlu.numbers import extract_amount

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


def _fuzzy_match_saved_payee(candidate: str) -> dict[str, Any] | None:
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
