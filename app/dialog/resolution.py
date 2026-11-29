"""Language resolution for dialog turns."""

from __future__ import annotations


def resolve_lang(detected: str, lang_hint: str) -> str:
    """Resolve the dialog language from the detected language and client hint."""
    if lang_hint in ("hi", "mr", "en"):
        return lang_hint
    if detected in ("hi", "mr", "en"):
        return detected
    return "hi"
