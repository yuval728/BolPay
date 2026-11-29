"""Small opt-in live speech roundtrip. Run: python -m scripts.check_providers.

Uses configured credentials server-side, never displays them, never prepares payments.
"""
import asyncio
import base64
import json
from datetime import datetime, timezone
from pathlib import Path
from fastapi import HTTPException
from app.config import load_settings
from app.providers.sarvam import synthesize_speech, transcribe_audio
from app.providers.rate_limit import limiter
from app.nlu.llm import extract_utterance
from app.providers.llm_client import call_llm_json

async def main():
    cfg = load_settings()
    report = {"timestamp": datetime.now(timezone.utc).isoformat(), "sarvam": [], "llm": "not_configured", "phone_verified": False}
    limiter.reset()
    phrases = {"hi": "बिजली का बिल भर दो।", "mr": "माझे वीज बिल भरा.", "en": "Pay my electricity bill."}
    for lang, phrase in phrases.items():
        if not cfg.sarvam_api_key:
            report["sarvam"].append({"language": lang, "status": "not_configured"}); continue
        try:
            audio = await synthesize_speech(phrase, lang, "live-smoke")
            transcript = await transcribe_audio(base64.b64decode(audio["audio_base64"]), "speech.wav", "audio/wav", lang, "live-smoke")
            report["sarvam"].append({"language": lang, "status": "passed", "audio_bytes": len(base64.b64decode(audio["audio_base64"])), "transcript": transcript["text"]})
        except HTTPException as exc:
            report["sarvam"].append({"language": lang, "status": "failed", "http_status": exc.status_code, "error": exc.detail})
    if cfg.llm_api_key:
        raw = await call_llm_json('Return only JSON: {"intent":"pay_person","payee":"Ramesh","payee_known":true,"amount":500,"language":"en"}')
        try:
            parsed = json.loads(raw or "")
            report["llm"] = "passed" if parsed.get("amount") == 500 else "unexpected_response"
        except ValueError:
            report["llm"] = "provider_failed_or_invalid_json"
    path = Path("docs/provider_smoke_results.json")
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
