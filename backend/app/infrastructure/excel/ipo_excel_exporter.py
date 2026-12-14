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

from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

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
        lang = normalize_report_lang(language)
        wb = Workbook()
        wb.remove(wb.active)

        ccy = valuation.get("currency") or "AOA"
        ex = valuation.get("exchange") or {}
        ex_code = ex.get("code") or "BODIVA"
        company = valuation.get("company_name") or getattr(mandate, "company_name", trilingue(lang, "Empresa Emissora", "Issuing Company", "Société Émettrice"))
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

        s1_title = trilingue(lang, "1 - Premissas", "1 - Assumptions", "1 - Hypothèses")
        s2_title = trilingue(lang, "2 - Drivers Operacionais", "2 - Operating Drivers", "2 - Moteurs Opérationnels")
        s3_title = trilingue(lang, "3 - Demonstração de Resultados", "3 - Income Statement", "3 - Compte de Résultat")
        s4_title = trilingue(lang, "4 - Balanço", "4 - Balance Sheet", "4 - Bilan")
        s5_title = trilingue(lang, "5 - Fluxo de Caixa", "5 - Cash Flow", "5 - Flux de Trésorerie")
        s6_title = "6 - DCF"
        s7_title = trilingue(lang, "7 - Múltiplos", "7 - Multiples", "7 - Multiples")
        s8_title = trilingue(lang, "8 - Sensibilidade", "8 - Sensitivity", "8 - Sensibilité")
        s9_title = "9 - IPO"

        # ── ABA 1: Premissas ──────────────────────────────────────────────────
        ws1 = wb.create_sheet(s1_title)
        ws1.sheet_properties.tabColor = _NAVY
        _style_banner(
            ws1,
            trilingue(lang, f"1. Premissas Macro, CAPM & WACC — {company}", f"1. Macro, CAPM & WACC Assumptions — {company}", f"1. Hypothèses Macro, MEDAF & CMPC — {company}"),
            f"{trilingue(lang, 'Bolsa', 'Exchange', 'Bourse')}: {ex_code} | {trilingue(lang, 'Moeda', 'Currency', 'Devise')}: {ccy}",
            max_col=4,
        )
        _style_header_row(
            ws1,
            4,
            trilingue(
                lang,
                ["Parâmetro Macro / Financeiro", "Valor", "Unidade", "Observação"],
                ["Macro / Financial Parameter", "Value", "Unit", "Notes"],
                ["Paramètre Macro / Financier", "Valeur", "Unité", "Observation"],
            ),
        )

        assump_rows = [
            (trilingue(lang, "Inflação de Referência", "Benchmark Inflation", "Inflation de Référence"), float(wacc.get("inflation_pct", 10.0)) / 100.0, pct_fmt, trilingue(lang, "Banco Central / FMI", "Central Bank / IMF", "Banque Centrale / FMI")),
            (trilingue(lang, "Crescimento Real do PIB", "Real GDP Growth", "Croissance Réelle du PIB"), float(wacc.get("gdp_growth_pct", 4.2)) / 100.0, pct_fmt, trilingue(lang, "Projeção macroeconómica", "Macroeconomic forecast", "Prévision macroéconomique")),
            (trilingue(lang, "Taxa de Câmbio (Referência)", "Reference FX Rate", "Taux de Change (Référence)"), str(wacc.get("exchange_rate_label", "USD Parity")), "@", f"{trilingue(lang, 'Paridade', 'Parity', 'Parité')} {ccy}"),
            (trilingue(lang, "Taxa de Juro da Dívida (Kd bruto)", "Pre-Tax Cost of Debt (Kd)", "Coût de la Dette Brut (Kd)"), float(wacc.get("cost_of_debt_pre_tax_pct", 13.0)) / 100.0, pct_fmt, trilingue(lang, "Taxa média financiamentos", "Average debt interest rate", "Taux moyen des financements")),
            (trilingue(lang, "Taxa de Imposto Corporativo (T)", "Corporate Tax Rate (T)", "Taux d'Impôt sur les Sociétés (T)"), float(wacc.get("tax_rate_pct", 25.0)) / 100.0, pct_fmt, trilingue(lang, "Código IRPC / Imposto Industrial", "Statutory CIT rate", "Impôt sur les sociétés")),
            (trilingue(lang, "Taxa Livre de Risco (Rf)", "Risk-Free Rate (Rf)", "Taux Sans Risque (Rf)"), float(wacc.get("risk_free_rate_pct", 4.25)) / 100.0, pct_fmt, trilingue(lang, "US Treasury 10Y / Soberano", "US Treasury 10Y / Sovereign", "Trésor US 10A / Souverain")),
            (trilingue(lang, "Beta Alavancado (βL)", "Levered Beta (βL)", "Bêta Endetté (βL)"), float(wacc.get("beta_levered", 1.10)), "0.000", trilingue(lang, "Risco sistemático sectorial", "Sector systematic risk", "Risque systématique sectoriel")),
            (trilingue(lang, "Prémio de Risco de Mercado (ERP)", "Equity Risk Premium (ERP)", "Prime de Risque Marché (ERP)"), float(wacc.get("equity_risk_premium_pct", 5.0)) / 100.0, pct_fmt, "Damodaran ERP"),
            (trilingue(lang, "Prémio de Risco País (CRP)", "Country Risk Premium (CRP)", "Prime de Risque Pays (CRP)"), float(wacc.get("country_risk_premium_pct", 6.5)) / 100.0, pct_fmt, f"{trilingue(lang, 'Spread soberano', 'Sovereign spread', 'Spread souverain')} {country_code}"),
            (trilingue(lang, "Custo de Capital Próprio (Ke — CAPM)", "Cost of Equity (Ke — CAPM)", "Coût des Fonds Propres (Ke — MEDAF)"), "=B10+B11*B12+B13", pct_fmt, trilingue(lang, "Fórmula CAPM: Rf + β(Rm-Rf) + CRP", "CAPM Formula: Rf + β(Rm-Rf) + CRP", "Formule MEDAF : Rf + β(Rm-Rf) + CRP")),
            (trilingue(lang, "Custo da Dívida Após Imposto (Kd líq.)", "After-Tax Cost of Debt (Kd net)", "Coût de la Dette Après Impôt (Kd net)"), "=B8*(1-B9)", pct_fmt, "Kd × (1 - T)"),
            (trilingue(lang, "Peso Capital Próprio (E / V)", "Equity Weight (E / V)", "Poids des Fonds Propres (E / V)"), float(wacc.get("equity_weight_pct", 70.0)) / 100.0, pct_fmt, trilingue(lang, "Estrutura alvo", "Target capital structure", "Structure cible")),
            (trilingue(lang, "Peso Dívida Financeira (D / V)", "Debt Weight (D / V)", "Poids de la Dette (D / V)"), "=1-B16", pct_fmt, trilingue(lang, "Complemento 100%", "Complement to 100%", "Complément à 100%")),
            (trilingue(lang, "WACC — Custo Médio Ponderado de Capital", "WACC — Weighted Average Cost of Capital", "CMPC (WACC) — Coût Moyen Pondéré du Capital"), "=B14*B16+B15*B17", pct_fmt, trilingue(lang, "Taxa de desconto do DCF", "DCF discount rate", "Taux d'actualisation DCF")),
            (trilingue(lang, "Crescimento na Perpetuidade (g)", "Perpetuity Growth Rate (g)", "Taux de Croissance à l'Infini (g)"), float(proj.get("perpetuity_growth_pct", 3.5)) / 100.0, pct_fmt, "Gordon Growth"),
            (trilingue(lang, "Múltiplo de Saída (EV/EBITDA)", "Exit Multiple (EV/EBITDA)", "Multiple de Sortie (VE/EBITDA)"), float(proj.get("exit_ev_ebitda", 5.5)), mult_fmt, f"{trilingue(lang, 'Referência', 'Benchmark', 'Référence')} {ex_code}"),
        ]
        for idx, (lbl, v, fmt, note) in enumerate(assump_rows, start=5):
            ws1.cell(row=idx, column=1, value=lbl).font = _FONT_BOLD if ("WACC" in lbl or "CAPM" in lbl or "CMPC" in lbl or "MEDAF" in lbl) else _FONT_BODY
            c_val = ws1.cell(row=idx, column=2, value=v)
            c_val.number_format = fmt
            c_val.font = _FONT_FORMULA if isinstance(v, str) and v.startswith("=") else _FONT_BODY
            c_val.alignment = Alignment(horizontal="right")
            ws1.cell(row=idx, column=3, value="%" if fmt == pct_fmt else ("x" if fmt == mult_fmt else trilingue(lang, "Ref.", "Ref.", "Réf."))).alignment = Alignment(horizontal="right")
            ws1.cell(row=idx, column=4, value=note).font = _FONT_SUB
            for cc in range(1, 5):
                ws1.cell(row=idx, column=cc).border = _BORDER_CELL
                if idx % 2 == 1:
                    ws1.cell(row=idx, column=cc).fill = _FILL_CREAM
        _autofit(ws1)

        # ── ABA 2: Drivers Operacionais & Fintech ─────────────────────────────
        ws2 = wb.create_sheet(s2_title)
        ws2.sheet_properties.tabColor = _GOLD
        _style_banner(
            ws2,
            trilingue(lang, f"2. Drivers Operacionais, Mercado & Fintech — {company}", f"2. Operating Drivers, Market & Fintech — {company}", f"2. Moteurs Opérationnels, Marché & Fintech — {company}"),
            f"TAM / SAM / SOM & Unit Economics ({ccy})",
            max_col=4,
        )
        _style_header_row(
            ws2,
            4,
            trilingue(
                lang,
                ["Driver / Indicador", "Valor", "Fórmula / Critério", "Categoria"],
                ["Driver / Indicator", "Value", "Formula / Criterion", "Category"],
                ["Moteur / Indicateur", "Valeur", "Formule / Critère", "Catégorie"],
            ),
        )

        cat_mkt = trilingue(lang, "Mercado", "Market", "Marché")
        cat_com = trilingue(lang, "Comercial", "Commercial", "Commercial")
        cat_fin = "Fintech / Digital"
        cat_mon = trilingue(lang, "Rentabilização", "Monetization", "Monétisation")
        cat_ops = trilingue(lang, "Operações", "Operations", "Opérations")
        drv_rows = [
            (trilingue(lang, "TAM (Mercado Endereçável Total)", "TAM (Total Addressable Market)", "TAM (Marché Total Adressable)"), float(mkt.get("tam", 0)), num_fmt, trilingue(lang, "Top-down macro", "Top-down macro", "Approche top-down"), cat_mkt),
            (trilingue(lang, "SAM (Mercado Endereçável Servido)", "SAM (Serviceable Available Market)", "SAM (Marché Accessible)"), float(mkt.get("sam", 0)), num_fmt, trilingue(lang, "Segmento elegível", "Eligible segment", "Segment éligible"), cat_mkt),
            (trilingue(lang, "SOM (Mercado Alvo Obtível)", "SOM (Serviceable Obtainable Market)", "SOM (Part de Marché Cible)"), float(mkt.get("som", 0)), num_fmt, trilingue(lang, "Curto/médio prazo", "Short/medium term", "Court/moyen terme"), cat_mkt),
            (trilingue(lang, "Quota de Mercado Estimada (Share)", "Estimated Market Share", "Part de Marché Estimée"), f"='{s3_title}'!{get_column_letter(1 + max(1, len(hist_years)))}5/B6", pct_fmt, trilingue(lang, "Receita Actual / SAM", "Current Revenue / SAM", "CA Actuel / SAM"), cat_mkt),
            (trilingue(lang, "Crescimento de Mercado (CAGR)", "Market Growth (CAGR)", "Croissance du Marché (TCAC)"), float(mkt.get("market_cagr_pct", 12.5)) / 100.0, pct_fmt, trilingue(lang, "Ritmo anual do sector", "Annual sector growth", "Rythme annuel sectoriel"), cat_mkt),
            (trilingue(lang, "Clientes / Utilizadores Registados", "Registered Users / Customers", "Clients / Utilisateurs Inscrits"), float(ft.get("registered_users", 250000)), "#,##0", trilingue(lang, "Base comercial total", "Total customer base", "Base commerciale totale"), cat_com),
            (trilingue(lang, "Utilizadores Activos", "Active Users", "Utilisateurs Actifs"), float(ft.get("active_users", 155000)), "#,##0", trilingue(lang, "Activos no período", "Active in period", "Actifs sur la période"), cat_com),
            ("MAU (Monthly Active Users)", float(ft.get("mau", 120000)), "#,##0", trilingue(lang, "Recorrência mensal", "Monthly recurrence", "Récurrence mensuelle"), cat_fin),
            ("DAU (Daily Active Users)", float(ft.get("dau", 41000)), "#,##0", trilingue(lang, "Engajamento diário", "Daily engagement", "Engagement quotidien"), cat_fin),
            ("Stickiness (DAU / MAU)", "=B13/B12", pct_fmt, trilingue(lang, "Fórmula: DAU / MAU", "Formula: DAU / MAU", "Formule : DAU / MAU"), cat_fin),
            (trilingue(lang, "Churn Rate Mensal", "Monthly Churn Rate", "Taux d'Attritions Mensuel (Churn)"), float(ft.get("churn_rate_monthly_pct", 2.4)) / 100.0, pct_fmt, trilingue(lang, "Taxa de cancelamento", "Cancellation rate", "Taux de résiliation"), cat_fin),
            (trilingue(lang, "ARPU Mensal", "Monthly ARPU", "ARPU Mensuel"), float(ft.get("arpu_monthly", 1500.0)), num_fmt, trilingue(lang, "Receita Média / Utilizador", "Avg Revenue / User", "Revenu Moyen / Utilisateur"), cat_mon),
            (trilingue(lang, "Margem Bruta (%)", "Gross Margin (%)", "Marge Brute (%)"), float(proj.get("gross_margin_pct", 44.0)) / 100.0, pct_fmt, trilingue(lang, "Margem contribuição", "Contribution margin", "Marge sur coûts directs"), cat_mon),
            (trilingue(lang, "LTV (Lifetime Value do Cliente)", "Customer Lifetime Value (LTV)", "Valeur Vie Client (LTV)"), "=(B16*B17)/B15", num_fmt, trilingue(lang, "ARPU × Margem Bruta / Churn", "ARPU × Gross Margin / Churn", "ARPU × Marge Brute / Churn"), cat_fin),
            (trilingue(lang, "CAC (Custo de Aquisição de Cliente)", "Customer Acquisition Cost (CAC)", "Coût d'Acquisition Client (CAC)"), float(ft.get("cac", 4800.0)), num_fmt, trilingue(lang, "Custo comercial unitário", "Unit acquisition cost", "Coût d'acquisition unitaire"), cat_fin),
            (trilingue(lang, "Rácio LTV / CAC", "LTV / CAC Ratio", "Ratio LTV / CAC"), "=B18/B19", mult_fmt, trilingue(lang, "Alvo investidores >= 3.0x", "Investor target >= 3.0x", "Cible investisseurs >= 3,0x"), cat_fin),
            (trilingue(lang, "Nº de Agências / Pontos / Lojas", "Branches / Stores Count", "Nombre d'Agences / Points de Vente"), float(drivers.get("branches_count", 18)), "#,##0", trilingue(lang, "Pegada física operacional", "Physical footprint", "Implantation physique"), cat_ops),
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
        ws3 = wb.create_sheet(s3_title)
        ws3.sheet_properties.tabColor = _NAVY
        _style_banner(
            ws3,
            trilingue(lang, f"3. Demonstração de Resultados (Histórico + Projecções) — {company}", f"3. Income Statement (Historical + Forecast) — {company}", f"3. Compte de Résultat (Historique + Prévisions) — {company}"),
            f"{trilingue(lang, 'Unidade', 'Unit', 'Unité')}: {ccy}",
            max_col=n_cols,
        )
        _style_header_row(ws3, 4, [trilingue(lang, "Rubrica DRE", "P&L Line Item", "Poste du Compte de Résultat")] + [str(y.get("year")) for y in all_years])

        # Linhas exactas PARTE III: Receitas, (-) Custos, Lucro Bruto, (-) Opex, EBITDA, (-) D&A, EBIT, (-) Juros, EBT, (-) Impostos, Lucro Líquido
        dre_rows = [
            (trilingue(lang, "Receitas", "Revenue", "Chiffre d'affaires"), "revenue", None),
            (trilingue(lang, "(-) Custos Directos (COGS)", "(-) Direct Costs (COGS)", "(-) Coûts Directs (COGS)"), "cogs", None),
            (trilingue(lang, "(=) Lucro Bruto", "(=) Gross Profit", "(=) Marge Brute"), "gross_profit", "=B5-B6"),
            (trilingue(lang, "(-) Custos Operacionais (OPEX)", "(-) Operating Expenses (OPEX)", "(-) Charges d'Exploitation (OPEX)"), "opex", None),
            ("(=) EBITDA", "ebitda", "=B7-B8"),
            (trilingue(lang, "(-) D&A (Depreciações & Amortizações)", "(-) D&A (Depreciation & Amortization)", "(-) Dotations aux Amortissements (D&A)"), "depreciation", None),
            (trilingue(lang, "(=) EBIT (Resultado Operacional)", "(=) EBIT (Operating Profit)", "(=) EBIT (Résultat d'Exploitation)"), "ebit", "=B9-B10"),
            (trilingue(lang, "(-) Juros e Encargos Financeiros", "(-) Interest & Financial Charges", "(-) Charges Financières / Intérêts"), "interest", None),
            (trilingue(lang, "(=) EBT (Resultado Antes de Impostos)", "(=) EBT (Earnings Before Tax)", "(=) Résultat Avant Impôts (EBT)"), "ebt", "=B11-B12"),
            (trilingue(lang, "(-) Impostos sobre o Rendimento", "(-) Corporate Income Tax", "(-) Impôt sur les Sociétés"), "taxes", None),
            (trilingue(lang, "(=) Lucro Líquido", "(=) Net Income", "(=) Résultat Net"), "net_income", "=B13-B14"),
            (trilingue(lang, "Margem EBITDA (%)", "EBITDA Margin (%)", "Marge EBITDA (%)"), "ebitda_margin", "=B9/B5"),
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
        chart_dre.title = trilingue(lang, f"Evolução de Receita, EBITDA e Lucro Líquido ({ccy})", f"Revenue, EBITDA & Net Income Trajectory ({ccy})", f"Évolution du Chiffre d'Affaires, EBITDA et Résultat Net ({ccy})")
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
        ws4 = wb.create_sheet(s4_title)
        ws4.sheet_properties.tabColor = _NAVY
        _style_banner(
            ws4,
            trilingue(lang, f"4. Balanço Patrimonial Auditado & Rácios — {company}", f"4. Audited Balance Sheet & Ratios — {company}", f"4. Bilan Audité & Ratios — {company}"),
            f"{trilingue(lang, 'Histórico Auditado', 'Audited Historical', 'Historique Audité')} ({ccy})",
            max_col=max(4, n_h),
        )
        _style_header_row(ws4, 4, [trilingue(lang, "Rubrica Balanço / Rácio", "Balance Sheet / Ratio Item", "Poste du Bilan / Ratio")] + [str(y.get("year")) for y in hist_years])

        bs_rows = [
            (trilingue(lang, "Caixa e Equivalentes", "Cash & Equivalents", "Trésorerie et Équivalents"), "cash", None, num_fmt),
            (trilingue(lang, "Clientes / Contas a Receber", "Accounts Receivable", "Clients et Comptes Rattachés"), "receivables", None, num_fmt),
            (trilingue(lang, "Inventários / Existências", "Inventory", "Stocks"), "inventory", None, num_fmt),
            (trilingue(lang, "(=) Activo Corrente", "(=) Current Assets", "(=) Actif Circulant"), "current_assets", "=SUM(B5:B7)", num_fmt),
            (trilingue(lang, "Activos Fixos / Imobilizado", "Fixed Assets", "Actifs Immobilisés"), "fixed_assets", None, num_fmt),
            (trilingue(lang, "(=) Total Activo", "(=) Total Assets", "(=) Total Actif"), "total_assets", "=B8+B9", num_fmt),
            (trilingue(lang, "Passivos Correntes", "Current Liabilities", "Passifs Circulants"), "current_liabilities", None, num_fmt),
            (trilingue(lang, "Dívida Financeira Total", "Total Financial Debt", "Dette Financière Totale"), "debt_total", None, num_fmt),
            (trilingue(lang, "(=) Passivos Totais", "(=) Total Liabilities", "(=) Total Passif"), "total_liabilities", None, num_fmt),
            (trilingue(lang, "(=) Capital Próprio", "(=) Total Equity", "(=) Capitaux Propres"), "equity", "=B10-B13", num_fmt),
            (trilingue(lang, "Liquidez Corrente (x)", "Current Ratio (x)", "Liquidité Générale (x)"), "cr", "=B8/B11", "0.00"),
            (trilingue(lang, "Liquidez Rápida (x)", "Quick Ratio (x)", "Liquidité Réduite (x)"), "qr", "=(B8-B7)/B11", "0.00"),
            ("Debt-to-Equity (x)", "dte", "=B12/B14", "0.00"),
            ("ROA (%)", "roa", f"='{s3_title}'!B15/B10", pct_fmt),
            ("ROE (%)", "roe", f"='{s3_title}'!B15/B14", pct_fmt),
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
        ws5 = wb.create_sheet(s5_title)
        ws5.sheet_properties.tabColor = _GOLD
        _style_banner(
            ws5,
            trilingue(lang, f"5. Demonstração de Fluxos de Caixa & FCF — {company}", f"5. Cash Flow Statement & FCF — {company}", f"5. Tableau des Flux de Trésorerie & FCF — {company}"),
            f"{trilingue(lang, 'Histórico + Projecção', 'Historical + Forecast', 'Historique + Prévisions')} ({ccy})",
            max_col=n_cols,
        )
        _style_header_row(ws5, 4, [trilingue(lang, "Rubrica Fluxo de Caixa", "Cash Flow Line Item", "Poste de Trésorerie")] + [str(y.get("year")) for y in all_years])

        cf_rows = [
            (trilingue(lang, "Fluxo Operacional (FCO)", "Operating Cash Flow (CFO)", "Flux Opérationnel (CFO)"), "cfo"),
            (trilingue(lang, "Fluxo de Investimento / CAPEX (FCI)", "Investing Cash Flow / CAPEX (CFI)", "Flux d'Investissement / CAPEX (CFI)"), "cfi"),
            (trilingue(lang, "Fluxo de Financiamento (FCF)", "Financing Cash Flow (CFF)", "Flux de Financement (CFF)"), "cff"),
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
        chart_cf.title = trilingue(lang, f"Trajectória Free Cash Flow ({ccy})", f"Free Cash Flow Trajectory ({ccy})", f"Trajectoire du Free Cash Flow ({ccy})")
        chart_cf.style = 10
        chart_cf.add_data(Reference(ws5, min_col=1, min_row=8, max_col=n_cols), from_rows=True, titles_from_data=True)
        chart_cf.set_categories(Reference(ws5, min_col=2, min_row=4, max_col=n_cols))
        chart_cf.width = 20
        chart_cf.height = 9
        ws5.add_chart(chart_cf, "A11")
        _autofit(ws5)

        # ── ABA 6: DCF ────────────────────────────────────────────────────────
        ws6 = wb.create_sheet(s6_title)
        ws6.sheet_properties.tabColor = _NAVY
        n_p = len(proj_years) + 1
        _style_banner(
            ws6,
            trilingue(lang, f"6. Discounted Cash Flow (DCF Valuation) — {company}", f"6. Discounted Cash Flow (DCF Valuation) — {company}", f"6. Évaluation par Flux Actualisés (DCF) — {company}"),
            trilingue(lang, f"WACC ligado à Aba {s1_title} | Fluxos à Aba {s3_title} & {s5_title} ({ccy})", f"WACC linked to {s1_title} | Flows from {s3_title} & {s5_title} ({ccy})", f"CMPC lié à {s1_title} | Flux liés à {s3_title} & {s5_title} ({ccy})"),
            max_col=max(5, n_p),
        )
        _style_header_row(ws6, 4, [trilingue(lang, "Componente DCF", "DCF Component", "Composante DCF")] + [str(y.get("year")) for y in proj_years])

        for idx_p, y in enumerate(proj_years):
            col = 2 + idx_p
            col_ltr = get_column_letter(col)
            ws6.cell(row=5, column=col, value=float(y.get("fcff", 0.0))).number_format = num_fmt
            ws6.cell(row=6, column=col, value=int(y.get("year_index", idx_p + 1))).number_format = "0"
            ws6.cell(row=7, column=col, value=f"=1/((1+'{s1_title}'!$B$18)^{col_ltr}6)").number_format = "0.0000"
            ws6.cell(row=8, column=col, value=f"={col_ltr}5*{col_ltr}7").number_format = num_fmt
        ws6.cell(row=5, column=1, value="Free Cash Flow to the Firm (FCFF)").font = _FONT_BODY
        ws6.cell(row=6, column=1, value=trilingue(lang, "Período de Desconto (t)", "Discount Period (t)", "Période d'Actualisation (t)")).font = _FONT_SUB
        ws6.cell(row=7, column=1, value=trilingue(lang, "Factor de Desconto @ WACC", "Discount Factor @ WACC", "Facteur d'Actualisation @ CMPC")).font = _FONT_SUB
        ws6.cell(row=8, column=1, value=trilingue(lang, "Valor Presente do FCFF (VP FCFF)", "Present Value of FCFF (PV FCFF)", "Valeur Actuelle du FCFF (VA FCFF)")).font = _FONT_BOLD

        last_p_ltr = get_column_letter(n_p)
        dcf_summary = [
            (trilingue(lang, "Soma VP dos Fluxos Projectados", "Sum of PV of Projected FCFF", "Somme des VA des Flux Projetés"), f"=SUM(B8:{last_p_ltr}8)"),
            (trilingue(lang, "Valor Terminal — Gordon Growth", "Terminal Value — Gordon Growth", "Valeur Terminale — Gordon-Shapiro"), f"=({last_p_ltr}5*(1+'{s1_title}'!$B$19))/('{s1_title}'!$B$18-'{s1_title}'!$B$19)"),
            (trilingue(lang, "VP do Valor Terminal (Gordon)", "PV of Terminal Value (Gordon)", "VA de la Valeur Terminale (Gordon)"), f"=B11*{last_p_ltr}7"),
            ("Enterprise Value (DCF Gordon)", "=B10+B12"),
            (trilingue(lang, "Dívida Líquida Actual (Dívida - Caixa)", "Current Net Debt (Debt - Cash)", "Dette Nette Actuelle (Dette - Trésorerie)"), float(dcf.get("net_debt", 0.0))),
            (trilingue(lang, "(=) Equity Value Implícito (DCF Gordon)", "(=) Implied Equity Value (DCF Gordon)", "(=) Valeur des Fonds Propres Implicite (DCF Gordon)"), "=MAX(0,B13-B14)"),
            (trilingue(lang, "Equity Value Implícito (DCF Múltiplo Saída)", "Implied Equity Value (Exit Multiple DCF)", "Valeur des Fonds Propres Implicite (Multiple de Sortie)"), float(dcf.get("equity_value_exit", 0.0))),
            (trilingue(lang, "(=) Equity Value DCF Ponderado (Base)", "(=) Blended DCF Equity Value (Base)", "(=) Valeur des Fonds Propres DCF Pondérée (Base)"), "=0.5*(B15+B16)"),
        ]
        for off, (lbl, val) in enumerate(dcf_summary):
            r = 10 + off
            ws6.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if ("Equity" in lbl or "Enterprise" in lbl or "Fonds Propres" in lbl) else _FONT_BODY
            c = ws6.cell(row=r, column=2, value=val)
            c.number_format = num_fmt
            c.font = _FONT_FORMULA if isinstance(val, str) and val.startswith("=") else _FONT_BODY
            ws6.cell(row=r, column=1).border = _BORDER_CELL
            c.border = _BORDER_CELL
        _autofit(ws6)

        # ── ABA 7: Múltiplos, NAV & SOTP ──────────────────────────────────────
        ws7 = wb.create_sheet(s7_title)
        ws7.sheet_properties.tabColor = _GOLD
        _style_banner(
            ws7,
            trilingue(lang, f"7. Múltiplos Comparáveis, NAV & SOTP — {company}", f"7. Comparable Multiples, NAV & SOTP — {company}", f"7. Multiples Comparables, ANR & SOTP — {company}"),
            trilingue(lang, f"Comparáveis de Mercado ({ex_code}) & Avaliação Patrimonial / SOTP", f"Market Peers ({ex_code}) & Asset / SOTP Valuation", f"Sociétés Comparables ({ex_code}) & Évaluation ANR / SOTP"),
            max_col=7,
        )
        _style_header_row(
            ws7,
            4,
            [
                trilingue(lang, "Empresa Par Cotada", "Listed Peer Company", "Société Comparable Cotée"),
                trilingue(lang, "Bolsa", "Exchange", "Bourse"),
                "EV/EBITDA",
                trilingue(lang, "EV/Receita", "EV/Revenue", "VE/CA"),
                "P/E",
                "PEG",
                "P/BV",
            ],
        )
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
        ws7.cell(row=med_r, column=1, value=trilingue(lang, "Mediana dos Comparáveis", "Peers Median", "Médiane des Comparables")).font = _FONT_BOLD
        for cc in range(3, 8):
            col_l = get_column_letter(cc)
            c = ws7.cell(row=med_r, column=cc, value=f"=MEDIAN({col_l}5:{col_l}{med_r - 1})")
            c.number_format = mult_fmt
            c.font = _FONT_FORMULA
            c.border = _BORDER_TOTAL

        sum_r = med_r + 2
        _style_header_row(
            ws7,
            sum_r,
            [
                trilingue(lang, "Método de Valuation (Football Field)", "Valuation Method (Football Field)", "Méthode d'Évaluation (Football Field)"),
                trilingue(lang, "Mínimo", "Low", "Minimum"),
                trilingue(lang, "Valor Base (Mid)", "Mid Value", "Valeur Médiane (Base)"),
                trilingue(lang, "Máximo", "High", "Maximum"),
                "",
                "",
                "",
            ],
        )
        for idx, item in enumerate(ff_items, start=sum_r + 1):
            ws7.cell(row=idx, column=1, value=item["method"]).font = _FONT_BOLD
            for j, k in enumerate(("low", "mid", "high"), start=2):
                cell = ws7.cell(row=idx, column=j, value=float(item[k]))
                cell.number_format = num_fmt
        ws7.cell(row=sum_r + len(ff_items) + 2, column=1, value=trilingue(lang, "Valor Patrimonial Líquido (NAV)", "Net Asset Value (NAV)", "Actif Net Réévalué (ANR / NAV)")).font = _FONT_BOLD
        c_nav = ws7.cell(row=sum_r + len(ff_items) + 2, column=2, value=float(nav.get("net_asset_value", 0.0)))
        c_nav.number_format = num_fmt
        ws7.cell(row=sum_r + len(ff_items) + 3, column=1, value="Sum-of-the-Parts (SOTP Equity)").font = _FONT_BOLD
        c_sotp = ws7.cell(row=sum_r + len(ff_items) + 3, column=2, value=float(sotp.get("sotp_equity_value", 0.0)))
        c_sotp.number_format = num_fmt
        _autofit(ws7)

        # ── ABA 8: Sensibilidade ──────────────────────────────────────────────
        ws8 = wb.create_sheet(s8_title)
        ws8.sheet_properties.tabColor = _NAVY
        _style_banner(
            ws8,
            trilingue(lang, f"8. Cenários & Análise de Sensibilidade — {company}", f"8. Scenarios & Sensitivity Analysis — {company}", f"8. Scénarios & Analyse de Sensibilité — {company}"),
            trilingue(lang, "Optimista / Base / Pessimista & Matriz WACC × Crescimento (g)", "Optimistic / Base / Pessimistic & WACC × Growth (g) Matrix", "Optimiste / Base / Pessimiste & Matrice CMPC × Croissance (g)"),
            max_col=5,
        )
        _style_header_row(
            ws8,
            4,
            trilingue(
                lang,
                ["Cenário", "Enterprise Value", "Equity Value", "Diferença vs Base", "Observação"],
                ["Scenario", "Enterprise Value", "Equity Value", "Diff vs Base", "Notes"],
                ["Scénario", "Enterprise Value", "Equity Value", "Écart vs Base", "Observation"],
            ),
        )
        scens = dcf.get("scenarios") or {}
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
            _style_header_row(ws8, 10, [trilingue(lang, "WACC \\ Perpetuidade", "WACC \\ Perpetuity", "CMPC \\ Perpétuité")] + g_cols)
            for off, row in enumerate(grid):
                r = 11 + off
                ws8.cell(row=r, column=1, value=f"{row['wacc_pct']:.2f}%").font = _FONT_BOLD
                for cc, gk in enumerate(g_cols, start=2):
                    ws8.cell(row=r, column=cc, value=float(row[gk])).number_format = num_fmt
        _autofit(ws8)

        # ── ABA 9: IPO & Use of Proceeds ──────────────────────────────────────
        ws9 = wb.create_sheet(s9_title)
        ws9.sheet_properties.tabColor = _GOLD
        _style_banner(
            ws9,
            trilingue(lang, f"9. Estrutura de Oferta IPO & Uso dos Recursos — {company}", f"9. IPO Offer Structure & Use of Proceeds — {company}", f"9. Structure de l'Offre IPO & Utilisation des Fonds — {company}"),
            f"{trilingue(lang, 'Bolsa-Alvo', 'Target Exchange', 'Bourse Cible')}: {ex_code} ({ex.get('regulator', '')})",
            max_col=4,
        )
        _style_header_row(
            ws9,
            4,
            trilingue(
                lang,
                ["Parâmetro da Emissão IPO", "Valor / Fórmula", "Unidade", "Critério"],
                ["IPO Issue Parameter", "Value / Formula", "Unit", "Criterion"],
                ["Paramètre de l'Émission IPO", "Valeur / Formule", "Unité", "Critère"],
            ),
        )

        uop = ipo.get("use_of_proceeds") or {}
        uop_lbl = "Use of Proceeds"
        min_lbl = trilingue(lang, "Mínimo", "Minimum", "Minimum")
        ipo_rows = [
            (trilingue(lang, "Valuation Pré-Money (Equity Value)", "Pre-Money Valuation (Equity Value)", "Valorisation Pré-Money (Fonds Propres)"), float(ipo.get("valuation_pre_money", 0.0)), num_fmt, "Blend DCF/Múltiplos/SOTP/NAV"),
            (trilingue(lang, "Montante Total a Captar (Primário)", "Total Primary Capital Raise", "Montant Total à Lever (Primaire)"), "=SUM(B13:B17)", num_fmt, trilingue(lang, "Soma dos Usos dos Recursos", "Sum of Uses of Proceeds", "Somme des Emplois des Fonds")),
            (trilingue(lang, "(=) Valuation Pós-Money / Market Cap", "(=) Post-Money Valuation / Market Cap", "(=) Valorisation Post-Money / Cap. Boursière"), "=B5+B6", num_fmt, trilingue(lang, "Pré-Money + Captação", "Pre-Money + Raise", "Pré-Money + Levée")),
            (trilingue(lang, "Nº Acções Existentes (Pré-IPO)", "Existing Shares (Pre-IPO)", "Nb d'Actions Existantes (Pré-IPO)"), float(ipo.get("existing_shares", 10_000_000)), "#,##0", trilingue(lang, "Capital actual", "Current share capital", "Capital actuel")),
            (trilingue(lang, "(=) Preço Indicativo por Acção", "(=) Indicative Share Price", "(=) Prix Indicatif par Action"), "=B5/B8", num_fmt, trilingue(lang, "Pré-Money / Acções actuais", "Pre-Money / Existing shares", "Pré-Money / Actions actuelles")),
            (trilingue(lang, "(=) Novas Acções a Emitir", "(=) New Shares Issued", "(=) Actions Nouvelles à Émettre"), "=ROUND(B6/B9,0)", "#,##0", trilingue(lang, "Montante / Preço por Acção", "Proceeds / Share Price", "Montant / Prix par Action")),
            (trilingue(lang, "(=) Total Acções Pós-IPO", "(=) Total Post-IPO Shares", "(=) Total Actions Post-IPO"), "=B8+B10", "#,##0", trilingue(lang, "Acções totais admitidas", "Total admitted shares", "Total des actions admises")),
            (trilingue(lang, "(=) Free Float / Diluição Pós-IPO (%)", "(=) Post-IPO Free Float / Dilution (%)", "(=) Flottant / Dilution Post-IPO (%)"), "=B10/B11", pct_fmt, f"{min_lbl} {ex_code}: {ex.get('free_float_min_pct', 15)}%"),
            (trilingue(lang, "11.1 Expansão Comercial & Industrial", "11.1 Commercial & Industrial Expansion", "11.1 Expansion Commerciale & Industrielle"), float(uop.get("expansion_amount", 0.0)), num_fmt, uop_lbl),
            (trilingue(lang, "11.2 Tecnologia, Sistemas & Cibersegurança", "11.2 Technology, Systems & Cybersecurity", "11.2 Technologie, Systèmes & Cybersécurité"), float(uop.get("technology_amount", 0.0)), num_fmt, uop_lbl),
            (trilingue(lang, "11.3 Capital Circulante", "11.3 Working Capital", "11.3 Fonds de Roulement"), float(uop.get("working_capital_amount", 0.0)), num_fmt, uop_lbl),
            (trilingue(lang, "11.4 Aquisições Estratégicas (M&A)", "11.4 Strategic Acquisitions (M&A)", "11.4 Acquisitions Stratégiques (M&A)"), float(uop.get("acquisitions_amount", 0.0)), num_fmt, uop_lbl),
            (trilingue(lang, "11.5 Desendividamento", "11.5 Debt Reduction", "11.5 Désendettement"), float(uop.get("debt_reduction_amount", 0.0)), num_fmt, uop_lbl),
        ]
        shares_unit = trilingue(lang, "Acções", "Shares", "Actions")
        for idx_offset, (lbl, v, fmt, crit) in enumerate(ipo_rows):
            r = 5 + idx_offset
            ws9.cell(row=r, column=1, value=lbl).font = _FONT_BOLD if idx_offset in (0, 2, 4, 7) else _FONT_BODY
            cv = ws9.cell(row=r, column=2, value=v)
            cv.number_format = fmt
            cv.font = _FONT_FORMULA if isinstance(v, str) and v.startswith("=") else _FONT_BODY
            ws9.cell(row=r, column=3, value="%" if fmt == pct_fmt else (shares_unit if fmt == "#,##0" else ccy)).alignment = Alignment(horizontal="right")
            ws9.cell(row=r, column=4, value=crit).font = _FONT_SUB
            for cc in range(1, 5):
                ws9.cell(row=r, column=cc).border = _BORDER_CELL
                if r >= 13:
                    ws9.cell(row=r, column=cc).fill = _FILL_GOLD_SOFT

        chart_uop = BarChart()
        chart_uop.type = "bar"
        chart_uop.title = trilingue(lang, f"Alocação dos Recursos Captados (Use of Proceeds — {ccy})", f"Use of Proceeds Allocation ({ccy})", f"Affectation des Produits de l'IPO ({ccy})")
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
