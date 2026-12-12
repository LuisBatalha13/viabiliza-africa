"""Gerador de Relatório Executivo PDF — ViabilizA+ InvestControl 360 (Performance Pós-Aprovação)."""

from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any

from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.catalog.country_packs import get_country_official_language
from app.infrastructure.pdf.editorial_layouts import (
    PARETO_LINE,
    PARETO_NAVY,
    PARETO_PINE_HEX,
    build_pareto_cover_flowables,
    draw_pareto_cover_background,
)
from app.infrastructure.pdf.report_themes import get_report_theme


def _build_scurve_drawing(s_curve: list[dict], *, currency: str, en: bool) -> Drawing:
    """Desenha gráfico vectorial Curva S EVM (PV vs EV vs AC) directamente em ReportLab."""
    w, h = 17.8 * cm, 6.4 * cm
    d = Drawing(w, h)
    pts = s_curve if s_curve else [{"period": "M1", "pv": 0, "ev": 0, "ac": 0}, {"period": "Atual", "pv": 0, "ev": 0, "ac": 0}]
    if len(pts) == 1:
        pts = [{"period": "T0", "pv": 0, "ev": 0, "ac": 0}, pts[0]]

    title = (
        f"S-Curve EVM — Cumulative Performance ({currency})"
        if en
        else f"Curva S (EVM) — Desempenho Acumulado ({currency})"
    )
    d.add(String(0, h - 12, title, fontName="Helvetica-Bold", fontSize=9.5, fillColor=PARETO_NAVY))

    pv_pts = [(i, float(p.get("pv") or 0)) for i, p in enumerate(pts)]
    ev_pts = [(i, float(p.get("ev") or 0)) for i, p in enumerate(pts)]
    ac_pts = [(i, float(p.get("ac") or 0)) for i, p in enumerate(pts)]
    max_y = max([v for _, v in pv_pts + ev_pts + ac_pts] + [1.0])

    lp = LinePlot()
    lp.x = 1.4 * cm
    lp.y = 1.0 * cm
    lp.width = w - 2.0 * cm
    lp.height = h - 2.3 * cm
    lp.data = [pv_pts, ev_pts, ac_pts]
    lp.lines[0].strokeColor = colors.HexColor("#64748B")
    lp.lines[0].strokeWidth = 1.8
    lp.lines[0].strokeDashArray = [4, 2]
    lp.lines[1].strokeColor = colors.HexColor("#0B2265")
    lp.lines[1].strokeWidth = 2.4
    lp.lines[2].strokeColor = colors.HexColor("#D97706")
    lp.lines[2].strokeWidth = 2.0
    lp.xValueAxis.valueMin = 0
    lp.xValueAxis.valueMax = max(1, len(pts) - 1)
    lp.xValueAxis.valueStep = 1
    lp.xValueAxis.labelTextFormat = lambda idx: str(pts[int(round(idx))].get("period") or "") if 0 <= int(round(idx)) < len(pts) else ""
    lp.xValueAxis.labels.fontSize = 7.2
    lp.yValueAxis.valueMin = 0
    lp.yValueAxis.valueMax = max_y * 1.12
    lp.yValueAxis.labels.fontSize = 7.2
    lp.yValueAxis.labelTextFormat = "%0.0f"
    d.add(lp)

    leg = Legend()
    leg.x = 1.4 * cm
    leg.y = 0.35 * cm
    leg.fontName = "Helvetica"
    leg.fontSize = 7.5
    leg.alignment = "right"
    leg.columnMaximum = 1
    leg.colorNamePairs = [
        (colors.HexColor("#64748B"), "PV (Planned)" if en else "PV (Planeado)"),
        (colors.HexColor("#0B2265"), "EV (Earned Value)" if en else "EV (Valor Agregado)"),
        (colors.HexColor("#D97706"), "AC (Actual Cost)" if en else "AC (Custo Real)"),
    ]
    d.add(leg)
    return d


