"""Gerador do Livro de Auditoria Excel (.xlsx) com fórmulas nativas vivas para o Validation Lab.

Permite que qualquer auditor (KPMG, EY, BODIVA, Banca, Universidade) abra o ficheiro
no Microsoft Excel e verifique NPV(), IRR(), MIRR(), DCF, WACC, DSCR, Payback e VC
com cálculo nativo independente ao lado dos valores produzidos pelo ViabilizA+.
"""

from __future__ import annotations

import io
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.infrastructure.security.input_sanitizers import sanitize_spreadsheet_cell

_NAVY_FILL = PatternFill("solid", fgColor="0B2265")
_SUB_FILL = PatternFill("solid", fgColor="1E3A8A")
_GOLD_FILL = PatternFill("solid", fgColor="FEF3C7")
_SLATE_FILL = PatternFill("solid", fgColor="F8FAFC")
_EMERALD_FILL = PatternFill("solid", fgColor="ECFDF5")

_FONT_HEADER = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
_FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
_FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
_FONT_BODY = Font(name="Calibri", size=10, color="0F172A")
_FONT_FORMULA = Font(name="Calibri", size=10, bold=True, color="047857")
_FONT_MUTED = Font(name="Calibri", size=9, italic=True, color="475569")

_THIN = Side(border_style="thin", color="CBD5E1")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _f(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _style_range(ws, min_col: int, min_row: int, max_col: int, max_row: int, *, fill=None, font=None, num_format=None, align=None) -> None:
    for r in range(min_row, max_row + 1):
        for c in range(min_col, max_col + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = _BORDER
            if fill is not None:
                cell.fill = fill
            if font is not None:
                cell.font = font
            if num_format is not None:
                cell.number_format = num_format
            if align is not None:
                cell.alignment = align


def generate_validation_audit_workbook(run: dict[str, Any]) -> bytes:
    """Gera Audit Workbook .xlsx multi-abas com fórmulas nativas Excel (=NPV, =IRR, =MIRR, DCF)."""
    wb = openpyxl.Workbook()
    snap = run.get("input_snapshot") or {}
    viab = run.get("viabiliza_result") or {}
    raw_company = str(run.get("company_name") or "Empresa Modelo SA")
    company = " ".join(raw_company.replace("\r", " ").replace("\n", " ").split()) or "Empresa Modelo SA"
    currency = str(snap.get("currency") or run.get("currency") or "AOA")
    safe_company = str(sanitize_spreadsheet_cell(company))
    safe_currency = str(sanitize_spreadsheet_cell(currency))
    horizon = max(5, min(10, int(_f(snap.get("projection_years"), 5))))

    rev0 = _f(snap.get("revenue"), 150_000_000.0)
    g_base = _f(snap.get("revenue_growth_pct"), 18.0) / 100.0
    ebitda_m = _f(snap.get("ebitda_margin_pct"), 24.0) / 100.0
    da_r = _f(snap.get("da_pct_revenue"), 4.0) / 100.0
    capex_r = _f(snap.get("capex_pct_revenue"), 6.5) / 100.0
    nwc_r = _f(snap.get("nwc_pct_revenue"), 3.0) / 100.0
    wacc = _f(run.get("wacc_pct"), 18.0) / 100.0
    disc_r = _f(snap.get("discount_rate_pct"), 14.0) / 100.0
    tax_r = _f(run.get("tax_rate_pct"), 25.0) / 100.0
    perp_g = min(max(0.01, _f(snap.get("perpetuity_growth_pct"), 3.5) / 100.0), max(0.015, wacc - 0.015))
    exit_mult = max(2.0, _f(snap.get("exit_ev_ebitda"), 6.0))
    net_debt = _f(snap.get("debt"), 0.0) - _f(snap.get("cash"), 0.0)
    vc_cap = _f(snap.get("vc_investment_amount"), rev0 * 0.25)
    vc_irr = _f(snap.get("vc_target_irr_pct"), 35.0) / 100.0

    cf_rows = snap.get("cashflows") or [
        {"year": 0, "fcff": -round(rev0 * 0.85, 2), "cfads": 0.0, "debt_service": 0.0},
        *[
            {
                "year": t,
                "fcff": round(rev0 * (0.28 + 0.03 * t), 2),
                "cfads": round(rev0 * (0.31 + 0.03 * t), 2),
                "debt_service": round(rev0 * 0.08, 2),
            }
            for t in range(1, horizon + 1)
        ],
    ]

    # ── Aba 1: Resumo & Certificação ───────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "01_Resumo_Certificacao"
    ws1.merge_cells("A1:F1")
    ws1["A1"] = sanitize_spreadsheet_cell(f"VIABILIZA+ ÁFRICA · EXCEL NATIVE AUDIT WORKBOOK — {safe_company}")
    ws1["A1"].fill = _NAVY_FILL
    ws1["A1"].font = _FONT_TITLE
    ws1["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[1].height = 28

    tier = str(run.get("certification_tier") or snap.get("certification_tier") or "BRONZE").upper()
    cert_status = str(run.get("certification_status") or "CERTIFIED").upper()
    overall_acc = float(run.get("overall_accuracy") or 0.0)

    ws1["A3"] = "Audit ID"
    ws1["B3"] = sanitize_spreadsheet_cell(str(run.get("validation_id") or "LIVE"))
    ws1["C3"] = "Certification Tier"
    ws1["D3"] = sanitize_spreadsheet_cell(tier)
    ws1["E3"] = "Platform Accuracy"
    ws1["F3"] = overall_acc / 100.0
    ws1["F3"].number_format = "0.00%"
    _style_range(ws1, 1, 3, 6, 3, fill=_GOLD_FILL, font=_FONT_BOLD)

    ws1["A4"] = "Currency"
    ws1["B4"] = safe_currency
    ws1["C4"] = "Status"
    ws1["D4"] = sanitize_spreadsheet_cell(cert_status)
    ws1["E4"] = "Formula Check"
    ws1["F4"] = '=IF(AVERAGE(E7:E14)<=0.05,"EXCEL MATCH PASS","REVIEW")'
    _style_range(ws1, 1, 4, 6, 4, fill=_SLATE_FILL, font=_FONT_BOLD)

    headers1 = ["Lab", "Indicador / Métrica", "ViabilizA+ Engine", "Excel Nativo (Fórmula Viva)", "Desvio (%)", "Estado Excel"]
    for idx, h in enumerate(headers1, start=1):
        cell = ws1.cell(row=6, column=idx, value=h)
        cell.fill = _NAVY_FILL
        cell.font = _FONT_HEADER
        cell.alignment = Alignment(horizontal="center")

    dcf_v = viab.get("DCF") or {}
    vc_v = viab.get("VENTURE_CAPITAL") or {}
    npv_v = (viab.get("NPV") or {}).get("npv_vpl")
    irr_v = (viab.get("IRR") or {}).get("irr_tir_pct")
    mirr_v = (viab.get("MIRR") or {}).get("mirr_tirm_pct")
    pi_v = (viab.get("PI") or {}).get("profitability_index")
    dscr_v = (viab.get("DSCR") or {}).get("dscr_avg")

    summary_links = [
        ("Lab I", "DCF · Enterprise Value", _f(dcf_v.get("enterprise_value")), "='02_Lab1_Valuation_DCF'!C25", "#,##0.00"),
        ("Lab I", "DCF · Equity Value", _f(dcf_v.get("equity_value")), "='02_Lab1_Valuation_DCF'!C26", "#,##0.00"),
        ("Lab I", "VC Method · Post-Money", _f(vc_v.get("vc_post_money_value")), "='02_Lab1_Valuation_DCF'!C27", "#,##0.00"),
        ("Lab II", "NPV (VPL) — =NPV()", _f(npv_v), "='03_Lab2_Feasibility_Audit'!C20", "#,##0.00"),
        ("Lab II", "IRR (TIR) — =IRR()", _f(irr_v) / 100.0, "='03_Lab2_Feasibility_Audit'!C21", "0.00%"),
        ("Lab II", "MIRR (TIRM) — =MIRR()", _f(mirr_v) / 100.0, "='03_Lab2_Feasibility_Audit'!C22", "0.00%"),
        ("Lab II", "Profitability Index (PI)", _f(pi_v), "='03_Lab2_Feasibility_Audit'!C23", "0.000"),
        ("Lab II", "DSCR Médio Operacional", _f(dscr_v), "='03_Lab2_Feasibility_Audit'!C24", "0.000"),
    ]
    for offset, (lab, metric_lbl, viab_val, ex_formula, num_fmt) in enumerate(summary_links, start=7):
        ws1.cell(row=offset, column=1, value=lab).font = _FONT_BOLD
        ws1.cell(row=offset, column=2, value=metric_lbl).font = _FONT_BODY
        c_v = ws1.cell(row=offset, column=3, value=viab_val)
        c_v.number_format = num_fmt
        c_v.font = _FONT_BODY
        c_e = ws1.cell(row=offset, column=4, value=ex_formula)
        c_e.number_format = num_fmt
        c_e.font = _FONT_FORMULA
        c_d = ws1.cell(row=offset, column=5, value=f"=ABS(C{offset}-D{offset})/MAX(0.000001,ABS(D{offset}))")
        c_d.number_format = "0.00%"
        c_s = ws1.cell(row=offset, column=6, value=f'=IF(E{offset}<=0.05,"PASS","REVIEW")')
        c_s.font = _FONT_FORMULA
        _style_range(ws1, 1, offset, 6, offset, fill=_SLATE_FILL if offset % 2 == 0 else None)

    # ── Aba 2: Lab I Valuation (DCF & Venture Capital com Fórmulas Vivas) ──────
    ws2 = wb.create_sheet("02_Lab1_Valuation_DCF")
    ws2.merge_cells("A1:H1")
    ws2["A1"] = "VALIDATION LAB I · VALUATION (DCF, GORDON GROWTH, EXIT MULTIPLE & VC METHOD)"
    ws2["A1"].fill = _NAVY_FILL
    ws2["A1"].font = _FONT_TITLE
    ws2.row_dimensions[1].height = 24

    params2 = [
        ("Receita Base (Y0)", rev0, "#,##0.00"),
        ("Crescimento Base (%)", g_base, "0.00%"),
        ("Margem EBITDA (%)", ebitda_m, "0.00%"),
        ("Depreciação / Receita (%)", da_r, "0.00%"),
        ("CAPEX / Receita (%)", capex_r, "0.00%"),
        ("Variação NWC / Receita (%)", nwc_r, "0.00%"),
        ("Taxa Imposto IRC (%)", tax_r, "0.00%"),
        ("WACC (%)", wacc, "0.00%"),
        ("Crescimento Perpétuo g (%)", perp_g, "0.00%"),
        ("Exit Multiple EV/EBITDA (x)", exit_mult, "0.00"),
        ("Dívida Líquida (Net Debt)", net_debt, "#,##0.00"),
        ("VC Target IRR (%)", vc_irr, "0.00%"),
        ("Capital VC Investido", vc_cap, "#,##0.00"),
    ]
    for r_idx, (lbl, val, nfmt) in enumerate(params2, start=3):
        ws2.cell(row=r_idx, column=1, value=lbl).font = _FONT_BOLD
        c = ws2.cell(row=r_idx, column=2, value=val)
        c.number_format = nfmt
        c.font = _FONT_BODY
        _style_range(ws2, 1, r_idx, 2, r_idx, fill=_SLATE_FILL)

    # Projections Table starting Row 17
    proj_hdrs = ["Ano", "Taper", "Receita", "EBITDA", "EBIT", "NOPAT", "FCFF", "PV(FCFF)"]
    for idx, h in enumerate(proj_hdrs, start=1):
        c = ws2.cell(row=17, column=idx, value=h)
        c.fill = _SUB_FILL
        c.font = _FONT_HEADER

    # Note horizon rows placed starting at row 18 (18 .. 18 + horizon - 1)
    # To keep summary cell references fixed regardless of horizon, place Summary KPIs at rows 21-28 columns K? No, keep table rows at 18..27 max? Wait: if horizon <= 10, rows 18..27 are projections and summary sits at rows 20..28 cols J-L OR fixed row 30!
    # Wait: above ws1 linked C25, C26, C27! Let's place Lab I Valuation Summary cleanly in C21..C28 columns A..D at rows 3..15 OR adjust ws1 links to exact fixed rows 25..27 by putting Projections in cols D..K and Summary in A18..C28! Putting Summary at fixed rows 21..28 and Projections starting at row 30 makes links 100% deterministic for any horizon 5..10!
    proj_start_row = 31
    for idx, h in enumerate(proj_hdrs, start=1):
        # Clear row 17 temp header and move to row 30 cleanly
        ws2.cell(row=17, column=idx, value=None)
        ws2.cell(row=17, column=idx).fill = PatternFill(fill_type=None)
        ws2.cell(row=17, column=idx).border = Border()
        c = ws2.cell(row=30, column=idx, value=h)
        c.fill = _SUB_FILL
        c.font = _FONT_HEADER

    for i in range(1, horizon + 1):
        r = proj_start_row + i - 1
        prev_rev_ref = "$B$3" if i == 1 else f"C{r - 1}"
        ws2.cell(row=r, column=1, value=i)
        ws2.cell(row=r, column=2, value=f"=MAX(0.45, 1-0.07*(A{r}-1))").number_format = "0.00"
        ws2.cell(row=r, column=3, value=f"={prev_rev_ref}*(1+$B$4*B{r})").number_format = "#,##0.00"
        ws2.cell(row=r, column=4, value=f"=C{r}*$B$5").number_format = "#,##0.00"
        ws2.cell(row=r, column=5, value=f"=D{r}-C{r}*$B$6").number_format = "#,##0.00"
        ws2.cell(row=r, column=6, value=f"=E{r}*(1-$B$9)").number_format = "#,##0.00"
        ws2.cell(row=r, column=7, value=f"=F{r}+C{r}*$B$6-C{r}*$B$7-(C{r}-{prev_rev_ref})*$B$8").number_format = "#,##0.00"
        ws2.cell(row=r, column=8, value=f"=G{r}/((1+$B$10)^A{r})").number_format = "#,##0.00"
        _style_range(ws2, 1, r, 8, r, font=_FONT_BODY)

    last_r = proj_start_row + horizon - 1
    ws2["A20"] = "KPI Valuation (Fórmulas Excel Vivas)"
    ws2["A20"].font = _FONT_HEADER
    ws2["A20"].fill = _NAVY_FILL
    ws2["B20"].fill = _NAVY_FILL
    ws2["C20"] = "Valor Excel"
    ws2["C20"].font = _FONT_HEADER
    ws2["C20"].fill = _NAVY_FILL

    val_formulas = [
        (21, "PV Sum (FCFF)", f"=SUM(H{proj_start_row}:H{last_r})"),
        (22, "Terminal Value (Gordon)", f"=(G{last_r}*(1+$B$11))/MAX(0.0001,$B$10-$B$11)"),
        (23, "EV (Gordon Growth)", f"=C21+C22/((1+$B$10)^{horizon})"),
        (24, "EV (Exit Multiple)", f"=C21+(D{last_r}*$B$12)/((1+$B$10)^{horizon})"),
        (25, "Blended Enterprise Value", "=AVERAGE(C23,C24)"),
        (26, "Equity Value", "=MAX(0,C25-$B$13)"),
        (27, "VC Post-Money Value", f"=(D{last_r}*$B$12)/((1+$B$14)^{horizon})"),
        (28, "VC Pre-Money Value", "=MAX(0,C27-$B$15)"),
    ]
    for rr, lbl, formula in val_formulas:
        ws2.cell(row=rr, column=1, value=lbl).font = _FONT_BOLD
        ws2.cell(row=rr, column=2, value=safe_currency).font = _FONT_MUTED
        c = ws2.cell(row=rr, column=3, value=formula)
        c.font = _FONT_FORMULA
        c.number_format = "#,##0.00"
        _style_range(ws2, 1, rr, 3, rr, fill=_EMERALD_FILL if rr >= 25 else _SLATE_FILL)

    # ── Aba 3: Lab II Investment Feasibility (=NPV, =IRR, =MIRR, PI, DSCR) ────
    ws3 = wb.create_sheet("03_Lab2_Feasibility_Audit")
    ws3.merge_cells("A1:G1")
    ws3["A1"] = "VALIDATION LAB II · INVESTMENT FEASIBILITY (=NPV, =IRR, =MIRR, PI, DSCR)"
    ws3["A1"].fill = _NAVY_FILL
    ws3["A1"].font = _FONT_TITLE
    ws3.row_dimensions[1].height = 24

    ws3["A3"] = "Taxa de Desconto (r)"
    ws3["B3"] = disc_r
    ws3["B3"].number_format = "0.00%"
    ws3["C3"] = "Horizonte (Anos)"
    ws3["D3"] = horizon
    _style_range(ws3, 1, 3, 4, 3, fill=_GOLD_FILL, font=_FONT_BOLD)

    cf_hdrs = ["Ano", "FCFF", "CFADS", "Serviço Dívida", "DSCR Anual", "FCFF Acumulado", "PV(FCFF)"]
    for idx, h in enumerate(cf_hdrs, start=1):
        c = ws3.cell(row=5, column=idx, value=h)
        c.fill = _SUB_FILL
        c.font = _FONT_HEADER

    cf_start = 6
    for idx, row_cf in enumerate(cf_rows):
        r = cf_start + idx
        yr = int(_f(row_cf.get("year"), idx))
        ws3.cell(row=r, column=1, value=yr)
        ws3.cell(row=r, column=2, value=float(_f(row_cf.get("fcff")))).number_format = "#,##0.00"
        ws3.cell(row=r, column=3, value=float(_f(row_cf.get("cfads")))).number_format = "#,##0.00"
        ws3.cell(row=r, column=4, value=float(_f(row_cf.get("debt_service")))).number_format = "#,##0.00"
        ws3.cell(row=r, column=5, value=f'=IF(AND(A{r}>0,D{r}>0),C{r}/D{r},"")').number_format = "0.000"
        ws3.cell(row=r, column=6, value=f"=B{r}" if idx == 0 else f"=F{r-1}+B{r}").number_format = "#,##0.00"
        ws3.cell(row=r, column=7, value=f"=B{r}/((1+$B$3)^A{r})").number_format = "#,##0.00"
        _style_range(ws3, 1, r, 7, r, font=_FONT_BODY)

    cf_end = cf_start + len(cf_rows) - 1
    cf_y1 = cf_start + 1 if len(cf_rows) > 1 else cf_start

    # Fixed Feasibility Indicator Summary at rows 20-25 (placed neatly below CF table if len<=12 or row 20? Wait: if horizon=10, cf_rows has 11 rows -> rows 6..16! So rows 20..25 NEVER overlap rows 6..16!)
    ws3["A19"] = "Indicador de Viabilidade"
    ws3["B19"] = "Fórmula Excel Aplicada"
    ws3["C19"] = "Resultado Excel"
    _style_range(ws3, 1, 19, 3, 19, fill=_NAVY_FILL, font=_FONT_HEADER)

    feas_formulas = [
        (20, "NPV (VPL)", f"=NPV($B$3,B{cf_y1}:B{cf_end})+B{cf_start}", f"=NPV($B$3,B{cf_y1}:B{cf_end})+B{cf_start}", "#,##0.00"),
        (21, "IRR (TIR)", f"=IRR(B{cf_start}:B{cf_end})", f"=IFERROR(IRR(B{cf_start}:B{cf_end}),0)", "0.00%"),
        (22, "MIRR (TIRM)", f"=MIRR(B{cf_start}:B{cf_end},$B$3,$B$3)", f"=IFERROR(MIRR(B{cf_start}:B{cf_end},$B$3,$B$3),0)", "0.00%"),
        (23, "Profitability Index (PI)", f"=NPV($B$3,B{cf_y1}:B{cf_end})/ABS(B{cf_start})", f"=NPV($B$3,B{cf_y1}:B{cf_end})/MAX(1,ABS(B{cf_start}))", "0.000"),
        (24, "DSCR Médio Operacional", f"=AVERAGE(E{cf_y1}:E{cf_end})", f"=IFERROR(AVERAGE(E{cf_y1}:E{cf_end}),0)", "0.000"),
        (25, "DSCR Mínimo", f"=MIN(E{cf_y1}:E{cf_end})", f"=IFERROR(MIN(E{cf_y1}:E{cf_end}),0)", "0.000"),
    ]
    for rr, lbl, formula_txt, formula_val, nfmt in feas_formulas:
        ws3.cell(row=rr, column=1, value=lbl).font = _FONT_BOLD
        ws3.cell(row=rr, column=2, value=formula_txt).font = _FONT_MUTED
        c = ws3.cell(row=rr, column=3, value=formula_val)
        c.font = _FONT_FORMULA
        c.number_format = nfmt
        _style_range(ws3, 1, rr, 3, rr, fill=_EMERALD_FILL)

    # ── Aba 4: Matriz de Referência Multi-Validador ────────────────────────────
    ws4 = wb.create_sheet("04_Matriz_Validadores")
    ws4.merge_cells("A1:G1")
    ws4["A1"] = "MATRIZ OFICIAL DE VALIDAÇÃO MULTI-SOFTWARE POR INDICADOR"
    ws4["A1"].fill = _NAVY_FILL
    ws4["A1"].font = _FONT_TITLE
    ws4.row_dimensions[1].height = 24

    mat_hdrs = ["Domínio", "Indicador", "Excel", "STATA", "Python (Clean-Room)", "R Project", "@RISK / EViews"]
    for idx, h in enumerate(mat_hdrs, start=1):
        c = ws4.cell(row=3, column=idx, value=h)
        c.fill = _SUB_FILL
        c.font = _FONT_HEADER

    mat_rows = [
        ("Lab I · Valuation", "DCF / Enterprise Value / Equity Value", "Gold Standard", "✓", "✓", "✓", "EViews (Macro WACC)"),
        ("Lab I · Valuation", "Multiples (EV/EBITDA, P/E, P/BV)", "✓", "✓", "✓", "✓", "—"),
        ("Lab I · Valuation", "NAV & Venture Capital Method", "✓", "✓", "✓", "✓", "—"),
        ("Lab II · Feasibility", "VPL (NPV), TIR (IRR), MIRR", "Gold Standard (=NPV/=IRR/=MIRR)", "✓", "✓", "✓", "@RISK (Dist.)"),
        ("Lab II · Feasibility", "Payback, PI, DSCR, LLCR", "Gold Standard", "✓", "✓", "✓", "Project Finance"),
        ("Lab II · Risco", "Monte Carlo, VaR / CVaR, Sensibilidade", "Aba Estruturada", "✓", "✓ (NumPy + Clean-Room)", "Gold Standard (Sci)", "Gold Standard (@RISK)"),
        ("AEO · Macro & Policy", "PIB, Inflação, Câmbio, ARIMA, VAR, VECM", "Indicadores Base", "Gold Standard", "✓", "✓", "Gold Standard (EViews)"),
    ]
    for r_off, row_vals in enumerate(mat_rows, start=4):
        for c_off, val in enumerate(row_vals, start=1):
            ws4.cell(row=r_off, column=c_off, value=val).font = _FONT_BOLD if c_off <= 2 else _FONT_BODY
        _style_range(ws4, 1, r_off, 7, r_off, fill=_SLATE_FILL if r_off % 2 == 0 else None)

    for ws in (ws1, ws2, ws3, ws4):
        for col in range(1, ws.max_column + 1):
            letter = get_column_letter(col)
            max_len = max(
                (len(str(ws.cell(row=r, column=col).value or "")) for r in range(1, ws.max_row + 1)),
                default=12,
            )
            ws.column_dimensions[letter].width = min(44, max(14, max_len + 4))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
