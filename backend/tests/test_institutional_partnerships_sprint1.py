"""Testes Sprint 1: Parcerias Institucionais, Botão Summit, Anexos de Contacto & Feed Público."""

from __future__ import annotations

import base64
from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask

from app.domain.enums.user_role import UserRole
from app.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher
from app.infrastructure.supabase.partnerships_repository import decode_and_validate_attachment
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.marketing_routes import marketing_bp
from app.presentation.api.v1.summit_routes import summit_bp
from tests.test_summit_2028_portal import _FakeSummitRepo


class _FakePartnershipsRepo:
    def __init__(self) -> None:
        self.partnerships: list[dict] = []
        self.attachments: list[dict] = []

    def list_partnerships(self, *, status=None, partner_type=None, search=None, public_only=False, limit=120):
        items = list(self.partnerships)
        if status:
            items = [x for x in items if x["status"] == status]
        if partner_type:
            items = [x for x in items if x["partner_type"] == partner_type]
        if public_only:
            items = [x for x in items if x.get("show_in_public_feed") and x.get("status") in {"pilot_90d", "active_partner"}]
        if search:
            q = search.lower()
            items = [x for x in items if q in x["institution_name"].lower() or q in (x.get("acronym") or "").lower()]
        for it in items:
            it["attachments_count"] = sum(1 for a in self.attachments if a.get("partnership_id") == it["id"])
        return {"items": items[:limit], "total": len(items), "migration_required": False}

    def get_partnership(self, pid):
        return next((x for x in self.partnerships if x["id"] == str(pid)), None)

    def create_partnership(self, payload: dict, *, created_by=None):
        row = {
            "id": str(uuid4()),
            "institution_name": payload["institution_name"],
            "acronym": payload.get("acronym"),
            "partner_type": payload.get("partner_type") or "professional_order",
            "program_focus": payload.get("program_focus"),
            "country": str(payload.get("country") or "AO").upper(),
            "contact_name": payload.get("contact_name"),
            "contact_email": payload["contact_email"],
            "contact_phone": payload.get("contact_phone"),
            "website_url": payload.get("website_url"),
            "logo_data_uri": payload.get("logo_data_uri"),
            "tagline": payload.get("tagline"),
            "status": payload.get("status") or "prospect",
            "show_in_public_feed": bool(payload.get("show_in_public_feed", False)),
            "protocol_years": int(payload.get("protocol_years") or 3),
            "source": payload.get("source") or "summit_portal",
            "notes": payload.get("notes"),
            "created_by": str(created_by) if created_by else None,
        }
        self.partnerships.append(row)
        return row

    def update_partnership(self, pid, patch: dict):
        it = self.get_partnership(pid)
        if not it:
            return None
        it.update(patch)
        return it

    def delete_partnership(self, pid):
        before = len(self.partnerships)
        self.partnerships = [x for x in self.partnerships if x["id"] != str(pid)]
        return len(self.partnerships) < before

    def list_attachments(self, *, partnership_id=None, marketing_contact_id=None):
        rows = [
            {k: v for k, v in a.items() if k != "file_data_b64"}
            for a in self.attachments
            if (not partnership_id or a.get("partnership_id") == str(partnership_id))
            and (not marketing_contact_id or a.get("marketing_contact_id") == str(marketing_contact_id))
        ]
        return {"items": rows, "total": len(rows), "migration_required": False}

    def get_attachment(self, att_id, *, include_data=False):
        it = next((a for a in self.attachments if a["id"] == str(att_id)), None)
        if not it:
            return None
        return it if include_data else {k: v for k, v in it.items() if k != "file_data_b64"}

    def add_attachment(self, payload: dict):
        if not payload.get("partnership_id") and not payload.get("marketing_contact_id"):
            raise ValueError("Parent required")
        mime, clean_b64, size = decode_and_validate_attachment(
            file_name=payload["file_name"],
            mime_type=payload.get("mime_type"),
            raw_b64_or_data_uri=payload["file_data_b64"],
        )
        row = {
            "id": str(uuid4()),
            "partnership_id": payload.get("partnership_id"),
            "marketing_contact_id": payload.get("marketing_contact_id"),
            "document_type": payload.get("document_type") or "outreach_letter",
            "title": payload.get("title") or payload["file_name"],
            "file_name": payload["file_name"],
            "mime_type": mime,
            "file_size_bytes": size,
            "file_data_b64": clean_b64,
            "uploaded_by_label": payload.get("uploaded_by_label"),
            "notes": payload.get("notes"),
            "created_at": "2026-12-15T14:00:00+00:00",
        }
        self.attachments.append(row)
        return {k: v for k, v in row.items() if k != "file_data_b64"}

    def delete_attachment(self, att_id):
        before = len(self.attachments)
        self.attachments = [a for a in self.attachments if a["id"] != str(att_id)]
        return len(self.attachments) < before

    def list_public_partners_feed(self, *, summit_sponsors=None):
        pub = self.list_partnerships(public_only=True)["items"]
        items = [
            {
                "id": p["id"],
                "institution_name": p["institution_name"],
                "acronym": p.get("acronym") or "",
                "partner_type": p["partner_type"],
                "program_focus": p.get("program_focus") or "",
                "country": p["country"],
                "logo_data_uri": p.get("logo_data_uri") or "",
                "tagline": p.get("tagline") or "",
                "status": p["status"],
                "kind": "institutional_partnership",
            }
            for p in pub
        ]
        seen = {x["institution_name"].lower() for x in items}
        for sp in summit_sponsors or []:
            if sp.get("status") in {"confirmed", "paid"} and sp["organization_name"].lower() not in seen:
                items.append(
                    {
                        "id": sp["id"],
                        "institution_name": sp["organization_name"],
                        "acronym": "",
                        "partner_type": sp.get("tier") or "institutional_partner",
                        "program_focus": "Summit 2028",
                        "country": sp.get("country") or "AO",
                        "logo_data_uri": "",
                        "tagline": "",
                        "status": sp["status"],
                        "kind": "summit_sponsor",
                    }
                )
        return {"items": items, "total": len(items), "migration_required": False}