def build_investcontrol_executive_pdf(
    *,
    project: Any,
    dashboard: dict[str, Any],
    language: str | None = None,
) -> bytes:
    """Constrói PDF Executivo Pós-Aprovação (Capa Oficial + EVM + Curva S + Variância CAP/OPE/PRD + Covenants)."""
    country_code = (
        project.country.value if hasattr(project.country, "value") else str(getattr(project, "country", "AO") or "AO")
    )
    eff_lang = (language or get_country_official_language(country_code) or "pt").lower()
    en = eff_lang.startswith("en")
    theme = get_report_theme("executive")
    cur = str(dashboard.get("currency") or "AOA")
    baseline = dashboard.get("baseline") or {}
    evm = dashboard.get("evm") or {}
    s_curve = dashboard.get("s_curve") or []
    variance_items = dashboard.get("variance_items") or []
    covenants = dashboard.get("covenants") or []
    changes = dashboard.get("change_requests") or []
    impact = dashboard.get("live_impact") or {}

    dossier = getattr(project, "bankable_dossier", None)
    bd_brand = dossier.get("branding") if isinstance(dossier, dict) else {}
    cover_model = (bd_brand.get("cover_style") if isinstance(bd_brand, dict) else None) or "navy_duotone_editorial"
    prov = getattr(project, "company_province", None) or ("HQ" if en else "Sede")
    promoter_lbl = getattr(project, "company_name", None) or project.name

    def _on_cover(c, doc):
        if doc.page == 1:
            draw_pareto_cover_background(
                c,
                theme,
                company_tax_id=getattr(project, "company_tax_id", None),
                year_label=str(datetime.now().year),
                currency=cur,
                normative_label="PIPM · EVM · IFC",
                brand_title="VIABILIZA+ INVESTCONTROL 360",
                unit_label="Terminal ViabilizA+ InvestControl 360",
                sector=project.sector.value if hasattr(project.sector, "value") else str(project.sector),
                country=country_code,
                province=prov,
                project_name=project.name,
                branding=bd_brand if isinstance(bd_brand, dict) else None,
                language="en" if en else "pt",
                cover_model=cover_model,
            )
        else:
            c.saveState()
            c.setFont("Helvetica", 7.2)
            c.setFillColor(colors.HexColor("#64748B"))
            c.drawString(1.5 * cm, A4[1] - 1.0 * cm, f"ViabilizA+ InvestControl 360  ·  {project.name[:45]}")
            c.drawRightString(A4[0] - 1.5 * cm, A4[1] - 1.0 * cm, f"Baseline v{baseline.get('version', 1)} · {cur}")
            c.line(1.5 * cm, A4[1] - 1.15 * cm, A4[0] - 1.5 * cm, A4[1] - 1.15 * cm)
            c.drawString(1.5 * cm, 1.0 * cm, f"Hash Baseline: {str(baseline.get('baseline_hash') or '')[:18]}...")
            c.drawRightString(A4[0] - 1.5 * cm, 1.0 * cm, f"{'Page' if en else 'Página'} {doc.page}")
            c.restoreState()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.6 * cm,
        title=f"InvestControl 360 — {project.name}",
    )

    flows: list = []
    flows.extend(
        build_pareto_cover_flowables(
            eyebrow="POST-APPROVAL EXECUTION & PERFORMANCE REPORT (PIPM / EVM)" if en else "RELATÓRIO DE EXECUÇÃO & PERFORMANCE PÓS-APROVAÇÃO (PIPM / EVM)",
            headline=f"InvestControl 360 — {project.name}",
            promoter_name=promoter_lbl,
            scope_label="Terminal ViabilizA+ Execute" if en else "Terminal ViabilizA+ InvestControl 360",
            location_label=f"{prov} · {country_code}",
            sector_label=str(project.sector.value if hasattr(project.sector, "value") else project.sector).replace("_", " ").title(),
            horizon_years=int(getattr(project, "project_horizon_years", 5) or 5),
            currency=cur,
            normative_short="EVM · PMI · UNIDO PIP",
            language="en" if en else "pt",
            width=16.8 * cm if cover_model == "sovereign_heritage_premium" else 18.0 * cm,
            cover_model=cover_model,
        )
    )

    h_style = ParagraphStyle("IC_H2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=PARETO_NAVY, spaceAfter=6)
    p_style = ParagraphStyle("IC_Body", fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#334155"))

    # Secção 1: Sumário EVM
    flows.append(Paragraph("1. Earned Value Management (EVM) & Baseline Health" if en else "1. Painel EVM (Valor Agregado) & Estado da Linha de Base", h_style))
    kpi_rows = [
        ["BAC (Orçamento Aprovado)" if not en else "BAC (Approved Budget)", f"{float(evm.get('bac', 0)):,.2f} {cur}",
         "AC (Custo Real)" if not en else "AC (Actual Cost)", f"{float(evm.get('ac', 0)):,.2f} {cur}"],
        ["EV (Valor Agregado)" if not en else "EV (Earned Value)", f"{float(evm.get('ev', 0)):,.2f} {cur}",
         "EAC (Estimativa Término)" if not en else "EAC (Est. at Completion)", f"{float(evm.get('eac', 0)):,.2f} {cur}"],
        ["CPI (Desempenho Custo)", f"{evm.get('cpi', 1.0):.2f}x",
         "SPI (Desempenho Prazo)", f"{evm.get('spi', 1.0):.2f}x"],
        ["Avanço Físico Ponderado" if not en else "Weighted Physical Progress", f"{evm.get('weighted_physical_pct', 0):.1f}%",
         "TIR Simulada Pós-Desvios" if not en else "Live Post-Deviation IRR", f"{float(impact.get('simulated_irr_pct', baseline.get('target_irr_pct', 0))):.2f}%"],
    ]
    t_kpi = Table(kpi_rows, colWidths=[4.7 * cm, 4.3 * cm, 4.7 * cm, 4.3 * cm])
    t_kpi.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("GRID", (0, 0), (-1, -1), 0.5, PARETO_LINE),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("TEXTCOLOR", (0, 0), (-1, -1), PARETO_NAVY),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    flows.extend([t_kpi, Spacer(1, 0.45 * cm)])

    # Secção 2: Curva S vectorial ReportLab
    flows.append(_build_scurve_drawing(s_curve, currency=cur, en=en))
    flows.append(Spacer(1, 0.4 * cm))

    # Secção 3: Variância Analítica CAPEX/OPEX/PRD
    flows.append(Paragraph("2. Analytical Cost & Revenue Control (CAPEX / OPEX / PRD)" if en else "2. Controlo Analítico Previsto vs Realizado (CAPEX / OPEX / PRD)", h_style))
    var_hdr = [
        "Grupo", "Código", "Descrição",
        "Baseline" if en else "Orçado",
        "Actual" if en else "Realizado",
        "Desvio %",
    ]
    var_data = [var_hdr]
    for r in variance_items[:28]:
        var_data.append(
            [
                str(r.get("cost_group") or ""),
                str(r.get("code") or ""),
                Paragraph(str(r.get("description") or "")[:44], p_style),
                f"{float(r.get('revised_budget', 0)):,.0f}",
                f"{float(r.get('actual_amount', 0)):,.0f}",
                f"{float(r.get('variance_pct', 0)):+.1f}%",
            ]
        )
    t_var = Table(var_data, colWidths=[1.8 * cm, 2.3 * cm, 6.4 * cm, 2.6 * cm, 2.6 * cm, 2.3 * cm], repeatRows=1)
    t_var.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PARETO_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    flows.extend([t_var, Spacer(1, 0.45 * cm)])

    # Secção 4: Covenants & Change Orders
    flows.append(Paragraph("3. Covenants Monitoring & Change Requests" if en else "3. Monitorização de Covenants & Pedidos de Alteração", h_style))
    cov_data = [["Código", "Regra / Covenant", "Limite", "Valor Actual", "Estado"]]
    for c_row in covenants:
        cov_data.append(
            [
                str(c_row.get("code") or ""),
                Paragraph(str(c_row.get("title") or ""), p_style),
                f"{c_row.get('operator')} {c_row.get('threshold_value')}",
                str(c_row.get("evaluated_value") if c_row.get("evaluated_value") is not None else "—"),
                str(c_row.get("status") or "compliant").upper(),
            ]
        )
    t_cov = Table(cov_data, colWidths=[3.4 * cm, 6.8 * cm, 2.5 * cm, 2.6 * cm, 2.7 * cm], repeatRows=1)
    t_cov.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PARETO_PINE_HEX)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    flows.append(t_cov)

    if changes:
        flows.append(Spacer(1, 0.35 * cm))
        flows.append(Paragraph(f"Change Orders registados: {len(changes)} (aprovados: {sum(1 for x in changes if x.get('status') == 'approved')})", p_style))

    seal_hash = hashlib.sha256(
        json.dumps({"project_id": str(project.id), "evm": evm, "baseline": baseline.get("baseline_hash")}, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
    flows.append(Spacer(1, 0.4 * cm))
    flows.append(
        Paragraph(
            f"<b>{'Integrity Seal (SHA-256)' if en else 'Selo de Integridade (SHA-256)'}:</b> {seal_hash} · {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            ParagraphStyle("IC_Seal", fontName="Helvetica", fontSize=7.3, textColor=colors.HexColor("#475569")),
        )
    )

    doc.build(flows, onFirstPage=_on_cover, onLaterPages=_on_cover)
    return buf.getvalue()
