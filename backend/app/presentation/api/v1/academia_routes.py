"""Rotas REST do Manual Didático ViabilizA+ Academia (Reference Manual & Syllabus)."""

from __future__ import annotations

import io

from flask import Blueprint, jsonify, request, send_file

from app.domain.catalog.academia_manual import get_academia_manual
from app.infrastructure.docx.academia_manual_docx import generate_academia_manual_docx
from app.infrastructure.pdf.academia_manual_pdf import generate_academia_manual_pdf
from app.presentation.decorators.rbac import require_auth

academia_bp = Blueprint("academia", __name__, url_prefix="/api/v1/academia")


@academia_bp.get("/manual")
@require_auth
def get_manual_catalog():
    language = (request.args.get("language") or "pt").strip().lower()
    return jsonify(get_academia_manual(language)), 200


@academia_bp.get("/export")
@require_auth
def export_manual_document():
    language = (request.args.get("language") or "pt").strip().lower()
    fmt = (request.args.get("format") or "pdf").strip().lower()
    chapter_id = (request.args.get("chapter") or "").strip() or None

    suffix = f"_{chapter_id}" if chapter_id else ""
    if fmt == "docx":
        content = generate_academia_manual_docx(language=language, chapter_id=chapter_id)
        filename = f"Manual_Didatico_Viabiliza_Academia_{language}{suffix}.docx"
        mimetype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        content = generate_academia_manual_pdf(language=language, chapter_id=chapter_id)
        filename = f"Manual_Didatico_Viabiliza_Academia_{language}{suffix}.pdf"
        mimetype = "application/pdf"

    return send_file(
        io.BytesIO(content),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename,
    )