class TestInstitutionalPartnershipsSprint1(unittest.TestCase):
    def _make_app(self):
        app = Flask(__name__)
        app.config["TESTING"] = True
        register_error_handlers(app)

        @app.before_request
        def _inject_admin():
            from flask import g, request
            if request.headers.get("Authorization") == "Bearer admin-token":
                g.current_user = SimpleNamespace(
                    id=uuid4(),
                    email="admin@viabiliza-africa.com",
                    full_name="Admin ViabilizA",
                    role=UserRole.ADMIN,
                    is_active=True,
                )
            else:
                g.current_user = None

        summit_repo = _FakeSummitRepo()
        partners_repo = _FakePartnershipsRepo()
        hasher = BcryptPasswordHasher()
        container = SimpleNamespace(
            config=SimpleNamespace(JWT_SECRET_KEY="test-secret-key-32-chars-minimum-ok", JWT_ALGORITHM="HS256"),
            summit_repository=summit_repo,
            partnerships_repository=partners_repo,
            marketing_repository=SimpleNamespace(),
            password_hasher=hasher,
        )
        summit_bp.container = container  # type: ignore[attr-defined]
        marketing_bp.container = container  # type: ignore[attr-defined]
        app.register_blueprint(summit_bp)
        app.register_blueprint(marketing_bp)
        return app, summit_repo, partners_repo, hasher

    def test_attachment_validation_accepts_pdf_and_rejects_executable_or_oversize(self):
        pdf_b64 = base64.b64encode(b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n").decode("ascii")
        mime, clean, size = decode_and_validate_attachment(
            file_name="oficio_oea.pdf",
            mime_type="application/pdf",
            raw_b64_or_data_uri=f"data:application/pdf;base64,{pdf_b64}",
        )
        self.assertEqual(mime, "application/pdf")
        self.assertGreater(size, 10)
        self.assertTrue(clean.startswith("JVBERi"))

        with self.assertRaises(ValueError):
            decode_and_validate_attachment(
                file_name="malware.exe",
                mime_type="application/x-msdownload",
                raw_b64_or_data_uri=pdf_b64,
            )

        too_big = base64.b64encode(b"x" * (2 * 1024 * 1024 + 10)).decode("ascii")
        with self.assertRaises(ValueError):
            decode_and_validate_attachment(
                file_name="big.pdf",
                mime_type="application/pdf",
                raw_b64_or_data_uri=too_big,
            )

    def test_public_apply_partnership_manager_activation_and_public_feed(self):
        app, summit_repo, partners_repo, hasher = self._make_app()
        client = app.test_client()

        # Charter inclui os 4 eixos de parceria institucional
        r_ch = client.get("/api/v1/summit/charter")
        self.assertEqual(r_ch.status_code, 200)
        progs = r_ch.get_json()["partnership_programs"]
        self.assertEqual([p["acronym"] for p in progs], ["OEA", "OCPCA", "OEAng", "UNI"])

        # Submissão pública via Botão 4 no Summit com anexo PDF
        pdf_b64 = base64.b64encode(b"%PDF-1.4 OEA Protocol Draft").decode("ascii")
        r_pub = client.post(
            "/api/v1/summit/public/apply-partnership",
            json={
                "institution_name": "Ordem dos Economistas de Angola",
                "acronym": "OEA",
                "partner_type": "professional_order",
                "program_focus": "EAC · Economista Avaliador Certificado",
                "country": "AO",
                "contact_name": "Secretariado OEA",
                "contact_email": "parcerias@oea.ao",
                "attachment": {
                    "document_type": "proposal",
                    "title": "Minuta Protocolo OEA 3 Anos",
                    "file_name": "protocolo_oea.pdf",
                    "file_data_b64": f"data:application/pdf;base64,{pdf_b64}",
                },
            },
        )
        self.assertEqual(r_pub.status_code, 201)
        created_id = r_pub.get_json()["item"]["id"]
        self.assertFalse(r_pub.get_json()["item"]["show_in_public_feed"])
        self.assertIsNotNone(r_pub.get_json()["attachment"])

        # Ainda não está activa nem publicada -> feed público vazio
        r_feed_0 = client.get("/api/v1/public/partners")
        self.assertEqual(r_feed_0.status_code, 200)
        self.assertEqual(r_feed_0.get_json()["total"], 0)

        # Gestor Summit com permissão aprova parceria e publica no Feed de Publicidade
        summit_repo.create_team_member(
            {
                "email": "parcerias@viabiliza-africa.com",
                "full_name": "Gestor Parcerias",
                "password_hash": hasher.hash("Summit2028!"),
                "summit_role": "partnerships_sponsors",
                "permissions": ["manage_sponsors", "view_analytics"],
            }
        )
        tok = client.post(
            "/api/v1/summit/auth/login",
            json={"email": "parcerias@viabiliza-africa.com", "password": "Summit2028!"},
        ).get_json()["summit_token"]

        r_patch = client.patch(
            f"/api/v1/summit/partnerships/{created_id}",
            headers={"X-Summit-Token": tok},
            json={"status": "active_partner", "show_in_public_feed": True, "tagline": "Formação EAC · 3 Anos"},
        )
        self.assertEqual(r_patch.status_code, 200)

        # Adicionar anexo a contacto CRM via Admin Marketing + verificar download
        contact_id = str(uuid4())
        r_att = client.post(
            "/api/v1/admin/marketing/attachments",
            headers={"Authorization": "Bearer admin-token"},
            json={
                "marketing_contact_id": contact_id,
                "document_type": "outreach_letter",
                "title": "Ofício N.º 012 OCPCA",
                "file_name": "oficio_ocpca.pdf",
                "file_data_b64": pdf_b64,
            },
        )
        self.assertEqual(r_att.status_code, 201)
        att_id = r_att.get_json()["item"]["id"]

        r_dl = client.get(
            f"/api/v1/admin/marketing/attachments/{att_id}/download",
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(r_dl.status_code, 200)
        self.assertIn(b"OEA Protocol Draft", r_dl.data)

        # Feed público de publicidade agora exibe a OEA + qualquer patrocinador confirmado
        sp = summit_repo.create_sponsor({"organization_name": "OCPCA Angola", "contact_email": "geral@ocpca.ao", "tier": "institutional_partner"})
        summit_repo.update_sponsor(sp["id"], {"status": "confirmed"})

        r_feed_1 = client.get("/api/v1/public/partners")
        self.assertEqual(r_feed_1.status_code, 200)
        feed_names = [x["institution_name"] for x in r_feed_1.get_json()["items"]]
        self.assertEqual(feed_names, ["Ordem dos Economistas de Angola", "OCPCA Angola"])
