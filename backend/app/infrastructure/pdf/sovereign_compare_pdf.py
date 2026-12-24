"""Gerador PDF institucional para Comparação Lado-a-Lado de Obrigações Soberanas (OT-NR / BT / SADC)."""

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


def generate_sovereign_compare_pdf(
    comparison: dict[str, Any],
    *,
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
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ViabBondTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.white,
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "ViabBondSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#cbd5e1"),
    )
    sec_style = ParagraphStyle(
        "ViabBondSec",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#0B2265"),
        spaceBefore=8,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "ViabBondBody",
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
                        "ViabilizA+ Markets · Comparação de Dívida Soberana (OT-NR / BT)",
                        "ViabilizA+ Markets · Sovereign Debt Yield Comparison",
                        "ViabilizA+ Markets · Comparaison Dette Souveraine",
                    ),
                    title_style,
                )
            ],
            [
                Paragraph(
                    f"{now_str} · {tr('Utilizador', 'Subscriber', 'Abonné')}: {xml_escape(str(user_label or 'ViabilizA+ Terminal'))}",
                    sub_style,
                )
            ],
        ],
        colWidths=[178 * mm],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#07162c")),
                ("LINEBELOW", (0, 1), (-1, 1), 2.5, colors.HexColor("#F5A623")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 8 * mm))

    summary = comparison.get("summary") or {}
    story.append(
        Paragraph(
            tr(
                f"Resumo Comparativo ({summary.get('count', 0)} Títulos Seleccionados)",
                f"Comparative Summary ({summary.get('count', 0)} Selected Instruments)",
                f"Résumé Comparatif ({summary.get('count', 0)} Titres Sélectionnés)",
            ),
            sec_style,
        )
    )
    bm_code = xml_escape(str(comparison.get("benchmark_code") or "—"))
    story.append(
        Paragraph(
            tr(
                f"Benchmark Base: {bm_code} ({comparison.get('benchmark_yield_pct', 0):.2f}%) · "
                f"Yield Média: {summary.get('avg_yield_pct', 0):.2f}% · Duration Média: {summary.get('avg_duration_years', 0):.2f} anos · "
                f"Inflação AOA assumida: {comparison.get('aoa_inflation_assumption_pct', 18.5):.1f}%.",
                f"Base Benchmark: {bm_code} ({comparison.get('benchmark_yield_pct', 0):.2f}%) · "
                f"Average Yield: {summary.get('avg_yield_pct', 0):.2f}% · Average Duration: {summary.get('avg_duration_years', 0):.2f} yrs · "
                f"Assumed AOA CPI: {comparison.get('aoa_inflation_assumption_pct', 18.5):.1f}%.",
                f"Référence : {bm_code} ({comparison.get('benchmark_yield_pct', 0):.2f}%) · "
                f"Rendement Moyen : {summary.get('avg_yield_pct', 0):.2f}% · Duration Moyenne : {summary.get('avg_duration_years', 0):.2f} ans.",
            ),
            body_style,
        )
    )
    story.append(Spacer(1, 5 * mm))

    headers = [
        tr("Código", "Code", "Code"),
        tr("Moeda", "Ccy", "Dev."),
        tr("Prazo", "Tenor", "Mat."),
        tr("Cupão", "Coupon", "Coupon"),
        tr("Yield (Rf)", "Yield (Rf)", "Taux (Rf)"),
        tr("Yield Real", "Real Yield", "Réel"),
        "Duration",
        tr("Preço Par 100", "Ind. Price", "Prix Ind."),
        "Spread",
    ]
    rows = [headers]
    unit_yr = tr("A", "Y", "A")
    for it in comparison.get("items") or []:
        mat_label = f"{it['maturity_years']:.2f}{unit_yr}" if it["maturity_years"] < 1 else f"{it['maturity_years']:.1f}{unit_yr}"
        rows.append(
            [
                str(it["instrument_code"]),
                str(it["currency"]),
                mat_label,
                f"{it['coupon_pct']:.2f}%",
                f"{it['yield_pct']:.2f}%",
                f"{it['real_yield_pct']:+.2f}%",
                f"{it['modified_duration']:.2f}",
                f"{it['indicative_price_par100']:.2f}",
                f"{it['spread_vs_base_bps']:+d} bps",
            ]
        )

    tbl = Table(rows, colWidths=[30 * mm, 14 * mm, 15 * mm, 18 * mm, 20 * mm, 20 * mm, 19 * mm, 22 * mm, 20 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B2265")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 8 * mm))
    story.append(
        Paragraph(
            tr(
                "Nota Técnica: Duration modificada calculada em base semestral (Par 100). Yield real calculada pela equação de Fisher. Documento informativo emitido por ViabilizA+ Markets para apoio a tesouraria, valuation CAPM e análise de dívida soberana.",
                "Technical Note: Modified duration computed on a semiannual Par 100 basis. Real yield via Fisher equation. Informational output generated by ViabilizA+ Markets.",
                "Note Technique : Duration modifiée calculée sur base semestrielle (Pair 100). Document informatif généré par ViabilizA+ Markets.",
            ),
            body_style,
        )
    )

    from app.infrastructure.pdf.market_pdf_chrome import (
        compute_short_sha256,
        make_institutional_canvas_factory,
    )

    sig_hash = compute_short_sha256(f"sovereign|{bm_code}|{len(comparison.get('items') or [])}|{summary.get('avg_yield_pct', 0)}")
    doc.build(story, canvasmaker=make_institutional_canvas_factory("Comparação Soberana · Dívida Pública", sig_hash))
    date_tag = datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = tr(
        "Viabiliza_Markets_Comparacao_Soberana",
        "Viabiliza_Markets_Sovereign_Comparison",
        "Viabiliza_Markets_Comparaison_Souveraine",
    )
    fname = f"{prefix}_{date_tag}.pdf"
    return buf.getvalue(), fname
