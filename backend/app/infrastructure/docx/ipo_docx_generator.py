"""Gerador DOCX editável para todos os documentos IPO (Valuation, Prospecto, DD, ESG, Pareceres)."""

from __future__ import annotations

import io
import re
from typing import Any

from docx import Document
from docx.shared import Pt, RGBColor

from app.infrastructure.pdf.ipo_reports import _build_sections

_TAG_RE = re.compile(r"<[^>]+>")


def _plain(html_str: str) -> str:
    return _TAG_RE.sub("", html_str or "").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")


class IpoDocxGenerator:
    """Exporta em Word (.docx) qualquer documento do pacote IPO para edição jurídica/consultiva."""

    def generate(self, mandate: Any, val: dict[str, Any], *, doc_type: str = "valuation_10ch", language: str = "pt") -> bytes:
        title, subtitle, chapters = _build_sections(mandate, val, doc_type, language)
        doc = Document()
        h1 = doc.add_heading(title, level=0)
        for run in h1.runs:
            run.font.color.rgb = RGBColor(11, 34, 101)

        p_sub = doc.add_paragraph(subtitle)
        if p_sub.runs:
            p_sub.runs[0].font.size = Pt(10)
            p_sub.runs[0].italic = True

        for ch in chapters:
            h2 = doc.add_heading(ch["heading"], level=1)
            for run in h2.runs:
                run.font.color.rgb = RGBColor(11, 34, 101)
            for p_html in ch["paragraphs"]:
                doc.add_paragraph(_plain(p_html))
            tbl_data = ch.get("table")
            if tbl_data:
                tbl = doc.add_table(rows=len(tbl_data), cols=len(tbl_data[0]))
                tbl.style = "Table Grid"
                for r_i, row in enumerate(tbl_data):
                    for c_i, val_cell in enumerate(row):
                        cell = tbl.cell(r_i, c_i)
                        cell.text = str(val_cell)
                        if r_i == 0 and cell.paragraphs and cell.paragraphs[0].runs:
                            cell.paragraphs[0].runs[0].bold = True

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()
