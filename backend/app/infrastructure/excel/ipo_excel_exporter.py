"""Modelo Financeiro Integrado de IPO em Excel (9 Abas Exactas PARTE III).

Abas:
  1 - Premissas
  2 - Drivers Operacionais
  3 - Demonstração de Resultados
  4 - Balanço
  5 - Fluxo de Caixa
  6 - DCF
  7 - Múltiplos
  8 - Sensibilidade
  9 - IPO

Todas as fórmulas inter-abas e agregações são nativas em Excel (=SUM, =MEDIAN, =IF, etc.)
acompanhadas de gráficos minimalistas profissionais (#0B2265 / #F5A623).
"""

from __future__ import annotations

import io
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

_NAVY = "0B2265"
_GOLD = "F5A623"
_CREAM = "FAF5EE"
_WHITE = "FFFFFF"
_SLATE = "334155"
_BORDER_CLR = "CBD5E1"

_THIN = Side(border_style="thin", color=_BORDER_CLR)
_GOLD_MED = Side(border_style="medium", color=_GOLD)
_NAVY_DOUBLE = Side(border_style="double", color=_NAVY)

_FILL_NAVY = PatternFill("solid", fgColor=_NAVY)
_FILL_CREAM = PatternFill("solid", fgColor=_CREAM)
_FILL_GOLD_SOFT = PatternFill("solid", fgColor="FEF3C7")

_FONT_TITLE = Font(name="Calibri", size=14, bold=True, color=_NAVY)
_FONT_SUB = Font(name="Calibri", size=10, italic=True, color=_SLATE)
_FONT_HDR = Font(name="Calibri", size=10, bold=True, color=_WHITE)
_FONT_SEC = Font(name="Calibri", size=10, bold=True, color=_NAVY)
_FONT_BODY = Font(name="Calibri", size=10, bold=False, color="0F172A")
_FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
_FONT_FORMULA = Font(name="Calibri", size=10, bold=True, color="0B2265")

_BORDER_CELL = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_BORDER_TOTAL = Border(top=_THIN, bottom=_NAVY_DOUBLE)


def _style_banner(ws, title: str, subtitle: str, max_col: int = 8) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws["A1"] = title
    ws["A1"].font = _FONT_TITLE
    ws["A2"] = subtitle
    ws["A2"].font = _FONT_SUB
    for col in range(1, max_col + 1):
        ws.cell(row=2, column=col).border = Border(bottom=_GOLD_MED)


def _style_header_row(ws, row: int, headers: list[str]) -> None:
    for c_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=c_idx, value=text)
        cell.fill = _FILL_NAVY
        cell.font = _FONT_HDR
        cell.alignment = Alignment(horizontal="left" if c_idx == 1 else "right", vertical="center")
        cell.border = _BORDER_CELL
    ws.row_dimensions[row].height = 22


def _autofit(ws, min_w: int = 14, max_w: int = 38) -> None:
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        longest = min_w
        for cell in col_cells:
            val = str(cell.value or "")
            if val.startswith("="):
                longest = max(longest, 16)
            else:
                longest = max(longest, min(max_w, len(val) + 3))
        ws.column_dimensions[col_letter].width = longest


