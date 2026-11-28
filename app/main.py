"""FastAPI entrypoint for Bolo Pay."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import get_public_config
from app.dialog.models import TurnRequest, TurnResponse
from app.dialog.state_machine import process_turn
from app.family.alerts import alert_store
from app.mock import add_trusted_payee, get_mock_snapshot
from app.nlu.llm import extract_utterance
from app.payment.upi import create_simulated_receipt
from app.providers.sarvam import synthesize_speech, transcribe_audio

app = FastAPI(title="Bolo Pay", version="0.1.0")


@app.exception_handler(HTTPException)
async def _http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


class SimulatePaymentRequest(BaseModel):
    payee: str
    amount: int
    bill_type: str | None = None


class TTSRequest(BaseModel):
    text: str
    lang: str = "hi"


class ResolveAlertRequest(BaseModel):
    decision: Literal["approve", "confirm_block"]


class AddTrustedPayeeRequest(BaseModel):
    name: str
    aliases: list[str] | None = None


@app.get("/api/config")
async def api_config() -> dict:
    """Return public runtime configuration (booleans only, never secrets)."""
    return get_public_config()


@app.get("/api/mock")
async def api_mock() -> dict:
    """Return mock account, saved payees, bills, and history snapshot."""
    return get_mock_snapshot()


@app.post("/api/turn", response_model=TurnResponse)
async def api_turn(req: TurnRequest, request: Request) -> TurnResponse:
    """Process one user turn through NLU, deterministic risk engine, and dialog state machine."""
    client_ip = request.client.host if request.client else "local"
    llm_parsed = await extract_utterance(req.text, client_ip=client_ip)
    return process_turn(req, llm_parsed=llm_parsed)


@app.post("/api/payment/simulate")
async def api_payment_simulate(req: SimulatePaymentRequest) -> dict:
    """Generate a clearly labelled simulated payment receipt."""
    return {"receipt": create_simulated_receipt(req.payee, req.amount, req.bill_type)}


@app.get("/api/family/alerts")
async def api_family_alerts() -> dict:
    """Return all recorded family alerts."""
    return {"alerts": alert_store.list_alerts()}


@app.post("/api/family/alerts/{alert_id}/resolve")
async def api_family_resolve_alert(alert_id: str, req: ResolveAlertRequest) -> dict:
    """Resolve a blocked alert as family-approved or confirmed scam, broadcasting via SSE."""
    updated = alert_store.resolve_alert(alert_id, req.decision)
    if not updated:
        raise HTTPException(status_code=404, detail={"error": "alert_not_found"})
    return {"alert": updated}


@app.post("/api/family/payees")
async def api_family_add_payee(req: AddTrustedPayeeRequest) -> dict:
    """Add a family-trusted payee in-memory."""
    if not req.name.strip():
        raise HTTPException(status_code=400, detail={"error": "invalid_name"})
    entry = add_trusted_payee(req.name, req.aliases)
    return {"payee": entry}


@app.get("/api/family/stream")
async def api_family_stream() -> StreamingResponse:
    """Server-Sent Events stream of live family alerts and resolutions."""
    return StreamingResponse(alert_store.stream(), media_type="text/event-stream")


@app.post("/api/stt")
async def api_stt(
    request: Request,
    file: UploadFile = File(...),
    lang_hint: str = Form("auto"),
) -> JSONResponse:
    """Keyed Sarvam STT proxy; returns 503 key_not_set when unkeyed."""
    client_ip = request.client.host if request.client else "local"
    audio_bytes = await file.read()
    result = await transcribe_audio(
        audio_bytes=audio_bytes,
        filename=file.filename or "audio.webm",
        content_type=file.content_type or "audio/webm",
        lang_hint=lang_hint,
        client_ip=client_ip,
    )
    return JSONResponse(result)


@app.post("/api/tts")
async def api_tts(req: TTSRequest, request: Request) -> JSONResponse:
    """Keyed Sarvam TTS proxy; returns 503 key_not_set when unkeyed."""
    client_ip = request.client.host if request.client else "local"
    result = await synthesize_speech(text=req.text, lang=req.lang, client_ip=client_ip)
    return JSONResponse(result)


_DIST_DIR = Path(__file__).resolve().parent.parent / "web" / "dist"
if _DIST_DIR.exists():
    _ASSETS_DIR = _DIST_DIR / "assets"
    if _ASSETS_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")

    @app.get("/")
    async def serve_index() -> FileResponse:
        return FileResponse(str(_DIST_DIR / "index.html"))

    @app.get("/family")
    async def serve_family() -> FileResponse:
        return FileResponse(str(_DIST_DIR / "index.html"))
