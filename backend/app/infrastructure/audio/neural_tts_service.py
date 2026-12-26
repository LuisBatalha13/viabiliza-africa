"""Serviço de Narração Neural TTS (Gemini 2.5 Flash TTS + OpenAI TTS) com cache LRU SHA-256.

- Suporta Google Gemini Neural TTS (`GEMINI_API_KEY` / `GOOGLE_AI_API_KEY`) e OpenAI TTS (`OPENAI_API_KEY`).
- Zero dependências externas adicionais (usa apenas `requests` e stdlib `struct`/`hashlib`/`OrderedDict`).
- Cache em memória por hash SHA-256 de (provider, locale, rate, text) para eliminar custos repetidos.
- Quando nenhuma chave de IA está configurada, sinaliza `fallback="browser_speech"` de forma limpa.
"""

from __future__ import annotations

import base64
from collections import OrderedDict
import hashlib
import logging
import os
import re
import struct
from typing import Any

import requests

logger = logging.getLogger(__name__)

_MAX_TEXT_CHARS = 2200
_CACHE_MAX_ENTRIES = 96
_AUDIO_CACHE: OrderedDict[str, tuple[bytes, str, str]] = OrderedDict()

_GEMINI_VOICES: dict[str, str] = {
    "pt": "Kore",
    "en": "Kore",
    "fr": "Aoede",
}

_OPENAI_VOICES: dict[str, str] = {
    "pt": "onyx",
    "en": "onyx",
    "fr": "alloy",
}

_LOCALE_STYLE_PROMPT: dict[str, str] = {
    "pt": "Lê em português claro, pausado, profissional e institucional, como locutor financeiro de estúdio:",
    "en": "Read in clear, calm, institutional financial broadcast English:",
    "fr": "Lis en français clair, posé et institutionnel, comme un présentateur financier de studio :",
}


def _pcm16_to_wav(pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1, bits_per_sample: int = 16) -> bytes:
    """Envolve áudio PCM-16 linear (formato devolvido pelo Gemini TTS) num cabeçalho RIFF/WAV padrão."""
    byte_rate = sample_rate * channels * (bits_per_sample // 8)
    block_align = channels * (bits_per_sample // 8)
    data_size = len(pcm_bytes)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,  # PCM
        channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        data_size,
    )
    return header + pcm_bytes


def _extract_sample_rate(mime_type: str | None) -> int:
    if not mime_type:
        return 24000
    m = re.search(r"rate=(\d+)", mime_type, re.I)
    if m:
        try:
            sr = int(m.group(1))
            if 8000 <= sr <= 96000:
                return sr
        except ValueError:
            pass
    return 24000


def _sanitize_text(text: str) -> str:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if len(clean) <= _MAX_TEXT_CHARS:
        return clean
    truncated = clean[:_MAX_TEXT_CHARS]
    last_stop = max(truncated.rfind("."), truncated.rfind("!"), truncated.rfind("?"))
    if last_stop >= _MAX_TEXT_CHARS // 2:
        return truncated[: last_stop + 1]
    return truncated.rstrip()


def get_tts_status() -> dict[str, Any]:
    gemini_ready = bool((os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY") or "").strip())
    openai_ready = bool((os.getenv("OPENAI_API_KEY") or "").strip())
    pref = (os.getenv("TTS_PROVIDER") or "auto").strip().lower()
    active: str | None = None
    if pref == "openai" and openai_ready:
        active = "openai"
    elif pref == "gemini" and gemini_ready:
        active = "gemini"
    elif gemini_ready:
        active = "gemini"
    elif openai_ready:
        active = "openai"
    return {
        "neural_enabled": active is not None,
        "active_provider": active,
        "preferred_provider": pref,
        "providers": {
            "gemini": gemini_ready,
            "openai": openai_ready,
        },
        "cache_entries": len(_AUDIO_CACHE),
    }


def _synthesize_gemini(text: str, locale: str, timeout: float) -> tuple[bytes, str] | None:
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY") or "").strip()
    if not api_key:
        return None
    model = (os.getenv("GEMINI_TTS_MODEL") or "gemini-2.5-flash-preview-tts").strip()
    voice_name = (os.getenv("GEMINI_TTS_VOICE") or _GEMINI_VOICES.get(locale, "Kore")).strip()
    style_hint = _LOCALE_STYLE_PROMPT.get(locale, _LOCALE_STYLE_PROMPT["pt"])

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": f"{style_hint}\n\n{text}"},
                ]
            }
        ],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice_name,
                    }
                }
            },
        },
    }
    resp = requests.post(
        url,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        json=payload,
        timeout=timeout,
    )
    if resp.status_code != 200:
        logger.warning("Gemini TTS HTTP %s: %s", resp.status_code, (resp.text or "")[:240])
        return None
    data = resp.json() or {}
    candidates = data.get("candidates") or []
    if not candidates:
        return None
    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    for part in parts:
        inline = part.get("inlineData") or part.get("inline_data")
        if not inline or not inline.get("data"):
            continue
        mime = str(inline.get("mimeType") or inline.get("mime_type") or "")
        raw_audio = base64.b64decode(inline["data"])
        if not raw_audio:
            continue
        if "wav" in mime.lower():
            return raw_audio, "audio/wav"
        if "mpeg" in mime.lower() or "mp3" in mime.lower():
            return raw_audio, "audio/mpeg"
        # Padrão Gemini TTS: audio/L16;codec=pcm;rate=24000 -> embrulhar em WAV válido
        sr = _extract_sample_rate(mime)
        return _pcm16_to_wav(raw_audio, sample_rate=sr), "audio/wav"
    return None


