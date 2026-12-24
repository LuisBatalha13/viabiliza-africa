"""Chrome institucional reutilizável para PDFs especializados (P2.4).

Adiciona cabeçalho, rodapé ``Página X de Y``, marca de data UTC e selo de
integridade ``SHA-256`` aos PDFs de mercado (``sovereign_compare_pdf``,
``portfolio_markowitz_pdf``, etc.) sem duplicar código.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def compute_short_sha256(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16].upper()


def make_institutional_canvas_factory(doc_title: str, integrity_hash: str):
    """Retorna um ``canvasmaker`` ReportLab com cabeçalho, rodapé Pág X/Y e SHA-256."""
    date_lbl = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    class _InstitutionalCanvas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states: list[dict] = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total_pages = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self._draw_chrome(total_pages)
                super().showPage()
            super().save()

        def _draw_chrome(self, total_pages: int) -> None:
            w, h = self._pagesize
            # Linha dourada fina no topo
            self.setStrokeColor(colors.HexColor("#C6A43F"))
            self.setLineWidth(1.2)
            self.line(16 * mm, h - 10 * mm, w - 16 * mm, h - 10 * mm)
            self.setFillColor(colors.HexColor("#475569"))
            self.setFont("Helvetica-Bold", 7.2)
            self.drawString(16 * mm, h - 8.5 * mm, "VIABILIZA+MARKETS")
            self.setFont("Helvetica", 7.0)
            self.drawRightString(w - 16 * mm, h - 8.5 * mm, doc_title[:70])

            # Rodapé institucional
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(16 * mm, 12 * mm, w - 16 * mm, 12 * mm)
            self.setFillColor(colors.HexColor("#64748B"))
            self.setFont("Helvetica", 6.8)
            self.drawString(16 * mm, 8.2 * mm, f"{date_lbl}  ·  SHA-256: {integrity_hash}")
            self.drawRightString(w - 16 * mm, 8.2 * mm, f"{self._pageNumber} / {total_pages}")

    return _InstitutionalCanvas
