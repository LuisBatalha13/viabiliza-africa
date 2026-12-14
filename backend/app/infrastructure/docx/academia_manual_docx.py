"""Gerador DOCX editável para o Manual & Syllabus Docente ViabilizA+ Academia."""

from __future__ import annotations

import io

from docx import Document
from docx.shared import Pt, RGBColor

from app.domain.catalog.academia_manual import get_academia_manual
from app.domain.catalog.report_i18n_fr import (
    normalize_report_lang,
    translate_en_to_fr_report_text,
    trilingue,
)


def generate_academia_manual_docx(
    *,
    language: str = "pt",
    chapter_id: str | None = None,
) -> bytes:
    """Exporta o Manual Didático / Syllabus Docente em formato Word (.docx) editável."""
    lang = normalize_report_lang(language)
    manual = get_academia_manual("en" if lang in ("en", "fr") else "pt")
    if lang == "fr":
        def _fr_manual(obj):
            if isinstance(obj, list):
                return [_fr_manual(x) for x in obj]
            if isinstance(obj, dict):
                return {
                    k: (v if k in ("id", "code", "language", "symbol", "week") else _fr_manual(v))
                    for k, v in obj.items()
                }
            if isinstance(obj, str):
                return translate_en_to_fr_report_text(obj)
            return obj

        manual = _fr_manual(manual)
        manual["language"] = "fr"

    chapters = manual["chapters"]
    if chapter_id:
        filtered = [c for c in chapters if c["id"] == chapter_id]
        if filtered:
            chapters = filtered

    doc = Document()
    h1 = doc.add_heading(manual["title"], level=0)
    for r in h1.runs:
        r.font.color.rgb = RGBColor(11, 34, 101)

    sub = doc.add_paragraph(f"{manual['subtitle']} — {manual['edition']}")
    if sub.runs:
        sub.runs[0].italic = True
        sub.runs[0].font.size = Pt(10)

    doc.add_paragraph(
        f"{trilingue(lang, 'Alinhamento Curricular', 'Curriculum Alignment', 'Alignement Académique')}: {' · '.join(manual['alignment_badges'])}"
    )

    for ch in chapters:
        ch_h = doc.add_heading(f"{ch['code']} — {ch['title']}", level=1)
        for r in ch_h.runs:
            r.font.color.rgb = RGBColor(11, 34, 101)
        doc.add_paragraph(f"{ch['subtitle']} ({ch['curriculum_alignment']})")
        doc.add_paragraph(ch["summary"])

        for topic in ch.get("topics", []):
            doc.add_heading(topic["title"], level=2)
            p_eq = doc.add_paragraph(f"{trilingue(lang, 'Fórmula', 'Formula', 'Formule')}: {topic['formula']}")
            if p_eq.runs:
                p_eq.runs[0].bold = True

            for v in topic.get("variables", []):
                doc.add_paragraph(f"• {v['symbol']}: {v['meaning']}")

            ex = topic["worked_example"]
            doc.add_paragraph(f"{ex['title']} — {ex['inputs']}")
            for stp in ex.get("steps", []):
                doc.add_paragraph(f"   {stp}")
            doc.add_paragraph(f"{trilingue(lang, 'Resultado', 'Result', 'Résultat')}: {ex['result']} ({ex['interpretation']})")
            doc.add_paragraph(f"{trilingue(lang, 'Módulo no Software', 'Software Module', 'Module Logiciel')}: {topic['software_module']}")
            doc.add_paragraph(f"{trilingue(lang, 'Armadilha de Exame', 'Exam Note', 'Piège d\'Examen')}: {topic['exam_trap']}")

    if not chapter_id or chapter_id == "cap6_instructor_syllabus":
        doc.add_heading(
            trilingue(
                lang,
                "Plano de Curso Universitário (12 Semanas)",
                "12-Week University Course Syllabus",
                "Programme de Cours Universitaire (12 Semaines)",
            ),
            level=1,
        )
        weeks = manual.get("syllabus_weeks", [])
        tbl = doc.add_table(rows=len(weeks) + 1, cols=3)
        tbl.style = "Table Grid"
        headers = [
            trilingue(lang, "Semana", "Week", "Semaine"),
            trilingue(lang, "Tema Lectivo", "Topic", "Thème du Cours"),
            trilingue(lang, "Laboratório ViabilizA+", "ViabilizA+ Lab", "Atelier ViabilizA+"),
        ]
        for ci, h_txt in enumerate(headers):
            cell = tbl.cell(0, ci)
            cell.text = h_txt
            if cell.paragraphs and cell.paragraphs[0].runs:
                cell.paragraphs[0].runs[0].bold = True
        for ri, w in enumerate(weeks, start=1):
            tbl.cell(ri, 0).text = w["week"]
            tbl.cell(ri, 1).text = w["theme"]
            tbl.cell(ri, 2).text = w["lab"]

        doc.add_heading(trilingue(lang, "Bibliografia", "Bibliography", "Bibliographie"), level=2)
        for ref in manual.get("bibliography", []):
            doc.add_paragraph(f"• {ref}")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
