"""FastAPI entrypoint for Bolo Pay."""

from __future__ import annotations

from fastapi import FastAPI

from app.config import get_public_config
from app.mock import get_mock_snapshot

app = FastAPI(title="Bolo Pay", version="0.1.0")


@app.get("/api/config")
async def api_config() -> dict:
    """Return public runtime configuration (booleans only, never secrets)."""
    return get_public_config()


@app.get("/api/mock")
async def api_mock() -> dict:
    """Return mock account, saved payees, bills, and history snapshot."""
    return get_mock_snapshot()
