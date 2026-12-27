"""Motor Determinístico de Temporalidade UNIDO COMFAR (Mensal / Trimestral / Anual / Híbrido).

Funcionalidades:
- Granularidade configurável: `monthly` (M1..M60), `quarterly` (Q1..Q40), `annual` (Y1..Y25)
  e `hybrid_comfar` (Fase de Construção Mensal C1..Ck + Operação Anual O1..ON).
- Equivalência financeira exacta: r_p = (1 + WACC)^(1/m) - 1 e TIR anualizada = (1 + TIR_p)^m - 1.
- Juros Intercalares durante a Construção (IDC — IAS 23) com opção de capitalização no Activo Fixo.
- Perfis de sazonalidade M1–M12 (uniforme, colheita agrícola, época alta turística, pico comercial Q4).
- Identificação exacta do período crítico de DSCR e da necessidade real máxima de Fundo de Maneio.
- Exportação Excel (.xlsx) com fórmulas vivas (=NPV, =(1+IRR(...))^m-1, =MIN).
"""

from __future__ import annotations

import io
import math
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SEASONALITY_PROFILES: dict[str, list[float]] = {
    "uniform": [1.0 / 12.0] * 12,
    "agro_harvest": [0.05, 0.05, 0.07, 0.11, 0.14, 0.14, 0.12, 0.09, 0.07, 0.06, 0.05, 0.05],
    "tourism_peak": [0.06, 0.06, 0.07, 0.08, 0.08, 0.11, 0.13, 0.13, 0.09, 0.07, 0.06, 0.06],
    "retail_q4": [0.06, 0.06, 0.07, 0.07, 0.08, 0.08, 0.08, 0.08, 0.09, 0.09, 0.11, 0.13],
}


def _normalize_weights(raw: list[float] | None, profile: str) -> list[float]:
    if raw and len(raw) == 12 and all(float(x) >= 0 for x in raw) and sum(float(x) for x in raw) > 0:
        s = sum(float(x) for x in raw)
        return [float(x) / s for x in raw]
    return list(SEASONALITY_PROFILES.get((profile or "uniform").strip().lower(), SEASONALITY_PROFILES["uniform"]))


