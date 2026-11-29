"""Backward-compatible re-export of the family alert store.

Implementation lives in :mod:`app.family.alert_store` (CRUD + SSE) and
:mod:`app.family.alert_resolver` (approve / confirm_block business logic).
"""

from __future__ import annotations

from app.family.alert_resolver import resolve_alert
from app.family.alert_store import FamilyAlertStore

alert_store = FamilyAlertStore()

__all__ = ["alert_store", "FamilyAlertStore", "resolve_alert"]