class IpoExcelExporter:
    """Exporta o Modelo Financeiro Integrado de IPO em 9 Abas Excel (.xlsx)."""

    def export(self, mandate: Any, valuation: dict[str, Any], *, language: str = "pt") -> bytes:
        wb = Workbook()
        wb.remove(wb.active)

        ccy = valuation.get("currency") or "AOA"
        ex = valuation.get("exchange") or {}
        ex_code = ex.get("code") or "BODIVA"
        company = valuation.get("company_name") or getattr(mandate, "company_name", "Empresa Emissora")
        wacc = valuation.get("macro_wacc_capm") or {}
        hist = valuation.get("historical") or {}
        hist_years: list[dict[str, Any]] = hist.get("years") or []
        proj = valuation.get("projections") or {}
        proj_years: list[dict[str, Any]] = proj.get("years") or []
        mult = valuation.get("multiples") or {}
        dcf = valuation.get("dcf") or {}
        nav = valuation.get("nav") or {}
        sotp = valuation.get("sotp") or {}
        ipo = valuation.get("ipo_offer") or {}
        mkt = valuation.get("market") or {}
        ft = valuation.get("fintech") or {}
        ff_items = valuation.get("football_field") or []
        country_code = valuation.get("country", "AO")
        inputs = getattr(mandate, "valuation_inputs", None) or {}
        drivers = inputs.get("drivers") or {}

        num_fmt = f'#,##0.00 "{ccy}"'
        pct_fmt = "0.00%"
        mult_fmt = '0.00"x"'

        # ── ABA 1: Premissas ──────────────────────────────────────────────────
        ws1 = wb.create_sheet("1 - Premissas")
        ws1.sheet_properties.tabColor = _NAVY
        _style_banner(ws1, f"1. Premissas Macro, CAPM & WACC — {company}", f"Bolsa: {ex_code} | Moeda: {ccy}", max_col=4)
        _style_header_row(ws1, 4, ["Parâmetro Macro / Financeiro", "Valor", "Unidade", "Observação"])

        assump_rows = [
            ("Inflação de Referência", float(wacc.get("inflation_pct", 10.0)) / 100.0, pct_fmt, "Banco Central / FMI"),
            ("Crescimento Real do PIB", float(wacc.get("gdp_growth_pct", 4.2)) / 100.0, pct_fmt, "Projeção macroeconómica"),
            ("Taxa de Câmbio (Referência)", str(wacc.get("exchange_rate_label", "USD Parity")), "@", f"Paridade {ccy}"),
            ("Taxa de Juro da Dívida (Kd bruto)", float(wacc.get("cost_of_debt_pre_tax_pct", 13.0)) / 100.0, pct_fmt, "Taxa média financiamentos"),
            ("Taxa de Imposto Corporativo (T)", float(wacc.get("tax_rate_pct", 25.0)) / 100.0, pct_fmt, "Código IRPC / Imposto Industrial"),
            ("Taxa Livre de Risco (Rf)", float(wacc.get("risk_free_rate_pct", 4.25)) / 100.0, pct_fmt, "US Treasury 10Y / Soberano"),
            ("Beta Alavancado (βL)", float(wacc.get("beta_levered", 1.10)), "0.000", "Risco sistemático sectorial"),
            ("Prémio de Risco de Mercado (ERP)", float(wacc.get("equity_risk_premium_pct", 5.0)) / 100.0, pct_fmt, "Damodaran ERP"),
            ("Prémio de Risco País (CRP)", float(wacc.get("country_risk_premium_pct", 6.5)) / 100.0, pct_fmt, f"Spread soberano {country_code}"),
            ("Custo de Capital Próprio (Ke — CAPM)", "=B10+B11*B12+B13", pct_fmt, "Fórmula CAPM: Rf + β(Rm-Rf) + CRP"),
            ("Custo da Dívida Após Imposto (Kd líq.)", "=B8*(1-B9)", pct_fmt, "Kd × (1 - T)"),
            ("Peso Capital Próprio (E / V)", float(wacc.get("equity_weight_pct", 70.0)) / 100.0, pct_fmt, "Estrutura alvo"),
            ("Peso Dívida Financeira (D / V)", "=1-B16", pct_fmt, "Complemento 100%"),
            ("WACC — Custo Médio Ponderado de Capital", "=B14*B16+B15*B17", pct_fmt, "Taxa de desconto do DCF"),
            ("Crescimento na Perpetuidade (g)", float(proj.get("perpetuity_growth_pct", 3.5)) / 100.0, pct_fmt, "Gordon Growth"),
            ("Múltiplo de Saída (EV/EBITDA)", float(proj.get("exit_ev_ebitda", 5.5)), mult_fmt, f"Referência {ex_code}"),
        ]
        for idx, (lbl, v, fmt, note) in enumerate(assump_rows, start=5):
            ws1.cell(row=idx, column=1, value=lbl).font = _FONT_BOLD if "WACC" in lbl or "CAPM" in lbl else _FONT_BODY
            c_val = ws1.cell(row=idx, column=2, value=v)
            c_val.number_format = fmt
            c_val.font = _FONT_FORMULA if isinstance(v, str) and v.startswith("=") else _FONT_BODY
            c_val.alignment = Alignment(horizontal="right")
            ws1.cell(row=idx, column=3, value="%" if fmt == pct_fmt else ("x" if fmt == mult_fmt else "Ref.")).alignment = Alignment(horizontal="right")
            ws1.cell(row=idx, column=4, value=note).font = _FONT_SUB
            for cc in range(1, 5):
                ws1.cell(row=idx, column=cc).border = _BORDER_CELL
                if idx % 2 == 1:
                    ws1.cell(row=idx, column=cc).fill = _FILL_CREAM
        _autofit(ws1)

        # ── ABA 2: Drivers Operacionais & Fintech ─────────────────────────────
        ws2 = wb.create_sheet("2 - Drivers Operacionais")
        ws2.sheet_properties.tabColor = _GOLD
        _style_banner(ws2, f"2. Drivers Operacionais, Mercado & Fintech — {company}", f"TAM / SAM / SOM & Unit Economics ({ccy})", max_col=4)
        _style_header_row(ws2, 4, ["Driver / Indicador", "Valor", "Fórmula / Critério", "Categoria"])

        drv_rows = [
            ("TAM (Mercado Endereçável Total)", float(mkt.get("tam", 0)), num_fmt, "Top-down macro", "Mercado"),
            ("SAM (Mercado Endereçável Servido)", float(mkt.get("sam", 0)), num_fmt, "Segmento elegível", "Mercado"),
            ("SOM (Mercado Alvo Obtível)", float(mkt.get("som", 0)), num_fmt, "Curto/médio prazo", "Mercado"),
            ("Quota de Mercado Estimada (Share)", f"='3 - Demonstração de Resultados'!{get_column_letter(1 + max(1, len(hist_years)))}5/B6", pct_fmt, "Receita Actual / SAM", "Mercado"),
            ("Crescimento de Mercado (CAGR)", float(mkt.get("market_cagr_pct", 12.5)) / 100.0, pct_fmt, "Ritmo anual do sector", "Mercado"),
            ("Clientes / Utilizadores Registados", float(ft.get("registered_users", 250000)), "#,##0", "Base comercial total", "Comercial"),
            ("Utilizadores Activos", float(ft.get("active_users", 155000)), "#,##0", "Activos no período", "Comercial"),
            ("MAU (Monthly Active Users)", float(ft.get("mau", 120000)), "#,##0", "Recorrência mensal", "Fintech / Digital"),
            ("DAU (Daily Active Users)", float(ft.get("dau", 41000)), "#,##0", "Engajamento diário", "Fintech / Digital"),
            ("Stickiness (DAU / MAU)", "=B13/B12", pct_fmt, "Fórmula: DAU / MAU", "Fintech / Digital"),
            ("Churn Rate Mensal", float(ft.get("churn_rate_monthly_pct", 2.4)) / 100.0, pct_fmt, "Taxa de cancelamento", "Fintech / Digital"),
            ("ARPU Mensal", float(ft.get("arpu_monthly", 1500.0)), num_fmt, "Receita Média / Utilizador", "Rentabilização"),
            ("Margem Bruta (%)", float(proj.get("gross_margin_pct", 44.0)) / 100.0, pct_fmt, "Margem contribuição", "Rentabilização"),
            ("LTV (Lifetime Value do Cliente)", "=(B16*B17)/B15", num_fmt, "ARPU × Margem Bruta / Churn", "Fintech / Digital"),
            ("CAC (Custo de Aquisição de Cliente)", float(ft.get("cac", 4800.0)), num_fmt, "Custo comercial unitário", "Fintech / Digital"),
            ("Rácio LTV / CAC", "=B18/B19", mult_fmt, "Alvo investidores >= 3.0x", "Fintech / Digital"),
            ("Nº de Agências / Pontos / Lojas", float(drivers.get("branches_count", 18)), "#,##0", "Pegada física operacional", "Operações"),
        ]
        for idx, (lbl, v, fmt, crit, cat) in enumerate(drv_rows, start=5):
            ws2.cell(row=idx, column=1, value=lbl).font = _FONT_BOLD if "LTV" in lbl or "TAM" in lbl else _FONT_BODY
            cv = ws2.cell(row=idx, column=2, value=v)
            cv.number_format = fmt
            cv.font = _FONT_FORMULA if isinstance(v, str) and v.startswith("=") else _FONT_BODY
            cv.alignment = Alignment(horizontal="right")
            ws2.cell(row=idx, column=3, value=crit).font = _FONT_SUB
            ws2.cell(row=idx, column=4, value=cat).alignment = Alignment(horizontal="right")
            for cc in range(1, 5):
                ws2.cell(row=idx, column=cc).border = _BORDER_CELL
                if idx % 2 == 1:
                    ws2.cell(row=idx, column=cc).fill = _FILL_CREAM
        _autofit(ws2)

        # ── ABA 3: Demonstração de Resultados (Histórico + Projecção) ─────────
        all_years = hist_years + proj_years
        n_cols = len(all_years) + 1
        ws3 = wb.create_sheet("3 - Demonstração de Resultados")
        ws3.sheet_properties.tabColor = _NAVY
        _style_banner(ws3, f"3. Demonstração de Resultados (Histórico + Projecções) — {company}", f"Unidade: {ccy}", max_col=n_cols)
        _style_header_row(ws3, 4, ["Rubrica DRE"] + [str(y.get("year")) for y in all_years])

        # Linhas exactas PARTE III: Receitas, (-) Custos, Lucro Bruto, (-) Opex, EBITDA, (-) D&A, EBIT, (-) Juros, EBT, (-) Impostos, Lucro Líquido
        dre_rows = [
            ("Receitas", "revenue", None),
            ("(-) Custos Directos (COGS)", "cogs", None),
            ("(=) Lucro Bruto", "gross_profit", "=B5-B6"),
            ("(-) Custos Operacionais (OPEX)", "opex", None),
            ("(=) EBITDA", "ebitda", "=B7-B8"),
            ("(-) D&A (Depreciações & Amortizações)", "depreciation", None),
            ("(=) EBIT (Resultado Operacional)", "ebit", "=B9-B10"),
            ("(-) Juros e Encargos Financeiros", "interest", None),
            ("(=) EBT (Resultado Antes de Impostos)", "ebt", "=B11-B12"),
            ("(-) Impostos sobre o Rendimento", "taxes", None),
            ("(=) Lucro Líquido", "net_income", "=B13-B14"),
            ("Margem EBITDA (%)", "ebitda_margin", "=B9/B5"),
        ]
        for r_off, (lbl, key, formula_tmpl) in enumerate(dre_rows):
            r = 5 + r_off
            is_calc = formula_tmpl is not None
            ws3.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if is_calc else _FONT_BODY
            ws3.cell(row=r, column=1).border = _BORDER_TOTAL if key == "net_income" else _BORDER_CELL
            for c_off, y in enumerate(all_years):
                col = 2 + c_off
                col_ltr = get_column_letter(col)
                if formula_tmpl:
                    val = formula_tmpl.replace("B", col_ltr)
                else:
                    val = float(y.get(key, 0.0))
                cell = ws3.cell(row=r, column=col, value=val)
                cell.number_format = pct_fmt if key == "ebitda_margin" else num_fmt
                cell.font = _FONT_FORMULA if is_calc else _FONT_BODY
                cell.border = _BORDER_TOTAL if key == "net_income" else _BORDER_CELL
                if r % 2 == 1:
                    cell.fill = _FILL_CREAM

        chart_dre = BarChart()
        chart_dre.type = "col"
        chart_dre.title = f"Evolução de Receita, EBITDA e Lucro Líquido ({ccy})"
        chart_dre.y_axis.title = ccy
        chart_dre.style = 10
        cats = Reference(ws3, min_col=2, min_row=4, max_col=n_cols)
        data_rev = Reference(ws3, min_col=1, min_row=5, max_col=n_cols)
        data_eb = Reference(ws3, min_col=1, min_row=9, max_col=n_cols)
        data_ni = Reference(ws3, min_col=1, min_row=15, max_col=n_cols)
        chart_dre.add_data(data_rev, from_rows=True, titles_from_data=True)
        chart_dre.add_data(data_eb, from_rows=True, titles_from_data=True)
        chart_dre.add_data(data_ni, from_rows=True, titles_from_data=True)
        chart_dre.set_categories(cats)
        chart_dre.width = 20
        chart_dre.height = 10
        ws3.add_chart(chart_dre, "A19")
        _autofit(ws3)

        # ── ABA 4: Balanço & Rácios (Histórico Auditado) ─────────────────────
        n_h = len(hist_years) + 1
        ws4 = wb.create_sheet("4 - Balanço")
        ws4.sheet_properties.tabColor = _NAVY
        _style_banner(ws4, f"4. Balanço Patrimonial Auditado & Rácios — {company}", f"Histórico Auditado ({ccy})", max_col=max(4, n_h))
        _style_header_row(ws4, 4, ["Rubrica Balanço / Rácio"] + [str(y.get("year")) for y in hist_years])

        bs_rows = [
            ("Caixa e Equivalentes", "cash", None, num_fmt),
            ("Clientes / Contas a Receber", "receivables", None, num_fmt),
            ("Inventários / Existências", "inventory", None, num_fmt),
            ("(=) Activo Corrente", "current_assets", "=SUM(B5:B7)", num_fmt),
            ("Activos Fixos / Imobilizado", "fixed_assets", None, num_fmt),
            ("(=) Total Activo", "total_assets", "=B8+B9", num_fmt),
            ("Passivos Correntes", "current_liabilities", None, num_fmt),
            ("Dívida Financeira Total", "debt_total", None, num_fmt),
            ("(=) Passivos Totais", "total_liabilities", None, num_fmt),
            ("(=) Capital Próprio", "equity", "=B10-B13", num_fmt),
            ("Liquidez Corrente (x)", "cr", "=B8/B11", "0.00"),
            ("Liquidez Rápida (x)", "qr", "=(B8-B7)/B11", "0.00"),
            ("Debt-to-Equity (x)", "dte", "=B12/B14", "0.00"),
            ("ROA (%)", "roa", "='3 - Demonstração de Resultados'!B15/B10", pct_fmt),
            ("ROE (%)", "roe", "='3 - Demonstração de Resultados'!B15/B14", pct_fmt),
        ]
        for off, (lbl, key, f_tmpl, fmt) in enumerate(bs_rows):
            r = 5 + off
            is_f = f_tmpl is not None
            ws4.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if is_f else _FONT_BODY
            ws4.cell(row=r, column=1).border = _BORDER_CELL
            for c_off, y in enumerate(hist_years):
                col = 2 + c_off
                col_ltr = get_column_letter(col)
                val = f_tmpl.replace("B", col_ltr) if f_tmpl else float(y.get(key, 0.0))
                cell = ws4.cell(row=r, column=col, value=val)
                cell.number_format = fmt
                cell.font = _FONT_FORMULA if is_f else _FONT_BODY
                cell.border = _BORDER_CELL
                if r % 2 == 1:
                    cell.fill = _FILL_CREAM
        _autofit(ws4)

        # ── ABA 5: Fluxo de Caixa ─────────────────────────────────────────────
        ws5 = wb.create_sheet("5 - Fluxo de Caixa")
        ws5.sheet_properties.tabColor = _GOLD
        _style_banner(ws5, f"5. Demonstração de Fluxos de Caixa & FCF — {company}", f"Histórico + Projecção ({ccy})", max_col=n_cols)
        _style_header_row(ws5, 4, ["Rubrica Fluxo de Caixa"] + [str(y.get("year")) for y in all_years])

        cf_rows = [
            ("Fluxo Operacional (FCO)", "cfo"),
            ("Fluxo de Investimento / CAPEX (FCI)", "cfi"),
            ("Fluxo de Financiamento (FCF)", "cff"),
            ("(=) Free Cash Flow (FCF / FCFF)", "fcf"),
        ]
        for off, (lbl, key) in enumerate(cf_rows):
            r = 5 + off
            ws5.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if key == "fcf" else _FONT_BODY
            ws5.cell(row=r, column=1).border = _BORDER_TOTAL if key == "fcf" else _BORDER_CELL
            for c_off, y in enumerate(all_years):
                col = 2 + c_off
                col_ltr = get_column_letter(col)
                is_proj = c_off >= len(hist_years)
                if key == "fcf":
                    val = f"={col_ltr}5+{col_ltr}6"
                elif is_proj:
                    if key == "cfo":
                        val = float(y.get("fcff", 0.0)) + float(y.get("capex", 0.0))
                    elif key == "cfi":
                        val = -float(y.get("capex", 0.0))
                    else:
                        val = -float(y.get("interest", 0.0))
                else:
                    val = float(y.get(key, 0.0))
                cell = ws5.cell(row=r, column=col, value=val)
                cell.number_format = num_fmt
                cell.font = _FONT_FORMULA if key == "fcf" else _FONT_BODY
                cell.border = _BORDER_TOTAL if key == "fcf" else _BORDER_CELL

        chart_cf = LineChart()
        chart_cf.title = f"Trajectória Free Cash Flow ({ccy})"
        chart_cf.style = 10
        chart_cf.add_data(Reference(ws5, min_col=1, min_row=8, max_col=n_cols), from_rows=True, titles_from_data=True)
        chart_cf.set_categories(Reference(ws5, min_col=2, min_row=4, max_col=n_cols))
        chart_cf.width = 20
        chart_cf.height = 9
        ws5.add_chart(chart_cf, "A11")
        _autofit(ws5)

        # ── ABA 6: DCF ────────────────────────────────────────────────────────
        ws6 = wb.create_sheet("6 - DCF")
        ws6.sheet_properties.tabColor = _NAVY
        n_p = len(proj_years) + 1
        _style_banner(ws6, f"6. Discounted Cash Flow (DCF Valuation) — {company}", f"WACC ligado à Aba 1 - Premissas | Fluxos à Aba 3 & 5 ({ccy})", max_col=max(5, n_p))
        _style_header_row(ws6, 4, ["Componente DCF"] + [str(y.get("year")) for y in proj_years])

        for idx_p, y in enumerate(proj_years):
            col = 2 + idx_p
            col_ltr = get_column_letter(col)
            ws6.cell(row=5, column=col, value=float(y.get("fcff", 0.0))).number_format = num_fmt
            ws6.cell(row=6, column=col, value=int(y.get("year_index", idx_p + 1))).number_format = "0"
            ws6.cell(row=7, column=col, value=f"=1/((1+'1 - Premissas'!$B$18)^{col_ltr}6)").number_format = "0.0000"
            ws6.cell(row=8, column=col, value=f"={col_ltr}5*{col_ltr}7").number_format = num_fmt
        ws6.cell(row=5, column=1, value="Free Cash Flow to the Firm (FCFF)").font = _FONT_BODY
        ws6.cell(row=6, column=1, value="Período de Desconto (t)").font = _FONT_SUB
        ws6.cell(row=7, column=1, value="Factor de Desconto @ WACC").font = _FONT_SUB
        ws6.cell(row=8, column=1, value="Valor Presente do FCFF (VP FCFF)").font = _FONT_BOLD

        last_p_ltr = get_column_letter(n_p)
        dcf_summary = [
            ("Soma VP dos Fluxos Projectados", f"=SUM(B8:{last_p_ltr}8)"),
            ("Valor Terminal — Gordon Growth", f"=({last_p_ltr}5*(1+'1 - Premissas'!$B$19))/('1 - Premissas'!$B$18-'1 - Premissas'!$B$19)"),
            ("VP do Valor Terminal (Gordon)", f"=B11*{last_p_ltr}7"),
            ("Enterprise Value (DCF Gordon)", "=B10+B12"),
            ("Dívida Líquida Actual (Dívida - Caixa)", float(dcf.get("net_debt", 0.0))),
            ("(=) Equity Value Implícito (DCF Gordon)", "=MAX(0,B13-B14)"),
            ("Equity Value Implícito (DCF Múltiplo Saída)", float(dcf.get("equity_value_exit", 0.0))),
            ("(=) Equity Value DCF Ponderado (Base)", "=0.5*(B15+B16)"),
        ]
        for off, (lbl, val) in enumerate(dcf_summary):
            r = 10 + off
            ws6.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if "Equity Value" in lbl or "Enterprise" in lbl else _FONT_BODY
            c = ws6.cell(row=r, column=2, value=val)
            c.number_format = num_fmt
            c.font = _FONT_FORMULA if isinstance(val, str) and val.startswith("=") else _FONT_BODY
            ws6.cell(row=r, column=1).border = _BORDER_CELL
            c.border = _BORDER_CELL
        _autofit(ws6)

        # ── ABA 7: Múltiplos, NAV & SOTP ──────────────────────────────────────
        ws7 = wb.create_sheet("7 - Múltiplos")
        ws7.sheet_properties.tabColor = _GOLD
        _style_banner(ws7, f"7. Múltiplos Comparáveis, NAV & SOTP — {company}", f"Comparáveis de Mercado ({ex_code}) & Avaliação Patrimonial / SOTP", max_col=7)
        _style_header_row(ws7, 4, ["Empresa Par Cotada", "Bolsa", "EV/EBITDA", "EV/Receita", "P/E", "PEG", "P/BV"])
        peers = mult.get("peers") or []
        for idx, p in enumerate(peers, start=5):
            ws7.cell(row=idx, column=1, value=p.get("name"))
            ws7.cell(row=idx, column=2, value=p.get("exchange"))
            ws7.cell(row=idx, column=3, value=float(p.get("ev_ebitda", 0))).number_format = mult_fmt
            ws7.cell(row=idx, column=4, value=float(p.get("ev_revenue", 0))).number_format = mult_fmt
            ws7.cell(row=idx, column=5, value=float(p.get("pe", 0))).number_format = mult_fmt
            ws7.cell(row=idx, column=6, value=float(p.get("peg", 0))).number_format = mult_fmt
            ws7.cell(row=idx, column=7, value=float(p.get("pbv", 0))).number_format = mult_fmt
        med_r = 5 + len(peers)
        ws7.cell(row=med_r, column=1, value="Mediana dos Comparáveis").font = _FONT_BOLD
        for cc in range(3, 8):
            col_l = get_column_letter(cc)
            c = ws7.cell(row=med_r, column=cc, value=f"=MEDIAN({col_l}5:{col_l}{med_r - 1})")
            c.number_format = mult_fmt
            c.font = _FONT_FORMULA
            c.border = _BORDER_TOTAL

        sum_r = med_r + 2
        _style_header_row(ws7, sum_r, ["Método de Valuation (Football Field)", "Mínimo", "Valor Base (Mid)", "Máximo", "", "", ""])
        for idx, item in enumerate(ff_items, start=sum_r + 1):
            ws7.cell(row=idx, column=1, value=item["method"]).font = _FONT_BOLD
            for j, k in enumerate(("low", "mid", "high"), start=2):
                cell = ws7.cell(row=idx, column=j, value=float(item[k]))
                cell.number_format = num_fmt
        ws7.cell(row=sum_r + len(ff_items) + 2, column=1, value="Valor Patrimonial Líquido (NAV)").font = _FONT_BOLD
        c_nav = ws7.cell(row=sum_r + len(ff_items) + 2, column=2, value=float(nav.get("net_asset_value", 0.0)))
        c_nav.number_format = num_fmt
        ws7.cell(row=sum_r + len(ff_items) + 3, column=1, value="Sum-of-the-Parts (SOTP Equity)").font = _FONT_BOLD
        c_sotp = ws7.cell(row=sum_r + len(ff_items) + 3, column=2, value=float(sotp.get("sotp_equity_value", 0.0)))
        c_sotp.number_format = num_fmt
        _autofit(ws7)

        # ── ABA 8: Sensibilidade ──────────────────────────────────────────────
        ws8 = wb.create_sheet("8 - Sensibilidade")
        ws8.sheet_properties.tabColor = _NAVY
        _style_banner(ws8, f"8. Cenários & Análise de Sensibilidade — {company}", "Optimista / Base / Pessimista & Matriz WACC × Crescimento (g)", max_col=5)
        _style_header_row(ws8, 4, ["Cenário", "Enterprise Value", "Equity Value", "Diferença vs Base", "Observação"])
        scens = dcf.get("scenarios") or {}
        base_eq = float((scens.get("base") or {}).get("equity_value", 1.0)) or 1.0
        for off, key in enumerate(("pessimistic", "base", "optimistic")):
            r = 5 + off
            sc = scens.get(key) or {}
            ws8.cell(row=r, column=1, value=sc.get("label", key.title())).font = _FONT_BOLD
            ws8.cell(row=r, column=2, value=float(sc.get("ev", 0.0))).number_format = num_fmt
            ws8.cell(row=r, column=3, value=float(sc.get("equity_value", 0.0))).number_format = num_fmt
            c_diff = ws8.cell(row=r, column=4, value=f"=(C{r}-$C$6)/$C$6")
            c_diff.number_format = pct_fmt
            c_diff.font = _FONT_FORMULA

        grid = dcf.get("sensitivity_wacc_g") or []
        if grid:
            g_cols = [k for k in grid[0].keys() if k != "wacc_pct"]
            _style_header_row(ws8, 10, ["WACC \\ Perpetuidade"] + g_cols)
            for off, row in enumerate(grid):
                r = 11 + off
                ws8.cell(row=r, column=1, value=f"{row['wacc_pct']:.2f}%").font = _FONT_BOLD
                for cc, gk in enumerate(g_cols, start=2):
                    ws8.cell(row=r, column=cc, value=float(row[gk])).number_format = num_fmt
        _autofit(ws8)

        # ── ABA 9: IPO & Use of Proceeds ──────────────────────────────────────
        ws9 = wb.create_sheet("9 - IPO")
        ws9.sheet_properties.tabColor = _GOLD
        _style_banner(ws9, f"9. Estrutura de Oferta IPO & Uso dos Recursos — {company}", f"Bolsa-Alvo: {ex_code} ({ex.get('regulator', '')})", max_col=4)
        _style_header_row(ws9, 4, ["Parâmetro da Emissão IPO", "Valor / Fórmula", "Unidade", "Critério"])

        uop = ipo.get("use_of_proceeds") or {}
        ipo_rows = [
            ("Valuation Pré-Money (Equity Value)", float(ipo.get("valuation_pre_money", 0.0)), num_fmt, "Blend DCF/Múltiplos/SOTP/NAV"),
            ("Montante Total a Captar (Primário)", "=SUM(B15:B19)", num_fmt, "Soma dos Usos dos Recursos"),
            ("(=) Valuation Pós-Money / Market Cap", "=B5+B6", num_fmt, "Pré-Money + Captação"),
            ("Nº Acções Existentes (Pré-IPO)", float(ipo.get("existing_shares", 10_000_000)), "#,##0", "Capital actual"),
            ("(=) Preço Indicativo por Acção", "=B5/B8", num_fmt, "Pré-Money / Acções actuais"),
            ("(=) Novas Acções a Emitir", "=ROUND(B6/B9,0)", "#,##0", "Montante / Preço por Acção"),
            ("(=) Total Acções Pós-IPO", "=B8+B10", "#,##0", "Acções totais admitidas"),
            ("(=) Free Float / Diluição Pós-IPO (%)", "=B10/B11", pct_fmt, f"Mínimo {ex_code}: {ex.get('free_float_min_pct', 15)}%"),
            ("11.1 Expansão Comercial & Industrial", float(uop.get("expansion_amount", 0.0)), num_fmt, "Use of Proceeds"),
            ("11.2 Tecnologia, Sistemas & Cibersegurança", float(uop.get("technology_amount", 0.0)), num_fmt, "Use of Proceeds"),
            ("11.3 Capital Circulante", float(uop.get("working_capital_amount", 0.0)), num_fmt, "Use of Proceeds"),
            ("11.4 Aquisições Estratégicas (M&A)", float(uop.get("acquisitions_amount", 0.0)), num_fmt, "Use of Proceeds"),
            ("11.5 Desendividamento", float(uop.get("debt_reduction_amount", 0.0)), num_fmt, "Use of Proceeds"),
        ]
        for idx_offset, (lbl, v, fmt, crit) in enumerate(ipo_rows):
            r = 5 + idx_offset
            if lbl.startswith("Montante Total"):
                v = "=SUM(B13:B17)"
            ws9.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if "Valuation" in lbl or "Preço" in lbl or "Free Float" in lbl else _FONT_BODY
            cv = ws9.cell(row=r, column=2, value=v)
            cv.number_format = fmt
            cv.font = _FONT_FORMULA if isinstance(v, str) and v.startswith("=") else _FONT_BODY
            ws9.cell(row=r, column=3, value="%" if fmt == pct_fmt else ("Acções" if fmt == "#,##0" else ccy)).alignment = Alignment(horizontal="right")
            ws9.cell(row=r, column=4, value=crit).font = _FONT_SUB
            for cc in range(1, 5):
                ws9.cell(row=r, column=cc).border = _BORDER_CELL
                if r >= 13:
                    ws9.cell(row=r, column=cc).fill = _FILL_GOLD_SOFT

        chart_uop = BarChart()
        chart_uop.type = "bar"
        chart_uop.title = f"Alocação dos Recursos Captados (Use of Proceeds — {ccy})"
        chart_uop.style = 10
        chart_uop.add_data(Reference(ws9, min_col=2, min_row=12, max_row=17), titles_from_data=True)
        chart_uop.set_categories(Reference(ws9, min_col=1, min_row=13, max_row=17))
        chart_uop.width = 18
        chart_uop.height = 9
        ws9.add_chart(chart_uop, "F5")
        _autofit(ws9)

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
