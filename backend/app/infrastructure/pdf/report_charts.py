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
            "accent": EMERALD,
            "accent_soft": EMERALD_SOFT,
            "secondary": GOLD,
            "muted": SLATE,
            "muted_light": SLATE_LIGHT,
            "grid": GRID_COLOR,
            "danger": ROSE,
            "danger_soft": ROSE_SOFT,
            "bg": BG_CARD,
            "palette": PALETTE,
        }
    return {
        "primary": theme.primary,
        "accent": theme.accent_secondary if theme.key == "classic" else theme.accent,
        "accent_soft": theme.soft_positive,
        "secondary": theme.accent if theme.key == "classic" else theme.accent_secondary,
        "muted": theme.text_muted,
        "muted_light": theme.border,
        "grid": theme.border_light,
        "danger": theme.danger,
        "danger_soft": theme.soft_danger,
        "bg": theme.bg_card,
        "palette": theme.chart_palette,
    }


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
) -> Drawing:
    """Gráfico 1: Evolução de Receitas, OPEX e EBITDA (Barras Agrupadas + Margem %)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 16, f"Evolução Operacional: Receitas, OPEX e EBITDA ({currency})", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    leg_items = [("Receitas", c["primary"]), ("OPEX", c["muted_light"]), ("EBITDA", c["accent"]), ("Margem %", c["secondary"])]
    lx = width - 220
    for lbl, col in leg_items:
        d.add(Rect(lx, height - 15, 7, 7, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(lx + 10, height - 14.5, lbl, fontName="Helvetica", fontSize=6.8, fillColor=c["muted"]))
        lx += 54

    n = min(len(years), len(revenues), len(opex), len(ebitda))
    if n <= 0:
        d.add(String(width / 2 - 45, height / 2, "Sem dados operacionais", fontName="Helvetica", fontSize=8, fillColor=c["muted"]))
        return d

    px0, py0, pw, ph = 46, 26, width - 86, height - 52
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
        d.add(String(cx, py0 - 11, f"Ano {years[i]}", fontName="Helvetica", fontSize=6.8, fillColor=c["primary"], textAnchor="middle"))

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
) -> Drawing:
    """Gráfico 2: Composição do CAPEX por Categoria (Gráfico de Rosca/Donut)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, "Composição do CAPEX", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    valid = [(lbl[:18], max(0.0, float(v))) for lbl, v in slices if float(v) > 0]
    total = sum(v for _, v in valid)
    if total <= 0:
        d.add(String(width / 2, height / 2, "Sem CAPEX registado", fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    cx, cy, r_out, r_in = 62, height / 2 - 6, 44, 24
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
) -> Drawing:
    """Gráfico 3: Fluxo de Caixa Acumulado & Cruzamento no Eixo Zero (Payback)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Fluxo de Caixa Acumulado ({currency})", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    n = min(len(years), len(cum_fcf))
    if n < 2:
        d.add(String(width / 2, height / 2, "Série insuficiente", fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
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

    for i in range(n):
        xp, yp = x_map(i), y_map(vals[i])
        col = c["accent"] if vals[i] >= 0 else c["danger"]
        d.add(Circle(xp, yp, 2.4, fillColor=col, strokeColor=colors.white, strokeWidth=0.6))
        d.add(String(xp, py0 - 11, f"A{years[i]}", fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))

    return d


def build_tornado_sensitivity_chart(
    tornado_items: list[dict],
    base_npv: float,
    currency: str = "AOA",
    width: float = 240,
    height: float = 155,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 4: Gráfico Tornado da Análise de Sensibilidade (Impacto no VPL)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, "Diagrama Tornado — Impacto no VPL", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    items = tornado_items[:5]
    if not items:
        d.add(String(width / 2, height / 2, "Sem análise de sensibilidade", fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    px0, py0, pw, ph = 85, 22, width - 98, height - 44
    deltas = []
    for it in items:
        low_d = float(it.get("low_npv", base_npv)) - base_npv
        high_d = float(it.get("high_npv", base_npv)) - base_npv
        deltas.extend([low_d, high_d, 0.0])

    dmin, dmax = min(deltas), max(deltas)
    if dmax <= dmin:
        dmax = dmin + 1.0
    span = dmax - dmin

    def x_map(v: float) -> float:
        return px0 + ((v - dmin) / span) * pw

    x_zero = x_map(0.0)
    d.add(Line(x_zero, py0, x_zero, py0 + ph, strokeColor=c["primary"], strokeWidth=0.9))

    row_h = ph / len(items)
    bar_h = min(13.0, row_h * 0.58)
    for idx, it in enumerate(items):
        cy = py0 + ph - (idx + 0.5) * row_h
        lbl = str(it.get("label") or it.get("key") or "Variável")[:16]
        low_d = float(it.get("low_npv", base_npv)) - base_npv
        high_d = float(it.get("high_npv", base_npv)) - base_npv

        d.add(String(px0 - 4, cy - 2.5, lbl, fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="end"))
        for delta in (low_d, high_d):
            col = c["accent"] if delta >= 0 else c["danger"]
            x_d = x_map(delta)
            bx = min(x_zero, x_d)
            bw = max(1.0, abs(x_d - x_zero))
            d.add(Rect(bx, cy - bar_h / 2.0, bw, bar_h, fillColor=col, strokeColor=col, strokeWidth=0))

    d.add(String(x_zero, py0 - 11, f"Base: {_fmt_compact(base_npv)} {currency}", fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_monte_carlo_histogram_chart(
    distribution: list[float],
    prob_positive: float,
    currency: str = "AOA",
    width: float = 240,
    height: float = 155,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 5: Histograma da Simulação de Monte Carlo (Distribuição do VPL)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Monte Carlo VPL — P(VPL>0): {prob_positive:.1f}%", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    vals = [float(v) for v in (distribution or [])]
    if len(vals) < 5:
        d.add(String(width / 2, height / 2, "Execute Monte Carlo (1.000+ iterações)", fontName="Helvetica", fontSize=7.2, fillColor=c["muted"], textAnchor="middle"))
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
) -> Drawing:
    """Infográfico IFC horizontal da cadeia de criação de valor do projecto."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(8, height - 12, "INFOGRÁFICO IFC · CADEIA DE CRIAÇÃO DE VALOR DO PROJECTO", fontName="Helvetica-Bold", fontSize=6.8, fillColor=c["primary"]))

    cards = [
        ("1. INVESTIMENTO I0", i0_label, "CAPEX + NFM0", c["primary"]),
        ("2. RECEITA ANO 1", rev_y1_label, "Arranque Operacional", c["secondary"]),
        ("3. EBITDA HORIZ.", ebitda_total_label, "Geração Operacional", c["accent"]),
        ("4. VAB NACIONAL", vab_total_label, f"{jobs_total} Empregos Totais", c["primary"]),
        ("5. COBERTURA DSCR", dscr_label, "Bancabilidade IFC", c["accent"]),
    ]
    gap = 7.0
    pad_x = 7.0
    card_w = (width - 2 * pad_x - 4 * gap) / 5.0
    card_h = height - 22.0
    y0 = 5.0

    for idx, (title, val, sub, col) in enumerate(cards):
        cx = pad_x + idx * (card_w + gap)
        d.add(Rect(cx, y0, card_w, card_h, fillColor=colors.white, strokeColor=c["grid"], strokeWidth=0.6, rx=3, ry=3))
        d.add(Rect(cx, y0 + card_h - 3.5, card_w, 3.5, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(cx + card_w / 2, y0 + card_h - 11.5, title[:18], fontName="Helvetica-Bold", fontSize=5.2, fillColor=c["muted"], textAnchor="middle"))
        d.add(String(cx + card_w / 2, y0 + card_h - 23.5, str(val)[:14], fontName="Helvetica-Bold", fontSize=7.0, fillColor=c["primary"], textAnchor="middle"))
        d.add(String(cx + card_w / 2, y0 + 5.0, str(sub)[:20], fontName="Helvetica", fontSize=5.0, fillColor=c["muted"], textAnchor="middle"))
        if idx < len(cards) - 1:
            ax = cx + card_w + 1.5
            ay = y0 + card_h / 2.0
            d.add(Polygon([ax, ay + 3, ax + 4.2, ay, ax, ay - 3], fillColor=c["accent"], strokeColor=None))
    return d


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
) -> Drawing:
    """Mapa vectorial de localização do investimento em Angola e corredores logísticos."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, "Mapa de Localização do Investimento (Angola)", fontName="Helvetica-Bold", fontSize=8.2, fillColor=c["primary"]))

    # Caixa de enquadramento cartográfico à esquerda
    mx0, my0, mw, mh = 10, 12, 130, height - 34
    d.add(Rect(mx0, my0, mw, mh, fillColor=colors.HexColor("#EFF6FF"), strokeColor=c["grid"], strokeWidth=0.6, rx=3, ry=3))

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

    # Corredor do Lobito (linha logística tracejada Benguela -> Huambo -> Moxico)
    for (p1, p2) in [("benguela", "huambo"), ("huambo", "moxico"), ("luanda", "malanje")]:
        x1, y1 = _xy(*_ANGOLA_PROVINCE_LONLAT[p1])
        x2, y2 = _xy(*_ANGOLA_PROVINCE_LONLAT[p2])
        d.add(Line(x1, y1, x2, y2, strokeColor=c["secondary"], strokeWidth=0.9, strokeDashArray=[2, 2]))

    # Ponto exacto do projecto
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

    # Outras cidades de referência (desloca o rótulo se sobrepuser o marcador do projecto)
    for cname, coords in (("Luanda", (13.23, -8.84)), ("Lobito", (13.55, -12.36)), ("Lubango", (13.50, -14.92))):
        cx, cy = _xy(*coords)
        d.add(Circle(cx, cy, 1.8, fillColor=c["muted"], strokeColor=colors.white, strokeWidth=0.4))
        near_pin = abs(px - cx) < 7.0 and abs(py - cy) < 7.0
        lbl_x = cx + (9.5 if near_pin else 3.5)
        d.add(String(lbl_x, cy - 2, cname, fontName="Helvetica", fontSize=5.2, fillColor=c["muted"]))

    d.add(Circle(px, py, 7.5, fillColor=c["accent_soft"], strokeColor=c["accent"], strokeWidth=0.7))
    d.add(Circle(px, py, 3.6, fillColor=c["danger"], strokeColor=colors.white, strokeWidth=0.8))
    d.add(String(mx0 + 5, my0 + 5, "OCEANO ATLÂNTICO", fontName="Helvetica", fontSize=4.8, fillColor=colors.HexColor("#3B82F6")))

    # Painel de coordenadas e logística à direita
    rx = mx0 + mw + 8
    d.add(String(rx, height - 34, "LOCALIZAÇÃO DO ACTIVO", fontName="Helvetica-Bold", fontSize=6.6, fillColor=c["accent"]))
    d.add(String(rx, height - 45, f"Província: {(province or 'Luanda')[:16]}", fontName="Helvetica-Bold", fontSize=6.8, fillColor=c["primary"]))
    d.add(String(rx, height - 55, f"Município: {(municipality or 'Sede')[:16]}", fontName="Helvetica", fontSize=6.4, fillColor=c["muted"]))
    d.add(String(rx, height - 67, f"Lat/Lon: {target_lat:.2f}, {target_lon:.2f}", fontName="Helvetica", fontSize=6.0, fillColor=c["muted"]))
    d.add(Line(rx, height - 74, width - 10, height - 74, strokeColor=c["grid"], strokeWidth=0.6))
    d.add(String(rx, height - 86, "LOGÍSTICA & PRONTIDÃO", fontName="Helvetica-Bold", fontSize=6.6, fillColor=c["accent"]))
    d.add(String(rx, height - 97, f"Dist. Mercado: {distance_km:.1f} km", fontName="Helvetica", fontSize=6.4, fillColor=c["primary"]))
    d.add(String(rx, height - 107, f"Infraestrutura: {infra_pct:.0f}%", fontName="Helvetica", fontSize=6.4, fillColor=c["primary"]))
    d.add(Circle(rx + 3, 28, 2.8, fillColor=c["danger"], strokeColor=colors.white, strokeWidth=0.5))
    d.add(String(rx + 9, 25.5, "Sítio do Projecto", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(Line(rx, 17, rx + 9, 17, strokeColor=c["secondary"], strokeWidth=1.0, strokeDashArray=[2, 2]))
    d.add(String(rx + 12, 15, "Corredores SADC", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_implementation_gantt_chart(
    *,
    horizon_years: int = 5,
    grace_years: int = 1,
    width: float = 250,
    height: float = 165,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Cronograma Visual (Gantt) das fases de implantação e operação do projecto."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, "Cronograma Visual de Implantação (Meses 1–24+)", fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    # Escala em meses até 24 meses (ou 18 meses se horizonte curto)
    total_months = 24
    phases = [
        ("1. Licenciamento", 0, 4, c["primary"], "M1–M4"),
        ("2. Obras Civis", 2, 9, c["secondary"], "M3–M9"),
        ("3. Aquisição CAPEX", 3, 11, c["primary"], "M4–M11"),
        ("4. Testes & Equipa", 8, 14, c["accent"], "M9–M14"),
        ("5. Operação Plena", max(11, min(14, 12)), 24, c["accent"], f"M12–A{horizon_years}"),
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

    grace_note = f"Carência: {grace_years} ano(s) · Maturidade: {horizon_years} anos"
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
) -> Drawing:
    """Ilustração técnica esquemática (engenharia de processo) adaptada ao sector."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 14, f"Arquitectura Técnica & Fluxo Operacional — {sector_label}", fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    sc = (sector_code or "").lower()
    if sc in ("agriculture", "agroindustry", "livestock", "fisheries"):
        stages = [
            ("1. INSUMOS & ORIGEM", "Matéria-Prima / Sementes", "Aprovisionamento Sustentável"),
            ("2. UNIDADE PRODUTIVA", f"Equipamentos · {capacity_pct:.0f}% Cap.", f"Equipa: {workers_count} colaboradores"),
            ("3. CONTROLO & FRIO", "Normas AGT / Qualidade IFC", "Rastreabilidade & Embalagem"),
            ("4. MERCADO & SUBSTITUIÇÃO", "Escoamento Nacional / SADC", "Redução de Importações"),
        ]
    elif sc == "energy":
        stages = [
            ("1. CAPTAÇÃO / RECURSO", "Irradiação Solar / Rede Base", "Estudo Técnico de Recurso"),
            ("2. CONVERSÃO & INVERSORES", f"Capacidade {capacity_pct:.0f}%", f"O&M: {workers_count} técnicos"),
            ("3. ARMAZENAMENTO / BESS", "Estabilização de Carga", "Redução Diesel / CO2"),
            ("4. FORNECIMENTO PPA", "Clientes Industriais / Rede", "Receita Previsível USD/AOA"),
        ]
    else:
        stages = [
            ("1. FORNECIMENTO & CAPEX", "Activos Novos / Facturas Pró-Forma", "Conteúdo Local + Importado"),
            ("2. OPERAÇÃO CORE", f"Utilização {capacity_pct:.0f}%", f"Efectivo: {workers_count} prof. (INSS)"),
            ("3. QUALIDADE & ESG", "Auditoria & Segurança HSE", "Normas IFC / BNA 10/2020"),
            ("4. ENTREGA & RECEITA", "Contratos B2B / B2C Angola", "Substituição de Importações"),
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
) -> Drawing:
    """Gráfico comparativo do Impacto Económico: VAB, Massa Salarial, Impostos e Divisas."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Impacto Macroeconómico Acumulado ({currency})", fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    items = [
        ("VAB Gerado", max(0.0, vab_total), c["primary"]),
        ("Poupança Divisas", max(0.0, net_fx_savings), c["accent"]),
        ("Massa Salarial", max(0.0, payroll_total), c["secondary"]),
        ("Contrib. Fiscal", max(0.0, fiscal_total), c["muted"]),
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
) -> Drawing:
    """Painel visual em barras dos pilares ESG e Prontidão Bancável (0–100%)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    title_txt = (
        f"ESG & Prontidão (A–F): {overall_score:.1f}%"
        if width < 340
        else f"Painel Visual ESG & Prontidão Bancável (A–F) — Índice Global: {overall_score:.1f}%"
    )
    d.add(String(10, height - 15, title_txt, fontName="Helvetica-Bold", fontSize=7.8 if width < 340 else 8.0, fillColor=c["primary"]))

    bars = [
        ("A. Viab. Comercial", float(pillars.get("commercial", 0.0))),
        ("B. Viab. Técnica", float(pillars.get("technical", 0.0))),
        ("C. Operacional", float(pillars.get("operational", 0.0))),
        ("D. Financeira / DSCR", float(pillars.get("financial", 0.0))),
        ("E. Governação (G)", float(pillars.get("governance", 0.0))),
        ("F. Ambiental & Social (E+S)", float(pillars.get("esg", 0.0))),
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
) -> Drawing:
    """Gráfico Radar Minimalista (6 Pilares A–F vs Meta Bancável 75%)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Radar Bancável IFC (A–F) · Índice {overall_score:.1f}%", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    axes = [
        ("Comercial", float(pillars.get("commercial", 0.0))),
        ("Técnica", float(pillars.get("technical", 0.0))),
        ("Operacional", float(pillars.get("operational", 0.0))),
        ("Financeira", float(pillars.get("financial", 0.0))),
        ("Governação", float(pillars.get("governance", 0.0))),
        ("ESG (E+S)", float(pillars.get("esg", 0.0))),
    ]
    cx, cy = width * 0.50, height * 0.44
    r_max = min(width, height) * 0.30
    n = len(axes)

    # Anéis concêntricos minimalistas (33%, 66%, 100%)
    for frac in (0.33, 0.66, 1.0):
        pts: list[float] = []
        for i in range(n):
            ang = math.pi / 2.0 - (2.0 * math.pi * i) / n
            pts.extend([cx + r_max * frac * math.cos(ang), cy + r_max * frac * math.sin(ang)])
        d.add(Polygon(pts, fillColor=None, strokeColor=c["grid"], strokeWidth=0.55))

    # Meta bancável 75% (tracejada)
    meta_pts: list[float] = []
    for i in range(n):
        ang = math.pi / 2.0 - (2.0 * math.pi * i) / n
        meta_pts.extend([cx + r_max * 0.75 * math.cos(ang), cy + r_max * 0.75 * math.sin(ang)])
    d.add(Polygon(meta_pts, fillColor=None, strokeColor=c["secondary"], strokeWidth=0.75, strokeDashArray=[2, 2]))

    # Eixos e rótulos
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

    d.add(String(10, 6, "— Projecto   -- Meta Bancável IFC (75%)", fontName="Helvetica", fontSize=5.6, fillColor=c["muted"]))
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
) -> Drawing:
    """Gráfico Linear Minimalista de Ponto de Equilíbrio (Break-Even)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Análise Ponto de Equilíbrio ({currency})", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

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

    # Custos fixos (horizontal tracejada)
    y_fc = y_map(fixed_cost_avg)
    d.add(Line(px0, y_fc, px0 + pw, y_fc, strokeColor=c["muted_light"], strokeWidth=0.9, strokeDashArray=[3, 2]))

    # Linha de Custo Total (0 -> 125% capacidade)
    rev_at_top = annual_rev_avg * 1.25 if annual_rev_avg > 0 else max_rev
    ct_top = fixed_cost_avg + rev_at_top * var_ratio
    d.add(Line(x_map(0.0), y_fc, x_map(1.25), y_map(ct_top), strokeColor=c["danger"], strokeWidth=1.3))

    # Linha de Receita Total
    d.add(Line(x_map(0.0), y_map(0.0), x_map(1.25), y_map(rev_at_top), strokeColor=c["accent"], strokeWidth=1.5))

    # Ponto BEP
    bep_ratio = (breakeven_rev / annual_rev_avg) if annual_rev_avg > 0 else 0.6
    bep_ratio_clamped = min(1.20, max(0.05, bep_ratio))
    bx = x_map(bep_ratio_clamped)
    by = y_map(breakeven_rev)
    d.add(Line(bx, py0, bx, by, strokeColor=c["secondary"], strokeWidth=0.7, strokeDashArray=[2, 2]))
    d.add(Circle(bx, by, 3.0, fillColor=c["secondary"], strokeColor=colors.white, strokeWidth=0.6))
    d.add(String(min(px0 + pw - 22, bx + 4), min(py0 + ph - 8, by + 5), f"BEP {_fmt_compact(breakeven_rev)}", fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"]))

    d.add(String(px0, py0 - 10, "0%", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    d.add(String(x_map(1.0), py0 - 10, "100% Cap.", fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"], textAnchor="middle"))
    d.add(String(10, 6, "Receita (Verde) vs Custo Total (Vermelho)", fontName="Helvetica", fontSize=5.5, fillColor=c["muted"]))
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
) -> Drawing:
    """Gráfico Minimalista Serviço da Dívida (Principal + Juros) vs CFADS & DSCR."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Cobertura Bancária: Serviço da Dívida vs CFADS & Rácio DSCR ({currency})", fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    n = min(len(years), len(principal), len(interest), len(cfads))
    if n <= 0:
        d.add(String(width / 2 - 45, height / 2, "Sem serviço de dívida", fontName="Helvetica", fontSize=8, fillColor=c["muted"]))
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
        d.add(String(cx, py0 - 10, f"Ano {years[i]}", fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))
        if i < len(dscr) and dscr[i] is not None:
            d_col = c["accent"] if float(dscr[i]) >= 1.2 else c["danger"]
            d.add(String(cx, min(py0 + ph - 4, cf_y + 5), f"{float(dscr[i]):.2f}x", fontName="Helvetica-Bold", fontSize=5.8, fillColor=d_col, textAnchor="middle"))

    for i in range(len(cfads_pts) - 1):
        d.add(Line(cfads_pts[i][0], cfads_pts[i][1], cfads_pts[i + 1][0], cfads_pts[i + 1][1], strokeColor=c["accent"], strokeWidth=1.5))
    for cx, cy_pt in cfads_pts:
        d.add(Circle(cx, cy_pt, 2.2, fillColor=c["accent"], strokeColor=colors.white, strokeWidth=0.5))

    d.add(String(width - 195, height - 14.5, "■ Capital  ■ Juros  ● CFADS (Linha)", fontName="Helvetica", fontSize=6.0, fillColor=c["muted"]))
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
) -> Drawing:
    """Gráfico Ponte/Waterfall Minimalista da Formação do Valor Acrescentado Bruto (VAB)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Ponte de Criação de VAB ({currency})", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    vmax = max(revenue_total, 1.0)
    px0, py0, pw, ph = 38, 24, width - 50, height - 48
    for i in range(4):
        frac = i / 3.0
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.45))
        d.add(String(px0 - 3, yp - 2, _fmt_compact(frac * vmax), fontName="Helvetica", fontSize=5.5, fillColor=c["muted"], textAnchor="end"))

    vab_val = max(0.0, revenue_total - intermediate_costs)
    bars = [
        ("Receita", 0.0, revenue_total, c["primary"]),
        ("-Insumos", vab_val, revenue_total, c["danger"]),
        ("VAB Total", 0.0, vab_val, c["accent"]),
        ("Salários", 0.0, min(vab_val, payroll_total), c["secondary"]),
        ("Estado", min(vab_val, payroll_total), min(vab_val, payroll_total + fiscal_total), c["muted"]),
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
) -> Drawing:
    """Barras Horizontais Minimalistas das Top Categorias de Custo (CAPEX + OPEX)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Top Categorias de Custo ({currency})", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    totals: dict[str, float] = {}
    for it in cost_items or []:
        cat = str(it.get("category") or "Operacional").strip()[:20]
        try:
            amt = float(it.get("total") or it.get("total_amount") or 0.0) * fx_rate
        except (TypeError, ValueError):
            amt = 0.0
        totals[cat] = totals.get(cat, 0.0) + max(0.0, amt)

    top = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    if not top:
        top = [("Matéria-Prima", 45.0), ("Mão-de-Obra", 25.0), ("Energia/Util.", 15.0), ("Logística", 10.0), ("Manutenção", 5.0)]

    vmax = max(v for _, v in top) or 1.0
    px0, py0, pw, ph = 78, 12, width - 118, height - 34
    row_h = ph / len(top)
    bh = min(11.0, row_h * 0.56)
    palette = c["palette"]
    for idx, (lbl, val) in enumerate(top):
        cy = py0 + ph - (idx + 0.5) * row_h
        col = palette[idx % len(palette)]
        d.add(String(px0 - 4, cy - 2.2, lbl[:15], fontName="Helvetica", fontSize=5.8, fillColor=c["primary"], textAnchor="end"))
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
) -> Drawing:
    """Gráfico horizontal dos 8 Pilares VUIFF v1.0 (0–100) com limiares de aprovação."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(
        String(
            12,
            height - 15,
            f"Perfil Analítico VUIFF v1.0 (8 Pilares) · Score: {overall_score:.1f}/100 — {decision}",
            fontName="Helvetica-Bold",
            fontSize=8.0,
            fillColor=c["primary"],
        )
    )

    items = pillars or []
    if not items:
        return d

    px0, py0, pw, ph = 142, 16, width - 196, height - 36
    # Linhas de referência 60 (Condicional), 70 (Viável), 80 (Muito Bom)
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
) -> Drawing:
    """Gráfico funil TAM -> SAM -> SOM -> Captura Ano 1 para Análise de Mercado."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Dimensão de Mercado & Captura ({currency})", fontName="Helvetica-Bold", fontSize=7.6, fillColor=c["primary"]))

    # Escala logarítmica/normalizada suave para manter proporção legível entre TAM e Ano 1
    rows = [
        ("TAM (Total)", max(0.0, tam), c["primary"]),
        ("SAM (Útil)", max(0.0, sam), c["muted"]),
        ("SOM (Alvo)", max(0.0, som), c["secondary"]),
        ("Receita Ano 1", max(0.0, rev_y1), c["accent"]),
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
) -> Drawing:
    """Gráfico duplo: Composição de Fontes de Financiamento + Alocação WBS de Implantação."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, f"Estrutura de Financiamento ({currency}) & Desembolso WBS", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    # Painel esquerdo: Barra empilhada de Fontes (0..100%)
    tot = max(1.0, equity + debt + grants)
    lx, ly, lw, lh = 14, height - 48, 222, 16
    segs = [
        ("Cap. Próprio", equity, c["accent"]),
        ("Dívida", debt, c["primary"]),
        ("Subvenção/VGF", grants, c["secondary"]),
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

    # Divisória central
    d.add(Line(248, 12, 248, height - 22, strokeColor=c["grid"], strokeWidth=0.75))

    # Painel direito: Alocação WBS (4 fases M1-M12)
    phases = wbs_pcts or [("WBS 1 Eng./Lic.", 8.0), ("WBS 2 Obras Civis", 35.0), ("WBS 3 Equip./Tech", 42.0), ("WBS 4 Capital Giro", 15.0)]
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
) -> Drawing:
    """Gráfico de barras comparativo de VPL (NPV) e TIR nos 4 Cenários IFC (incluindo Stress)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, f"Comparativo de VPL (NPV) nos 4 Cenários IFC ({currency})", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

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

    for idx, sc in enumerate(scenarios):
        v = float(sc.get("npv") or 0.0) * fx_rate
        irr = sc.get("irr")
        cx = px0 + (idx + 0.5) * slot_w
        if v >= 0:
            bh = max(2.0, (v / vmax) * up_h)
            col = c["accent"] if "Optimista" in sc.get("name", "") else (c["primary"] if "Base" in sc.get("name", "") else c["secondary"])
            d.add(Rect(cx - bw / 2.0, zero_y, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
            lbl_y = min(py0 + ph + 2, zero_y + bh + 3)
        else:
            bh = max(2.0, (abs(v) / vmax) * dn_h)
            col = c["danger"]
            d.add(Rect(cx - bw / 2.0, zero_y - bh, bw, bh, fillColor=col, strokeColor=col, strokeWidth=0, rx=2, ry=2))
            lbl_y = max(py0 - 8, zero_y - bh - 9)

        irr_s = f"TIR {float(irr):.1f}%" if irr is not None else "TIR <0%"
        d.add(String(cx, lbl_y, f"{_fmt_compact(v)} ({irr_s})", fontName="Helvetica-Bold", fontSize=5.8, fillColor=c["primary"], textAnchor="middle"))
        short_nm = str(sc.get("name") or "").replace("Cenário ", "")[:18]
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
) -> Drawing:
    """Gráfico evolutivo de Autonomia Financeira (%) vs ROE (%) ao longo do horizonte."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, "Tendência Multianual: Autonomia Financeira (%) vs ROE (%)", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    # Legenda
    d.add(Rect(width - 175, height - 15, 7, 7, fillColor=c["primary"], strokeColor=c["primary"]))
    d.add(String(width - 164, height - 14, "Autonomia", fontName="Helvetica", fontSize=6.0, fillColor=c["primary"]))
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
    for i, yr in enumerate(years):
        cx = px0 + (i + 0.5) * slot
        a_v = autonomy_pct[i] if i < len(autonomy_pct) else 0.0
        r_v = roe_pct[i] if i < len(roe_pct) else 0.0
        y_a = py0 + ((a_v - vmin) / span) * ph
        y_z = py0 + ((0.0 - vmin) / span) * ph
        bh = max(1.5, abs(y_a - y_z))
        d.add(Rect(cx - bw / 2.0, min(y_a, y_z), bw, bh, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0, rx=1.5, ry=1.5))
        d.add(String(cx, 8, f"Ano {yr}", fontName="Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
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
) -> Drawing:
    """Gráfico EV / Equity Value de Saída & MOIC por Múltiplo EBITDA para Fundos."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, f"Valuation de Saída por Múltiplo EV/EBITDA ({currency}) & MOIC", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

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
) -> Drawing:
    """Diagrama Visual UNIDO COMFAR (Fluxo de Informação Financeira & 3Es: Economia, Ambiente, Emprego)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, f"Diagrama de Fluxo Financeiro UNIDO COMFAR & 3Es ({currency})", fontName="Helvetica-Bold", fontSize=8.0, fillColor=c["primary"]))

    boxes = [
        ("1. PACOTE INICIAL I0", [f"Fixos: {_fmt_compact(fixed_assets)}", f"Pré-Op: {_fmt_compact(pre_prod)}", f"NFM0: {_fmt_compact(nfm0)}", f"Total: {_fmt_compact(i0_total)}"], c["primary"]),
        ("2. PRODUÇÃO & VENDAS", [f"Rec. A1: {_fmt_compact(rev_y1)}", f"Local: {local_pct:.0f}%", f"FX Imp.: {100 - local_pct:.0f}%", "Ramp-up 65%→95%"], c["secondary"]),
        ("3. CUSTO INDUSTRIAL", [f"OPEX A1: {_fmt_compact(opx_y1)}", "COGS + Overheads", "Manutenção & OEE", "Ponto Equilíbrio"], c["muted"]),
        ("4. RESULTADOS & 3Es", [f"VAB: {_fmt_compact(vab_total)}", f"Empregos: {jobs_total}", "Ambiente: ESMS/EIA", "VPL · TIR · Payback"], c["accent"]),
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

    d.add(String(14, 9, "3Es UNIDO: Economia Competitiva (VAB/VPL) · Ambiente Sustentável (PS1–PS8) · Emprego Produtivo", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_unido_rampup_oee_chart(
    *,
    rampup_points: list[dict],
    currency: str = "AOA",
    fx_rate: float = 1.0,
    width: float = 510,
    height: float = 136,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico UNIDO COMFAR: Ramp-Up de Capacidade (%), OEE (%) e Receita vs Break-Even."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, f"UNIDO COMFAR: Curva de Ramp-Up (Capacidade & OEE %) vs Receita & BEP ({currency})", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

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

    for idx, pt in enumerate(pts):
        cx = px0 + (idx + 0.5) * slot
        cap = max(0.0, min(100.0, float(pt.get("capacity_pct") or 0.0)))
        oee = max(0.0, min(100.0, float(pt.get("oee_pct") or 0.0)))
        h_cap = max(2.0, (cap / 100.0) * ph)
        h_oee = max(2.0, (oee / 100.0) * ph)
        d.add(Rect(cx - bw - 1.0, py0, bw, h_cap, fillColor=c["primary"], strokeColor=c["primary"], strokeWidth=0, rx=1.2, ry=1.2))
        d.add(Rect(cx + 1.0, py0, bw, h_oee, fillColor=c["accent"], strokeColor=c["accent"], strokeWidth=0, rx=1.2, ry=1.2))
        d.add(String(cx, py0 - 10, f"A{pt['year']}", fontName="Helvetica", fontSize=6.0, fillColor=c["primary"], textAnchor="middle"))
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

    d.add(String(width - 240, 6, "■ Capacidade %  ■ OEE %  ● Receita  -- BEP", fontName="Helvetica", fontSize=5.8, fillColor=c["muted"]))
    return d


def build_unido_cpm_network_chart(
    *,
    width: float = 510,
    height: float = 108,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Diagrama de Rede CPM (Caminho Crítico UNIDO Módulo 3) — Precedências & Folgas."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, "Rede PERT/CPM UNIDO — Caminho Crítico (205 Dias · Folga Zero em A→B→C→E→F)", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

    # Nós (id, título, tempo, pos_x, pos_y, critico)
    nodes = [
        ("A", "Estudos/EIA (30d)", 20, 52, True),
        ("B", "Terreno (45d)", 114, 62, True),
        ("C", "Obra Civil (60d)", 208, 62, True),
        ("D", "Equip. FX (75d · +30d)", 208, 22, False),
        ("E", "Montagem (40d)", 318, 52, True),
        ("F", "Comiss. (30d)", 414, 52, True),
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

    d.add(String(12, 7, "Linha Vermelha: Caminho Crítico (Slack = 0 dias)   -- Tracejado: Folga de 30 dias na importação de máquinas (D)", fontName="Helvetica", fontSize=5.6, fillColor=c["muted"]))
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
) -> Drawing:
    """Gráfico de Stress da Taxa de Desconto (WACC) vs VPL resultante (Switching Value)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 15, f"Sensibilidade do VPL à Taxa de Actualização WACC ({currency})", fontName="Helvetica-Bold", fontSize=7.8, fillColor=c["primary"]))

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
