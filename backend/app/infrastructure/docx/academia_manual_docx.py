"""Gerador DOCX editável para o Manual & Syllabus Docente ViabilizA+ Academia."""

from __future__ import annotations

import io

from docx import Document
from docx.shared import Pt, RGBColor

from app.domain.catalog.academia_manual import get_academia_manual


def generate_academia_manual_docx(
    *,
    language: str = "pt",
    chapter_id: str | None = None,
) -> bytes:
    """Exporta o Manual Didático / Syllabus Docente em formato Word (.docx) editável."""
    manual = get_academia_manual(language)
    is_en = manual["language"] == "en"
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

    doc.add_paragraph(f"{('Curriculum Alignment' if is_en else 'Alinhamento Curricular')}: {' · '.join(manual['alignment_badges'])}")

    for ch in chapters:
        ch_h = doc.add_heading(f"{ch['code']} — {ch['title']}", level=1)
        for r in ch_h.runs:
            r.font.color.rgb = RGBColor(11, 34, 101)
        doc.add_paragraph(f"{ch['subtitle']} ({ch['curriculum_alignment']})")
        doc.add_paragraph(ch["summary"])

        for topic in ch.get("topics", []):
            doc.add_heading(topic["title"], level=2)
            p_eq = doc.add_paragraph(f"{('Formula' if is_en else 'Fórmula')}: {topic['formula']}")
            if p_eq.runs:
                p_eq.runs[0].bold = True

            for v in topic.get("variables", []):
                doc.add_paragraph(f"• {v['symbol']}: {v['meaning']}")

            ex = topic["worked_example"]
            doc.add_paragraph(f"{ex['title']} — {ex['inputs']}")
            for stp in ex.get("steps", []):
                doc.add_paragraph(f"   {stp}")
            doc.add_paragraph(f"{('Result' if is_en else 'Resultado')}: {ex['result']} ({ex['interpretation']})")
            doc.add_paragraph(f"{('Software Module' if is_en else 'Módulo no Software')}: {topic['software_module']}")
            doc.add_paragraph(f"{('Exam Note' if is_en else 'Armadilha de Exame')}: {topic['exam_trap']}")

    if not chapter_id or chapter_id == "cap6_instructor_syllabus":
        doc.add_heading(
            "12-Week University Course Syllabus" if is_en else "Plano de Curso Universitário (12 Semanas)",
            level=1,
        )
        weeks = manual.get("syllabus_weeks", [])
        tbl = doc.add_table(rows=len(weeks) + 1, cols=3)
        tbl.style = "Table Grid"
        headers = ["Week", "Topic", "ViabilizA+ Lab"] if is_en else ["Semana", "Tema Lectivo", "Laboratório ViabilizA+"]
        for ci, h_txt in enumerate(headers):
            cell = tbl.cell(0, ci)
            cell.text = h_txt
            if cell.paragraphs and cell.paragraphs[0].runs:
                cell.paragraphs[0].runs[0].bold = True
        for ri, w in enumerate(weeks, start=1):
            tbl.cell(ri, 0).text = w["week"]
            tbl.cell(ri, 1).text = w["theme"]
            tbl.cell(ri, 2).text = w["lab"]

        doc.add_heading("Bibliography" if is_en else "Bibliografia", level=2)
        for ref in manual.get("bibliography", []):
            doc.add_paragraph(f"• {ref}")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
