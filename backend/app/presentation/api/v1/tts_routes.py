"""Rotas de Narração Neural TTS (Gemini / OpenAI) com cache SHA-256 e protecção por autenticação."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from app.infrastructure.audio.neural_tts_service import get_tts_status, synthesize_neural_speech
from app.presentation.decorators.rbac import require_auth

tts_bp = Blueprint("tts", __name__, url_prefix="/api/v1/tts")


@tts_bp.get("/status")
@require_auth
def tts_status():
    """Informa o cliente se o motor Neural TTS (Gemini/OpenAI) está activo."""
    return jsonify(get_tts_status()), 200


@tts_bp.post("/synthesize")
@require_auth
def tts_synthesize():
    """Sintetiza texto em áudio neural equalizado (WAV/MP3) com cache SHA-256."""
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("text") or "")
    locale = str(payload.get("locale") or "pt")
    try:
        rate = float(payload.get("rate") or 1.0)
    except (TypeError, ValueError):
        rate = 1.0

    result = synthesize_neural_speech(text, locale=locale, rate=rate)
    if not result.get("ok"):
        return (
            jsonify(
                {
                    "error": result.get("error", "tts_unavailable"),
                    "fallback": result.get("fallback", "browser_speech"),
                }
            ),
            int(result.get("status_code") or 503),
        )

    resp = Response(result["audio"], status=200, mimetype=result["mime_type"])
    resp.headers["X-TTS-Provider"] = str(result["provider"])
    resp.headers["X-TTS-Cache"] = str(result["cache"])
    resp.headers["Cache-Control"] = "private, max-age=86400"
    return resp
