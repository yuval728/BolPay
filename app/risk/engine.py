"""Deterministic scam risk engine driven by app/risk/risk_rules.json.

The LLM never decides money or risk thresholds; all risk scoring is
deterministic and reproducible.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.mock import THREE_X_MEDIAN_AMOUNT

_RULES_PATH = Path(__file__).with_name("risk_rules.json")
with _RULES_PATH.open("r", encoding="utf-8") as _f:
    RISK_RULES: dict[str, Any] = json.load(_f)

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_PUNCT_RE = re.compile(r"[^\w\s\u0900-\u097F]", re.UNICODE)


def normalize_text(text: str) -> str:
    """Lowercase, convert Devanagari digits to ASCII, strip punctuation, collapse spaces."""
    if not text:
        return ""
    out = text.translate(_DEVANAGARI_DIGITS).lower()
    out = _PUNCT_RE.sub(" ", out)
    return " ".join(out.split())


def _match_keyword(norm_text: str, keyword: str) -> str | None:
    norm_kw = normalize_text(keyword)
    if not norm_kw:
        return None
    if norm_kw in norm_text:
        return keyword
    return None


def build_reason_text(signals: list[dict[str, Any]], lang: str, level: str) -> str:
    """Generate a one-line plain-language risk explanation in hi, mr, or en."""
    if level == "allow" and not signals:
        if lang == "mr":
            return "ही नेहमीची सुरक्षित पेमेंट दिसते."
        if lang == "en":
            return "This looks like a safe, familiar payment."
        return "Yeh surakshit aur jaani-pehchani payment lag rahi hai."

    ids = {s["id"] for s in signals}
    if lang == "mr":
        parts = []
        if "otp_remote" in ids:
            parts.append("ओटीपी किंवा स्क्रीन-शेअर मागितले आहे")
        if "refund_trick" in ids:
            parts.append("रिफंड किंवा बक्षीसाचे आमिष आहे")
        if "impersonation" in ids:
            parts.append("बँक किंवा पोलिस असल्याचे सांगितले आहे")
        if "urgency" in ids:
            parts.append("तातडीने पैसे पाठवण्याचा दबाव आहे")
        if "third_party_pressure" in ids:
            parts.append("फोनवरून कोणीतरी पैसे पाठवायला सांगत आहे")
        if "new_payee" in ids:
            parts.append("नवीन व्यक्तीला पेमेंट आहे")
        if "large_amount" in ids:
            parts.append("रक्कम नेहमीपेक्षा मोठी आहे")
        return "सावधान: " + ", ".join(parts) + "."

    if lang == "en":
        parts = []
        if "otp_remote" in ids:
            parts.append("OTP or screen-sharing was requested")
        if "refund_trick" in ids:
            parts.append("it mentions a refund, prize, or fee trick")
        if "impersonation" in ids:
            parts.append("the caller claims to be bank, police, or courier")
        if "urgency" in ids:
            parts.append("there is urgent threat pressure")
        if "third_party_pressure" in ids:
            parts.append("someone on the phone is instructing the payment")
        if "new_payee" in ids:
            parts.append("this is a new/unsaved recipient")
        if "large_amount" in ids:
            parts.append("the amount is unusually large")
        return "Caution: " + ", ".join(parts) + "."

    parts = []
    if "otp_remote" in ids:
        parts.append("OTP ya screen-share maanga gaya hai")
    if "refund_trick" in ids:
        parts.append("refund ya inaam ka lalach hai")
    if "impersonation" in ids:
        parts.append("bank, police ya courier ban kar baat ki gayi hai")
    if "urgency" in ids:
        parts.append("turant bhejne ka dabaav diya ja raha hai")
    if "third_party_pressure" in ids:
        parts.append("phone par koi payment karne ko bol raha hai")
    if "new_payee" in ids:
        parts.append("yeh naya aur unsaved payee hai")
    if "large_amount" in ids:
        parts.append("rakam aam payment se kaafi badi hai")
    return "Savdhaan: " + ", ".join(parts) + "."


def evaluate_risk(
    text: str,
    payee: str | None = None,
    payee_known: bool = False,
    amount: int | float | None = None,
    lang: str = "hi",
    third_party_pressure: bool = False,
) -> dict[str, Any]:
    """Deterministically score a payment turn and return score, level, signals, and reason."""
    norm = normalize_text(text)
    signals_cfg = RISK_RULES["signals"]
    matched_signals: list[dict[str, Any]] = []

    # 1. new_payee: only when a recipient was specified and is not in saved payees
    if payee and not payee_known:
        matched_signals.append(
            {
                "id": "new_payee",
                "weight": signals_cfg["new_payee"]["weight"],
                "matched": payee,
            }
        )

    # 2. large_amount: >= 5000 OR > 3 * median_history (3150)
    if amount is not None:
        min_abs = signals_cfg["large_amount"]["min_absolute"]
        if amount >= min_abs or amount > THREE_X_MEDIAN_AMOUNT:
            matched_signals.append(
                {
                    "id": "large_amount",
                    "weight": signals_cfg["large_amount"]["weight"],
                    "matched": str(int(amount)),
                }
            )

    # 3. Keyword-based signals
    for sig_id in ("urgency", "otp_remote", "refund_trick", "third_party_pressure", "impersonation"):
        cfg = signals_cfg[sig_id]
        if sig_id == "third_party_pressure" and third_party_pressure:
            matched_signals.append(
                {
                    "id": sig_id,
                    "weight": cfg["weight"],
                    "matched": "confirmed_phone_pressure",
                }
            )
            continue

        for kw in cfg["keywords"]:
            hit = _match_keyword(norm, kw)
            if hit is not None:
                matched_signals.append(
                    {
                        "id": sig_id,
                        "weight": cfg["weight"],
                        "matched": hit,
                    }
                )
                break

    score = sum(s["weight"] for s in matched_signals)
    thresholds = RISK_RULES["thresholds"]
    if score >= thresholds["block"]:
        level = "block"
    elif score >= thresholds["warn"]:
        level = "warn"
    else:
        level = "allow"

    return {
        "score": score,
        "level": level,
        "signals": matched_signals,
        "reason_text": build_reason_text(matched_signals, lang, level),
    }
