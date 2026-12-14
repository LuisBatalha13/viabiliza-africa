"""Gráficos vetoriais nativos ReportLab harmonizados por tema editorial (V2.0)."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String, Wedge
from reportlab.lib import colors

if TYPE_CHECKING:
    from app.infrastructure.pdf.report_themes import ReportTheme

NAVY = colors.HexColor("#0B1E3D")
EMERALD = colors.HexColor("#0D9488")
EMERALD_SOFT = colors.HexColor("#CCFBF1")
SLATE = colors.HexColor("#475569")
SLATE_LIGHT = colors.HexColor("#94A3B8")
GRID_COLOR = colors.HexColor("#E2E8F0")
GOLD = colors.HexColor("#D97706")
ROSE = colors.HexColor("#DC2626")
ROSE_SOFT = colors.HexColor("#FEE2E2")
BG_CARD = colors.HexColor("#F8FAFC")

PALETTE = [
    colors.HexColor("#0B1E3D"),
    colors.HexColor("#0D9488"),
    colors.HexColor("#2563EB"),
    colors.HexColor("#D97706"),
    colors.HexColor("#64748B"),
    colors.HexColor("#7C3AED"),
]


def _resolve_chart_colors(theme: ReportTheme | None) -> dict:
    if theme is None:
        return {
            "primary": NAVY,
            "accent": colors.HexColor("#2F5D50"),
            "accent_soft": EMERALD_SOFT,
            "secondary": colors.HexColor("#C6973F"),
            "muted": SLATE,
            "muted_light": SLATE_LIGHT,
            "grid": GRID_COLOR,
            "danger": colors.HexColor("#B44C34"),
            "danger_soft": ROSE_SOFT,
            "bg": colors.white,
            "palette": PALETTE,
        }
    if theme.key == "executive":
        return {
            "primary": theme.primary,
            "accent": theme.accent,
            "accent_soft": colors.HexColor("#FEF3C7"),
            "secondary": colors.HexColor("#2563EB"),
            "muted": theme.text_muted,
            "muted_light": colors.HexColor("#94A3B8"),
            "grid": colors.HexColor("#E5DDD3"),
            "danger": colors.HexColor("#B44C34"),
            "danger_soft": theme.soft_danger,
            "bg": colors.white,
            "palette": [
                colors.HexColor("#0B2265"),
                colors.HexColor("#F5A623"),
                colors.HexColor("#2F5D50"),
                colors.HexColor("#6482A0"),
                colors.HexColor("#D98218"),
                colors.HexColor("#64748B"),
            ],
        }
    return {
        "primary": theme.primary,
        "accent": colors.HexColor("#2F5D50") if theme.key in ("modern", "minimal") else (theme.accent_secondary if theme.key == "classic" else theme.accent),
        "accent_soft": theme.soft_positive,
        "secondary": colors.HexColor("#C6973F") if theme.key in ("modern", "minimal") else (theme.accent if theme.key == "classic" else theme.accent_secondary),
        "muted": theme.text_muted,
        "muted_light": theme.border,
        "grid": theme.border_light,
        "danger": colors.HexColor("#B44C34"),
        "danger_soft": theme.soft_danger,
        "bg": colors.white if theme.key in ("modern", "minimal") else theme.bg_card,
        "palette": theme.chart_palette,
    }


def _draw_editorial_chart_frame(d: Drawing, width: float, height: float, c: dict, title: str) -> None:
    """Fundo editorial limpo estilo Pareto/BDC com filete superior fino e sem caixas pesadas."""
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.35))
    d.add(Line(0, height - 1.2, width, height - 1.2, strokeColor=c["primary"], strokeWidth=1.5))
    d.add(Line(0, height - 1.2, min(30.0, width * 0.14), height - 1.2, strokeColor=c["secondary"], strokeWidth=2.0))
    d.add(String(10, height - 15, title, fontName="Helvetica-Bold", fontSize=8.2, fillColor=c["primary"]))


def _is_en(language: str | None) -> bool:
    return (language or "pt").strip().lower().startswith("en")


def _t(language: str | None, pt: str, en: str, fr: str | None = None) -> str:
    from app.domain.catalog.report_i18n_fr import trilingue

    return trilingue(language, pt, en, fr)


def _fmt_compact(val: float) -> str:
    abs_v = abs(val)
    sign = "-" if val < 0 else ""
    if abs_v >= 1_000_000_000:
        return f"{sign}{abs_v / 1_000_000_000:.1f}B"
    if abs_v >= 1_000_000:
        return f"{sign}{abs_v / 1_000_000:.1f}M"
    if abs_v >= 1_000:
        return f"{sign}{abs_v / 1_000:.0f}k"
    return f"{val:.0f}"


def build_revenue_opex_ebitda_chart(
    years: list[int],
    revenues: list[float],
    opex: list[float],
    ebitda: list[float],
    currency: str = "AOA",
    width: float = 490,
    height: float = 165,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico 1: Evolução de Receitas, OPEX e EBITDA (Barras Agrupadas + Margem %)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, _t(language, f"Evolução Operacional: Receitas, OPEX e EBITDA ({currency})", f"Operating Trend: Revenue, OPEX & EBITDA ({currency})"))

    leg_items = [
        (_t(language, "Receitas", "Revenue"), c["primary"]),
        ("OPEX", c["muted_light"]),
        ("EBITDA", c["accent"]),
        (_t(language, "Margem %", "Margin %"), c["secondary"]),
    ]
    lx = width - 220
    for lbl, col in leg_items:
        d.add(Rect(lx, height - 15, 7, 7, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(lx + 10, height - 14.5, lbl, fontName="Helvetica", fontSize=6.8, fillColor=c["muted"]))
        lx += 54

    n = min(len(years), len(revenues), len(opex), len(ebitda))
    if n <= 0:
        d.add(String(width / 2 - 45, height / 2, _t(language, "Sem dados operacionais", "No operating data"), fontName="Helvetica", fontSize=8, fillColor=c["muted"]))
        return d

    px0, py0, pw, ph = 46, 26, width - 86, height - 60
    all_vals = list(revenues[:n]) + list(opex[:n]) + list(ebitda[:n]) + [0.0]
    vmin, vmax = min(all_vals), max(all_vals)
    if vmax <= vmin:
        vmax = vmin + 1.0
    span = vmax - vmin

    def y_map(v: float) -> float:
        return py0 + ((v - vmin) / span) * ph

    y_zero = y_map(0.0)
    for i in range(5):
        frac = i / 4.0
        yv = vmin + frac * span
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.5))
        d.add(String(px0 - 4, yp - 2.5, _fmt_compact(yv), fontName="Helvetica", fontSize=6.5, fillColor=c["muted"], textAnchor="end"))
    d.add(Line(px0, y_zero, px0 + pw, y_zero, strokeColor=c["muted"], strokeWidth=0.8))

    group_w = pw / n
    bar_w = max(5.0, min(14.0, (group_w * 0.72) / 3.0))
    margin_pts: list[tuple[float, float, float]] = []
    yr_lbl = _t(language, "Ano", "Yr")

    for i in range(n):
        cx = px0 + (i + 0.5) * group_w
        series_vals = [(revenues[i], c["primary"]), (opex[i], c["muted_light"]), (ebitda[i], c["accent"] if ebitda[i] >= 0 else c["danger"])]
        start_bx = cx - 1.5 * bar_w - 1.5
        for j, (val, col) in enumerate(series_vals):
            bx = start_bx + j * (bar_w + 1.5)
            yv = y_map(val)
            by = min(y_zero, yv)
            bh = max(0.5, abs(yv - y_zero))
            d.add(Rect(bx, by, bar_w, bh, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(cx, py0 - 11, f"{yr_lbl} {years[i]}", fontName="Helvetica", fontSize=6.8, fillColor=c["primary"], textAnchor="middle"))

        margin = (ebitda[i] / revenues[i] * 100.0) if revenues[i] > 0 else 0.0
        clamped_m = max(-50.0, min(100.0, margin))
        my = py0 + ((clamped_m + 50.0) / 150.0) * ph
        margin_pts.append((cx, my, margin))

    for i in range(len(margin_pts) - 1):
        d.add(Line(margin_pts[i][0], margin_pts[i][1], margin_pts[i + 1][0], margin_pts[i + 1][1], strokeColor=c["secondary"], strokeWidth=1.4))
    for cx, my, mval in margin_pts:
        d.add(Circle(cx, my, 2.3, fillColor=c["secondary"], strokeColor=colors.white, strokeWidth=0.5))
        d.add(String(cx, my + 5, f"{mval:.0f}%", fontName="Helvetica-Bold", fontSize=6, fillColor=c["secondary"], textAnchor="middle"))

    return d


def build_capex_donut_chart(
    slices: list[tuple[str, float]],
    currency: str = "AOA",
    width: float = 235,
    height: float = 155,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico 2: Composição do CAPEX por Categoria (Gráfico de Rosca/Donut)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, _t(language, "Composição do CAPEX", "CAPEX Breakdown"))

    valid = [(lbl[:18], max(0.0, float(v))) for lbl, v in slices if float(v) > 0]
    total = sum(v for _, v in valid)
    if total <= 0:
        d.add(String(width / 2, height / 2, _t(language, "Sem CAPEX registado", "No CAPEX recorded"), fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    cx, cy, r_out, r_in = 58, height / 2 - 7, 42, 27
    start_ang = 90.0
    palette = c["palette"]
    for idx, (lbl, val) in enumerate(valid[:6]):
        sweep = (val / total) * 360.0
        col = palette[idx % len(palette)]
        d.add(Wedge(cx, cy, r_out, start_ang - sweep, start_ang, fillColor=col, strokeColor=colors.white, strokeWidth=0.8))
        ly = height - 34 - idx * 18
        d.add(Rect(120, ly, 7, 7, fillColor=col, strokeColor=col, strokeWidth=0))
        pct = (val / total) * 100.0
        d.add(String(131, ly + 1, f"{lbl}", fontName="Helvetica", fontSize=6.5, fillColor=c["primary"]))
        d.add(String(131, ly - 7, f"{pct:.1f}% ({_fmt_compact(val)})", fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["muted"]))
        start_ang -= sweep

    d.add(Circle(cx, cy, r_in, fillColor=c["bg"], strokeColor=c["bg"], strokeWidth=0))
    d.add(String(cx, cy + 2, _fmt_compact(total), fontName="Helvetica-Bold", fontSize=7.5, fillColor=c["primary"], textAnchor="middle"))
    d.add(String(cx, cy - 7, currency, fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="middle"))
    return d


def build_cumulative_cashflow_chart(
    years: list[int],
    cum_fcf: list[float],
    currency: str = "AOA",
    width: float = 245,
    height: float = 155,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico 3: Fluxo de Caixa Acumulado & Cruzamento no Eixo Zero (Payback)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, _t(language, f"Fluxo de Caixa Acumulado ({currency})", f"Cumulative Cash Flow ({currency})"))

    n = min(len(years), len(cum_fcf))
    if n < 2:
        d.add(String(width / 2, height / 2, _t(language, "Série insuficiente", "Insufficient series"), fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    px0, py0, pw, ph = 42, 24, width - 54, height - 48
    vals = [float(v) for v in cum_fcf[:n]]
    vmin, vmax = min(vals + [0.0]), max(vals + [0.0])
    if vmax <= vmin:
        vmax = vmin + 1.0
    span = vmax - vmin

    def x_map(i: int) -> float:
        return px0 + (i / max(1, n - 1)) * pw

    def y_map(v: float) -> float:
        return py0 + ((v - vmin) / span) * ph

    y_zero = y_map(0.0)
    for frac in (0.0, 0.5, 1.0):
        yv = vmin + frac * span
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.5))
        d.add(String(px0 - 4, yp - 2.5, _fmt_compact(yv), fontName="Helvetica", fontSize=6.2, fillColor=c["muted"], textAnchor="end"))
    d.add(Line(px0, y_zero, px0 + pw, y_zero, strokeColor=c["muted"], strokeWidth=0.9))

    for i in range(n - 1):
        x1, y1 = x_map(i), y_map(vals[i])
        x2, y2 = x_map(i + 1), y_map(vals[i + 1])
        avg = (vals[i] + vals[i + 1]) / 2.0
        fill = c["accent_soft"] if avg >= 0 else c["danger_soft"]
        d.add(Polygon([x1, y_zero, x1, y1, x2, y2, x2, y_zero], fillColor=fill, strokeColor=None, strokeWidth=0))

    for i in range(n - 1):
        x1, y1 = x_map(i), y_map(vals[i])
        x2, y2 = x_map(i + 1), y_map(vals[i + 1])
        col = c["accent"] if vals[i + 1] >= 0 else c["danger"]
        d.add(Line(x1, y1, x2, y2, strokeColor=col, strokeWidth=1.8))

    yr_p = _t(language, "A", "Y")
    for i in range(n):
        xp, yp = x_map(i), y_map(vals[i])
        col = c["accent"] if vals[i] >= 0 else c["danger"]
        d.add(Circle(xp, yp, 2.4, fillColor=col, strokeColor=colors.white, strokeWidth=0.6))
        d.add(String(xp, py0 - 11, f"{yr_p}{years[i]}", fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))

    return d


def build_tornado_sensitivity_chart(
    tornado_items: list[dict],
    base_npv: float,
    currency: str = "AOA",
    width: float = 240,
    height: float = 155,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico Tornado divergente estilo Pareto Fig. 75 (Tijolo Desfavorável vs Pinho Favorável)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, _t(language, "Diagrama Tornado — Sensibilidade do VPL", "Tornado Chart — NPV Sensitivity"))

    items = tornado_items[:5]
    if not items:
        d.add(String(width / 2, height / 2, _t(language, "Sem análise de sensibilidade", "No sensitivity data"), fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    brick = colors.HexColor("#B44C34")
    pine = colors.HexColor("#2F5D50")

    # Legenda discreta topo direito
    d.add(Rect(width - 134, height - 26, 6, 6, fillColor=brick, strokeColor=brick, strokeWidth=0))
    d.add(String(width - 125, height - 25.2, _t(language, "Desfavorável", "Downside"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(Rect(width - 68, height - 26, 6, 6, fillColor=pine, strokeColor=pine, strokeWidth=0))
    d.add(String(width - 59, height - 25.2, _t(language, "Favorável", "Upside"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))

    px0, py0, pw, ph = 86, 22, width - 118, height - 52
    deltas = []
    for it in items:
        low_d = float(it.get("low_npv", base_npv)) - base_npv
        high_d = float(it.get("high_npv", base_npv)) - base_npv
        deltas.extend([low_d, high_d, 0.0])

    dmin, dmax = min(deltas), max(deltas)
    if dmax <= dmin:
        dmax = dmin + 1.0
    span = dmax - dmin
    bar_x0 = px0 + 26
    bar_pw = max(40.0, pw - 42)

    def x_map(v: float) -> float:
        return bar_x0 + ((v - dmin) / span) * bar_pw

    x_zero = x_map(0.0)
    d.add(Line(x_zero, py0, x_zero, py0 + ph, strokeColor=c["primary"], strokeWidth=0.9))

    row_h = ph / len(items)
    bar_h = min(13.0, row_h * 0.56)
    for idx, it in enumerate(items):
        cy = py0 + ph - (idx + 0.5) * row_h
        lbl = str(it.get("label") or it.get("key") or _t(language, "Variável", "Variable"))[:15]
        low_d = float(it.get("low_npv", base_npv)) - base_npv
        high_d = float(it.get("high_npv", base_npv)) - base_npv

        d.add(Line(px0, cy, px0 + pw, cy, strokeColor=c["grid"], strokeWidth=0.35, strokeDashArray=[2, 2]))
        d.add(String(px0 - 4, cy - 2.3, lbl, fontName="Helvetica-Bold" if idx == 0 else "Helvetica", fontSize=6.1, fillColor=c["primary"], textAnchor="end"))
        for delta in (low_d, high_d):
            col = pine if delta >= 0 else brick
            x_d = x_map(delta)
            bx = min(x_zero, x_d)
            bw = max(1.0, abs(x_d - x_zero))
            d.add(Rect(bx, cy - bar_h / 2.0, bw, bar_h, fillColor=col, strokeColor=col, strokeWidth=0))
            if abs(delta) > span * 0.04:
                lbl_val = f"{'+' if delta > 0 else ''}{_fmt_compact(delta)}"
                tx = x_d + (2.5 if delta >= 0 else -2.5)
                d.add(String(tx, cy - 2.1, lbl_val, fontName="Helvetica", fontSize=5.2, fillColor=col, textAnchor="start" if delta >= 0 else "end"))

    d.add(String(x_zero, py0 - 11, f"Base: {_fmt_compact(base_npv)} {currency}", fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_monte_carlo_histogram_chart(
    distribution: list[float],
    prob_positive: float,
    currency: str = "AOA",
    width: float = 240,
    height: float = 155,
    theme: ReportTheme | None = None,
    language: str = "pt",
    percentiles: dict | None = None,
    statistics: dict | None = None,
    fx_rate: float = 1.0,
) -> Drawing:
    """Gráfico 5: Histograma da Simulação de Monte Carlo (ou barras de percentis P5..P95)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, _t(language, f"Monte Carlo VPL — P(VPL>0): {prob_positive:.1f}%", f"Monte Carlo NPV — P(NPV>0): {prob_positive:.1f}%"))

    vals = [float(v) for v in (distribution or [])]
    if len(vals) < 5:
        pct_map = percentiles or {}
        st_map = statistics or {}
        pct_points = []
        for k_lbl, k_key in (("P5", "p5"), ("P25", "p25"), ("P50", "p50"), ("P75", "p75"), ("P95", "p95")):
            raw_v = pct_map.get(k_key)
            if raw_v is None and k_key == "p50":
                raw_v = st_map.get("median") or st_map.get("mean")
            if raw_v is not None:
                try:
                    pct_points.append((k_lbl, float(raw_v) * float(fx_rate or 1.0)))
                except (TypeError, ValueError):
                    pass
        if len(pct_points) >= 3:
            p_vals = [v for _, v in pct_points]
            pmin = min(min(p_vals), 0.0)
            pmax = max(max(p_vals), 1.0)
            span = (pmax - pmin) or 1.0
            px0, py0, pw, ph = 24, 24, width - 36, height - 48
            y_zero = py0 + ((0.0 - pmin) / span) * ph
            bw = pw / len(pct_points)
            for idx, (lbl, pv) in enumerate(pct_points):
                col = c["accent"] if pv >= 0 else c["danger"]
                y_v = py0 + ((pv - pmin) / span) * ph
                by = min(y_zero, y_v)
                bh = max(3.0, abs(y_v - y_zero))
                bx = px0 + idx * bw + bw * 0.18
                b_wid = max(6.0, bw * 0.64)
                d.add(Rect(bx, by, b_wid, bh, fillColor=col, strokeColor=col, strokeWidth=0))
                d.add(String(bx + b_wid / 2, py0 - 10, lbl, fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))
                d.add(String(bx + b_wid / 2, max(y_v, y_zero) + 2, _fmt_compact(pv), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"], textAnchor="middle"))
            d.add(Line(px0, y_zero, px0 + pw, y_zero, strokeColor=c["muted"], strokeWidth=0.7))
            return d
        d.add(String(width / 2, height / 2, _t(language, "Execute Monte Carlo (1.000+ iterações)", "Run Monte Carlo (1,000+ iterations)"), fontName="Helvetica", fontSize=7.2, fillColor=c["muted"], textAnchor="middle"))
        return d

    vmin, vmax = min(vals), max(vals)
    if vmax <= vmin:
        vmax = vmin + 1.0

    bins = 12
    step = (vmax - vmin) / bins
    counts = [0] * bins
    for v in vals:
        b = min(bins - 1, max(0, int((v - vmin) / step)))
        counts[b] += 1

    max_c = max(counts) or 1
    px0, py0, pw, ph = 24, 24, width - 36, height - 48
    bw = pw / bins

    for b in range(bins):
        b_mid = vmin + (b + 0.5) * step
        col = c["accent"] if b_mid >= 0 else c["danger"]
        bh = (counts[b] / max_c) * ph
        d.add(Rect(px0 + b * bw + 1, py0, max(2.0, bw - 2), bh, fillColor=col, strokeColor=col, strokeWidth=0))

    d.add(Line(px0, py0, px0 + pw, py0, strokeColor=c["muted"], strokeWidth=0.8))
    if vmin < 0 < vmax:
        xz = px0 + ((0.0 - vmin) / (vmax - vmin)) * pw
        d.add(Line(xz, py0, xz, py0 + ph, strokeColor=c["primary"], strokeWidth=1.0, strokeDashArray=[2, 2]))
        d.add(String(xz, py0 + ph + 3, "0", fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))

    d.add(String(px0, py0 - 11, _fmt_compact(vmin), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="start"))
    d.add(String(px0 + pw, py0 - 11, _fmt_compact(vmax), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="end"))
    return d


# Coordenadas aproximadas (lon, lat) das capitais provinciais de Angola
_ANGOLA_PROVINCE_LONLAT: dict[str, tuple[float, float]] = {
    "cabinda": (12.20, -5.55),
    "zaire": (14.24, -6.27),
    "uige": (15.06, -7.61),
    "bengo": (13.66, -8.58),
    "luanda": (13.23, -8.84),
    "cuanza norte": (14.91, -9.30),
    "kwanza norte": (14.91, -9.30),
    "cuanza sul": (13.84, -11.21),
    "kwanza sul": (13.84, -11.21),
    "malanje": (16.34, -9.54),
    "malange": (16.34, -9.54),
    "lunda norte": (20.82, -7.36),
    "lunda sul": (20.39, -9.66),
    "benguela": (13.41, -12.58),
    "huambo": (15.74, -12.78),
    "bie": (16.95, -12.38),
    "bié": (16.95, -12.38),
    "moxico": (19.91, -11.78),
    "namibe": (12.15, -15.20),
    "huila": (13.50, -14.92),
    "huíla": (13.50, -14.92),
    "cunene": (15.73, -17.07),
    "cuando cubango": (17.69, -14.66),
    "kuando kubango": (17.69, -14.66),
}

# Polígono simplificado real do território de Angola (lon, lat)
_ANGOLA_MAIN_POLY: list[tuple[float, float]] = [
    (12.35, -6.05), (14.20, -5.85), (16.60, -5.88), (17.30, -8.05),
    (20.10, -6.85), (21.85, -7.30), (22.30, -10.90), (24.05, -10.90),
    (24.05, -13.00), (22.00, -13.10), (22.00, -16.10), (23.40, -17.65),
    (18.00, -17.40), (14.00, -17.40), (11.75, -17.25), (11.82, -15.10),
    (12.55, -13.30), (13.40, -12.50), (13.75, -11.10), (13.15, -8.85),
    (12.30, -6.10),
]
_ANGOLA_CABINDA_POLY: list[tuple[float, float]] = [
    (12.05, -5.05), (12.70, -4.40), (13.02, -5.00), (12.40, -5.75), (12.08, -5.45),
]


def build_value_chain_infographic(
    *,
    i0_label: str,
    rev_y1_label: str,
    ebitda_total_label: str,
    vab_total_label: str,
    dscr_label: str,
    jobs_total: int,
    width: float = 345,
    height: float = 68,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Infográfico IFC horizontal da cadeia de criação de valor do projecto."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.6))
    d.add(Rect(0, height - 2.0, width, 2.0, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0))
    d.add(Rect(0, height - 2.0, 26.0, 2.0, fillColor=c["accent"], strokeColor=c["accent"], strokeWidth=0))
    d.add(String(8, height - 12.5, _t(language, "INFOGRÁFICO IFC · CADEIA DE CRIAÇÃO DE VALOR DO PROJECTO", "IFC INFOGRAPHIC · PROJECT VALUE CREATION CHAIN"), fontName="Helvetica-Bold", fontSize=6.6, fillColor=c["primary"]))

    cards = [
        (_t(language, "1. INVESTIMENTO I0", "1. CAPEX + NWC I0"), i0_label, _t(language, "CAPEX + NFM0", "CAPEX + NWC0"), c["primary"]),
        (_t(language, "2. RECEITA ANO 1", "2. YEAR 1 REVENUE"), rev_y1_label, _t(language, "Arranque Operacional", "Operating Launch"), c["secondary"]),
        (_t(language, "3. EBITDA HORIZ.", "3. CUM. EBITDA"), ebitda_total_label, _t(language, "Geração Operacional", "Operating Cash Gen."), c["accent"]),
        (_t(language, "4. VAB NACIONAL", "4. NATIONAL GVA"), vab_total_label, _t(language, f"{jobs_total} Empregos Totais", f"{jobs_total} Total Jobs"), c["primary"]),
        (_t(language, "5. COBERTURA DSCR", "5. DSCR COVERAGE"), dscr_label, _t(language, "Bancabilidade IFC", "IFC Bankability"), c["accent"]),
    ]
    gap = 7.0
    pad_x = 7.0
    card_w = (width - 2 * pad_x - 4 * gap) / 5.0
    card_h = max(36.0, height - 20.0)
    y0 = 4.0

    for idx, (title, val, sub, col) in enumerate(cards):
        cx = pad_x + idx * (card_w + gap)
        d.add(Rect(cx, y0, card_w, card_h, fillColor=colors.white, strokeColor=c["grid"], strokeWidth=0.5))
        d.add(Rect(cx, y0 + card_h - 3.0, card_w, 3.0, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(cx + card_w / 2, y0 + card_h - 11.0, title[:18], fontName="Helvetica-Bold", fontSize=5.0, fillColor=c["muted"], textAnchor="middle"))
        d.add(String(cx + card_w / 2, y0 + card_h * 0.42, str(val)[:14], fontName="Helvetica-Bold", fontSize=6.8, fillColor=c["primary"], textAnchor="middle"))
        d.add(String(cx + card_w / 2, y0 + 5.0, str(sub)[:20], fontName="Helvetica", fontSize=4.9, fillColor=c["muted"], textAnchor="middle"))
        if idx < len(cards) - 1:
            ax = cx + card_w + 1.5
            ay = y0 + card_h / 2.0
            d.add(Polygon([ax, ay + 3, ax + 4.2, ay, ax, ay - 3], fillColor=c["accent"], strokeColor=None))
    return d


_SADC_MAP_CONFIG: dict[str, dict] = {
    "MZ": {
        "name_pt": "Moçambique",
        "name_en": "Mozambique",
        "sea_pt": "OCEANO ÍNDICO",
        "sea_en": "INDIAN OCEAN",
        "bounds": (29.8, 41.2, -27.2, -10.2),
        "poly": [(30.2, -26.8), (32.8, -26.8), (35.5, -24.0), (34.8, -19.8), (37.5, -17.5), (40.7, -14.5), (40.5, -10.5), (36.5, -11.5), (34.5, -13.5), (35.0, -16.5), (33.0, -15.5), (30.4, -15.0), (32.8, -20.5), (31.5, -23.5), (30.2, -26.8)],
        "hubs": [("Maputo", (32.57, -25.97)), ("Beira", (34.84, -19.84)), ("Nacala", (40.67, -14.54))],
        "corridors": [((32.57, -25.97), (34.84, -19.84)), ((34.84, -19.84), (40.67, -14.54))],
        "default_hub": (32.57, -25.97),
        "provinces": {"maputo": (32.57, -25.97), "beira": (34.84, -19.84), "sofala": (34.84, -19.84), "nampula": (39.27, -15.12), "nacala": (40.67, -14.54), "tete": (33.59, -16.16), "cabo delgado": (40.52, -12.97), "pemba": (40.52, -12.97)},
    },
    "ZA": {
        "name_pt": "África do Sul",
        "name_en": "South Africa",
        "sea_pt": "ATLÂNTICO / ÍNDICO",
        "sea_en": "ATLANTIC / INDIAN",
        "bounds": (16.0, 33.2, -35.2, -21.8),
        "poly": [(16.5, -28.6), (20.0, -24.8), (22.5, -26.2), (26.5, -23.0), (31.2, -22.3), (32.8, -26.9), (31.0, -29.9), (27.9, -33.0), (22.4, -34.0), (18.4, -34.2), (17.9, -32.0), (16.5, -28.6)],
        "hubs": [("Joanesburgo", (28.05, -26.20)), ("Durban", (31.02, -29.86)), ("Cidade Cabo", (18.42, -33.92))],
        "corridors": [((28.05, -26.20), (31.02, -29.86)), ((28.05, -26.20), (18.42, -33.92))],
        "default_hub": (28.05, -26.20),
        "provinces": {"gauteng": (28.05, -26.20), "johannesburg": (28.05, -26.20), "pretoria": (28.19, -25.75), "western cape": (18.42, -33.92), "cape town": (18.42, -33.92), "kwazulu-natal": (31.02, -29.86), "durban": (31.02, -29.86), "eastern cape": (25.60, -33.96)},
    },
    "NA": {
        "name_pt": "Namíbia",
        "name_en": "Namibia",
        "sea_pt": "OCEANO ATLÂNTICO",
        "sea_en": "ATLANTIC OCEAN",
        "bounds": (11.5, 25.5, -29.2, -16.5),
        "poly": [(12.0, -17.3), (18.0, -17.4), (24.8, -17.8), (21.0, -22.0), (20.0, -28.8), (16.5, -28.6), (14.5, -23.0), (12.0, -17.3)],
        "hubs": [("Windhoek", (17.08, -22.56)), ("Walvis Bay", (14.51, -22.96)), ("Oshakati", (15.70, -17.79))],
        "corridors": [((14.51, -22.96), (17.08, -22.56)), ((17.08, -22.56), (15.70, -17.79))],
        "default_hub": (17.08, -22.56),
        "provinces": {"khomas": (17.08, -22.56), "windhoek": (17.08, -22.56), "erongo": (14.51, -22.96), "walvis bay": (14.51, -22.96), "oshana": (15.70, -17.79), "karas": (18.13, -26.58)},
    },
}


def build_angola_location_map(
    *,
    province: str | None,
    municipality: str | None,
    latitude: str | None = None,
    longitude: str | None = None,
    distance_km: float = 0.0,
    infra_pct: float = 100.0,
    width: float = 250,
    height: float = 165,
    theme: ReportTheme | None = None,
    language: str = "pt",
    country: str | None = "AO",
) -> Drawing:
    """Mapa vectorial de localização do investimento (Angola & Corredores SADC)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))

    cc = (country or "AO").strip().upper()
    if cc in ("ANGOLA", ""):
        cc = "AO"
    elif cc in ("MOZAMBIQUE", "MOCAMBIQUE", "MOÇAMBIQUE"):
        cc = "MZ"
    elif cc in ("SOUTH AFRICA", "ÁFRICA DO SUL", "AFRICA DO SUL"):
        cc = "ZA"
    elif cc in ("NAMIBIA", "NAMÍBIA"):
        cc = "NA"

    mx0, my0, mw, mh = 10, 12, 130, height - 34
    d.add(Rect(mx0, my0, mw, mh, fillColor=colors.HexColor("#EFF6FF"), strokeColor=c["grid"], strokeWidth=0.6, rx=3, ry=3))

    if cc == "AO":
        country_lbl = "Angola"
        lon_min, lon_max = 10.8, 24.6
        lat_min, lat_max = -18.5, -4.1

        def _xy(lon: float, lat: float) -> tuple[float, float]:
            x = mx0 + 4 + ((lon - lon_min) / (lon_max - lon_min)) * (mw - 8)
            y = my0 + 4 + ((lat - lat_min) / (lat_max - lat_min)) * (mh - 8)
            return x, y

        main_pts: list[float] = []
        for lo, la in _ANGOLA_MAIN_POLY:
            x, y = _xy(lo, la)
            main_pts.extend([x, y])
        d.add(Polygon(main_pts, fillColor=colors.HexColor("#E2E8F0"), strokeColor=c["primary"], strokeWidth=0.9))

        cab_pts: list[float] = []
        for lo, la in _ANGOLA_CABINDA_POLY:
            x, y = _xy(lo, la)
            cab_pts.extend([x, y])
        d.add(Polygon(cab_pts, fillColor=colors.HexColor("#E2E8F0"), strokeColor=c["primary"], strokeWidth=0.8))

        for (p1, p2) in [("benguela", "huambo"), ("huambo", "moxico"), ("luanda", "malanje")]:
            x1, y1 = _xy(*_ANGOLA_PROVINCE_LONLAT[p1])
            x2, y2 = _xy(*_ANGOLA_PROVINCE_LONLAT[p2])
            d.add(Line(x1, y1, x2, y2, strokeColor=c["secondary"], strokeWidth=0.9, strokeDashArray=[2, 2]))

        prov_clean = (province or "Luanda").strip().lower()
        target_lon, target_lat = _ANGOLA_PROVINCE_LONLAT.get(prov_clean, (13.23, -8.84))
        try:
            if latitude and longitude:
                lat_f, lon_f = float(latitude), float(longitude)
                if -20.0 <= lat_f <= -3.5 and 10.5 <= lon_f <= 25.0:
                    target_lat, target_lon = lat_f, lon_f
        except (TypeError, ValueError):
            pass

        px, py = _xy(target_lon, target_lat)
        for cname, coords in (("Luanda", (13.23, -8.84)), ("Lobito", (13.55, -12.36)), ("Lubango", (13.50, -14.92))):
            cx, cy = _xy(*coords)
            d.add(Circle(cx, cy, 1.8, fillColor=c["muted"], strokeColor=colors.white, strokeWidth=0.4))
            near_pin = abs(px - cx) < 7.0 and abs(py - cy) < 7.0
            lbl_x = cx + (9.5 if near_pin else 3.5)
            d.add(String(lbl_x, cy - 2, cname, fontName="Helvetica", fontSize=5.2, fillColor=c["muted"]))

        d.add(String(mx0 + 5, my0 + 5, _t(language, "OCEANO ATLÂNTICO", "ATLANTIC OCEAN"), fontName="Helvetica", fontSize=4.8, fillColor=colors.HexColor("#3B82F6")))
    else:
        cfg = _SADC_MAP_CONFIG.get(cc)
        if cfg:
            country_lbl = cfg["name_en"] if _is_en(language) else cfg["name_pt"]
            lon_min, lon_max, lat_min, lat_max = cfg["bounds"]

            def _xy(lon: float, lat: float) -> tuple[float, float]:
                x = mx0 + 4 + ((lon - lon_min) / (lon_max - lon_min)) * (mw - 8)
                y = my0 + 4 + ((lat - lat_min) / (lat_max - lat_min)) * (mh - 8)
                return x, y

            poly_pts: list[float] = []
            for lo, la in cfg["poly"]:
                x, y = _xy(lo, la)
                poly_pts.extend([x, y])
            d.add(Polygon(poly_pts, fillColor=colors.HexColor("#E2E8F0"), strokeColor=c["primary"], strokeWidth=0.9))

            for c1, c2 in cfg["corridors"]:
                x1, y1 = _xy(*c1)
                x2, y2 = _xy(*c2)
                d.add(Line(x1, y1, x2, y2, strokeColor=c["secondary"], strokeWidth=0.9, strokeDashArray=[2, 2]))

            prov_clean = (province or "").strip().lower()
            target_lon, target_lat = cfg["provinces"].get(prov_clean, cfg["default_hub"])
            try:
                if latitude and longitude:
                    lat_f, lon_f = float(latitude), float(longitude)
                    if lat_min - 2.0 <= lat_f <= lat_max + 2.0 and lon_min - 2.0 <= lon_f <= lon_max + 2.0:
                        target_lat, target_lon = lat_f, lon_f
            except (TypeError, ValueError):
                pass
            px, py = _xy(target_lon, target_lat)
            for cname, coords in cfg["hubs"]:
                cx, cy = _xy(*coords)
                d.add(Circle(cx, cy, 1.8, fillColor=c["muted"], strokeColor=colors.white, strokeWidth=0.4))
                near_pin = abs(px - cx) < 7.0 and abs(py - cy) < 7.0
                lbl_x = cx + (9.5 if near_pin else 3.5)
                d.add(String(lbl_x, cy - 2, cname, fontName="Helvetica", fontSize=5.0, fillColor=c["muted"]))
            d.add(String(mx0 + 5, my0 + 5, cfg["sea_en"] if _is_en(language) else cfg["sea_pt"], fontName="Helvetica", fontSize=4.6, fillColor=colors.HexColor("#3B82F6")))
        else:
            country_lbl = cc
            target_lat, target_lon = -15.0, 24.0
            px, py = mx0 + mw * 0.5, my0 + mh * 0.5
            d.add(Circle(px, py, 24, fillColor=colors.HexColor("#E2E8F0"), strokeColor=c["primary"], strokeWidth=0.9))
            d.add(String(mx0 + 5, my0 + 5, _t(language, "CORREDOR SADC", "SADC CORRIDOR"), fontName="Helvetica", fontSize=4.8, fillColor=colors.HexColor("#3B82F6")))

    d.add(String(10, height - 15, _t(language, f"Mapa de Localização do Investimento ({country_lbl})", f"Project Investment Location Map ({country_lbl})"), fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))
    d.add(Circle(px, py, 7.5, fillColor=c["accent_soft"], strokeColor=c["accent"], strokeWidth=0.7))
    d.add(Circle(px, py, 3.6, fillColor=c["danger"], strokeColor=colors.white, strokeWidth=0.8))

    # Painel de coordenadas e logística à direita
    rx = mx0 + mw + 8
    d.add(String(rx, height - 34, _t(language, "LOCALIZAÇÃO DO ACTIVO", "ASSET LOCATION"), fontName="Helvetica-Bold", fontSize=6.6, fillColor=c["accent"]))
    d.add(String(rx, height - 45, f"{_t(language, 'Província', 'Province')}: {(province or country_lbl)[:16]}", fontName="Helvetica-Bold", fontSize=6.8, fillColor=c["primary"]))
    d.add(String(rx, height - 55, f"{_t(language, 'Município', 'City')}: {(municipality or _t(language, 'Sede', 'HQ'))[:16]}", fontName="Helvetica", fontSize=6.4, fillColor=c["muted"]))
    d.add(String(rx, height - 67, f"Lat/Lon: {target_lat:.2f}, {target_lon:.2f}", fontName="Helvetica", fontSize=6.0, fillColor=c["muted"]))
    d.add(Line(rx, height - 74, width - 10, height - 74, strokeColor=c["grid"], strokeWidth=0.6))
    d.add(String(rx, height - 86, _t(language, "LOGÍSTICA & PRONTIDÃO", "LOGISTICS & READINESS"), fontName="Helvetica-Bold", fontSize=6.6, fillColor=c["accent"]))
    d.add(String(rx, height - 97, f"{_t(language, 'Dist. Mercado', 'Mkt Dist.')}: {distance_km:.1f} km", fontName="Helvetica", fontSize=6.4, fillColor=c["primary"]))
    d.add(String(rx, height - 107, f"{_t(language, 'Infraestrutura', 'Infrastructure')}: {infra_pct:.0f}%", fontName="Helvetica", fontSize=6.4, fillColor=c["primary"]))
    d.add(Circle(rx + 3, 28, 2.8, fillColor=c["danger"], strokeColor=colors.white, strokeWidth=0.5))
    d.add(String(rx + 9, 25.5, _t(language, "Sítio do Projecto", "Project Site"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(Line(rx, 17, rx + 9, 17, strokeColor=c["secondary"], strokeWidth=1.0, strokeDashArray=[2, 2]))
    d.add(String(rx + 12, 15, _t(language, "Corredores SADC", "SADC Corridors"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_implementation_gantt_chart(
    *,
    horizon_years: int = 5,
    grace_years: int = 1,
    width: float = 250,
    height: float = 165,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Cronograma Visual (Gantt) das fases de implantação e operação do projecto."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, "Cronograma Visual de Implantação (Meses 1–24+)", "Implementation Schedule (Months 1–24+)"), fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    total_months = 24
    yr_s = _t(language, "A", "Y")
    phases = [
        (_t(language, "1. Licenciamento", "1. Licensing"), 0, 4, c["primary"], "M1–M4"),
        (_t(language, "2. Obras Civis", "2. Civil Works"), 2, 9, c["secondary"], "M3–M9"),
        (_t(language, "3. Aquisição CAPEX", "3. CAPEX Procure."), 3, 11, c["primary"], "M4–M11"),
        (_t(language, "4. Testes & Equipa", "4. Testing & Team"), 8, 14, c["accent"], "M9–M14"),
        (_t(language, "5. Operação Plena", "5. Full Operations"), max(11, min(14, 12)), 24, c["accent"], f"M12–{yr_s}{horizon_years}"),
    ]

    px0, py0, pw, ph = 86, 22, width - 98, height - 46
    for m in (0, 6, 12, 18, 24):
        xm = px0 + (m / total_months) * pw
        d.add(Line(xm, py0, xm, py0 + ph, strokeColor=c["grid"], strokeWidth=0.5))
        lbl_m = f"M{m}" if m > 0 else "M1"
        d.add(String(xm, py0 - 10, lbl_m, fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="middle"))

    row_h = ph / len(phases)
    bar_h = min(13.0, row_h * 0.56)
    for idx, (label, m_start, m_end, col, tag) in enumerate(phases):
        cy = py0 + ph - (idx + 0.5) * row_h
        d.add(String(px0 - 4, cy - 2.2, label[:22], fontName="Helvetica", fontSize=5.8, fillColor=c["primary"], textAnchor="end"))
        bx = px0 + (m_start / total_months) * pw
        bw = max(6.0, ((m_end - m_start) / total_months) * pw)
        d.add(Rect(bx, cy - bar_h / 2.0, bw, bar_h, fillColor=col, strokeColor=colors.white, strokeWidth=0.5, rx=2, ry=2))
        if bw > 22:
            d.add(String(bx + bw / 2.0, cy - 2.2, tag, fontName="Helvetica-Bold", fontSize=5.4, fillColor=colors.white, textAnchor="middle"))

    grace_note = _t(language, f"Carência: {grace_years} ano(s) · Maturidade: {horizon_years} anos", f"Grace: {grace_years} yr(s) · Horizon: {horizon_years} yrs")
    d.add(String(10, 6, grace_note, fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_sector_technical_diagram(
    *,
    sector_label: str,
    sector_code: str,
    capacity_pct: float = 80.0,
    workers_count: int = 12,
    width: float = 510,
    height: float = 86,
    theme: ReportTheme | None = None,
    language: str = "pt",
    country_name: str = "SADC",
) -> Drawing:
    """Ilustração técnica esquemática (engenharia de processo) adaptada ao sector."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 14, _t(language, f"Arquitectura Técnica & Fluxo Operacional — {sector_label}", f"Technical Architecture & Operating Flow — {sector_label}"), fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    sc = (sector_code or "").lower()
    if sc in ("agriculture", "agroindustry", "livestock", "fisheries"):
        stages = [
            (_t(language, "1. INSUMOS & ORIGEM", "1. INPUTS & ORIGIN"), _t(language, "Matéria-Prima / Sementes", "Raw Material / Seeds"), _t(language, "Aprovisionamento Sustentável", "Sustainable Sourcing")),
            (_t(language, "2. UNIDADE PRODUTIVA", "2. PRODUCTION UNIT"), _t(language, f"Equipamentos · {capacity_pct:.0f}% Cap.", f"Equipment · {capacity_pct:.0f}% Cap."), _t(language, f"Equipa: {workers_count} colaboradores", f"Team: {workers_count} employees")),
            (_t(language, "3. CONTROLO & FRIO", "3. QA & COLD CHAIN"), _t(language, "Normas Fiscais / Qualidade IFC", "Tax & IFC Quality Standards"), _t(language, "Rastreabilidade & Embalagem", "Traceability & Packaging")),
            (_t(language, "4. MERCADO & SUBSTITUIÇÃO", "4. MARKET & SUBSTITUTION"), _t(language, "Escoamento Nacional / SADC", "Domestic / SADC Off-take"), _t(language, "Redução de Importações", "Import Substitution")),
        ]
    elif sc == "energy":
        stages = [
            (_t(language, "1. CAPTAÇÃO / RECURSO", "1. RESOURCE CAPTURE"), _t(language, "Irradiação Solar / Rede Base", "Solar Resource / Grid Tie"), _t(language, "Estudo Técnico de Recurso", "Technical Resource Yield")),
            (_t(language, "2. CONVERSÃO & INVERSORES", "2. CONVERSION & INVERTERS"), _t(language, f"Capacidade {capacity_pct:.0f}%", f"Capacity {capacity_pct:.0f}%"), _t(language, f"O&M: {workers_count} técnicos", f"O&M: {workers_count} technicians")),
            (_t(language, "3. ARMAZENAMENTO / BESS", "3. STORAGE / BESS"), _t(language, "Estabilização de Carga", "Load Stabilization"), _t(language, "Redução Diesel / CO2", "Diesel & CO2 Displacement")),
            (_t(language, "4. FORNECIMENTO PPA", "4. PPA SUPPLY"), _t(language, "Clientes Industriais / Rede", "Industrial Off-takers / Grid"), _t(language, "Receita Previsível PPA", "Predictable PPA Revenue")),
        ]
    else:
        stages = [
            (_t(language, "1. FORNECIMENTO & CAPEX", "1. SUPPLY & CAPEX"), _t(language, "Activos Novos / Pró-Formas", "New Assets / Pro-Formas"), _t(language, "Conteúdo Local + Importado", "Local + Imported Content")),
            (_t(language, "2. OPERAÇÃO CORE", "2. CORE OPERATIONS"), _t(language, f"Utilização {capacity_pct:.0f}%", f"Utilization {capacity_pct:.0f}%"), _t(language, f"Efectivo: {workers_count} prof.", f"Staff: {workers_count} professionals")),
            (_t(language, "3. QUALIDADE & ESG", "3. QUALITY & ESG"), _t(language, "Auditoria & Segurança HSE", "HSE & Quality Audit"), _t(language, "Normas IFC PS1–PS8", "IFC PS1–PS8 Standards")),
            (_t(language, "4. ENTREGA & RECEITA", "4. DELIVERY & REVENUE"), _t(language, f"Contratos B2B / B2C ({country_name})", f"B2B / B2C Contracts ({country_name})"), _t(language, "Substituição de Importações", "Import Substitution")),
        ]

    gap = 12.0
    pad_x = 10.0
    bw = (width - 2 * pad_x - 3 * gap) / 4.0
    bh = height - 26.0
    y0 = 6.0
    for idx, (s_title, s_mid, s_bot) in enumerate(stages):
        bx = pad_x + idx * (bw + gap)
        col = c["primary"] if idx % 2 == 0 else c["accent"]
        d.add(Rect(bx, y0, bw, bh, fillColor=colors.white, strokeColor=c["grid"], strokeWidth=0.6, rx=3, ry=3))
        d.add(Rect(bx, y0 + bh - 14, bw, 14, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(bx + bw / 2, y0 + bh - 10, s_title, fontName="Helvetica-Bold", fontSize=5.8, fillColor=colors.white, textAnchor="middle"))
        d.add(String(bx + bw / 2, y0 + 25, s_mid[:28], fontName="Helvetica-Bold", fontSize=6.4, fillColor=c["primary"], textAnchor="middle"))
        d.add(String(bx + bw / 2, y0 + 11, s_bot[:30], fontName="Helvetica", fontSize=5.6, fillColor=c["muted"], textAnchor="middle"))
        if idx < 3:
            ax = bx + bw + 2.5
            ay = y0 + bh / 2.0
            d.add(Polygon([ax, ay + 4, ax + 6.5, ay, ax, ay - 4], fillColor=c["secondary"], strokeColor=None))
    return d


def build_economic_impact_chart(
    *,
    vab_total: float,
    payroll_total: float,
    fiscal_total: float,
    net_fx_savings: float,
    currency: str = "AOA",
    width: float = 250,
    height: float = 155,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico comparativo do Impacto Económico: VAB, Massa Salarial, Impostos e Divisas."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, f"Impacto Macroeconómico Acumulado ({currency})", f"Cumulative Macroeconomic Impact ({currency})"), fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    items = [
        (_t(language, "VAB Gerado", "Gross Value Added"), max(0.0, vab_total), c["primary"]),
        (_t(language, "Poupança Divisas", "FX Savings"), max(0.0, net_fx_savings), c["accent"]),
        (_t(language, "Massa Salarial", "Total Payroll"), max(0.0, payroll_total), c["secondary"]),
        (_t(language, "Contrib. Fiscal", "Fiscal Tax"), max(0.0, fiscal_total), c["muted"]),
    ]
    vmax = max([v for _, v, _ in items] + [1.0])
    px0, py0, pw, ph = 72, 16, width - 115, height - 38
    row_h = ph / len(items)
    bh = min(14.0, row_h * 0.58)
    for idx, (lbl, val, col) in enumerate(items):
        cy = py0 + ph - (idx + 0.5) * row_h
        d.add(String(px0 - 4, cy - 2.2, lbl, fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="end"))
        w = max(2.0, (val / vmax) * pw)
        d.add(Rect(px0, cy - bh / 2.0, w, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
        d.add(String(px0 + w + 4, cy - 2.2, _fmt_compact(val), fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"]))
    return d


def build_esg_bankability_bars_chart(
    *,
    pillars: dict[str, float],
    overall_score: float,
    width: float = 510,
    height: float = 112,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Painel visual em barras dos pilares ESG e Prontidão Bancável (0–100%)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    title_txt = (
        _t(language, f"ESG & Prontidão (A–F): {overall_score:.1f}%", f"ESG & Bankability (A–F): {overall_score:.1f}%")
        if width < 340
        else _t(language, f"Painel Visual ESG & Prontidão Bancável (A–F) — Índice Global: {overall_score:.1f}%", f"ESG & Bankability Readiness Panel (A–F) — Overall Index: {overall_score:.1f}%")
    )
    d.add(String(10, height - 15, title_txt, fontName="Helvetica-Bold", fontSize=7.8 if width < 340 else 8.0, fillColor=c["primary"]))

    bars = [
        (_t(language, "A. Viab. Comercial", "A. Commercial Viab."), float(pillars.get("commercial", 0.0))),
        (_t(language, "B. Viab. Técnica", "B. Technical Viab."), float(pillars.get("technical", 0.0))),
        (_t(language, "C. Operacional", "C. Operational"), float(pillars.get("operational", 0.0))),
        (_t(language, "D. Financeira / DSCR", "D. Financial / DSCR"), float(pillars.get("financial", 0.0))),
        (_t(language, "E. Governação (G)", "E. Governance (G)"), float(pillars.get("governance", 0.0))),
        (_t(language, "F. Ambiental & Social (E+S)", "F. Env. & Social (E+S)"), float(pillars.get("esg", 0.0))),
    ]
    px0, py0, pw, ph = 115, 10, width - 165, height - 30
    row_h = ph / len(bars)
    bh = min(9.5, row_h * 0.6)
    for idx, (lbl, val) in enumerate(bars):
        cy = py0 + ph - (idx + 0.5) * row_h
        pct = max(0.0, min(100.0, val))
        col = c["accent"] if pct >= 80.0 else (c["secondary"] if pct >= 60.0 else c["danger"])
        d.add(String(px0 - 5, cy - 2.2, lbl, fontName="Helvetica", fontSize=6.3, fillColor=c["primary"], textAnchor="end"))
        d.add(Rect(px0, cy - bh / 2.0, pw, bh, fillColor=colors.white, strokeColor=c["grid"], strokeWidth=0.5, rx=2, ry=2))
        if pct > 0:
            d.add(Rect(px0, cy - bh / 2.0, (pct / 100.0) * pw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
        d.add(String(px0 + pw + 6, cy - 2.2, f"{pct:.0f}%", fontName="Helvetica-Bold", fontSize=6.5, fillColor=c["primary"]))
    return d


def build_bankability_radar_chart(
    *,
    pillars: dict[str, float],
    overall_score: float,
    width: float = 250,
    height: float = 170,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico Radar Minimalista (6 Pilares A–F vs Meta Bancável 75%)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, f"Radar Bancável IFC (A–F) · Índice {overall_score:.1f}%", f"IFC Bankability Radar (A–F) · Index {overall_score:.1f}%"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    axes = [
        (_t(language, "Comercial", "Commercial"), float(pillars.get("commercial", 0.0))),
        (_t(language, "Técnica", "Technical"), float(pillars.get("technical", 0.0))),
        (_t(language, "Operacional", "Operational"), float(pillars.get("operational", 0.0))),
        (_t(language, "Financeira", "Financial"), float(pillars.get("financial", 0.0))),
        (_t(language, "Governação", "Governance"), float(pillars.get("governance", 0.0))),
        ("ESG (E+S)", float(pillars.get("esg", 0.0))),
    ]
    cx, cy = width * 0.50, height * 0.44
    r_max = min(width, height) * 0.30
    n = len(axes)

    for frac in (0.33, 0.66, 1.0):
        pts: list[float] = []
        for i in range(n):
            ang = math.pi / 2.0 - (2.0 * math.pi * i) / n
            pts.extend([cx + r_max * frac * math.cos(ang), cy + r_max * frac * math.sin(ang)])
        d.add(Polygon(pts, fillColor=None, strokeColor=c["grid"], strokeWidth=0.55))

    meta_pts: list[float] = []
    for i in range(n):
        ang = math.pi / 2.0 - (2.0 * math.pi * i) / n
        meta_pts.extend([cx + r_max * 0.75 * math.cos(ang), cy + r_max * 0.75 * math.sin(ang)])
    d.add(Polygon(meta_pts, fillColor=None, strokeColor=c["secondary"], strokeWidth=0.75, strokeDashArray=[2, 2]))

    val_pts: list[float] = []
    for i, (lbl, val) in enumerate(axes):
        ang = math.pi / 2.0 - (2.0 * math.pi * i) / n
        ax_x = cx + r_max * math.cos(ang)
        ax_y = cy + r_max * math.sin(ang)
        d.add(Line(cx, cy, ax_x, ax_y, strokeColor=c["grid"], strokeWidth=0.5))

        lx = cx + (r_max + 18) * math.cos(ang)
        ly = cy + (r_max + 12) * math.sin(ang)
        anchor = "middle"
        if math.cos(ang) > 0.3:
            anchor = "start"
            lx = cx + (r_max + 6) * math.cos(ang)
        elif math.cos(ang) < -0.3:
            anchor = "end"
            lx = cx + (r_max + 6) * math.cos(ang)
        pct = max(0.0, min(100.0, val))
        d.add(String(lx, ly, f"{lbl} ({pct:.0f}%)", fontName="Helvetica", fontSize=5.8, fillColor=c["primary"], textAnchor=anchor))
        val_pts.extend([cx + r_max * (pct / 100.0) * math.cos(ang), cy + r_max * (pct / 100.0) * math.sin(ang)])

    fill_col = colors.Color(c["accent"].red, c["accent"].green, c["accent"].blue, alpha=0.22)
    d.add(Polygon(val_pts, fillColor=fill_col, strokeColor=c["accent"], strokeWidth=1.4))
    for i in range(0, len(val_pts), 2):
        d.add(Circle(val_pts[i], val_pts[i + 1], 2.0, fillColor=c["accent"], strokeColor=colors.white, strokeWidth=0.5))

    d.add(String(10, 6, _t(language, "— Projecto   -- Meta Bancável IFC (75%)", "— Project   -- IFC Bankable Target (75%)"), fontName="Helvetica", fontSize=5.6, fillColor=c["muted"]))
    return d


def build_breakeven_chart(
    *,
    annual_rev_avg: float,
    fixed_cost_avg: float,
    variable_cost_avg: float,
    breakeven_rev: float,
    currency: str = "AOA",
    width: float = 250,
    height: float = 165,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico Linear Minimalista de Ponto de Equilíbrio (Break-Even)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, f"Análise Ponto de Equilíbrio ({currency})", f"Break-Even Point Analysis ({currency})"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    px0, py0, pw, ph = 40, 24, width - 56, height - 48
    max_rev = max(annual_rev_avg * 1.25, breakeven_rev * 1.35, fixed_cost_avg * 2.0, 1.0)
    var_ratio = min(0.85, max(0.10, (variable_cost_avg / annual_rev_avg) if annual_rev_avg > 0 else 0.45))

    def x_map(q: float) -> float:
        return px0 + (q / 1.25) * pw

    def y_map(v: float) -> float:
        return py0 + min(1.0, max(0.0, v / max_rev)) * ph

    for i in range(4):
        frac = i / 3.0
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 4, yp - 2, _fmt_compact(frac * max_rev), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"], textAnchor="end"))

    y_fc = y_map(fixed_cost_avg)
    d.add(Line(px0, y_fc, px0 + pw, y_fc, strokeColor=c["muted_light"], strokeWidth=0.9, strokeDashArray=[3, 2]))

    rev_at_top = annual_rev_avg * 1.25 if annual_rev_avg > 0 else max_rev
    ct_top = fixed_cost_avg + rev_at_top * var_ratio
    d.add(Line(x_map(0.0), y_fc, x_map(1.25), y_map(ct_top), strokeColor=c["danger"], strokeWidth=1.3))
    d.add(Line(x_map(0.0), y_map(0.0), x_map(1.25), y_map(rev_at_top), strokeColor=c["accent"], strokeWidth=1.5))

    bep_ratio = (breakeven_rev / annual_rev_avg) if annual_rev_avg > 0 else 0.6
    bep_ratio_clamped = min(1.20, max(0.05, bep_ratio))
    bx = x_map(bep_ratio_clamped)
    by = y_map(breakeven_rev)
    d.add(Line(bx, py0, bx, by, strokeColor=c["secondary"], strokeWidth=0.7, strokeDashArray=[2, 2]))
    d.add(Circle(bx, by, 3.0, fillColor=c["secondary"], strokeColor=colors.white, strokeWidth=0.6))
    d.add(String(min(px0 + pw - 22, bx + 4), min(py0 + ph - 8, by + 5), f"BEP {_fmt_compact(breakeven_rev)}", fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"]))

    d.add(String(px0, py0 - 10, "0%", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(String(x_map(1.0), py0 - 10, _t(language, "100% Cap.", "100% Cap."), fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"], textAnchor="middle"))
    d.add(String(10, 6, _t(language, "Receita (Verde) vs Custo Total (Vermelho)", "Revenue (Green) vs Total Cost (Red)"), fontName="Helvetica", fontSize=5.5, fillColor=c["muted"]))
    return d


def build_debt_service_dscr_chart(
    *,
    years: list[int],
    principal: list[float],
    interest: list[float],
    cfads: list[float],
    dscr: list[float | None],
    currency: str = "AOA",
    width: float = 510,
    height: float = 152,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico Minimalista Serviço da Dívida (Principal + Juros) vs CFADS & DSCR."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, f"Cobertura Bancária: Serviço da Dívida vs CFADS & Rácio DSCR ({currency})", f"Bank Coverage: Debt Service vs CFADS & DSCR Ratio ({currency})"), fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    n = min(len(years), len(principal), len(interest), len(cfads))
    if n <= 0:
        d.add(String(width / 2 - 45, height / 2, _t(language, "Sem serviço de dívida", "No debt service"), fontName="Helvetica", fontSize=8, fillColor=c["muted"]))
        return d

    px0, py0, pw, ph = 46, 24, width - 70, height - 48
    vmax = max(
        max((principal[i] + interest[i]) for i in range(n)),
        max(cfads[:n]),
        1.0,
    )
    for i in range(4):
        frac = i / 3.0
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 4, yp - 2, _fmt_compact(frac * vmax), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="end"))

    group_w = pw / n
    bw = max(6.0, min(20.0, group_w * 0.48))
    cfads_pts: list[tuple[float, float]] = []
    yr_lbl = _t(language, "Ano", "Yr")

    for i in range(n):
        cx = px0 + (i + 0.5) * group_w
        p_h = max(0.0, (principal[i] / vmax) * ph)
        int_h = max(0.0, (interest[i] / vmax) * ph)
        if p_h > 0:
            d.add(Rect(cx - bw / 2.0, py0, bw, p_h, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0))
        if int_h > 0:
            d.add(Rect(cx - bw / 2.0, py0 + p_h, bw, int_h, fillColor=c["secondary"], strokeColor=c["secondary"], strokeWidth=0))
        cf_y = py0 + max(0.0, min(1.0, cfads[i] / vmax)) * ph
        cfads_pts.append((cx, cf_y))
        d.add(String(cx, py0 - 10, f"{yr_lbl} {years[i]}", fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))
        if i < len(dscr) and dscr[i] is not None:
            d_col = c["accent"] if float(dscr[i]) >= 1.2 else c["danger"]
            d.add(String(cx, min(py0 + ph - 4, cf_y + 5), f"{float(dscr[i]):.2f}x", fontName="Helvetica-Bold", fontSize=5.8, fillColor=d_col, textAnchor="middle"))

    for i in range(len(cfads_pts) - 1):
        d.add(Line(cfads_pts[i][0], cfads_pts[i][1], cfads_pts[i + 1][0], cfads_pts[i + 1][1], strokeColor=c["accent"], strokeWidth=1.5))
    for cx, cy_pt in cfads_pts:
        d.add(Circle(cx, cy_pt, 2.2, fillColor=c["accent"], strokeColor=colors.white, strokeWidth=0.5))

    d.add(String(width - 195, height - 14.5, _t(language, "■ Capital  ■ Juros  ● CFADS (Linha)", "■ Principal  ■ Interest  ● CFADS (Line)"), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"]))
    return d


def build_vab_waterfall_chart(
    *,
    revenue_total: float,
    intermediate_costs: float,
    payroll_total: float,
    fiscal_total: float,
    ebitda_residual: float,
    currency: str = "AOA",
    width: float = 250,
    height: float = 165,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico Ponte/Waterfall Minimalista da Formação do Valor Acrescentado Bruto (VAB)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, f"Ponte de Criação de VAB ({currency})", f"Gross Value Added Bridge ({currency})"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    vmax = max(revenue_total, 1.0)
    px0, py0, pw, ph = 38, 24, width - 50, height - 48
    for i in range(4):
        frac = i / 3.0
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 3, yp - 2, _fmt_compact(frac * vmax), fontName="Helvetica", fontSize=5.5, fillColor=c["muted"], textAnchor="end"))

    vab_val = max(0.0, revenue_total - intermediate_costs)
    bars = [
        (_t(language, "Receita", "Revenue"), 0.0, revenue_total, c["primary"]),
        (_t(language, "-Insumos", "-Inputs"), vab_val, revenue_total, c["danger"]),
        (_t(language, "VAB Total", "Total GVA"), 0.0, vab_val, c["accent"]),
        (_t(language, "Salários", "Payroll"), 0.0, min(vab_val, payroll_total), c["secondary"]),
        (_t(language, "Estado", "Taxes"), min(vab_val, payroll_total), min(vab_val, payroll_total + fiscal_total), c["muted"]),
    ]
    slot_w = pw / len(bars)
    bw = min(22.0, slot_w * 0.62)
    for idx, (lbl, low, high, col) in enumerate(bars):
        cx = px0 + (idx + 0.5) * slot_w
        y_l = py0 + max(0.0, min(1.0, low / vmax)) * ph
        y_h = py0 + max(0.0, min(1.0, high / vmax)) * ph
        bh = max(1.5, abs(y_h - y_l))
        d.add(Rect(cx - bw / 2.0, min(y_l, y_h), bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(cx, py0 - 10, lbl, fontName="Helvetica", fontSize=5.6, fillColor=c["primary"], textAnchor="middle"))
        d.add(String(cx, min(py0 + ph - 2, max(y_l, y_h) + 3), _fmt_compact(high - low), fontName="Helvetica-Bold", fontSize=5.3, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_opex_composition_chart(
    *,
    cost_items: list[dict],
    currency: str = "AOA",
    fx_rate: float = 1.0,
    width: float = 250,
    height: float = 165,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Barras Horizontais Minimalistas das Top Categorias de Custo (CAPEX + OPEX)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    opex_only = [
        it for it in (cost_items or [])
        if str(it.get("type") or it.get("item_type") or "").lower() == "opex"
    ]
    src_items = opex_only or list(cost_items or [])
    d.add(String(10, height - 15, _t(language, f"Top Categorias de {'OPEX' if opex_only else 'Custo'} ({currency})", f"Top {'OPEX' if opex_only else 'Cost'} Categories ({currency})"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    totals: dict[str, float] = {}
    for it in src_items:
        cat = str(it.get("category") or _t(language, "Operacional", "Operating")).strip()[:26]
        try:
            amt = float(it.get("total") or it.get("total_amount") or 0.0) * fx_rate
        except (TypeError, ValueError):
            amt = 0.0
        totals[cat] = totals.get(cat, 0.0) + max(0.0, amt)

    top = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    if not top:
        top = [
            (_t(language, "Matéria-Prima", "Raw Materials"), 45.0),
            (_t(language, "Mão-de-Obra", "Labor"), 25.0),
            (_t(language, "Energia/Util.", "Power/Utils"), 15.0),
            (_t(language, "Logística", "Logistics"), 10.0),
            (_t(language, "Manutenção", "Maintenance"), 5.0),
        ]

    vmax = max(v for _, v in top) or 1.0
    px0, py0, pw, ph = 88, 12, width - 128, height - 34
    row_h = ph / len(top)
    bh = min(11.0, row_h * 0.56)
    palette = c["palette"]
    for idx, (lbl, val) in enumerate(top):
        cy = py0 + ph - (idx + 0.5) * row_h
        col = palette[idx % len(palette)]
        d.add(String(px0 - 4, cy - 2.2, lbl[:20], fontName="Helvetica", fontSize=5.8, fillColor=c["primary"], textAnchor="end"))
        w = max(2.0, (val / vmax) * pw)
        d.add(Rect(px0, cy - bh / 2.0, w, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(px0 + w + 4, cy - 2.2, _fmt_compact(val), fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"]))
    return d


def build_vuiff_pillars_chart(
    *,
    pillars: list[dict],
    overall_score: float,
    decision: str = "Aprovar",
    width: float = 510,
    height: float = 142,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico horizontal dos 8 Pilares VUIFF v1.0 (0–100) com limiares de aprovação."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(
        String(
            12,
            height - 15,
            _t(
                language,
                f"Perfil Analítico VUIFF v1.0 (8 Pilares) · Score: {overall_score:.1f}/100 — {decision}",
                f"VUIFF v1.0 Analytical Profile (8 Pillars) · Score: {overall_score:.1f}/100 — {decision}",
            ),
            fontName="Helvetica-Bold",
            fontSize=8.0,
            fillColor=c["primary"],
        )
    )

    items = pillars or []
    if not items:
        return d

    px0, py0, pw, ph = 142, 16, width - 196, height - 36
    for thresh, t_col, t_lbl in [(60, c["danger"], "60"), (70, c["secondary"], "70"), (80, c["accent"], "80")]:
        tx = px0 + (thresh / 100.0) * pw
        d.add(Line(tx, py0 - 2, tx, py0 + ph, strokeColor=t_col, strokeWidth=0.6, strokeDashArray=[2, 2]))
        d.add(String(tx, py0 - 10, f"{t_lbl}", fontName="Helvetica-Bold", fontSize=5.5, fillColor=t_col, textAnchor="middle"))

    row_h = ph / len(items)
    bh = min(9.5, row_h * 0.60)
    for idx, pr in enumerate(items):
        sc = max(0.0, min(100.0, float(pr.get("score") or 0.0)))
        wt = int(pr.get("weight_pct") or 10)
        lbl = f"{str(pr.get('label') or '')[:22]} ({wt}%)"
        cy = py0 + ph - (idx + 0.5) * row_h
        col = c["accent"] if sc >= 75.0 else (c["secondary"] if sc >= 60.0 else c["danger"])
        d.add(String(px0 - 6, cy - 2.3, lbl, fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="end"))
        d.add(Rect(px0, cy - bh / 2.0, pw, bh, fillColor=c["grid"], strokeColor=c["grid"], strokeWidth=0, rx=1.5, ry=1.5))
        bw = max(2.0, (sc / 100.0) * pw)
        d.add(Rect(px0, cy - bh / 2.0, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(px0 + pw + 6, cy - 2.3, f"{sc:.1f}", fontName="Helvetica-Bold", fontSize=6.5, fillColor=c["primary"]))
    return d


def build_tam_sam_som_chart(
    *,
    tam: float,
    sam: float,
    som: float,
    rev_y1: float,
    currency: str = "AOA",
    width: float = 250,
    height: float = 142,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico funil TAM -> SAM -> SOM -> Captura Ano 1 para Análise de Mercado."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, _t(language, f"Dimensão de Mercado & Captura ({currency})", f"Market Sizing & Capture ({currency})"), fontName="Helvetica-Bold", fontSize=7.6, fillColor=c["primary"]))

    rows = [
        ("TAM (Total)", max(0.0, tam), c["primary"]),
        (_t(language, "SAM (Útil)", "SAM (Serviceable)"), max(0.0, sam), c["muted"]),
        (_t(language, "SOM (Alvo)", "SOM (Target)"), max(0.0, som), c["secondary"]),
        (_t(language, "Receita Ano 1", "Year 1 Revenue"), max(0.0, rev_y1), c["accent"]),
    ]
    vmax = max((v for _, v, _ in rows), default=1.0) or 1.0
    px0, py0, pw, ph = 66, 14, width - 114, height - 36
    row_h = ph / len(rows)
    bh = min(13.0, row_h * 0.58)
    for idx, (lbl, val, col) in enumerate(rows):
        cy = py0 + ph - (idx + 0.5) * row_h
        d.add(String(px0 - 4, cy - 2.3, lbl, fontName="Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="end"))
        frac = math.sqrt(val / vmax) if val > 0 else 0.03
        w = max(3.0, min(pw, frac * pw))
        d.add(Rect(px0, cy - bh / 2.0, w, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
        d.add(String(px0 + w + 4, cy - 2.3, _fmt_compact(val), fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["primary"]))
    return d


def build_financing_wbs_chart(
    *,
    equity: float,
    debt: float,
    grants: float,
    wbs_pcts: list[tuple[str, float]] | None = None,
    currency: str = "AOA",
    width: float = 510,
    height: float = 122,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico duplo: Composição de Fontes de Financiamento + Alocação WBS de Implantação."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, f"Estrutura de Financiamento ({currency}) & Desembolso WBS", f"Financing Structure ({currency}) & WBS Allocation"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    tot = max(1.0, equity + debt + grants)
    lx, ly, lw, lh = 14, height - 48, 222, 16
    segs = [
        (_t(language, "Cap. Próprio", "Equity"), equity, c["accent"]),
        (_t(language, "Dívida", "Debt"), debt, c["primary"]),
        (_t(language, "Subvenção/VGF", "Grants/VGF"), grants, c["secondary"]),
    ]
    cur_x = lx
    for lbl, val, col in segs:
        if val > 0:
            sw = (val / tot) * lw
            d.add(Rect(cur_x, ly, sw, lh, fillColor=col, strokeColor=colors.white, strokeWidth=0.6))
            if sw >= 34:
                d.add(String(cur_x + sw / 2.0, ly + 5, f"{(val / tot) * 100:.0f}%", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.white, textAnchor="middle"))
            cur_x += sw

    leg_y = ly - 15
    for idx, (lbl, val, col) in enumerate(segs):
        d.add(Rect(lx, leg_y - idx * 14, 7, 7, fillColor=col, strokeColor=col))
        d.add(String(lx + 11, leg_y - idx * 14 + 1, f"{lbl}: {_fmt_compact(val)} ({(val / tot) * 100:.1f}%)", fontName="Helvetica", fontSize=6.2, fillColor=c["primary"]))

    d.add(Line(248, 12, 248, height - 22, strokeColor=c["grid"], strokeWidth=0.75))

    phases = wbs_pcts or [
        (_t(language, "WBS 1 Eng./Lic.", "WBS 1 Eng./Lic."), 8.0),
        (_t(language, "WBS 2 Obras Civis", "WBS 2 Civil Works"), 35.0),
        (_t(language, "WBS 3 Equip./Tech", "WBS 3 Equip./Tech"), 42.0),
        (_t(language, "WBS 4 Capital Giro", "WBS 4 Work. Cap."), 15.0),
    ]
    rx0, ry0, rpw, rph = 328, 16, width - 358, height - 38
    rh = rph / len(phases)
    rbh = min(10.0, rh * 0.56)
    pal = c["palette"]
    for idx, (plbl, ppct) in enumerate(phases):
        cy = ry0 + rph - (idx + 0.5) * rh
        col = pal[idx % len(pal)]
        d.add(String(rx0 - 5, cy - 2.3, plbl[:17], fontName="Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="end"))
        d.add(Rect(rx0, cy - rbh / 2.0, rpw, rbh, fillColor=c["grid"], strokeColor=c["grid"], strokeWidth=0, rx=1.5, ry=1.5))
        d.add(Rect(rx0, cy - rbh / 2.0, max(2.0, (ppct / 50.0) * rpw), rbh, fillColor=col, strokeColor=col, strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(rx0 + min(rpw, (ppct / 50.0) * rpw) + 4, cy - 2.3, f"{ppct:.0f}%", fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["primary"]))
    return d


def build_scenarios_npv_chart(
    *,
    scenarios: list[dict],
    currency: str = "AOA",
    fx_rate: float = 1.0,
    width: float = 510,
    height: float = 136,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico de barras comparativo de VPL (NPV) e TIR nos 4 Cenários IFC (incluindo Stress)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, f"Comparativo de VPL (NPV) nos 4 Cenários IFC ({currency})", f"NPV Comparison Across 4 IFC Scenarios ({currency})"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    if not scenarios:
        return d
    vals = [float(sc.get("npv") or 0.0) * fx_rate for sc in scenarios]
    vmax = max([abs(v) for v in vals] + [1.0])
    has_neg = any(v < 0 for v in vals)
    px0, py0, pw, ph = 56, 22, width - 74, height - 48
    zero_y = py0 + (ph * 0.42 if has_neg else 2.0)

    d.add(Line(px0, zero_y, px0 + pw, zero_y, strokeColor=c["muted"], strokeWidth=0.7))
    slot_w = pw / len(scenarios)
    bw = min(46.0, slot_w * 0.55)
    up_h = (py0 + ph) - zero_y
    dn_h = max(12.0, zero_y - py0)
    irr_word = _t(language, "TIR", "IRR")

    for idx, sc in enumerate(scenarios):
        v = float(sc.get("npv") or 0.0) * fx_rate
        irr = sc.get("irr")
        cx = px0 + (idx + 0.5) * slot_w
        sc_name = str(sc.get("name") or "")
        if v >= 0:
            bh = max(2.0, (v / vmax) * up_h)
            col = c["accent"] if ("Optimista" in sc_name or "Upside" in sc_name or "Optimistic" in sc_name) else (c["primary"] if "Base" in sc_name else c["secondary"])
            d.add(Rect(cx - bw / 2.0, zero_y, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
            lbl_y = min(py0 + ph + 2, zero_y + bh + 3)
        else:
            bh = max(2.0, (abs(v) / vmax) * dn_h)
            col = c["danger"]
            d.add(Rect(cx - bw / 2.0, zero_y - bh, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
            lbl_y = max(py0 - 8, zero_y - bh - 9)

        irr_s = f"{irr_word} {float(irr):.1f}%" if irr is not None else f"{irr_word} <0%"
        d.add(String(cx, lbl_y, f"{_fmt_compact(v)} ({irr_s})", fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"], textAnchor="middle"))
        short_nm = sc_name.replace("Cenário ", "").replace(" Case", "")[:18]
        d.add(String(cx, 8, short_nm, fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_balance_ratios_trend_chart(
    *,
    years: list[int],
    autonomy_pct: list[float],
    roe_pct: list[float],
    width: float = 510,
    height: float = 128,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico evolutivo de Autonomia Financeira (%) vs ROE (%) ao longo do horizonte."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, "Tendência Multianual: Autonomia Financeira (%) vs ROE (%)", "Multi-Year Trend: Equity Autonomy (%) vs ROE (%)"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    d.add(Rect(width - 175, height - 15, 7, 7, fillColor=c["primary"], strokeColor=c["primary"]))
    d.add(String(width - 164, height - 14, _t(language, "Autonomia", "Autonomy"), fontName="Helvetica", fontSize=6.0, fillColor=c["primary"]))
    d.add(Circle(width - 92, height - 11.5, 3.0, fillColor=c["accent"], strokeColor=c["accent"]))
    d.add(String(width - 85, height - 14, "ROE (%)", fontName="Helvetica", fontSize=6.0, fillColor=c["primary"]))

    n = max(1, len(years))
    vmax = max(autonomy_pct + roe_pct + [40.0])
    vmin = min(autonomy_pct + roe_pct + [0.0])
    span = max(1.0, vmax - vmin)
    px0, py0, pw, ph = 38, 22, width - 54, height - 48

    for i in range(4):
        yp = py0 + (i / 3.0) * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 4, yp - 2, f"{vmin + (i / 3.0) * span:.0f}%", fontName="Helvetica", fontSize=5.5, fillColor=c["muted"], textAnchor="end"))

    slot = pw / n
    bw = min(18.0, slot * 0.45)
    pts_roe: list[tuple[float, float]] = []
    yr_lbl = _t(language, "Ano", "Yr")
    for i, yr in enumerate(years):
        cx = px0 + (i + 0.5) * slot
        a_v = autonomy_pct[i] if i < len(autonomy_pct) else 0.0
        r_v = roe_pct[i] if i < len(roe_pct) else 0.0
        y_a = py0 + ((a_v - vmin) / span) * ph
        y_z = py0 + ((0.0 - vmin) / span) * ph
        bh = max(1.5, abs(y_a - y_z))
        d.add(Rect(cx - bw / 2.0, min(y_a, y_z), bw, bh, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(cx, 8, f"{yr_lbl} {yr}", fontName="Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
        pts_roe.append((cx, py0 + ((r_v - vmin) / span) * ph))

    for i in range(1, len(pts_roe)):
        d.add(Line(pts_roe[i - 1][0], pts_roe[i - 1][1], pts_roe[i][0], pts_roe[i][1], strokeColor=c["accent"], strokeWidth=1.8))
    for i, (px, py) in enumerate(pts_roe):
        d.add(Circle(px, py, 3.0, fillColor=c["accent"], strokeColor=colors.white, strokeWidth=0.6))
        d.add(String(px, min(py0 + ph - 2, py + 5), f"{roe_pct[i]:.0f}%", fontName="Helvetica-Bold", fontSize=5.5, fillColor=c["accent"], textAnchor="middle"))
    return d


def build_multiples_moic_chart(
    *,
    multiples_table: list[dict],
    currency: str = "AOA",
    fx_rate: float = 1.0,
    width: float = 510,
    height: float = 122,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico EV / Equity Value de Saída & MOIC por Múltiplo EBITDA para Fundos."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, f"Valuation de Saída por Múltiplo EV/EBITDA ({currency}) & MOIC", f"Exit Valuation by EV/EBITDA Multiple ({currency}) & MOIC"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    if not multiples_table:
        return d
    evs = [float(m.get("enterprise_value") or 0.0) * fx_rate for m in multiples_table]
    eqs = [float(m.get("equity_value_exit") or 0.0) * fx_rate for m in multiples_table]
    vmax = max(evs + eqs + [1.0])
    px0, py0, pw, ph = 52, 22, width - 68, height - 46
    for i in range(3):
        yp = py0 + (i / 2.0) * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 4, yp - 2, _fmt_compact((i / 2.0) * vmax), fontName="Helvetica", fontSize=5.5, fillColor=c["muted"], textAnchor="end"))

    slot = pw / len(multiples_table)
    bw = min(22.0, slot * 0.28)
    for idx, m in enumerate(multiples_table):
        cx = px0 + (idx + 0.5) * slot
        h1 = max(2.0, (evs[idx] / vmax) * ph)
        h2 = max(2.0, (eqs[idx] / vmax) * ph)
        d.add(Rect(cx - bw - 1.5, py0, bw, h1, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0, rx=1.5, ry=1.5))
        d.add(Rect(cx + 1.5, py0, bw, h2, fillColor=c["accent"], strokeColor=c["accent"], strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(cx, py0 + max(h1, h2) + 3, f"MOIC {float(m.get('moic') or 0):.2f}x", fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
        d.add(String(cx, 8, f"{float(m.get('multiple') or 0):.1f}x EBITDA", fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_unido_comfar_flow_diagram(
    *,
    fixed_assets: float,
    pre_prod: float,
    nfm0: float,
    i0_total: float,
    rev_y1: float,
    opx_y1: float,
    vab_total: float,
    jobs_total: int,
    local_pct: float,
    currency: str = "AOA",
    width: float = 510,
    height: float = 128,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Diagrama Visual UNIDO COMFAR (Fluxo de Informação Financeira & 3Es: Economia, Ambiente, Emprego)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, f"Diagrama de Fluxo Financeiro UNIDO COMFAR & 3Es ({currency})", f"UNIDO COMFAR Financial Flow & 3Es Diagram ({currency})"), fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    boxes = [
        (_t(language, "1. PACOTE INICIAL I0", "1. INITIAL PACKAGE I0"), [_t(language, f"Fixos: {_fmt_compact(fixed_assets)}", f"Fixed: {_fmt_compact(fixed_assets)}"), _t(language, f"Pré-Op: {_fmt_compact(pre_prod)}", f"Pre-Op: {_fmt_compact(pre_prod)}"), _t(language, f"NFM0: {_fmt_compact(nfm0)}", f"NWC0: {_fmt_compact(nfm0)}"), f"Total: {_fmt_compact(i0_total)}"], c["primary"]),
        (_t(language, "2. PRODUÇÃO & VENDAS", "2. PRODUCTION & SALES"), [_t(language, f"Rec. A1: {_fmt_compact(rev_y1)}", f"Rev. Y1: {_fmt_compact(rev_y1)}"), f"Local: {local_pct:.0f}%", _t(language, f"FX Imp.: {100 - local_pct:.0f}%", f"Imported: {100 - local_pct:.0f}%"), "Ramp-up 65%→95%"], c["secondary"]),
        (_t(language, "3. CUSTO INDUSTRIAL", "3. INDUSTRIAL COST"), [_t(language, f"OPEX A1: {_fmt_compact(opx_y1)}", f"OPEX Y1: {_fmt_compact(opx_y1)}"), "COGS + Overheads", _t(language, "Manutenção & OEE", "Maintenance & OEE"), _t(language, "Ponto Equilíbrio", "Break-Even Point")], c["muted"]),
        (_t(language, "4. RESULTADOS & 3Es", "4. RESULTS & 3Es"), [_t(language, f"VAB: {_fmt_compact(vab_total)}", f"GVA: {_fmt_compact(vab_total)}"), _t(language, f"Empregos: {jobs_total}", f"Jobs: {jobs_total}"), _t(language, "Ambiente: ESMS/EIA", "Env.: ESMS/ESIA"), _t(language, "VPL · TIR · Payback", "NPV · IRR · Payback")], c["accent"]),
    ]
    bw = 108.0
    bh = 74.0
    gap = (width - 28.0 - 4.0 * bw) / 3.0
    y0 = 26.0
    for idx, (hdr, lines, col) in enumerate(boxes):
        bx = 14.0 + idx * (bw + gap)
        d.add(Rect(bx, y0, bw, bh, fillColor=colors.white, strokeColor=col, strokeWidth=1.0, rx=3, ry=3))
        d.add(Rect(bx, y0 + bh - 16, bw, 16, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
        d.add(String(bx + bw / 2.0, y0 + bh - 11, hdr, fontName="Helvetica-Bold", fontSize=6.2, fillColor=colors.white, textAnchor="middle"))
        for li, txt in enumerate(lines):
            d.add(String(bx + 6, y0 + bh - 28 - li * 12, txt, fontName="Helvetica" if li < 3 else "Helvetica-Bold", fontSize=6.0, fillColor=c["primary"]))
        if idx < 3:
            ax1 = bx + bw + 2
            ax2 = bx + bw + gap - 2
            ay = y0 + bh / 2.0
            d.add(Line(ax1, ay, ax2, ay, strokeColor=c["accent"], strokeWidth=1.4))
            d.add(Polygon([ax2, ay, ax2 - 4, ay + 3, ax2 - 4, ay - 3], fillColor=c["accent"], strokeColor=c["accent"], strokeWidth=0))

    d.add(String(14, 9, _t(language, "3Es UNIDO: Economia Competitiva (VAB/VPL) · Ambiente Sustentável (PS1–PS8) · Emprego Produtivo", "UNIDO 3Es: Competitive Economy (GVA/NPV) · Clean Environment (PS1–PS8) · Productive Jobs"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_unido_rampup_oee_chart(
    *,
    rampup_points: list[dict],
    currency: str = "AOA",
    fx_rate: float = 1.0,
    width: float = 510,
    height: float = 136,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico UNIDO COMFAR: Ramp-Up de Capacidade (%), OEE (%) e Receita vs Break-Even."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, f"UNIDO COMFAR: Curva de Ramp-Up (Capacidade & OEE %) vs Receita & BEP ({currency})", f"UNIDO COMFAR: Ramp-Up Curve (Capacity & OEE %) vs Revenue & BEP ({currency})"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    pts = rampup_points[:10]
    if not pts:
        return d

    px0, py0, pw, ph = 40, 24, width - 58, height - 48
    for i in range(4):
        yp = py0 + (i / 3.0) * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 4, yp - 2, f"{int(i / 3.0 * 100)}%", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"], textAnchor="end"))

    max_rev = max([float(p.get("revenue") or 0.0) * fx_rate for p in pts] + [float(pts[0].get("breakeven") or 1.0) * fx_rate * 1.15, 1.0])
    slot = pw / len(pts)
    bw = min(14.0, slot * 0.28)
    rev_line: list[tuple[float, float]] = []
    yr_p = _t(language, "A", "Y")

    for idx, pt in enumerate(pts):
        cx = px0 + (idx + 0.5) * slot
        cap = max(0.0, min(100.0, float(pt.get("capacity_pct") or 0.0)))
        oee = max(0.0, min(100.0, float(pt.get("oee_pct") or 0.0)))
        h_cap = max(2.0, (cap / 100.0) * ph)
        h_oee = max(2.0, (oee / 100.0) * ph)
        d.add(Rect(cx - bw - 1.0, py0, bw, h_cap, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0, rx=1.2, ry=1.2))
        d.add(Rect(cx + 1.0, py0, bw, h_oee, fillColor=c["accent"], strokeColor=c["accent"], strokeWidth=0, rx=1.2, ry=1.2))
        d.add(String(cx, py0 - 10, f"{yr_p}{pt['year']}", fontName="Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
        ry = py0 + min(1.0, max(0.0, (float(pt.get("revenue") or 0.0) * fx_rate) / max_rev)) * ph
        rev_line.append((cx, ry))

    bep_y = py0 + min(1.0, max(0.0, (float(pts[0].get("breakeven") or 0.0) * fx_rate) / max_rev)) * ph
    d.add(Line(px0, bep_y, px0 + pw, bep_y, strokeColor=c["danger"], strokeWidth=0.9, strokeDashArray=[3, 2]))
    for i in range(1, len(rev_line)):
        d.add(Line(rev_line[i - 1][0], rev_line[i - 1][1], rev_line[i][0], rev_line[i][1], strokeColor=c["secondary"], strokeWidth=1.5))
    for idx, (rx, ry) in enumerate(rev_line):
        d.add(Circle(rx, ry, 2.3, fillColor=c["secondary"], strokeColor=colors.white, strokeWidth=0.5))
        if idx == 0 or idx == len(rev_line) - 1:
            d.add(String(rx, min(py0 + ph - 3, ry + 4), _fmt_compact(float(pts[idx]["revenue"]) * fx_rate), fontName="Helvetica-Bold", fontSize=5.5, fillColor=c["secondary"], textAnchor="middle"))

    d.add(String(width - 240, 6, _t(language, "■ Capacidade %  ■ OEE %  ● Receita  -- BEP", "■ Capacity %  ■ OEE %  ● Revenue  -- BEP"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_unido_cpm_network_chart(
    *,
    width: float = 510,
    height: float = 108,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Diagrama de Rede CPM (Caminho Crítico UNIDO Módulo 3) — Precedências & Folgas."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, "Rede PERT/CPM UNIDO — Caminho Crítico (205 Dias · Folga Zero em A→B→C→E→F)", "UNIDO PERT/CPM Network — Critical Path (205 Days · Zero Slack on A→B→C→E→F)"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    nodes = [
        ("A", _t(language, "Estudos/EIA (30d)", "Studies/ESIA (30d)"), 20, 52, True),
        ("B", _t(language, "Terreno (45d)", "Site Prep (45d)"), 114, 62, True),
        ("C", _t(language, "Obra Civil (60d)", "Civil Works (60d)"), 208, 62, True),
        ("D", _t(language, "Equip. FX (75d · +30d)", "Equip. FX (75d · +30d)"), 208, 22, False),
        ("E", _t(language, "Montagem (40d)", "Install. (40d)"), 318, 52, True),
        ("F", _t(language, "Comiss. (30d)", "Commiss. (30d)"), 414, 52, True),
    ]
    nw, nh = 84, 24
    coords = {nid: (x, y) for nid, _, x, y, _ in nodes}
    edges = [("A", "B", True), ("B", "C", True), ("A", "D", False), ("C", "E", True), ("D", "E", False), ("E", "F", True)]
    for u, v, crit in edges:
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        col = c["danger"] if crit else c["muted_light"]
        d.add(Line(x1 + nw, y1 + nh / 2.0, x2, y2 + nh / 2.0, strokeColor=col, strokeWidth=1.5 if crit else 0.9, strokeDashArray=None if crit else [3, 2]))

    for nid, lbl, x, y, crit in nodes:
        col = c["primary"] if crit else c["muted"]
        fill = colors.white
        d.add(Rect(x, y, nw, nh, fillColor=fill, strokeColor=c["danger"] if crit else col, strokeWidth=1.2 if crit else 0.8, rx=2.5, ry=2.5))
        d.add(Rect(x, y, 16, nh, fillColor=c["danger"] if crit else col, strokeColor=col, strokeWidth=0))
        d.add(String(x + 8, y + 8, nid, fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white, textAnchor="middle"))
        d.add(String(x + 20, y + 8, lbl[:17], fontName="Helvetica-Bold" if crit else "Helvetica", fontSize=5.8, fillColor=c["primary"]))

    d.add(String(12, 7, _t(language, "Linha Vermelha: Caminho Crítico (Slack = 0 dias)   -- Tracejado: Folga de 30 dias na importação de máquinas (D)", "Red Line: Critical Path (Zero Slack)   -- Dashed: 30-day Float on Imported Equipment Procurement (D)"), fontName="Helvetica", fontSize=5.6, fillColor=c["muted"]))
    return d


def build_wacc_stress_chart(
    *,
    wacc_rates_pct: list[float],
    npvs: list[float],
    base_wacc_pct: float,
    currency: str = "AOA",
    fx_rate: float = 1.0,
    width: float = 510,
    height: float = 126,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico de Stress da Taxa de Desconto (WACC) vs VPL resultante (Switching Value)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, _t(language, f"Sensibilidade do VPL à Taxa de Actualização WACC ({currency})", f"NPV Sensitivity to Discount Rate WACC ({currency})"), fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    n = min(len(wacc_rates_pct), len(npvs))
    if n <= 0:
        return d

    vals = [float(v) * fx_rate for v in npvs[:n]]
    vmax = max([abs(v) for v in vals] + [1.0])
    has_neg = any(v < 0 for v in vals)
    px0, py0, pw, ph = 52, 22, width - 70, height - 46
    zero_y = py0 + (ph * 0.40 if has_neg else 2.0)
    d.add(Line(px0, zero_y, px0 + pw, zero_y, strokeColor=c["muted"], strokeWidth=0.8))

    slot = pw / n
    bw = min(34.0, slot * 0.56)
    up_h = (py0 + ph) - zero_y
    dn_h = max(10.0, zero_y - py0)
    for i in range(n):
        cx = px0 + (i + 0.5) * slot
        v = vals[i]
        is_base = abs(wacc_rates_pct[i] - base_wacc_pct) < 0.05
        if v >= 0:
            bh = max(2.0, (v / vmax) * up_h)
            col = c["primary"] if is_base else c["accent"]
            d.add(Rect(cx - bw / 2.0, zero_y, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=1.5, ry=1.5))
            ly = min(py0 + ph + 1, zero_y + bh + 3)
        else:
            bh = max(2.0, (abs(v) / vmax) * dn_h)
            col = c["danger"]
            d.add(Rect(cx - bw / 2.0, zero_y - bh, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=1.5, ry=1.5))
            ly = max(py0 - 8, zero_y - bh - 8)
        d.add(String(cx, ly, _fmt_compact(v), fontName="Helvetica-Bold" if is_base else "Helvetica", fontSize=5.8, fillColor=c["primary"], textAnchor="middle"))
        tag = f"{wacc_rates_pct[i]:.1f}%*" if is_base else f"{wacc_rates_pct[i]:.1f}%"
        d.add(String(cx, 8, tag, fontName="Helvetica-Bold" if is_base else "Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_dumbbell_comparison_chart(
    items: list[tuple[str, float, float, str]],
    *,
    start_label: str = "Ano 1",
    end_label: str = "Ano N",
    title: str = "Evolução Comparativa dos Rácios e Margens",
    width: float = 510,
    height: float = 148,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico Dumbbell (Amplitude por Pontos) estilo Pareto Fig. 2 — Ano 1 (○) vs Horizonte Final (●)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, title)

    rows = list(items[:6])
    if not rows:
        return d

    navy = c["primary"]
    steel = colors.HexColor("#6482A0")
    pine = colors.HexColor("#2F5D50")
    brick = colors.HexColor("#B44C34")

    # Legenda superior direita
    d.add(Circle(width - 132, height - 13, 3.0, fillColor=colors.white, strokeColor=steel, strokeWidth=1.1))
    d.add(String(width - 126, height - 15.5, start_label[:12], fontName="Helvetica", fontSize=6.2, fillColor=c["muted"]))
    d.add(Circle(width - 66, height - 13, 3.2, fillColor=navy, strokeColor=navy, strokeWidth=0))
    d.add(String(width - 60, height - 15.5, end_label[:12], fontName="Helvetica-Bold", fontSize=6.2, fillColor=navy))

    all_vals = [float(v1) for _, v1, _, _ in rows] + [float(v2) for _, _, v2, _ in rows] + [0.0]
    vmin, vmax = min(all_vals), max(all_vals)
    if vmax <= vmin:
        vmax = vmin + 1.0
    pad = (vmax - vmin) * 0.08
    vmin -= pad
    vmax += pad
    span = vmax - vmin

    px0, py0, pw, ph = 118, 20, width - 175, height - 44

    def x_map(v: float) -> float:
        return px0 + ((v - vmin) / span) * pw

    if vmin <= 0 <= vmax:
        xz = x_map(0.0)
        d.add(Line(xz, py0, xz, py0 + ph, strokeColor=c["grid"], strokeWidth=0.8))

    row_h = ph / len(rows)
    for idx, (lbl, v_start, v_end, unit) in enumerate(rows):
        cy = py0 + ph - (idx + 0.5) * row_h
        x1 = x_map(float(v_start))
        x2 = x_map(float(v_end))
        improved = float(v_end) >= float(v_start)
        bar_col = colors.HexColor("#CBD5E1")
        dot_end_col = pine if improved else brick

        d.add(Line(px0, cy, px0 + pw, cy, strokeColor=c["grid"], strokeWidth=0.35, strokeDashArray=[2, 2]))
        d.add(String(px0 - 6, cy - 2.3, str(lbl)[:22], fontName="Helvetica-Bold", fontSize=6.3, fillColor=navy, textAnchor="end"))

        # Barra conectora entre os dois marcos
        d.add(Line(x1, cy, x2, cy, strokeColor=bar_col, strokeWidth=3.2))
        d.add(Circle(x1, cy, 3.5, fillColor=colors.white, strokeColor=steel, strokeWidth=1.2))
        d.add(Circle(x2, cy, 3.8, fillColor=dot_end_col, strokeColor=colors.white, strokeWidth=0.6))

        delta_val = float(v_end) - float(v_start)
        delta_txt = f"{delta_val:+.1f}{unit}" if abs(delta_val) < 1000 else f"{'+' if delta_val >= 0 else ''}{_fmt_compact(delta_val)}{unit}"
        d.add(String(width - 10, cy - 2.3, delta_txt, fontName="Helvetica-Bold", fontSize=6.3, fillColor=dot_end_col, textAnchor="end"))

    return d


def build_diverging_waterfall_chart(
    years: list[int],
    annual_values: list[float],
    *,
    cumulative_values: list[float] | None = None,
    currency: str = "AOA",
    title: str = "Fluxo Líquido Anual & Acumulado (Divergência Positivo/Negativo)",
    width: float = 510,
    height: float = 148,
    theme: ReportTheme | None = None,
    language: str = "pt",
) -> Drawing:
    """Gráfico de barras divergentes + linha acumulada estilo Pareto Fig. 11 (Navy > 0 vs Tijolo < 0)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    _draw_editorial_chart_frame(d, width, height, c, title)

    n = min(len(years), len(annual_values))
    if n <= 0:
        return d

    navy = c["primary"]
    brick = colors.HexColor("#B44C34")
    gold = colors.HexColor("#C6973F")

    vals = [float(v) for v in annual_values[:n]]
    cums = [float(v) for v in (cumulative_values[:n] if cumulative_values and len(cumulative_values) >= n else [])]
    all_v = vals + cums + [0.0]
    vmin, vmax = min(all_v), max(all_v)
    if vmax <= vmin:
        vmax = vmin + 1.0
    span = vmax - vmin

    px0, py0, pw, ph = 52, 24, width - 72, height - 52

    def y_map(v: float) -> float:
        return py0 + ((v - vmin) / span) * ph

    y_zero = y_map(0.0)
    for frac in (0.0, 0.5, 1.0):
        yp = py0 + frac * ph
        yv = vmin + frac * span
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45, strokeDashArray=[2, 2]))
        d.add(String(px0 - 4, yp - 2.3, _fmt_compact(yv), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="end"))

    d.add(Line(px0, y_zero, px0 + pw, y_zero, strokeColor=navy, strokeWidth=0.85))

    slot = pw / n
    bw = max(8.0, min(26.0, slot * 0.52))
    cum_pts: list[tuple[float, float]] = []
    yr_p = _t(language, "Ano", "Yr")

    for i in range(n):
        cx = px0 + (i + 0.5) * slot
        v = vals[i]
        yv = y_map(v)
        by = min(y_zero, yv)
        bh = max(1.0, abs(yv - y_zero))
        col = navy if v >= 0 else brick
        d.add(Rect(cx - bw / 2.0, by, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(cx, py0 - 11, f"{yr_p} {years[i]}", fontName="Helvetica", fontSize=6.1, fillColor=navy, textAnchor="middle"))
        if cums:
            cum_pts.append((cx, y_map(cums[i])))

    if len(cum_pts) >= 2:
        for i in range(len(cum_pts) - 1):
            d.add(Line(cum_pts[i][0], cum_pts[i][1], cum_pts[i + 1][0], cum_pts[i + 1][1], strokeColor=gold, strokeWidth=1.7))
        for cx, cy in cum_pts:
            d.add(Circle(cx, cy, 2.5, fillColor=gold, strokeColor=colors.white, strokeWidth=0.6))

    d.add(Rect(width - 170, height - 15, 6, 6, fillColor=navy, strokeColor=navy, strokeWidth=0))
    d.add(String(width - 161, height - 14.2, _t(language, "Superávit", "Surplus"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(Rect(width - 116, height - 15, 6, 6, fillColor=brick, strokeColor=brick, strokeWidth=0))
    d.add(String(width - 107, height - 14.2, _t(language, "Défice", "Deficit"), fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(Line(width - 66, height - 12, width - 54, height - 12, strokeColor=gold, strokeWidth=1.7))
    d.add(String(width - 51, height - 14.2, _t(language, "Acum.", "Cum."), fontName="Helvetica", fontSize=5.8, fillColor=gold))
    return d