def _solve_irr_periodic(flows: list[float]) -> float | None:
    if not flows or not (any(f < 0 for f in flows) and any(f > 0 for f in flows)):
        return None

    def npv_at(r: float) -> float:
        return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(flows))

    lo, hi = -0.45, 5.0
    f_lo, f_hi = npv_at(lo), npv_at(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(90):
        mid = 0.5 * (lo + hi)
        f_mid = npv_at(mid)
        if abs(f_mid) < 1e-6:
            return mid
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def compute_comfar_periodic_schedule(
    *,
    project_name: str,
    currency: str,
    periodicity: str = "quarterly",
    horizon_years: int = 5,
    initial_investment: float = 1_500_000.0,
    annual_revenue_year1: float = 1_800_000.0,
    annual_opex_year1: float = 1_150_000.0,
    revenue_growth_pct: float = 6.0,
    opex_growth_pct: float = 4.5,
    discount_rate_pct: float = 14.0,
    tax_rate_pct: float = 25.0,
    debt_ratio_pct: float = 40.0,
    interest_rate_pct: float = 12.0,
    construction_months: int = 0,
    capitalize_idc: bool = True,
    seasonality_profile: str = "uniform",
    custom_monthly_weights: list[float] | None = None,
) -> dict[str, Any]:
    """Calcula a matriz periódica COMFAR completa com equivalência financeira exacta."""
    mode = (periodicity or "quarterly").strip().lower()
    if mode not in ("monthly", "quarterly", "annual", "hybrid_comfar"):
        mode = "quarterly"

    years = max(1, min(15 if mode == "annual" else (10 if mode == "quarterly" else 5), int(horizon_years or 5)))
    capex_total = max(1.0, float(initial_investment or 1.0))
    rev_y1 = max(0.0, float(annual_revenue_year1 or 0.0))
    opex_y1 = max(0.0, float(annual_opex_year1 or 0.0))
    g_rev = float(revenue_growth_pct or 0.0) / 100.0
    g_opex = float(opex_growth_pct or 0.0) / 100.0
    wacc_annual = max(0.005, float(discount_rate_pct or 12.0) / 100.0)
    tax_r = max(0.0, min(0.60, float(tax_rate_pct or 25.0) / 100.0))
    debt_ratio = max(0.0, min(0.95, float(debt_ratio_pct or 0.0) / 100.0))
    i_annual = max(0.0, float(interest_rate_pct or 0.0) / 100.0)
    c_months = max(0, min(24, int(construction_months or 0)))
    if mode == "hybrid_comfar" and c_months == 0:
        c_months = 6

    m_weights = _normalize_weights(custom_monthly_weights, seasonality_profile)
    q_weights = [sum(m_weights[i * 3 : (i + 1) * 3]) for i in range(4)]

    periods: list[dict[str, Any]] = []
    cash_cum = 0.0
    total_idc = 0.0
    debt_principal_base = capex_total * debt_ratio
    debt_drawn = 0.0
    r_month_debt = (1.0 + i_annual) ** (1.0 / 12.0) - 1.0 if i_annual > 0 else 0.0

    # ── 1. Fase de Construção Mensal (quando c_months > 0) ──
    if c_months > 0:
        monthly_capex = capex_total / c_months
        monthly_debt_draw = debt_principal_base / c_months
        for m in range(1, c_months + 1):
            debt_drawn += monthly_debt_draw
            idc = debt_drawn * r_month_debt
            total_idc += idc
            capex_out = monthly_capex + (idc if capitalize_idc else 0.0)
            interest_cash = 0.0 if capitalize_idc else idc
            fcf = -capex_out - interest_cash
            cash_cum += fcf
            periods.append(
                {
                    "index": len(periods),
                    "label": f"C{m} (Obra)",
                    "phase": "construction",
                    "year": 0,
                    "duration_years": 1.0 / 12.0,
                    "revenue": 0.0,
                    "opex": 0.0,
                    "ebitda": 0.0,
                    "taxes": 0.0,
                    "capex": round(capex_out, 2),
                    "idc": round(idc, 2),
                    "debt_service": round(interest_cash, 2),
                    "fcf": round(fcf, 2),
                    "cumulative_cash": round(cash_cum, 2),
                    "dscr": None,
                }
            )
    else:
        # Desembolso clássico no Período 0
        cash_cum = -capex_total
        periods.append(
            {
                "index": 0,
                "label": "T0 (Invest.)",
                "phase": "construction",
                "year": 0,
                "duration_years": 0.0,
                "revenue": 0.0,
                "opex": 0.0,
                "ebitda": 0.0,
                "taxes": 0.0,
                "capex": round(capex_total, 2),
                "idc": 0.0,
                "debt_service": 0.0,
                "fcf": round(-capex_total, 2),
                "cumulative_cash": round(cash_cum, 2),
                "dscr": None,
            }
        )
        debt_drawn = debt_principal_base

    # ── 2. Fase Operacional na Granularidade Escolhida ──
    eff_debt = debt_drawn + (total_idc if (c_months > 0 and capitalize_idc) else 0.0)
    eff_depreciable_base = capex_total + (total_idc if (c_months > 0 and capitalize_idc) else 0.0)

    op_per_year = 12 if mode == "monthly" else (4 if mode == "quarterly" else 1)
    total_op_periods = years * op_per_year
    r_debt_op = (1.0 + i_annual) ** (1.0 / op_per_year) - 1.0 if i_annual > 0 else 0.0
    principal_per_op = eff_debt / total_op_periods if total_op_periods > 0 else 0.0
    depr_per_op = eff_depreciable_base / total_op_periods if total_op_periods > 0 else 0.0
    remaining_debt = eff_debt

    for yr in range(1, years + 1):
        yr_rev = rev_y1 * ((1.0 + g_rev) ** (yr - 1))
        yr_opex = opex_y1 * ((1.0 + g_opex) ** (yr - 1))

        for sub in range(op_per_year):
            w = m_weights[sub] if op_per_year == 12 else (q_weights[sub] if op_per_year == 4 else 1.0)
            p_rev = yr_rev * w
            p_opex = yr_opex * w
            p_ebitda = p_rev - p_opex
            p_interest = remaining_debt * r_debt_op
            p_ebt = p_ebitda - depr_per_op - p_interest
            p_tax = max(0.0, p_ebt * tax_r)
            p_cfads = p_ebitda - p_tax
            p_ds = principal_per_op + p_interest if remaining_debt > 0.01 else 0.0
            p_dscr = round(p_cfads / p_ds, 3) if p_ds > 0 else None
            p_fcf = p_ebitda - p_tax  # FCFF operacional
            remaining_debt = max(0.0, remaining_debt - principal_per_op)
            cash_cum += p_fcf

            lbl = (
                f"Y{yr}-M{sub + 1:02d}"
                if op_per_year == 12
                else (f"Y{yr}-Q{sub + 1}" if op_per_year == 4 else f"Ano {yr}")
            )
            periods.append(
                {
                    "index": len(periods),
                    "label": lbl,
                    "phase": "operation",
                    "year": yr,
                    "duration_years": 1.0 / op_per_year,
                    "revenue": round(p_rev, 2),
                    "opex": round(p_opex, 2),
                    "ebitda": round(p_ebitda, 2),
                    "taxes": round(p_tax, 2),
                    "capex": 0.0,
                    "idc": 0.0,
                    "debt_service": round(p_ds, 2),
                    "fcf": round(p_fcf, 2),
                    "cumulative_cash": round(cash_cum, 2),
                    "dscr": p_dscr,
                }
            )

    # ── 3. Cálculo Exacto de VAL (desconto contínuo por tempo acumulado) & TIR Anualizada ──
    t_years = 0.0
    vpl = 0.0
    for p in periods:
        t_years += float(p["duration_years"])
        vpl += float(p["fcf"]) / ((1.0 + wacc_annual) ** t_years)

    # Para TIR periódica (quando frequência uniforme) ou anualizada por fluxo anual consolidado
    if mode in ("monthly", "quarterly", "annual") and c_months == 0:
        flows = [float(p["fcf"]) for p in periods]
        irr_p = _solve_irr_periodic(flows)
        tir_annual = ((1.0 + irr_p) ** op_per_year - 1.0) * 100.0 if irr_p is not None else None
        r_period_equiv = ((1.0 + wacc_annual) ** (1.0 / op_per_year) - 1.0) * 100.0
    else:
        # Rollup anual para TIR híbrida
        by_yr: dict[int, float] = {}
        for p in periods:
            by_yr[p["year"]] = by_yr.get(p["year"], 0.0) + float(p["fcf"])
        ann_flows = [by_yr[k] for k in sorted(by_yr.keys())]
        irr_a = _solve_irr_periodic(ann_flows)
        tir_annual = irr_a * 100.0 if irr_a is not None else None
        r_period_equiv = ((1.0 + wacc_annual) ** (1.0 / 12.0) - 1.0) * 100.0

    # DSCR mínimo & caixa mínimo (necessidade real de Fundo de Maneio)
    op_dscrs = [(p["dscr"], p["label"]) for p in periods if p["dscr"] is not None]
    min_dscr, worst_dscr_lbl = min(op_dscrs, key=lambda x: x[0]) if op_dscrs else (None, None)
    min_cash_pt = min(periods, key=lambda p: p["cumulative_cash"])

    # Rollup anual consolidado
    rollup_map: dict[int, dict[str, Any]] = {}
    for p in periods:
        yr = p["year"]
        b = rollup_map.setdefault(
            yr,
            {"year": yr, "revenue": 0.0, "opex": 0.0, "ebitda": 0.0, "capex": 0.0, "fcf": 0.0},
        )
        b["revenue"] = round(b["revenue"] + p["revenue"], 2)
        b["opex"] = round(b["opex"] + p["opex"], 2)
        b["ebitda"] = round(b["ebitda"] + p["ebitda"], 2)
        b["capex"] = round(b["capex"] + p["capex"], 2)
        b["fcf"] = round(b["fcf"] + p["fcf"], 2)

    return {
        "project_name": project_name,
        "currency": currency,
        "periodicity": mode,
        "periods_per_year": op_per_year,
        "construction_months": c_months,
        "capitalize_idc": capitalize_idc,
        "seasonality_profile": seasonality_profile,
        "summary": {
            "vpl": round(vpl, 2),
            "tir_annualized_pct": round(tir_annual, 2) if tir_annual is not None else None,
            "wacc_annual_pct": round(wacc_annual * 100.0, 2),
            "wacc_periodic_equiv_pct": round(r_period_equiv, 4),
            "dscr_min_periodic": round(min_dscr, 3) if min_dscr is not None else None,
            "worst_dscr_period": worst_dscr_lbl,
            "min_cash_balance": round(min_cash_pt["cumulative_cash"], 2),
            "min_cash_period": min_cash_pt["label"],
            "total_idc_capitalized": round(total_idc, 2) if capitalize_idc else 0.0,
            "total_periods": len(periods),
        },
        "periods": periods,
        "annual_rollup": [rollup_map[k] for k in sorted(rollup_map.keys())],
    }


def build_comfar_periodic_excel(schedule: dict[str, Any]) -> bytes:
    """Exporta a matriz COMFAR periódica para Excel (.xlsx) com fórmulas vivas (=NPV, =IRR, =MIN)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Fluxo_Periodico_COMFAR"

    hdr_fill = PatternFill(start_color="0A1A2E", end_color="0A1A2E", fill_type="solid")
    hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=10, bold=True)

    periods = schedule.get("periods") or []
    summary = schedule.get("summary") or {}
    m = int(schedule.get("periods_per_year") or 1)

    ws["A1"] = f"Viabiliza+Africa · Modelo Periódico UNIDO COMFAR ({schedule.get('periodicity', '').upper()})"
    ws["A1"].font = Font(name="Calibri", size=13, bold=True, color="0A1A2E")
    ws["A2"] = f"Projecto: {schedule.get('project_name')} · Moeda: {schedule.get('currency')} · WACC Anual: {summary.get('wacc_annual_pct')}%"

    # Cabeçalho das colunas (A = Rubrica, B.. = Períodos)
    ws.cell(row=4, column=1, value="Rubrica").fill = hdr_fill
    ws.cell(row=4, column=1).font = hdr_font
    for idx, p in enumerate(periods, start=2):
        c = ws.cell(row=4, column=idx, value=p["label"])
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="right")

    rows_spec = [
        ("Receita Operacional", "revenue", 5),
        ("Custos Operacionais (OPEX)", "opex", 6),
        ("EBITDA", "ebitda", 7),
        ("Impostos", "taxes", 8),
        ("CAPEX / Construção", "capex", 9),
        ("Juros Intercalares (IDC)", "idc", 10),
        ("Serviço da Dívida", "debt_service", 11),
        ("Fluxo de Caixa Livre (FCF)", "fcf", 12),
        ("Caixa Acumulado", "cumulative_cash", 13),
        ("DSCR Periódico (x)", "dscr", 14),
    ]
    for label, key, r_idx in rows_spec:
        ws.cell(row=r_idx, column=1, value=label).font = bold_font if key in ("ebitda", "fcf", "dscr") else Font(name="Calibri", size=10)
        for idx, p in enumerate(periods, start=2):
            v = p.get(key)
            cell = ws.cell(row=r_idx, column=idx, value=v if v is not None else "")
            if isinstance(v, (int, float)):
                cell.number_format = "0.00" if key == "dscr" else "#,##0"

    last_col = get_column_letter(max(2, len(periods) + 1))
    r_equiv = (float(summary.get("wacc_periodic_equiv_pct") or 1.0)) / 100.0

    # Fórmulas vivas no resumo inferior
    ws["A16"] = "INDICADORES COM FÓRMULAS VIVAS (COMFAR)"
    ws["A16"].font = bold_font
    ws["A17"] = "Taxa Equivalente por Período"
    ws["B17"] = round(r_equiv, 6)
    ws["B17"].number_format = "0.00%"
    ws["A18"] = "VAL / VPL (Fórmula Viva)"
    ws["B18"] = f"=B12+NPV(B17,C12:{last_col}12)" if len(periods) > 1 else "=B12"
    ws["B18"].number_format = "#,##0"
    ws["A19"] = "TIR Anualizada (Fórmula Viva)"
    ws["B19"] = f"=IFERROR((1+IRR(B12:{last_col}12))^{m}-1,0)" if len(periods) > 1 else 0
    ws["B19"].number_format = "0.00%"
    ws["A20"] = "DSCR Mínimo Periódico (Fórmula Viva)"
    ws["B20"] = f"=IFERROR(MIN(B14:{last_col}14),0)"
    ws["B20"].number_format = "0.00"
    ws["A21"] = "Caixa Mínimo / Pico Fundo de Maneio"
    ws["B21"] = f"=MIN(B13:{last_col}13)"
    ws["B21"].number_format = "#,##0"

    ws.column_dimensions["A"].width = 34
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
