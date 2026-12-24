"""Gerador PDF institucional para Carteira Markowitz, IAC (Lei 14/25), VaR 99% & Stress Cambial (Sprint 6)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_portfolio_markowitz_pdf(
    optimization: dict[str, Any],
    *,
    portfolio_name: str = "Carteira Institucional BODIVA + SADC",
    backtest: dict[str, Any] | None = None,
    language: str = "pt",
    user_label: str | None = None,
) -> tuple[bytes, str]:
    lang = (language or "pt").strip().lower()
    if lang not in ("pt", "en", "fr"):
        lang = "pt"

    def tr(pt: str, en: str, fr: str) -> str:
        return en if lang == "en" else (fr if lang == "fr" else pt)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ViabPortTitle",
        parent=styles["Heading1"],
        fontSize=14,
        textColor=colors.white,
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "ViabPortSub",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#cbd5e1"),
    )
    sec_style = ParagraphStyle(
        "ViabPortSec",
        parent=styles["Heading2"],
        fontSize=10.5,
        textColor=colors.HexColor("#0B2265"),
        spaceBefore=8,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "ViabPortBody",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#334155"),
        leading=12,
    )

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story: list[Any] = []

    banner = Table(
        [
            [
                Paragraph(
                    tr(
                        f"ViabilizA+ Markets · Relatório de Carteira Markowitz ({xml_escape(portfolio_name)})",
                        f"ViabilizA+ Markets · Markowitz Portfolio Report ({xml_escape(portfolio_name)})",
                        f"ViabilizA+ Markets · Rapport Portefeuille Markowitz ({xml_escape(portfolio_name)})",
                    ),
                    title_style,
                )
            ],
            [
                Paragraph(
                    f"{now_str} · {tr('Analista', 'Analyst', 'Analyste')}: {xml_escape(str(user_label or 'ViabilizA+ Terminal'))} · FX {optimization.get('fx_usd_aoa', 920)} AOA/USD",
                    sub_style,
                )
            ],
        ],
        colWidths=[180 * mm],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0B2265")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 5 * mm))

    cur = optimization.get("current_portfolio") or {}
    opt = optimization.get("optimal_portfolio") or {}
    cur_iac = cur.get("iac_lei_14_25") or {}
    opt_iac = opt.get("iac_lei_14_25") or {}
    cur_var = cur.get("risk_metrics") or {}
    opt_var = opt.get("risk_metrics") or {}
    cur_liq = cur.get("liquidity") or {}
    opt_liq = opt.get("liquidity") or {}
    opt_chk = opt.get("constraints_check") or {}

    story.append(
        Paragraph(
            tr(
                "1. Síntese Comparativa: Carteira Atual vs Ótima (IAC Lei n.º 14/25)",
                "1. Executive Comparison: Current vs Optimal Portfolio (IAC Law 14/25)",
                "1. Synthèse Comparative : Portefeuille Actuel vs Optimal (IAC Loi 14/25)",
            ),
            sec_style,
        )
    )

    kpi_rows = [
        [
            tr("Indicador", "Metric", "Indicateur"),
            tr("Carteira Atual", "Current Portfolio", "Portefeuille Actuel"),
            tr("Carteira Ótima", "Optimal Portfolio", "Portefeuille Optimal"),
        ],
        [
            tr("Retorno Bruto Esperado", "Gross Expected Return", "Rendement Brut"),
            f"{cur.get('gross_return_pct', 0):.2f}%",
            f"{opt.get('gross_return_pct', 0):.2f}%",
        ],
        [
            tr("Retorno Líquido após IAC", "Net Return after IAC", "Rendement Net IAC"),
            f"{cur_iac.get('net_return_pct', 0):.2f}% (IAC {cur_iac.get('effective_rate_pct', 10):.1f}%)",
            f"{opt_iac.get('net_return_pct', 0):.2f}% (IAC {opt_iac.get('effective_rate_pct', 10):.1f}%)",
        ],
        [
            tr("Volatilidade Anualizada / Sharpe", "Volatility / Sharpe Ratio", "Volatilité / Sharpe"),
            f"{cur.get('volatility_pct', 0):.2f}% / {cur.get('sharpe_ratio', 0):.2f}",
            f"{opt.get('volatility_pct', 0):.2f}% / {opt.get('sharpe_ratio', 0):.2f}",
        ],
        [
            "VaR 99% (10d) / CVaR 99% (10d)",
            f"-{abs(float(cur_var.get('var_99_10d_pct', 0))):.2f}% / -{abs(float(cur_var.get('cvar_99_10d_pct', 0))):.2f}%",
            f"-{abs(float(opt_var.get('var_99_10d_pct', 0))):.2f}% / -{abs(float(opt_var.get('cvar_99_10d_pct', 0))):.2f}%",
        ],
        [
            tr("Liquidez (Ponderada / Gargalo)", "Liquidity (Weighted / Bottleneck)", "Liquidité (Moy. / Goulot)"),
            f"{cur_liq.get('weighted_exit_days', 0)}d / {cur_liq.get('bottleneck_exit_days', 0)}d",
            f"{opt_liq.get('weighted_exit_days', 0)}d / {opt_liq.get('bottleneck_exit_days', 0)}d ({opt_liq.get('bottleneck_asset_code', '—')})",
        ],
        [
            tr("Exposição Estado / Hedge USD", "State Exposure / USD Hedge", "Exposition État / Couverture USD"),
            "—",
            f"{opt_chk.get('state_exposure_pct', 0):.1f}% / {opt_chk.get('usd_linked_hedge_pct', 0):.1f}%",
        ],
    ]
    kpi_tbl = Table(kpi_rows, colWidths=[72 * mm, 54 * mm, 54 * mm])
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 4 * mm))

    story.append(
        Paragraph(
            tr(
                f"2. Alocação Ótima & Estabilidade Bootstrap ({optimization.get('bootstrap_runs', 100)} Simulações)",
                f"2. Optimal Allocation & Bootstrap Stability ({optimization.get('bootstrap_runs', 100)} Runs)",
                f"2. Allocation Optimale & Stabilité Bootstrap ({optimization.get('bootstrap_runs', 100)} Simulations)",
            ),
            sec_style,
        )
    )
    alloc_rows = [
        [
            tr("Código", "Code", "Code"),
            tr("Activo", "Asset", "Actif"),
            tr("Atual %", "Curr %", "Act. %"),
            tr("Ótimo %", "Opt %", "Opt. %"),
            "Delta",
            "Bootstrap P10–P90",
        ]
    ]
    for a in optimization.get("allocations") or []:
        alloc_rows.append(
            [
                str(a.get("code") or ""),
                str(a.get("name") or "")[:36],
                f"{a.get('current_weight_pct', 0):.1f}%",
                f"{a.get('optimal_weight_pct', 0):.1f}%",
                f"{a.get('delta_weight_pp', 0):+.1f} p.p.",
                f"{a.get('bootstrap_p10_pct', 0):.0f}%–{a.get('bootstrap_p90_pct', 0):.0f}% ({a.get('inclusion_freq_pct', 0):.0f}%)",
            ]
        )
    alloc_tbl = Table(alloc_rows, colWidths=[24 * mm, 64 * mm, 18 * mm, 18 * mm, 22 * mm, 34 * mm])
    alloc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B2265")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(alloc_tbl)
    story.append(Spacer(1, 4 * mm))

    fx_stress = opt.get("fx_stress_bank") or []
    if fx_stress:
        story.append(
            Paragraph(
                tr(
                    "3. Stress Cambial Bancário AOA/USD (±15% e +30%)",
                    "3. Bank AOA/USD FX Stress Scenarios (±15% & +30%)",
                    "3. Scénarios de Stress FX Bancaire AOA/USD (±15% & +30%)",
                ),
                sec_style,
            )
        )
        fx_rows = [
            [
                tr("Cenário", "Scenario", "Scénario"),
                "USD/AOA",
                tr("Variação USD", "USD Change", "Variation USD"),
                tr("Variação AOA", "AOA Change", "Variation AOA"),
                tr("Valor (USD)", "Value (USD)", "Valeur (USD)"),
            ]
        ]
        for s in fx_stress:
            fx_rows.append(
                [
                    str(s.get("shock_label") or ""),
                    f"{s.get('projected_usd_aoa', 0):,.2f}",
                    f"{s.get('portfolio_usd_change_pct', 0):+.2f}%",
                    f"{s.get('portfolio_aoa_change_pct', 0):+.2f}%",
                    f"${s.get('portfolio_value_usd', 0):,.0f}",
                ]
            )
        fx_tbl = Table(fx_rows, colWidths=[38 * mm, 34 * mm, 34 * mm, 34 * mm, 40 * mm])
        fx_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        story.append(fx_tbl)
        story.append(Spacer(1, 4 * mm))

    if backtest and backtest.get("summary"):
        bs = backtest["summary"]
        story.append(
            Paragraph(
                tr(
                    "4. Backtest Simulado 12 Meses (Base 100 vs Benchmark IVBA-AO)",
                    "4. 12-Month Simulated Backtest (Base 100 vs IVBA-AO Benchmark)",
                    "4. Backtest Simulé 12 Mois (Base 100 vs Benchmark IVBA-AO)",
                ),
                sec_style,
            )
        )
        story.append(
            Paragraph(
                tr(
                    f"Retorno acumulado 12M Ótima: {float(bs.get('optimal_total_return_pct', 0)):+.2f}% | Atual: {float(bs.get('current_total_return_pct', 0)):+.2f}% | Benchmark: {float(bs.get('benchmark_total_return_pct', 0)):+.2f}% | Alpha: {float(bs.get('alpha_vs_benchmark_pp', 0)):+.2f} p.p. | Max Drawdown Ótima: -{abs(float(bs.get('optimal_max_drawdown_pct', 0))):.2f}%.",
                    f"12M Optimal Cumulative Return: {float(bs.get('optimal_total_return_pct', 0)):+.2f}% | Current: {float(bs.get('current_total_return_pct', 0)):+.2f}% | Benchmark: {float(bs.get('benchmark_total_return_pct', 0)):+.2f}% | Alpha: {float(bs.get('alpha_vs_benchmark_pp', 0)):+.2f} p.p. | Max Drawdown Optimal: -{abs(float(bs.get('optimal_max_drawdown_pct', 0))):.2f}%.",
                    f"Rendement 12M Optimal : {float(bs.get('optimal_total_return_pct', 0)):+.2f}% | Actuel : {float(bs.get('current_total_return_pct', 0)):+.2f}% | Benchmark : {float(bs.get('benchmark_total_return_pct', 0)):+.2f}% | Alpha : {float(bs.get('alpha_vs_benchmark_pp', 0)):+.2f} p.p.",
                ),
                body_style,
            )
        )
        story.append(Spacer(1, 3 * mm))

    story.append(
        Paragraph(
            tr(
                "Nota Metodológica: Simulação média-variância quantitativa para apoio institucional de tesouraria e gestão de activos na BODIVA/SADC. Enquadramento fiscal IAC conforme Lei n.º 14/25.",
                "Methodology Note: Quantitative mean-variance optimization for institutional treasury decision support across BODIVA/SADC. Angolan IAC fiscal regime per Law 14/25.",
                "Note Méthodologique : Optimisation moyenne-variance pour gestion institutionnelle BODIVA/SADC (IAC selon Loi 14/25).",
            ),
            body_style,
        )
    )

    from app.infrastructure.pdf.market_pdf_chrome import (
        compute_short_sha256,
        make_institutional_canvas_factory,
    )

    sig_hash = compute_short_sha256(f"markowitz|{portfolio_name}|{cur.get('volatility_pct', 0)}|{opt.get('sharpe_ratio', 0)}")
    doc.build(story, canvasmaker=make_institutional_canvas_factory(f"Optimização Markowitz · {portfolio_name}", sig_hash))
    return buf.getvalue(), "viabiliza_portfolio_markowitz_report.pdf"