def _synthesize_openai(text: str, locale: str, rate: float, timeout: float) -> tuple[bytes, str] | None:
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        return None
    model = (os.getenv("OPENAI_TTS_MODEL") or "gpt-4o-mini-tts").strip()
    voice = (os.getenv("OPENAI_TTS_VOICE") or _OPENAI_VOICES.get(locale, "onyx")).strip()
    speed = max(0.75, min(1.5, float(rate)))

    resp = requests.post(
        "https://api.openai.com/v1/audio/speech",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "voice": voice,
            "input": text,
            "response_format": "mp3",
            "speed": round(speed, 2),
        },
        timeout=timeout,
    )
    if resp.status_code != 200 or not resp.content:
        return None
    return resp.content, "audio/mpeg"


def synthesize_neural_speech(
    text: str,
    *,
    locale: str = "pt",
    rate: float = 1.0,
    timeout: float = 35.0,
) -> dict[str, Any]:
    """Sintetiza áudio Neural TTS com cache LRU SHA-256 e fallback automático entre provedores."""
    clean_text = _sanitize_text(text)
    if not clean_text:
        return {"ok": False, "error": "empty_text", "status_code": 400}

    norm_locale = locale.strip().lower()[:2]
    if norm_locale not in ("pt", "en", "fr"):
        norm_locale = "pt"
    norm_rate = round(max(0.7, min(1.5, float(rate))), 2)

    status = get_tts_status()
    if not status["neural_enabled"]:
        return {
            "ok": False,
            "error": "neural_tts_not_configured",
            "fallback": "browser_speech",
            "status_code": 503,
        }

    pref = status["preferred_provider"]
    order = ["openai", "gemini"] if pref == "openai" else ["gemini", "openai"]
    cache_key = hashlib.sha256(f"{pref}|{norm_locale}|{norm_rate}|{clean_text}".encode("utf-8")).hexdigest()

    if cache_key in _AUDIO_CACHE:
        _AUDIO_CACHE.move_to_end(cache_key)
        audio_bytes, mime_type, provider = _AUDIO_CACHE[cache_key]
        return {
            "ok": True,
            "audio": audio_bytes,
            "mime_type": mime_type,
            "provider": provider,
            "cache": "HIT",
        }

    for prov in order:
        try:
            res = (
                _synthesize_gemini(clean_text, norm_locale, timeout)
                if prov == "gemini"
                else _synthesize_openai(clean_text, norm_locale, norm_rate, timeout)
            )
        except Exception:
            res = None
        if res is not None:
            audio_bytes, mime_type = res
            _AUDIO_CACHE[cache_key] = (audio_bytes, mime_type, prov)
            _AUDIO_CACHE.move_to_end(cache_key)
            while len(_AUDIO_CACHE) > _CACHE_MAX_ENTRIES:
                _AUDIO_CACHE.popitem(last=False)
            return {
                "ok": True,
                "audio": audio_bytes,
                "mime_type": mime_type,
                "provider": prov,
                "cache": "MISS",
            }

    return {
        "ok": False,
        "error": "neural_tts_upstream_failed",
        "fallback": "browser_speech",
        "status_code": 503,
    }
