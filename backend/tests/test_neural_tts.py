"""Testes unitários do motor Neural TTS (Gemini / OpenAI + cache SHA-256 + WAV PCM16 + fallback)."""

from __future__ import annotations

import base64
import os
import unittest
from unittest.mock import MagicMock, patch

from app.infrastructure.audio.neural_tts_service import (
    _AUDIO_CACHE,
    _pcm16_to_wav,
    get_tts_status,
    synthesize_neural_speech,
)


class TestNeuralTtsService(unittest.TestCase):
    def setUp(self) -> None:
        _AUDIO_CACHE.clear()

    def test_pcm16_to_wav_produces_valid_riff_header(self) -> None:
        pcm = b"\x00\x01" * 160
        wav = _pcm16_to_wav(pcm, sample_rate=24000)
        self.assertTrue(wav.startswith(b"RIFF"))
        self.assertEqual(wav[8:12], b"WAVE")
        self.assertEqual(len(wav), 44 + len(pcm))

    def test_unconfigured_providers_return_503_browser_fallback(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            st = get_tts_status()
            self.assertFalse(st["neural_enabled"])
            res = synthesize_neural_speech("Olá, bem-vindo ao Viabiliza+Africa.", locale="pt")
            self.assertFalse(res["ok"])
            self.assertEqual(res["status_code"], 503)
            self.assertEqual(res["fallback"], "browser_speech")

    @patch("app.infrastructure.audio.neural_tts_service.requests.post")
    def test_gemini_tts_wraps_pcm_and_caches_by_sha256(self, mock_post: MagicMock) -> None:
        pcm = b"\x10\x20" * 100
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "inlineData": {
                                    "mimeType": "audio/L16;codec=pcm;rate=24000",
                                    "data": base64.b64encode(pcm).decode("ascii"),
                                }
                            }
                        ]
                    }
                }
            ]
        }
        mock_post.return_value = mock_resp

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini-key"}, clear=True):
            first = synthesize_neural_speech("Análise financeira concluída.", locale="pt", rate=1.0)
            self.assertTrue(first["ok"])
            self.assertEqual(first["provider"], "gemini")
            self.assertEqual(first["mime_type"], "audio/wav")
            self.assertEqual(first["cache"], "MISS")
            self.assertTrue(first["audio"].startswith(b"RIFF"))

            second = synthesize_neural_speech("Análise financeira concluída.", locale="pt", rate=1.0)
            self.assertTrue(second["ok"])
            self.assertEqual(second["cache"], "HIT")
            self.assertEqual(mock_post.call_count, 1)

    @patch("app.infrastructure.audio.neural_tts_service.requests.post")
    def test_openai_tts_returns_mp3_when_preferred(self, mock_post: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = b"ID3fake-mp3-audio-bytes"
        mock_post.return_value = mock_resp

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-openai-key", "TTS_PROVIDER": "openai"}, clear=True):
            res = synthesize_neural_speech("Executive summary ready.", locale="en", rate=1.1)
            self.assertTrue(res["ok"])
            self.assertEqual(res["provider"], "openai")
            self.assertEqual(res["mime_type"], "audio/mpeg")
            self.assertEqual(res["audio"], b"ID3fake-mp3-audio-bytes")


if __name__ == "__main__":
    unittest.main()
