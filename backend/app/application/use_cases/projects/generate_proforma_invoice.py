"""Caso de uso: Geração automática de Factura Pró-Forma para o Dossier Documental."""

from __future__ import annotations

from decimal import Decimal
import html as html_lib
from html.parser import HTMLParser
import io
import re
import subprocess
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.application.services.proforma_generator_service import ProformaGeneratorService
from app.infrastructure.pdf.chrome_pdf import html_to_pdf


class _ProformaHtmlTableExtractor(HTMLParser):
    """Extrai tabelas e blocos estruturados do HTML da Factura Pró-Forma."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._cur_table: list[list[str]] | None = None
        self._cur_row: list[str] | None = None
        self._cur_cell: list[str] | None = None
        self.headings: list[str] = []
        self._in_heading = False
        self._cur_heading: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "table":
            self._cur_table = []
        elif t == "tr" and self._cur_table is not None:
            self._cur_row = []
        elif t in ("th", "td") and self._cur_row is not None:
            self._cur_cell = []
        elif t in ("h1", "h2") and not self._in_heading:
            self._in_heading = True
            self._cur_heading = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("th", "td") and self._cur_cell is not None and self._cur_row is not None:
            self._cur_row.append(re.sub(r"\s+", " ", "".join(self._cur_cell)).strip())
            self._cur_cell = None
        elif t == "tr" and self._cur_row is not None and self._cur_table is not None:
            if any(self._cur_row):
                self._cur_table.append(self._cur_row)
            self._cur_row = None
        elif t == "table" and self._cur_table is not None:
            if self._cur_table:
                self.tables.append(self._cur_table)
            self._cur_table = None
        elif t in ("h1", "h2") and self._in_heading:
            txt = re.sub(r"\s+", " ", "".join(self._cur_heading)).strip()
            if txt:
                self.headings.append(txt)
            self._in_heading = False

    def handle_data(self, data: str) -> None:
        if self._cur_cell is not None:
            self._cur_cell.append(data)
        if self._in_heading:
            self._cur_heading.append(data)


def _strip_tags(fragment: str) -> str:
    txt = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.IGNORECASE)
    txt = re.sub(r"</?(p|div|li|tr)[^>]*>", "\n", txt, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = html_lib.unescape(txt)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in txt.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _html_to_reportlab_fallback(
    html_content: str,
    *,
    proforma_data: dict[str, Any] | None = None,
) -> bytes:
    """Gera PDF institucional estilizado em ReportLab quando Chrome headless não está disponível (ex.: Vercel)."""
    navy = colors.HexColor("#0F172A")
    teal = colors.HexColor("#0D9488")
    soft_bg = colors.HexColor("#F8FAFC")
    border = colors.HexColor("#CBD5E1")
    text_dark = colors.HexColor("#1E293B")
    text_muted = colors.HexColor("#475569")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="Factura Pró-Forma — ViabilizA+ África",
    )
    base_styles = getSampleStyleSheet()
    st_h = ParagraphStyle("PfHdr", parent=base_styles["Normal"], fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=colors.white)
    st_h_sub = ParagraphStyle("PfHdrSub", parent=base_styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.HexColor("#CCFBF1"))
    st_lbl = ParagraphStyle("PfLbl", parent=base_styles["Normal"], fontName="Helvetica-Bold", fontSize=8, leading=10.5, textColor=teal)
    st_body = ParagraphStyle("PfBody", parent=base_styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=text_dark)
    st_th = ParagraphStyle("PfTh", parent=base_styles["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white)
    st_td = ParagraphStyle("PfTd", parent=base_styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=text_dark)
    st_td_r = ParagraphStyle("PfTdR", parent=st_td, alignment=TA_RIGHT)
    st_td_c = ParagraphStyle("PfTdC", parent=st_td, alignment=TA_CENTER)
    st_sig = ParagraphStyle("PfSig", parent=base_styles["Normal"], fontName="Helvetica", fontSize=8, leading=11, alignment=TA_CENTER, textColor=text_muted)

    story: list[Any] = []

    if isinstance(proforma_data, dict) and proforma_data.get("items"):
        supplier = proforma_data.get("supplier") or {}
        client = proforma_data.get("client") or {}
        inv_num = str(proforma_data.get("invoice_number") or "FP-2026")
        issue_date = str(proforma_data.get("issue_date") or "")
        due_date = str(proforma_data.get("due_date") or "")
        validity = int(proforma_data.get("validity_days") or 90)
        items = list(proforma_data.get("items") or [])
        subtotal = float(proforma_data.get("subtotal") or 0)
        tax_rate = float(proforma_data.get("tax_rate") or 0)
        tax_amount = float(proforma_data.get("tax_amount") or 0)
        total_amount = float(proforma_data.get("total_amount") or 0)
        tax_note = str(proforma_data.get("tax_note") or "")
        terms = list(proforma_data.get("commercial_terms") or [])
    else:
        parser = _ProformaHtmlTableExtractor()
        parser.feed(html_content)
        inv_match = re.search(r"N[ºo°]:</strong>\s*([^<\n]+)", html_content, re.IGNORECASE)
        date_match = re.search(r"Data:</strong>\s*([^<\n]+)", html_content, re.IGNORECASE)
        due_match = re.search(r"Validade:</strong>\s*([^<\n]+)", html_content, re.IGNORECASE)
        inv_num = html_lib.unescape(inv_match.group(1).strip()) if inv_match else "FP-2026"
        issue_date = html_lib.unescape(date_match.group(1).strip()) if date_match else ""
        due_date = html_lib.unescape(due_match.group(1).strip()) if due_match else ""
        validity = 90
        party_blocks = re.findall(r'<div class="party-col">([\s\S]*?)</div>\s*(?=<div class="party-col">|</div>)', html_content)
        supplier_txt = _strip_tags(party_blocks[0]) if len(party_blocks) >= 1 else (parser.headings[0] if parser.headings else "Fornecedor")
        client_txt = _strip_tags(party_blocks[1]) if len(party_blocks) >= 2 else "Promotor do Projecto"
        supplier = {"name": supplier_txt.splitlines()[0] if supplier_txt else "Fornecedor", "raw": supplier_txt}
        client = {"name": client_txt.splitlines()[0] if client_txt else "Cliente", "raw": client_txt}
        items = []
        if parser.tables:
            for row in parser.tables[0][1:]:
                if len(row) >= 5:
                    items.append(
                        {
                            "ref": row[0],
                            "description": row[1],
                            "quantity_str": row[2],
                            "unit_price_str": row[3],
                            "total_price_str": row[4],
                        }
                    )
        totals_rows = parser.tables[1] if len(parser.tables) > 1 else []
        subtotal_str = totals_rows[0][1] if len(totals_rows) > 0 and len(totals_rows[0]) > 1 else "0,00 Kz"
        tax_lbl = totals_rows[1][0] if len(totals_rows) > 1 and len(totals_rows[1]) > 0 else "IVA (0%):"
        tax_str = totals_rows[1][1] if len(totals_rows) > 1 and len(totals_rows[1]) > 1 else "0,00 Kz"
        total_str = totals_rows[2][1] if len(totals_rows) > 2 and len(totals_rows[2]) > 1 else subtotal_str
        sec_blocks = re.findall(r'<div class="section-box">([\s\S]*?)</div>\s*(?=<div class="section-box">|<div class="signatures">)', html_content)
        terms = [_strip_tags(b) for b in sec_blocks]
        tax_note = ""

    # Cabeçalho institucional
    hdr_tbl = Table(
        [
            [
                Paragraph(f"FACTURA PRÓ-FORMA · {html_lib.escape(str(supplier.get('name') or 'ViabilizA+ África'))}", st_h),
                Paragraph(f"<b>Nº {html_lib.escape(inv_num)}</b><br/>Emissão: {html_lib.escape(issue_date)}<br/>Validade: {html_lib.escape(due_date)} ({validity} dias)", st_h_sub),
            ]
        ],
        colWidths=[11.5 * cm, 6.3 * cm],
    )
    hdr_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), navy),
                ("BACKGROUND", (1, 0), (1, 0), teal),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(hdr_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # Blocos Emitente / Promotor
    sup_body = supplier.get("raw") or (
        f"<b>{html_lib.escape(str(supplier.get('name', '—')))}</b><br/>"
        f"NIF: {html_lib.escape(str(supplier.get('nif', '—')))}<br/>"
        f"{html_lib.escape(str(supplier.get('address', 'Luanda, Angola')))}<br/>"
        f"Tel: {html_lib.escape(str(supplier.get('phone', '—')))} | {html_lib.escape(str(supplier.get('email', '—')))}"
    )
    cli_body = client.get("raw") or (
        f"<b>{html_lib.escape(str(client.get('name', '—')))}</b><br/>"
        f"NIF/BI: {html_lib.escape(str(client.get('tax_id', '—')))}<br/>"
        f"{html_lib.escape(str(client.get('address', 'Angola')))}"
    )
    parties_tbl = Table(
        [
            [Paragraph("EMITENTE / FORNECEDOR CREDENCIADO", st_lbl), Paragraph("CLIENTE / PROMOTOR DO PROJECTO", st_lbl)],
            [Paragraph(sup_body.replace("\n", "<br/>"), st_body), Paragraph(cli_body.replace("\n", "<br/>"), st_body)],
        ],
        colWidths=[8.9 * cm, 8.9 * cm],
    )
    parties_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), soft_bg),
                ("BOX", (0, 0), (-1, -1), 0.6, border),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, border),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(parties_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # Tabela de Itens
    tbl_rows = [[
        Paragraph("REF", st_th),
        Paragraph("DESCRIÇÃO DO EQUIPAMENTO / ESPECIFICAÇÃO TÉCNICA", st_th),
        Paragraph("QTD", ParagraphStyle("PfThC", parent=st_th, alignment=TA_CENTER)),
        Paragraph("PREÇO UNIT.", ParagraphStyle("PfThR", parent=st_th, alignment=TA_RIGHT)),
        Paragraph("TOTAL LÍQUIDO", ParagraphStyle("PfThR2", parent=st_th, alignment=TA_RIGHT)),
    ]]
    if items:
        for it in items:
            qty_txt = it.get("quantity_str") or f"{it.get('quantity', 1)} {it.get('unit', 'un')}"
            up_txt = it.get("unit_price_str") or f"{float(it.get('unit_price', 0)):,.2f} Kz"
            tot_txt = it.get("total_price_str") or f"{float(it.get('total_price', 0)):,.2f} Kz"
            tbl_rows.append(
                [
                    Paragraph(html_lib.escape(str(it.get("ref") or "—")), st_td),
                    Paragraph(html_lib.escape(str(it.get("description") or "—")), st_td),
                    Paragraph(html_lib.escape(qty_txt), st_td_c),
                    Paragraph(html_lib.escape(up_txt), st_td_r),
                    Paragraph(f"<b>{html_lib.escape(tot_txt)}</b>", st_td_r),
                ]
            )
    else:
        plain = _strip_tags(html_content)
        tbl_rows.append([Paragraph("—", st_td), Paragraph(html_lib.escape(plain[:300]), st_td), Paragraph("1", st_td_c), Paragraph("—", st_td_r), Paragraph("—", st_td_r)])

    items_tbl = Table(tbl_rows, colWidths=[2.3 * cm, 7.8 * cm, 2.1 * cm, 2.8 * cm, 2.8 * cm], repeatRows=1)
    items_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, soft_bg]),
                ("BOX", (0, 0), (-1, -1), 0.6, border),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, border),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(items_tbl)
    story.append(Spacer(1, 0.3 * cm))

    # Resumo Totais
    if isinstance(proforma_data, dict) and proforma_data.get("items"):
        sub_s = f"{subtotal:,.2f} Kz"
        iva_l = f"IVA ({tax_rate * 100:.0f}%):"
        iva_s = f"{tax_amount:,.2f} Kz"
        tot_s = f"{total_amount:,.2f} Kz"
    else:
        sub_s = subtotal_str
        iva_l = tax_lbl
        iva_s = tax_str
        tot_s = total_str

    tot_tbl = Table(
        [
            ["", Paragraph("Subtotal Ilíquido:", st_td), Paragraph(html_lib.escape(sub_s), st_td_r)],
            ["", Paragraph(html_lib.escape(iva_l), st_td), Paragraph(html_lib.escape(iva_s), st_td_r)],
            ["", Paragraph("<b>TOTAL GERAL (AOA):</b>", st_th), Paragraph(f"<b>{html_lib.escape(tot_s)}</b>", ParagraphStyle("PfTotW", parent=st_th, alignment=TA_RIGHT))],
        ],
        colWidths=[9.8 * cm, 4.2 * cm, 3.8 * cm],
    )
    tot_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (1, 0), (2, 1), soft_bg),
                ("BACKGROUND", (1, 2), (2, 2), teal),
                ("BOX", (1, 0), (2, 2), 0.6, border),
                ("INNERGRID", (1, 0), (2, 2), 0.35, border),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (1, 0), (2, 2), 8),
                ("RIGHTPADDING", (1, 0), (2, 2), 8),
            ]
        )
    )
    story.append(tot_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # Notas Fiscais, Termos e Coordenadas Bancárias
    if tax_note:
        story.append(Paragraph("ENQUADRAMENTO FISCAL", st_lbl))
        story.append(Paragraph(html_lib.escape(tax_note), st_body))
        story.append(Spacer(1, 0.2 * cm))
    if terms:
        story.append(Paragraph("CONDIÇÕES COMERCIAIS E BANCÁRIAS (AVISO 10 BNA / BDA / BFA)", st_lbl))
        for item in terms[:6]:
            story.append(Paragraph(f"• {html_lib.escape(item).replace(chr(10), '<br/>')}", st_body))
        story.append(Spacer(1, 0.2 * cm))
    if isinstance(supplier, dict) and supplier.get("iban"):
        story.append(Paragraph("COORDENADAS BANCÁRIAS PARA CRÉDITO DOCUMENTÁRIO", st_lbl))
        story.append(
            Paragraph(
                f"Banco: <b>{html_lib.escape(str(supplier.get('bank_name', '—')))}</b> · "
                f"IBAN: <b>{html_lib.escape(str(supplier.get('iban', '—')))}</b> · "
                f"SWIFT: {html_lib.escape(str(supplier.get('swift', '—')))}",
                st_body,
            )
        )
        story.append(Spacer(1, 0.45 * cm))

    # Assinaturas
    sig_tbl = Table(
        [
            [
                Paragraph("____________________________________<br/><b>Pela Direcção Comercial do Fornecedor</b><br/>(Assinatura e Carimbo)", st_sig),
                Paragraph("____________________________________<br/><b>Pelo Promotor / Cliente</b><br/>(Submissão Bancária)", st_sig),
            ]
        ],
        colWidths=[8.9 * cm, 8.9 * cm],
    )
    story.append(sig_tbl)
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

    def render_pdf(self, html: str, *, proforma_data: dict[str, Any] | None = None) -> bytes:
        try:
            return html_to_pdf(html)
        except (RuntimeError, OSError, subprocess.SubprocessError):
            return _html_to_reportlab_fallback(html, proforma_data=proforma_data)

    def render_pdf_from_data(self, proforma_data: dict[str, Any]) -> tuple[bytes, dict[str, Any]]:
        html, normalized = self._service.render_html_from_data(proforma_data)
        return self.render_pdf(html, proforma_data=normalized), normalized
