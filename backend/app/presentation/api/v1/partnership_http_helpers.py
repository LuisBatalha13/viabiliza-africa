"""Helpers HTTP partilhados entre Summit e Marketing CRM para Parcerias & Anexos."""

from __future__ import annotations

import base64
import io
import re
from uuid import UUID

from flask import jsonify, send_file

from app.infrastructure.supabase.partnerships_repository import SupabasePartnershipsRepository

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def handle_create_partnership(
    repo: SupabasePartnershipsRepository,
    body: dict,
    *,
    created_by: UUID | None = None,
    default_source: str = "summit_portal",
    allow_public_status: bool = True,
):
    name = str(body.get("institution_name") or "").strip()
    email = str(body.get("contact_email") or "").strip().lower()
    if len(name) < 2 or not _EMAIL_RE.match(email):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Indique o nome da instituição e um e-mail de contacto válido.",
                    }
                }
            ),
            400,
        )

    payload = dict(body)
    payload["institution_name"] = name
    payload["contact_email"] = email
    payload.setdefault("source", default_source)
    if not allow_public_status:
        payload["status"] = "proposal_sent" if body.get("attachment") else "prospect"
        payload["show_in_public_feed"] = False

    try:
        item = repo.create_partnership(payload, created_by=created_by)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400

    att_payload = body.get("attachment")
    attached_doc = None
    if isinstance(att_payload, dict) and att_payload.get("file_data_b64") and item.get("id"):
        try:
            attached_doc = repo.add_attachment(
                {
                    **att_payload,
                    "partnership_id": item["id"],
                    "uploaded_by_label": str(body.get("contact_name") or email)[:160],
                }
            )
        except ValueError as exc:
            return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400

    return jsonify({"item": item, "attachment": attached_doc}), 201


def handle_add_attachment(
    repo: SupabasePartnershipsRepository,
    body: dict,
    *,
    uploaded_by_label: str | None = None,
):
    try:
        saved = repo.add_attachment(
            {
                **body,
                "uploaded_by_label": uploaded_by_label or body.get("uploaded_by_label"),
            }
        )
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify({"item": saved}), 201


def handle_download_attachment(repo: SupabasePartnershipsRepository, att_id: UUID):
    att = repo.get_attachment(att_id, include_data=True)
    if att is None:
        return jsonify({"error": {"code": "not_found", "message": "Anexo não encontrado."}}), 404
    raw_bytes = base64.b64decode(att["file_data_b64"])
    return send_file(
        io.BytesIO(raw_bytes),
        mimetype=att.get("mime_type") or "application/octet-stream",
        as_attachment=True,
        download_name=att.get("file_name") or "documento_parceria",
    )
