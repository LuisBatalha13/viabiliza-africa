"""Testes unitários da Fase 2 do Morning Call Original (migração 077 + Admin CRUD + sanitização URL)."""

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock

from flask import Flask, g

from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.presentation.api.v1.market_routes import (
    extract_safe_youtube_video_id,
    markets_bp,
    public_markets_bp,
    sanitize_public_https_url,
)


class TestMorningCallPhase2(unittest.TestCase):
    def test_youtube_id_extraction_safe_variants(self) -> None:
        self.assertEqual(extract_safe_youtube_video_id("https://youtu.be/dQw4w9WgXcQ"), "dQw4w9WgXcQ")
        self.assertEqual(
            extract_safe_youtube_video_id("https://www.youtube.com/watch?v=abc123DEF45&t=10"),
            "abc123DEF45",
        )
        self.assertEqual(
            extract_safe_youtube_video_id("https://www.youtube.com/live/LiveId_98765"),
            "LiveId_98765",
        )
        self.assertIsNone(extract_safe_youtube_video_id("javascript:alert(1)"))
        self.assertIsNone(extract_safe_youtube_video_id("https://evil.example/watch?v=abc123DEF45"))

    def test_sanitize_public_https_url_blocks_unsafe_targets(self) -> None:
        self.assertEqual(
            sanitize_public_https_url("https://www.youtube.com/@viabilizaafrica"),
            "https://www.youtube.com/@viabilizaafrica",
        )
        for bad in (
            "javascript:alert(1)",
            "http://www.youtube.com/@viabiliza",
            "https://localhost/admin",
            "https://127.0.0.1/internal",
            "https://169.254.169.254/latest/meta-data/",
        ):
            with self.assertRaises(ValidationError):
                sanitize_public_https_url(bad)

    def test_migration_077_has_strict_rls_and_revokes(self) -> None:
        sql_path = Path(__file__).resolve().parents[1] / "migrations" / "supabase" / "077_morning_call_episodes.sql"
        sql = sql_path.read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS public.morning_call_episodes", sql)
        self.assertIn("ENABLE ROW LEVEL SECURITY", sql)
        self.assertIn("REVOKE ALL ON TABLE public.morning_call_episodes FROM anon, authenticated", sql)
        self.assertIn("TO service_role", sql)

    def test_admin_routes_fail_closed_for_non_admin_and_allow_admin(self) -> None:
        app = Flask(__name__)
        mock_repo = MagicMock()
        mock_repo.list_morning_call_episodes.return_value = {"items": [], "migration_required": False}
        mock_repo.create_morning_call_episode.return_value = {
            "item": {"id": "11111111-1111-1111-1111-111111111111", "episode_number": 1, "title": "Abertura BODIVA"},
            "migration_required": False,
        }
        mock_container = SimpleNamespace(market_repository=mock_repo)
        markets_bp.container = mock_container  # type: ignore[attr-defined]
        public_markets_bp.container = mock_container  # type: ignore[attr-defined]

        current_role = {"role": UserRole.USER}

        @app.before_request
        def _inject_user():
            if current_role["role"] is not None:
                g.current_user = SimpleNamespace(id="00000000-0000-0000-0000-000000000001", role=current_role["role"])

        app.register_blueprint(markets_bp)
        app.register_blueprint(public_markets_bp)
        client = app.test_client()

        # Public endpoint works without auth
        current_role["role"] = None
        pub = client.get("/api/v1/public/markets/morning-call/episodes")
        self.assertEqual(pub.status_code, 200)

        # USER rejected with 403 on admin endpoint
        current_role["role"] = UserRole.USER
        denied = client.get("/api/v1/markets/admin/morning-call/episodes")
        self.assertEqual(denied.status_code, 403)

        # ADMIN allowed to list & create
        current_role["role"] = UserRole.ADMIN
        ok_list = client.get("/api/v1/markets/admin/morning-call/episodes")
        self.assertEqual(ok_list.status_code, 200)
        ok_create = client.post(
            "/api/v1/markets/admin/morning-call/episodes",
            json={
                "episode_number": 1,
                "title": "Abertura BODIVA & Câmbio",
                "air_date": "2026-12-24",
                "youtube_url": "https://youtu.be/abc123DEF45",
                "status": "published",
            },
        )
        self.assertEqual(ok_create.status_code, 201)
        mock_repo.create_morning_call_episode.assert_called_once()


if __name__ == "__main__":
    unittest.main()
