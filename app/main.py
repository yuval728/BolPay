"""FastAPI entrypoint for Bolo Pay."""

from __future__ import annotations

import structlog
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import get_public_config
from app.dialog.models import TurnRequest, TurnResponse
from app.dialog.state_machine import process_turn
from app.family.alerts import alert_store
from app.logging import api_logger
from app.mock import add_trusted_payee, get_mock_snapshot
from app.nlu.llm import extract_utterance
from app.payment.upi import create_simulated_receipt
from app.providers.sarvam import synthesize_speech, transcribe_audio

main_logger = structlog.get_logger("bolo_pay.main")

app = FastAPI(title="Bolo Pay", version="0.1.0")


@app.exception_handler(HTTPException)
async def _http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


class SimulatePaymentRequest(BaseModel):
    payee: str
    amount: int = Field(gt=0, strict=True)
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
    main_logger.info("config_request")
    return get_public_config()


@app.get("/api/mock")
async def api_mock() -> dict:
    """Return mock account, saved payees, bills, and history snapshot."""
    main_logger.info("mock_snapshot_request")
    return get_mock_snapshot()


@app.post("/api/turn", response_model=TurnResponse)
async def api_turn(req: TurnRequest, request: Request) -> TurnResponse:
    """Process one user turn through NLU, deterministic risk engine, and dialog state machine."""
    start_time = time.monotonic()
    client_ip = request.client.host if request.client else "local"
    main_logger.info(
        "turn_request_start",
        client_ip=client_ip,
        session_id=req.session_id,
        text=req.text[:200],
        lang_hint=req.lang_hint,
        confidence=req.confidence,
    )
    try:
        llm_parsed = await extract_utterance(req.text, client_ip=client_ip)
        resp = process_turn(req, llm_parsed=llm_parsed)
        main_logger.info(
            "turn_request_end",
            client_ip=client_ip,
            session_id=req.session_id,
            intent=resp.intent,
            risk_level=resp.risk.level,
            risk_score=resp.risk.score,
            state=resp.state,
            payment_status=resp.payment.status,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        return resp
    except Exception as exc:
        main_logger.error(
            "turn_request_error",
            client_ip=client_ip,
            session_id=req.session_id,
            error=str(exc),
            error_type=type(exc).__name__,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
        )
        raise


@app.post("/api/payment/simulate")
async def api_payment_simulate(req: SimulatePaymentRequest) -> dict:
    """Generate a clearly labelled simulated payment receipt."""
    main_logger.info(
        "payment_simulate_start",
        payee=req.payee,
        amount=req.amount,
        bill_type=req.bill_type,
    )
    try:
        result = {"receipt": create_simulated_receipt(req.payee, req.amount, req.bill_type)}
        main_logger.info(
            "payment_simulate_end",
            payee=req.payee,
            amount=req.amount,
            receipt_id=result["receipt"]["receipt_id"],
        )
        return result
    except Exception as exc:
        main_logger.error(
            "payment_simulate_error",
            payee=req.payee,
            amount=req.amount,
            error=str(exc),
            error_type=type(exc).__name__,
        )
        raise


@app.get("/api/family/alerts")
async def api_family_alerts() -> dict:
    """Return all recorded family alerts."""
    main_logger.info("family_alerts_request")
    return {"alerts": alert_store.list_alerts()}


@app.post("/api/family/alerts/{alert_id}/resolve")
async def api_family_resolve_alert(alert_id: str, req: ResolveAlertRequest) -> dict:
    """Resolve a blocked alert as family-approved or confirmed scam, broadcasting via SSE."""
    main_logger.info(
        "family_resolve_alert_start",
        alert_id=alert_id,
        decision=req.decision,
    )
    try:
        try:
            updated = alert_store.resolve_alert(alert_id, req.decision)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail={"error": "stale_or_incomplete_payment"}) from exc
        if not updated:
            main_logger.warning(
                "family_resolve_alert_not_found",
                alert_id=alert_id,
            )
            raise HTTPException(status_code=404, detail={"error": "alert_not_found"})
        main_logger.info(
            "family_resolve_alert_end",
            alert_id=alert_id,
            decision=req.decision,
            resolved_alert_id=updated["id"],
        )
        return {"alert": updated}
    except HTTPException:
        raise
    except Exception as exc:
        main_logger.error(
            "family_resolve_alert_error",
            alert_id=alert_id,
            decision=req.decision,
            error=str(exc),
            error_type=type(exc).__name__,
        )
        raise


@app.post("/api/family/payees")
async def api_family_add_payee(req: AddTrustedPayeeRequest) -> dict:
    """Add a family-trusted payee in-memory."""
    main_logger.info(
        "family_add_payee_start",
        name=req.name,
        aliases=req.aliases,
    )
    try:
        entry = add_trusted_payee(req.name, req.aliases)
        main_logger.info(
            "family_add_payee_end",
            name=req.name,
            payee_id=entry["id"],
        )
        return {"payee": entry}
    except Exception as exc:
        main_logger.error(
            "family_add_payee_error",
            name=req.name,
            aliases=req.aliases,
            error=str(exc),
            error_type=type(exc).__name__,
        )
        raise


@app.get("/api/family/stream")
async def api_family_stream() -> StreamingResponse:
    """Server-Sent Events stream of live family alerts and resolutions."""
    main_logger.info("family_stream_request")
    return StreamingResponse(alert_store.stream(), media_type="text/event-stream")


@app.post("/api/stt")
async def api_stt(
    request: Request,
    file: UploadFile = File(...),
    lang_hint: str = Form("auto"),
) -> JSONResponse:
    """Keyed Sarvam STT proxy; returns 503 key_not_set when unkeyed."""
    start_time = time.monotonic()
    client_ip = request.client.host if request.client else "local"
    audio_bytes = await file.read(5 * 1024 * 1024 + 1)
    main_logger.info(
        "api_stt_entry",
        client_ip=client_ip,
        lang_hint=lang_hint,
        file_size=len(audio_bytes),
        filename=file.filename,
    )
    try:
        result = await transcribe_audio(
            audio_bytes=audio_bytes,
            filename=file.filename or "audio.webm",
            content_type=file.content_type or "audio/webm",
            lang_hint=lang_hint,
            client_ip=client_ip,
        )
        main_logger.info(
            "api_stt_end",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
            success=result.get("text", "") != "",
        )
        return JSONResponse(result)
    except Exception as exc:
        main_logger.error(
            "api_stt_error",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
            error=str(exc),
            error_type=type(exc).__name__,
        )
        raise


@app.post("/api/tts")
async def api_tts(req: TTSRequest, request: Request) -> JSONResponse:
    """Keyed Sarvam TTS proxy; returns 503 key_not_set when unkeyed."""
    start_time = time.monotonic()
    client_ip = request.client.host if request.client else "local"
    main_logger.info(
        "api_tts_entry",
        client_ip=client_ip,
        text=req.text[:200],
        lang=req.lang,
    )
    try:
        result = await synthesize_speech(text=req.text, lang=req.lang, client_ip=client_ip)
        main_logger.info(
            "api_tts_end",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
            success=result.get("audio_base64") is not None,
            cached=result.get("cached"),
        )
        return JSONResponse(result)
    except Exception as exc:
        main_logger.error(
            "api_tts_error",
            client_ip=client_ip,
            duration_ms=round((time.monotonic() - start_time) * 1000, 2),
            error=str(exc),
            error_type=type(exc).__name__,
        )
        raise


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