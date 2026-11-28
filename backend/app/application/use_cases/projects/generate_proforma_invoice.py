"""Caso de uso: Geração automática de Factura Pró-Forma para o Dossier Documental."""

from __future__ import annotations

from decimal import Decimal
import html as html_lib
import io
import re
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.application.services.proforma_generator_service import ProformaGeneratorService
from app.infrastructure.pdf.chrome_pdf import html_to_pdf


def _html_to_reportlab_fallback(html_content: str) -> bytes:
    """Fallback em ReportLab quando Chrome/Edge headless não está disponível (ex.: Vercel)."""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html_content, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<(br|p|div|tr|li|h[1-6])[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<t[dh][^>]*>", " | ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html_lib.unescape(text)
    lines = [re.sub(r"\s+", " ", line).strip(" |") for line in text.splitlines()]
    lines = [line for line in lines if line]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    story = [Paragraph("<b>Factura Pró-Forma — ViabilizA+ África</b>", styles["Heading2"]), Spacer(1, 10)]
    for line in lines:
        story.append(Paragraph(html_lib.escape(line), styles["Normal"]))
        story.append(Spacer(1, 4))
    doc.build(story)
    return buffer.getvalue()


class GenerateProformaInvoiceUseCase:
    def __init__(self, service: ProformaGeneratorService) -> None:
        self._service = service

    def execute(
        self,
        *,
        sector: str = "agricultura",
        target_budget: Decimal | float | None = None,
        client_name: str | None = None,
        client_tax_id: str | None = None,
        client_address: str | None = None,
        supplier_name: str | None = None,
        supplier_nif: str | None = None,
        custom_items: list[dict[str, Any]] | None = None,
        tax_exempt: bool = True,
    ) -> dict[str, Any]:
        return self._service.generate(
            sector=sector,
            target_budget=target_budget,
            client_name=client_name,
            client_tax_id=client_tax_id,
            client_address=client_address,
            supplier_name=supplier_name,
            supplier_nif=supplier_nif,
            custom_items=custom_items,
            tax_exempt=tax_exempt,
        )

    def render_pdf(self, html: str) -> bytes:
        try:
            return html_to_pdf(html)
        except RuntimeError:
            return _html_to_reportlab_fallback(html)
