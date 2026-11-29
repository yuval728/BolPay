"""Family alert resolution: approve-by-family or confirm-scam business logic."""

from __future__ import annotations

from typing import Any, Literal

from .alert_store import FamilyAlertStore


def resolve_alert(
    store: FamilyAlertStore,
    alert_id: str,
    decision: Literal["approve", "confirm_block"],
) -> dict[str, Any] | None:
    """Resolve a blocked alert as family-approved or confirmed scam.

    Delegates to ``FamilyAlertStore.resolve_alert``.
    """
    return store.resolve_alert(alert_id, decision)
