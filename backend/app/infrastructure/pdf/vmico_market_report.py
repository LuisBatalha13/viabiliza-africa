"""Gerador de Relatório Executivo PDF — V-MICO (Market Intelligence, Benchmarks & Forecasts)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import io
import json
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
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.infrastructure.pdf.editorial_layouts import (
    PARETO_LINE,
    PARETO_NAVY,
    PARETO_PINE_HEX,
    build_pareto_cover_flowables,
    draw_pareto_cover_background,
)
from app.infrastructure.pdf.report_themes import get_report_theme


def _build_forecast_drawing(
    *,
    product_name: str,
    history: list[dict[str, Any]],
    forecast: list[dict[str, Any]],
    currency: str,
    en: bool = False,
    language: str | None = None,
) -> Drawing:
    lang = normalize_report_lang(language if language is not None else ("en" if en else "pt"))
    w, h = 17.8 * cm, 6.2 * cm
    d = Drawing(w, h)
    title = trilingue(
        lang,
        f"Histórico Real vs Previsão Holt-Winters — {product_name} ({currency})",
        f"Historical vs Holt-Winters Forecast — {product_name} ({currency})",
        f"Historique Réel vs Prévision Holt-Winters — {product_name} ({currency})",
    )
    d.add(String(0, h - 12, title[:82], fontName="Helvetica-Bold", fontSize=9.2, fillColor=PARETO_NAVY))

    hist_pts: list[tuple[int, float]] = []
    fc_pts: list[tuple[int, float]] = []
    hi_pts: list[tuple[int, float]] = []
    lo_pts: list[tuple[int, float]] = []

    offset = len(history)
    for i, pt in enumerate(history):
        hist_pts.append((i, float(pt.get("price") or 0.0)))

    if history and forecast:
        last_v = float(history[-1].get("price") or 0.0)
        fc_pts.append((offset - 1, last_v))
        hi_pts.append((offset - 1, last_v))
        lo_pts.append((offset - 1, last_v))

    for j, pt in enumerate(forecast):
        idx = offset + j
        fc_pts.append((idx, float(pt.get("predicted_price") or 0.0)))
        hi_pts.append((idx, float(pt.get("upper_bound") or 0.0)))
        lo_pts.append((idx, float(pt.get("lower_bound") or 0.0)))

    if len(hist_pts) < 2 and len(fc_pts) < 2:
        hist_pts = [(0, 0.0), (1, 0.0)]
    all_vals = [v for _, v in hist_pts + fc_pts + hi_pts + lo_pts] + [1.0]
    min_y = max(0.0, min(all_vals) * 0.88)
    max_y = max(all_vals) * 1.08

    lp = LinePlot()
    lp.x = 1.6 * cm
    lp.y = 1.0 * cm
    lp.width = w - 2.2 * cm
    lp.height = h - 2.3 * cm
    series = [s for s in (hist_pts, fc_pts, hi_pts, lo_pts) if len(s) >= 2]
    lp.data = series
    palette = [
        (colors.HexColor("#0B2265"), 2.3, None),
        (colors.HexColor("#D97706"), 2.3, [4, 2]),
        (colors.HexColor("#94A3B8"), 1.0, [2, 2]),
        (colors.HexColor("#94A3B8"), 1.0, [2, 2]),
    ]
    for idx_s in range(len(series)):
        col, width, dash = palette[idx_s]
        lp.lines[idx_s].strokeColor = col
        lp.lines[idx_s].strokeWidth = width
        if dash:
            lp.lines[idx_s].strokeDashArray = dash

    max_x = max(1, (offset + len(forecast)) - 1)
    lp.xValueAxis.valueMin = 0
    lp.xValueAxis.valueMax = max_x
    lp.xValueAxis.valueStep = max(1, max_x // 6)
    lp.yValueAxis.valueMin = min_y
    lp.yValueAxis.valueMax = max_y
    lp.yValueAxis.labelTextFormat = "%0.0f"
    d.add(lp)

    leg = Legend()
    leg.x = 1.8 * cm
    leg.y = 0.2 * cm
    leg.fontSize = 7.4
    leg.alignment = "right"
    leg.columnMaximum = 1
    leg.dxTextSpace = 4
    leg.colorNamePairs = [
        (colors.HexColor("#0B2265"), trilingue(lang, "Real Histórico", "Historical", "Historique Réel")),
        (colors.HexColor("#D97706"), trilingue(lang, "Previsão Holt-Winters", "Forecast", "Prévision Holt-Winters")),
        (colors.HexColor("#94A3B8"), trilingue(lang, "Banda 85% (Inf/Sup)", "85% Band", "Bande 85% (Inf/Sup)")),
    ]
    d.add(leg)
    return d


def generate_vmico_market_pdf(
    *,
    country_code: str,
    city: str,
    currency: str,
    indices_payload: dict[str, Any],
    benchmarks_list: list[dict[str, Any]],
    focus_benchmark: dict[str, Any] | None,
    price_forecast_payload: dict[str, Any] | None,
    language: str | None = None,
) -> bytes:
    """Gera o Relatório PDF do Observatório de Preços e Inteligência de Mercado V-MICO."""
    lang = normalize_report_lang(language or get_country_official_language(country_code))
    theme = get_report_theme("pareto_institutional")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.4 * cm,
        title=f"V-MICO Market Intelligence - {country_code}",
    )

    def _on_page(canvas, d_obj):
        if d_obj.page == 1:
            draw_pareto_cover_background(
                canvas,
                theme,
                company_tax_id=None,
                year_label=str(datetime.now().year),
                currency=currency,
                normative_label="V-MICO · ACIP · ICP · NUMBEO",
                brand_title=trilingue(lang, "VIABILIZA+ ÁFRICA · V-MICO", "VIABILIZA+ AFRICA · V-MICO", "VIABILIZA+ AFRIQUE · V-MICO"),
                unit_label=trilingue(
                    lang,
                    "ViabilizA+ Observatório de Preços & Inteligência de Mercado",
                    "ViabilizA+ Market Intelligence & Cost Observatory",
                    "ViabilizA+ Observatoire des Prix & Intelligence de Marché",
                ),
                sector="manufacturing",
                country=country_code,
                province=city,
                project_name=trilingue(
                    lang,
                    f"Observatório de Mercado V-MICO — {country_code}",
                    f"V-MICO Market Observatory — {country_code}",
                    f"Observatoire de Marché V-MICO — {country_code}",
                ),
                language=lang,
                cover_model="navy_duotone_editorial",
            )
        else:
            canvas.saveState()
            canvas.setStrokeColor(PARETO_LINE)
            canvas.setLineWidth(0.5)
            canvas.line(1.5 * cm, A4[1] - 1.15 * cm, A4[0] - 1.5 * cm, A4[1] - 1.15 * cm)
            canvas.setFont("Helvetica-Bold", 7.5)
            canvas.setFillColor(PARETO_NAVY)
            canvas.drawString(
                1.5 * cm,
                A4[1] - 0.95 * cm,
                trilingue(
                    lang,
                    f"VIABILIZA+ ÁFRICA · OBSERVATÓRIO DE MERCADO V-MICO ({country_code})",
                    f"VIABILIZA+ AFRICA · V-MICO MARKET OBSERVATORY ({country_code})",
                    f"VIABILIZA+ AFRIQUE · OBSERVATOIRE DE MARCHÉ V-MICO ({country_code})",
                ),
            )
            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(colors.HexColor("#64748B"))
            pg_lbl = trilingue(lang, "Pág.", "Page", "Page")
            canvas.drawRightString(A4[0] - 1.5 * cm, A4[1] - 0.95 * cm, f"{currency} · {pg_lbl} {d_obj.page}")
            canvas.restoreState()

    h_style = ParagraphStyle("VM_H", fontName="Helvetica-Bold", fontSize=11.5, textColor=PARETO_NAVY, spaceBefore=6, spaceAfter=5)
    p_style = ParagraphStyle("VM_P", fontName="Helvetica", fontSize=8.4, leading=11.2, textColor=colors.HexColor("#1E293B"))

    flows: list[Any] = []
    flows.extend(
        build_pareto_cover_flowables(
            eyebrow=trilingue(
                lang,
                f"OBSERVATÓRIO DE PREÇOS & INTELIGÊNCIA DE MERCADO · {country_code}",
                f"MARKET INTELLIGENCE & COST OBSERVATORY · {country_code}",
                f"OBSERVATOIRE DES PRIX & INTELLIGENCE DE MARCHÉ · {country_code}",
            ),
            headline=trilingue(
                lang,
                f"Observatório de Mercado V-MICO — {country_code} ({city})",
                f"V-MICO Market Observatory — {country_code} ({city})",
                f"Observatoire de Marché V-MICO — {country_code} ({city})",
            ),
            promoter_name="ViabilizA+ Market Intelligence",
            scope_label=trilingue(
                lang,
                "Facturas ERP · Banco Mundial ICP · Numbeo · Holt-Winters",
                "ERP Invoices · World Bank ICP · Numbeo · Holt-Winters",
                "Factures ERP · Banque Mondiale PCI/ICP · Numbeo · Holt-Winters",
            ),
            location_label=f"{city} · {country_code}",
            sector_label=trilingue(
                lang,
                "Construção · Indústria · Agricultura",
                "Construction · Industrial · Agriculture",
                "Construction · Industrie · Agriculture",
            ),
            horizon_years=1,
            currency=currency,
            normative_short="V-MICO · ACIP · Z-SCORE/IQR",
            language=lang,
            width=18.0 * cm,
            cover_model="navy_duotone_editorial",
        )
    )

    # Secção 1: Índices Compostos Sectoriais (Base 100)
    flows.append(
        Paragraph(
            trilingue(
                lang,
                "1. Índices Sectoriais Compostos (Base 100)",
                "1. Composite Cost Indices (Base 100)",
                "1. Indices Sectoriels Composés (Base 100)",
            ),
            h_style,
        )
    )
    idx_map = indices_payload.get("indices") or {}
    idx_rows = [[
        trilingue(lang, "Índice Sectorial", "Sector Index", "Indice Sectoriel"),
        trilingue(lang, "Mês Base", "Base Month", "Mois de Base"),
        trilingue(lang, "Último Mês", "Latest Month", "Dernier Mois"),
        trilingue(lang, "Valor Actual", "Current Value", "Valeur Actuelle"),
        trilingue(lang, "Variação Acum.", "Cumul. Change", "Variation Cumul."),
    ]]
    for key in ("construction", "industrial", "agriculture"):
        item = idx_map.get(key)
        if not item:
            continue
        idx_lbl = (
            item.get("label_fr")
            if lang == "fr" and item.get("label_fr")
            else trilingue(lang, item.get("label_pt") or key.title(), item.get("label_en") or key.title())
        )
        idx_rows.append([
            idx_lbl,
            str(indices_payload.get("base_month") or "—"),
            str(indices_payload.get("latest_month") or "—"),
            f"{float(item.get('current_index') or 100):.2f}",
            f"{float(item.get('cumulative_change_pct') or 0):+.2f}%",
        ])
    t_idx = Table(idx_rows, colWidths=[6.4 * cm, 2.7 * cm, 2.7 * cm, 3.0 * cm, 3.0 * cm], repeatRows=1)
    t_idx.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PARETO_NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.0),
            ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    flows.extend([t_idx, Spacer(1, 0.45 * cm)])

    # Secção 2: Matriz de Benchmarks ERP vs Numbeo vs ICP
    flows.append(
        Paragraph(
            trilingue(
                lang,
                "2. Matriz de Benchmark de Preços (ERP vs Mercado vs Numbeo vs ICP)",
                "2. Cross-Benchmark Matrix (ERP vs Market vs Numbeo vs ICP)",
                "2. Matrice de Benchmark des Prix (ERP vs Marché vs Numbeo vs ICP)",
            ),
            h_style,
        )
    )
    bm_rows = [[
        trilingue(lang, "Item", "Item", "Article"),
        trilingue(lang, "Unid.", "Unit", "Unité"),
        trilingue(lang, "ERP Real", "ERP Avg", "Moy. ERP"),
        trilingue(lang, "Mercado", "Market", "Marché"),
        "Numbeo",
        "ICP (WB)",
        trilingue(lang, "Desv. ICP", "ICP Dev.", "Écart ICP"),
        trilingue(lang, "Conf.", "Conf.", "Conf."),
    ]]
    for row in benchmarks_list[:15]:
        erp_val = f"{float(row['erp_average']):,.0f}" if row.get("erp_average") is not None else "—"
        dev_icp = f"{float(row['deviation_icp']):+.1f}%" if row.get("deviation_icp") is not None else "—"
        bm_rows.append([
            Paragraph(str(row.get("product_name") or row.get("product_code"))[:38], p_style),
            str(row.get("unit") or ""),
            erp_val,
            f"{float(row.get('market_average') or 0):,.0f}",
            f"{float(row.get('numbeo') or 0):,.0f}",
            f"{float(row.get('icp') or 0):,.0f}",
            dev_icp,
            f"{int(round(float(row.get('confidence_score') or 0.7) * 100))}%",
        ])
    t_bm = Table(bm_rows, colWidths=[5.1 * cm, 1.5 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 1.8 * cm, 1.4 * cm], repeatRows=1)
    t_bm.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PARETO_PINE_HEX)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("PADDING", (0, 0), (-1, -1), 4),
        ])
    )
    icp_src = str((focus_benchmark or {}).get("icp_source") or (benchmarks_list[0].get("icp_source") if benchmarks_list else "parametric_icp_model"))
    icp_yr = (focus_benchmark or {}).get("icp_year") or (benchmarks_list[0].get("icp_year") if benchmarks_list else None)
    num_src = str((focus_benchmark or {}).get("numbeo_source") or (benchmarks_list[0].get("numbeo_source") if benchmarks_list else "parametric_city_model"))
    icp_lbl = (
        trilingue(
            lang,
            f"World Bank Open Data ICP Ao Vivo ({icp_yr})",
            f"World Bank Open Data Live ICP ({icp_yr})",
            f"World Bank Open Data PCI/ICP en Direct ({icp_yr})",
        )
        if icp_src == "wb_icp_live"
        else trilingue(
            lang,
            "Modelo Paramétrico ICP V-MICO",
            "V-MICO Parametric ICP Model",
            "Modèle Paramétrique ICP V-MICO",
        )
    )
    num_lbl = (
        trilingue(lang, "Numbeo Official API Cache", "Numbeo Official API Cache", "Cache API Officiel Numbeo")
        if num_src == "numbeo_live_api"
        else trilingue(
            lang,
            "Modelo Paramétrico de Cidade V-MICO",
            "V-MICO Parametric City Model",
            "Modèle Paramétrique de Ville V-MICO",
        )
    )
    flows.extend([
        t_bm,
        Spacer(1, 0.15 * cm),
        Paragraph(
            f"<i><b>{trilingue(lang, 'Proveniência Externa', 'External Data Sources', 'Provenance des Données')}:</b> ICP = {icp_lbl} · Numbeo = {num_lbl}.</i>",
            p_style,
        ),
        Spacer(1, 0.4 * cm),
    ])

    # Secção 3: Previsão NumPy Holt-Winters para o item em foco
    if price_forecast_payload:
        p_name = str(price_forecast_payload.get("product_name") or price_forecast_payload.get("product") or "")
        flows.append(
            Paragraph(
                trilingue(
                    lang,
                    f"3. Previsão de Preço — {p_name}",
                    f"3. Short-Term Price Forecast (Holt-Winters Damped Trend) — {p_name}",
                    f"3. Prévision de Prix à Court Terme (Holt-Winters) — {p_name}",
                ),
                h_style,
            )
        )
        flows.append(
            _build_forecast_drawing(
                product_name=p_name,
                history=price_forecast_payload.get("history") or [],
                forecast=price_forecast_payload.get("forecast") or [],
                currency=currency,
                language=lang,
            )
        )
        flows.append(Spacer(1, 0.3 * cm))

        fc_tbl_rows = [[
            trilingue(lang, "Mês", "Month", "Mois"),
            trilingue(lang, "Previsão", "Forecast", "Prévision"),
            trilingue(lang, "Limite Inf. (85%)", "Lower Bound (85%)", "Borne Inf. (85%)"),
            trilingue(lang, "Limite Sup. (85%)", "Upper Bound (85%)", "Borne Sup. (85%)"),
            trilingue(lang, "Confiança", "Confidence", "Confiance"),
        ]]
        for pt in (price_forecast_payload.get("forecast") or [])[:12]:
            fc_tbl_rows.append([
                str(pt.get("date") or ""),
                f"{float(pt.get('predicted_price') or 0):,.2f} {currency}",
                f"{float(pt.get('lower_bound') or 0):,.2f}",
                f"{float(pt.get('upper_bound') or 0):,.2f}",
                f"{int(round(float(pt.get('confidence') or 0.8) * 100))}%",
            ])
        t_fc = Table(fc_tbl_rows, colWidths=[3.0 * cm, 4.2 * cm, 3.8 * cm, 3.8 * cm, 3.0 * cm], repeatRows=1)
        t_fc.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PARETO_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ])
        )
        flows.append(t_fc)

    if focus_benchmark and focus_benchmark.get("outlier_count", 0) > 0:
        out_cnt = focus_benchmark["outlier_count"]
        prod_n = focus_benchmark.get("product_name")
        flows.append(Spacer(1, 0.3 * cm))
        flows.append(
            Paragraph(
                trilingue(
                    lang,
                    f"<b>Controlo de Qualidade (Z-Score / IQR):</b> {out_cnt} observação(ões) anómala(s) excluída(s) automaticamente em {prod_n}.",
                    f"<b>Quality Control (Z-Score / IQR):</b> {out_cnt} anomalous observation(s) automatically excluded for {prod_n}.",
                    f"<b>Contrôle Qualité (Z-Score / IQR) :</b> {out_cnt} observation(s) aberrante(s) exclue(s) automatiquement pour {prod_n}.",
                ),
                p_style,
            )
        )

    seal = hashlib.sha256(
        json.dumps({"country": country_code, "currency": currency, "benchmarks": len(benchmarks_list), "indices": idx_map}, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
    flows.append(Spacer(1, 0.45 * cm))
    flows.append(
        Paragraph(
            f"<b>{trilingue(lang, 'Selo de Integridade V-MICO (SHA-256)', 'V-MICO Integrity Seal (SHA-256)', 'Sceau d\'Intégrité V-MICO (SHA-256)')}:</b> {seal} · {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            ParagraphStyle("VM_Seal", fontName="Helvetica", fontSize=7.2, textColor=colors.HexColor("#475569")),
        )
    )

    doc.build(flows, onFirstPage=_on_page, onLaterPages=_on_page)
    return buf.getvalue()
