"""Session storage and lifecycle management for the dialog state machine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class SessionState:
    """Mutable per-session dialog state, authoritative on the backend."""

    state: str = "IDLE"
    ask: str = "none"
    pending_payment: dict[str, Any] | None = None
    last_risk: dict[str, Any] | None = None
    last_text: str = ""
    language: str = "hi"
    completed_payment: dict[str, Any] | None = None
    active_alert_id: str | None = None


_SESSIONS: dict[str, SessionState] = {}


def get_session(session_id: str) -> SessionState:
    """Return the session for ``session_id``, creating it if absent."""
    if session_id not in _SESSIONS:
        _SESSIONS[session_id] = SessionState()
    return _SESSIONS[session_id]


def reset_sessions() -> None:
    """Clear all in-memory sessions (test helper)."""
    _SESSIONS.clear()


def clear_payment(session: SessionState) -> None:
    """Clear pending payment, completed payment, last risk, and ask state."""
    session.active_alert_id = None
    session.pending_payment = None
    session.completed_payment = None
    session.last_risk = None
    session.ask = "none"
