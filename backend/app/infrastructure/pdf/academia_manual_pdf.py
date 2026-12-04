"""Gerador PDF oficial para o Manual Didático ViabilizA+ Academia (PT & EN)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.catalog.academia_manual import get_academia_manual

_NAVY = colors.HexColor("#0B2265")
_GOLD = colors.HexColor("#F5A623")
_CREAM = colors.HexColor("#F8FAFC")
_WARM = colors.HexColor("#FFFBEB")
_BORDER = colors.HexColor("#CBD5E1")
_DARK = colors.HexColor("#0F172A")
_MUTED = colors.HexColor("#475569")


def _esc(val: Any) -> str:
    return escape(str(val or ""))


def generate_academia_manual_pdf(
    *,
    language: str = "pt",
    chapter_id: str | None = None,
) -> bytes:
    """Gera o Manual Didático ViabilizA+ Academia em PDF (completo ou capítulo específico)."""
    manual = get_academia_manual(language)
    is_en = manual["language"] == "en"

    chapters = manual["chapters"]
    if chapter_id:
        filtered = [c for c in chapters if c["id"] == chapter_id]
        if filtered:
            chapters = filtered

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=manual["title"],
        author="ViabilizA+ Academia · África",
    )

    styles = getSampleStyleSheet()
    s_cover_tag = ParagraphStyle("AcCovTag", parent=styles["Normal"], fontSize=9, textColor=_GOLD, fontName="Helvetica-Bold", spaceAfter=6)
    s_cover_title = ParagraphStyle("AcCovTitle", parent=styles["Title"], fontSize=22, leading=26, textColor=_NAVY, fontName="Helvetica-Bold", alignment=0, spaceAfter=8)
    s_cover_sub = ParagraphStyle("AcCovSub", parent=styles["Normal"], fontSize=11, leading=15, textColor=_MUTED, spaceAfter=14)
    s_h1 = ParagraphStyle("AcH1", parent=styles["Heading1"], fontSize=14, leading=18, textColor=_NAVY, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4)
    s_h2 = ParagraphStyle("AcH2", parent=styles["Heading2"], fontSize=11, leading=14, textColor=_NAVY, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4)
    s_body = ParagraphStyle("AcBody", parent=styles["Normal"], fontSize=9.2, leading=13, textColor=_DARK, spaceAfter=5)
    s_muted = ParagraphStyle("AcMuted", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=_MUTED, spaceAfter=5)
    s_formula = ParagraphStyle("AcFormula", parent=styles["Normal"], fontSize=9.5, leading=13, fontName="Courier-Bold", textColor=_NAVY)

    story: list[Any] = []

    # ── Capa ────────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 1.2 * cm))
    story.append(Paragraph(_esc(manual["edition"].upper()), s_cover_tag))
    story.append(Paragraph(_esc(manual["title"]), s_cover_title))
    story.append(Paragraph(_esc(manual["subtitle"]), s_cover_sub))

    badges_tbl = Table(
        [[_esc(" · ".join(manual["alignment_badges"]))]],
        colWidths=[doc.width],
    )
    badges_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(badges_tbl)
    story.append(Spacer(1, 0.5 * cm))
    story.append(
        Paragraph(
            f"<b>{('Target Audience' if is_en else 'Público-Alvo')}:</b> {_esc(manual['audience'])}",
            s_body,
        )
    )
    story.append(
        Paragraph(
            f"<b>{('Published' if is_en else 'Edição Gerada em')}:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d')} · ViabilizA+ África Reference Press",
            s_muted,
        )
    )
    story.append(Spacer(1, 0.5 * cm))

    # Índice Sumário
    toc_rows = [[("Chapter" if is_en else "Capítulo"), ("Scope & Curriculum Alignment" if is_en else "Âmbito & Alinhamento Curricular")]]
    for ch in chapters:
        toc_rows.append([f"{ch['code']} — {ch['title']}", f"{ch['subtitle']}\n({ch['curriculum_alignment']})"])
    toc_tbl = Table(toc_rows, colWidths=[5.6 * cm, doc.width - 5.6 * cm])
    toc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(toc_tbl)
    story.append(PageBreak())

    # ── Capítulos e Fórmulas ────────────────────────────────────────────────────
    for idx_ch, ch in enumerate(chapters):
        story.append(Paragraph(f"{_esc(ch['code'])} · {_esc(ch['title'])}", s_h1))
        story.append(Paragraph(f"<i>{_esc(ch['subtitle'])}</i> — {_esc(ch['curriculum_alignment'])}", s_muted))
        story.append(Paragraph(_esc(ch["summary"]), s_body))
        story.append(Spacer(1, 0.2 * cm))

        for topic in ch.get("topics", []):
            story.append(Paragraph(_esc(topic["title"]), s_h2))

            f_box = Table([[Paragraph(_esc(topic["formula"]), s_formula)]], colWidths=[doc.width])
            f_box.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), _CREAM),
                        ("LINEBEFORE", (0, 0), (0, -1), 3, _GOLD),
                        ("BOX", (0, 0), (-1, -1), 0.5, _BORDER),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ("LEFTPADDING", (0, 0), (-1, -1), 9),
                    ]
                )
            )
            story.append(f_box)
            story.append(Spacer(1, 0.15 * cm))

            var_rows = [[("Variable" if is_en else "Variável"), ("Definition" if is_en else "Significado / Interpretação")]]
            for v in topic.get("variables", []):
                var_rows.append([v["symbol"], Paragraph(_esc(v["meaning"]), s_body)])
            var_tbl = Table(var_rows, colWidths=[3.0 * cm, doc.width - 3.0 * cm])
            var_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                        ("GRID", (0, 0), (-1, -1), 0.35, _BORDER),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(var_tbl)
            story.append(Spacer(1, 0.15 * cm))

            ex = topic["worked_example"]
            ex_lines = (
                f"<b>{_esc(ex['title'])}</b><br/>"
                f"<i>{('Inputs' if is_en else 'Dados')}:</i> {_esc(ex['inputs'])}<br/>"
                + "<br/>".join(_esc(stp) for stp in ex.get("steps", []))
                + f"<br/><b>{('Result' if is_en else 'Resultado')}:</b> {_esc(ex['result'])} — {_esc(ex['interpretation'])}"
            )
            story.append(Paragraph(ex_lines, s_body))

            trap_box = Table(
                [
                    [
                        Paragraph(
                            f"<b>{('Software Engine' if is_en else 'Motor no Software')}:</b> {_esc(topic['software_module'])}<br/>"
                            f"<b>{('Exam / Analyst Trap' if is_en else 'Armadilha de Exame / Análise')}:</b> {_esc(topic['exam_trap'])}",
                            s_muted,
                        )
                    ]
                ],
                colWidths=[doc.width],
            )
            trap_box.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), _WARM),
                        ("BOX", (0, 0), (-1, -1), 0.4, _GOLD),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            story.append(trap_box)
            story.append(Spacer(1, 0.25 * cm))

        if idx_ch < len(chapters) - 1:
            story.append(PageBreak())

    # ── Syllabus Semanal & Bibliografia ─────────────────────────────────────────
    if not chapter_id or chapter_id == "cap6_instructor_syllabus":
        story.append(PageBreak())
        story.append(
            Paragraph(
                "12-Week University Course Syllabus & Practical Labs" if is_en else "Plano de Curso Universitário (12 Semanas) & Laboratórios",
                s_h1,
            )
        )
        syl_rows = [[("Week" if is_en else "Semana"), ("Core Topic" if is_en else "Tema Lectivo"), ("ViabilizA+ Computer Lab" if is_en else "Laboratório no Software")]]
        for w in manual.get("syllabus_weeks", []):
            syl_rows.append([w["week"], Paragraph(_esc(w["theme"]), s_body), Paragraph(_esc(w["lab"]), s_body)])
        syl_tbl = Table(syl_rows, colWidths=[2.3 * cm, 7.7 * cm, doc.width - 10.0 * cm])
        syl_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                    ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(syl_tbl)
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph("Academic & Institutional References" if is_en else "Referências Académicas & Institucionais", s_h2))
        for ref in manual.get("bibliography", []):
            story.append(Paragraph(f"• {_esc(ref)}", s_body))

    doc.build(story)
    return buf.getvalue()
