"""Gerador de Relatório Técnico Aduaneiro Auditável (VCI-08) em PDF (ReportLab).

Inclui:
- Cabeçalho institucional Viabiliza Customs Intelligence (VCI) + hash SHA-256.
- Identificação da operação (destino, exportação, origem, união aduaneira, Incoterm, HS Code).
- Quadro FOB → CIF → Valor Aduaneiro → Direitos → IEC → IVA → Desembolso de Caixa vs Custo Económico.
- Tabela de rastreabilidade linha-a-linha com estado da regra (``pending`` / ``active``) e fonte legal.
- Aviso legal obrigatório (VFTA-DQ-001).
"""

from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _esc(val: Any) -> str:
    txt = str(val if val is not None else "—")
    return txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_customs_estimate_pdf(
    estimate: dict[str, Any],
    *,
    product_description: str = "Mercadoria Geral",
    hs_code: str | None = None,
    importer_name: str | None = None,
) -> tuple[bytes, str]:
    """Devolve ``(pdf_bytes, sha256_hex)``."""
    digest = hashlib.sha256(
        json.dumps(estimate, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    vals = estimate.get("values") or {}
    ccy = str(estimate.get("currency") or "USD")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Relatório Técnico Aduaneiro — Viabiliza Customs Intelligence",
    )
    styles = getSampleStyleSheet()
    teal = colors.HexColor("#0f766e")
    dark = colors.HexColor("#0f172a")
    muted = colors.HexColor("#475569")
    amber_bg = colors.HexColor("#fef3c7")
    amber_border = colors.HexColor("#f59e0b")

    h_title = ParagraphStyle("vciTitle", parent=styles["Heading1"], fontSize=15, textColor=dark, spaceAfter=4)
    h_sub = ParagraphStyle("vciSub", parent=styles["Normal"], fontSize=9, textColor=muted, spaceAfter=10)
    h_sec = ParagraphStyle("vciSec", parent=styles["Heading2"], fontSize=11, textColor=teal, spaceBefore=10, spaceAfter=5)
    body = ParagraphStyle("vciBody", parent=styles["Normal"], fontSize=8.5, textColor=dark, leading=11.5)
    warn_st = ParagraphStyle("vciWarn", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#78350f"), leading=11)

    story: list[Any] = [
        Paragraph("VIABILIZA CUSTOMS INTELLIGENCE (VCI-08)", h_sub),
        Paragraph("Relatório Técnico de Previsibilidade de Custos & Conformidade Aduaneira", h_title),
        Paragraph(
            f"Emitido em {now_str} · SHA-256: <font size='7'>{digest[:24]}...</font> · "
            f"Estado da Regra: <b>{_esc(estimate.get('rule_status'))}</b>",
            h_sub,
        ),
    ]

    # 1. Identificação da Operação
    story.append(Paragraph("1. Identificação da Operação", h_sec))
    meta_rows = [
        ["Importador", _esc(importer_name or "Não especificado"), "Incoterm", _esc(estimate.get("incoterm"))],
        ["Mercadoria", _esc(product_description), "Código HS (Proposto)", _esc(hs_code or "A classificar")],
        ["Destino", _esc(estimate.get("destination_country")), "União Aduaneira", _esc(estimate.get("customs_union"))],
        ["Exportação", _esc(estimate.get("export_country")), "Origem (Preferência)", _esc(estimate.get("origin_country"))],
        ["Autoridade", _esc(estimate.get("authority")), "Quantidade", _esc(estimate.get("quantity"))],
    ]
    t_meta = Table(meta_rows, colWidths=[32 * mm, 64 * mm, 34 * mm, 48 * mm])
    t_meta.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t_meta)

    # 2. Composição do Valor Aduaneiro & Landed Cost
    def _fmt(v: Any) -> str:
        try:
            return f"{float(v or 0):,.2f} {ccy}"
        except (TypeError, ValueError):
            return f"0.00 {ccy}"

    story.append(Paragraph("2. Valor Aduaneiro, Impostos & Custo Total (Landed Cost)", h_sec))
    calc_rows = [
        ["Componente", f"Montante ({ccy})", "Nota"],
        ["Valor FOB", _fmt(vals.get("fob_value")), "Base mercadoria"],
        ["Frete Adicionado", _fmt(vals.get("freight_added")), "0 se CIF/CFR/DDP"],
        ["Seguro Adicionado", _fmt(vals.get("insurance_added")), "0 se CIF/DDP"],
        ["Valor CIF", _fmt(vals.get("cif_value")), "FOB + Frete + Seguro"],
        ["Valor Aduaneiro", _fmt(vals.get("customs_value")), "CIF ± Ajustamentos"],
        ["Direitos de Importação", _fmt(vals.get("import_duty")), "Conforme regra pautal"],
        ["IEC / Imposto Especial", _fmt(vals.get("iec")), "Conforme legislação"],
        ["IVA (Base Configurável)", _fmt(vals.get("vat")), "Recuperável" if vals.get("vat_recoverable") else "Não recuperável"],
        ["Emolumentos / Outras Taxas", _fmt(vals.get("other_fees")), "Encargos administrativos"],
        ["Logística Local & Outros", _fmt(float(vals.get("local_logistics") or 0) + float(vals.get("other_expenses") or 0)), "Porto, despachante, transporte"],
        ["Desembolso Total de Caixa", _fmt(vals.get("cash_outlay_total")), "Impacto NFM₀ / Tesouraria"],
        ["Custo Económico (líq. IVA rec.)", _fmt(vals.get("economic_cost_total")), "Impacto CAPEX / CMV"],
        ["Custo Unitário Económico", _fmt(vals.get("economic_cost_per_unit")), "Por unidade importada"],
    ]
    t_calc = Table(calc_rows, colWidths=[68 * mm, 48 * mm, 62 * mm])
    t_calc.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), teal),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 11), (-1, 12), colors.HexColor("#ecfdf5")),
                ("FONTNAME", (0, 11), (-1, 13), "Helvetica-Bold"),
                ("ALIGN", (1, 1), (1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(t_calc)

    # 3. Rastreabilidade & Fontes
    story.append(Paragraph("3. Rastreabilidade Tributária (VFTA-DQ-001)", h_sec))
    tr_rows = [["Linha", "Base", "Taxa %", "Montante", "Estado", "Fonte Legal"]]
    for tr in estimate.get("traceability") or []:
        tr_rows.append(
            [
                _esc(tr.get("line")),
                _fmt(tr.get("base")),
                f"{float(tr.get('rate_pct') or 0):.2f}%",
                _fmt(tr.get("amount")),
                _esc(tr.get("status")),
                _esc(tr.get("source") or "Pendente de validação oficial"),
            ]
        )
    t_tr = Table(tr_rows, colWidths=[24 * mm, 32 * mm, 18 * mm, 30 * mm, 26 * mm, 48 * mm])
    t_tr.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), dark),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.2),
                ("ALIGN", (1, 1), (3, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(t_tr)

    # 4. Avisos & Disclaimer Legal
    story.append(Spacer(1, 8))
    warn_lines = "<br/>".join(f"• {_esc(w)}" for w in (estimate.get("warnings") or []))
    disclaimer = _esc(estimate.get("disclaimer") or "Documento de estimativa técnica.")
    box_html = f"<b>Aviso Legal &amp; Limitações (VFTA-DQ-001):</b><br/>{disclaimer}"
    if warn_lines:
        box_html += f"<br/><br/>{warn_lines}"
    t_warn = Table([[Paragraph(box_html, warn_st)]], colWidths=[178 * mm])
    t_warn.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), amber_bg),
                ("BOX", (0, 0), (-1, -1), 0.7, amber_border),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t_warn)

    doc.build(story)
    return buf.getvalue(), digest
