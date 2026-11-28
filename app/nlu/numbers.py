"""Number parsing for ASCII digits, Devanagari digits, and Hindi/Marathi/English words."""

from __future__ import annotations

import re

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_UNITS: dict[str, int] = {
    # English
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    # Hindi (romanized + Devanagari) — exclude "do" (ambiguous with imperative)
    "ek": 1, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5,
    "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "bees": 20, "pachas": 50, "pachaas": 50,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    # Marathi
    "पाच": 5, "दोन": 2, "सहा": 6, "पन्नास": 50,
    "पाचशे": 500, "पाचशेच": 500, "शंभर": 100, "दोनशे": 200, "तीनशे": 300,
    "चारशे": 400, "सहाशे": 600, "सातशे": 700, "आठशे": 800, "नऊशे": 900,
}

_MULTIPLIERS: dict[str, int] = {
    "hundred": 100,
    "sau": 100,
    "सौ": 100,
    "शे": 100,
    "thousand": 1000,
    "hazaar": 1000,
    "hajar": 1000,
    "हजार": 1000,
    "lakh": 100000,
    "लाख": 100000,
}

_DIGIT_RE = re.compile(r"\b\d[\d,]*\b")


def extract_amount(text: str) -> int | None:
    """Extract a monetary amount from digits or Hindi/Marathi/English number words."""
    if not text:
        return None

    normalized = text.translate(_DEVANAGARI_DIGITS).lower()
    # Clean commas inside numbers like 5,000
    cleaned = re.sub(r"(?<=\d),(?=\d)", "", normalized)

    # First check explicit digits (e.g. 4500, 7000, 5,000, ८०००) unless a multiplier follows a digit (e.g. "5 hazaar")
    tokens = re.findall(r"[\w\u0900-\u097F]+", cleaned)
    for i, tok in enumerate(tokens):
        if tok.isdigit() and i + 1 < len(tokens) and tokens[i + 1] in _MULTIPLIERS:
            return int(tok) * _MULTIPLIERS[tokens[i + 1]]

    # Check word-based numbers with multipliers (e.g. "paanch sau", "five thousand", "पाचशे")
    total = 0
    current = 0
    has_multiplier_or_compound = False

    for tok in tokens:
        if tok.isdigit():
            if current == 0:
                current = int(tok)
            else:
                current += int(tok)
        elif tok in _UNITS:
            val = _UNITS[tok]
            if val >= 100:
                total += val
                has_multiplier_or_compound = True
            else:
                current += val
        elif tok in _MULTIPLIERS:
            mult = _MULTIPLIERS[tok]
            if current == 0:
                current = 1
            total += current * mult
            current = 0
            has_multiplier_or_compound = True
        else:
            if has_multiplier_or_compound and (total > 0 or current > 0):
                break
            total = 0
            current = 0

    if has_multiplier_or_compound and (total + current) > 0:
        return total + current

    # Fallback: standalone ASCII/Devanagari digits
    digit_matches = _DIGIT_RE.findall(cleaned)
    for m in digit_matches:
        val = int(m.replace(",", ""))
        if val > 0:
            return val

    # Last resort: bare unit words like "ek"
    for tok in tokens:
        if tok in _UNITS and _UNITS[tok] > 0:
            return _UNITS[tok]

    return None
