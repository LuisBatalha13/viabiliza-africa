"""Exportador Excel Didáctico (.xlsx) para Aulas Universitárias de Finanças (PT/EN)."""

from __future__ import annotations

import io
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue


class AcademicExcelExporter:
    """Gera folha de cálculo pedagógica (.xlsx) com fórmulas vivas e guia docente opcional."""

    _NAVY = "0F2942"
    _TEAL = "0F766E"
    _ALT = "F8FAFC"
    _INPUT_BG = "FEFCE8"

    def export(self, data: ReportDataBundle) -> bytes:
        include_guide = bool(getattr(data, "include_teacher_guide", True))
        pack = build_academic_pedagogical_pack(data, include_teacher_guide=include_guide)
        lang = normalize_report_lang(pack.get("language") or getattr(data, "report_language", "pt"))
        capm = pack["capm_breakdown"]
        fx = float(data.exchange_rate or 1.0)
        ccy = pack["currency"]
        p = data.project
        cf = data.cash_flows or {}
        s = data.indicators_summary or {}
        assump = data.assumptions or {}

        wb = openpyxl.Workbook()
        # Remover folha padrão após criar a primeira
        ws1 = wb.active
        ws1.title = trilingue(lang, "1_Inputs_Caso", "1_Case_Inputs", "1_Données_Cas")

        hdr_fill = PatternFill("solid", fgColor=self._NAVY)
        sub_fill = PatternFill("solid", fgColor=self._TEAL)
        alt_fill = PatternFill("solid", fgColor=self._ALT)
        inp_fill = PatternFill("solid", fgColor=self._INPUT_BG)
        hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        bold_font = Font(name="Calibri", size=10, bold=True, color="0F172A")
        norm_font = Font(name="Calibri", size=10, color="1E293B")
        thin = Side(style="thin", color="CBD5E1")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        def style_header(ws, row_idx: int, max_col: int, fill=hdr_fill) -> None:
            for c in range(1, max_col + 1):
                cell = ws.cell(row=row_idx, column=c)
                cell.fill = fill
                cell.font = hdr_font
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                cell.border = border

        def autosize(ws, min_w: int = 14, max_w: int = 48) -> None:
            for col in ws.columns:
                col_letter = get_column_letter(col[0].column)
                longest = max((len(str(c.value or "")) for c in col if not str(c.value or "").startswith("=")), default=min_w)
                ws.column_dimensions[col_letter].width = max(min_w, min(max_w, longest + 4))

        # ── Folha 1: Inputs & SSoT Parameters ───────────────────────────────
        ws1["A1"] = trilingue(
            lang,
            f"VIABILIZA+ ACADEMIA — CADERNO EXCEL DIDÁCTICO ({p.name})",
            f"VIABILIZA+ ACADEMIA — UNIVERSITY TEACHING SPREADSHEET ({p.name})",
            f"VIABILIZA+ ACADEMIA — CAHIER EXCEL PÉDAGOGIQUE ({p.name})",
        )
        ws1["A1"].font = Font(name="Calibri", size=13, bold=True, color=self._NAVY)
        ws1.merge_cells("A1:D1")

        ws1.append(
            trilingue(
                lang,
                ["PARÂMETRO", "VALOR", "UNIDADE", "NOTA DIDÁCTICA"],
                ["PARAMETER", "VALUE", "UNIT", "PEDAGOGICAL NOTE"],
                ["PARAMÈTRE", "VALEUR", "UNITÉ", "NOTE PÉDAGOGIQUE"],
            )
        )
        style_header(ws1, 2, 4)

        txt_u = trilingue(lang, "texto", "text", "texte")
        rows_1: list[tuple[str, Any, str, str, bool]] = [
            (trilingue(lang, "Nome do Projecto", "Project Name", "Nom du Projet"), p.name, txt_u, trilingue(lang, "Entidade do estudo de caso", "Case study entity", "Entité de l'étude de cas"), False),
            (trilingue(lang, "País", "Country", "Pays"), capm["country_label"], txt_u, trilingue(lang, "Jurisdição do projecto", "Host jurisdiction", "Juridiction du projet"), False),
            (trilingue(lang, "Moeda", "Currency", "Devise"), ccy, txt_u, trilingue(lang, "Moeda de relato", "Reporting currency", "Devise de présentation"), False),
            (trilingue(lang, "WACC (Taxa Desconto Nominal)", "WACC (Nominal Discount Rate)", "CMPC (Taux d'Actualisation Nominal)"), round(pack["wacc_pct"] / 100.0, 6), "0.00%", trilingue(lang, "Taxa mínima nominal (célula editável em aula)", "Input hurdle rate (yellow cell editable in lab)", "Taux minimal nominal (cellule jaune éditable)"), True),
            (trilingue(lang, "Taxa de Inflação (π)", "Inflation Rate (π)", "Taux d'Inflation (π)"), round(capm["inflation_pct"] / 100.0, 6), "0.00%", trilingue(lang, "Usada na equação de Fisher", "Used in Fisher parity", "Utilisé dans l'équation de Fisher"), True),
            (trilingue(lang, "CAPEX Inicial", "CAPEX Initial", "CAPEX Initial"), round(pack["capex"] * fx, 2), "#,##0.00", trilingue(lang, "Imobilizado inicial", "Fixed capital expenditure", "Immobilisations initiales"), True),
            (trilingue(lang, "NFM Inicial (NFM0)", "NWC Initial (NWC0)", "BFR Initial (BFR0)"), round(pack["nfm0"] * fx, 2), "#,##0.00", trilingue(lang, "Capital circulante no Ano 0", "Working capital at Year 0", "Besoin en fonds de roulement An 0"), True),
            (trilingue(lang, "Investimento Global I0 (= CAPEX + NFM0)", "Global Outlay I0 (= CAPEX + NWC0)", "Investissement Global I0 (= CAPEX + BFR0)"), "=B8+B9", "#,##0.00", trilingue(lang, "Fórmula Excel SSoT", "Live Excel Sum formula", "Formule Excel dynamique SSoT"), False),
            (trilingue(lang, "Horizonte (Anos)", "Horizon (Years)", "Horizon (Ans)"), pack["horizon"], "0", trilingue(lang, "Horizonte de avaliação", "Projection period", "Horizon d'évaluation"), False),
            (trilingue(lang, "Rácio Dívida (%)", "Debt Ratio (%)", "Ratio d'Endettement (%)"), round(float(s.get("debt_ratio") or assump.get("debt_ratio") or 0.0) / 100.0, 4), "0.0%", trilingue(lang, "Alavancagem financeira", "Leverage share", "Levier financier"), True),
            (trilingue(lang, "Imposto Industrial / CIT", "Corporate Tax Rate", "Impôt sur les Sociétés (IS)"), round(float(assump.get("tax_rate") or 25.0) / 100.0, 4), "0.0%", trilingue(lang, "Taxa fiscal nominal", "Effective statutory tax", "Taux d'imposition légal"), True),
            (trilingue(lang, "VAL Económico Social (ENPV 10%)", "Economic NPV (CBA 10%)", "VAN Économique Sociale (ACA 10%)"), round(float(s.get("enpv") or 0.0) * fx, 2), "#,##0.00", trilingue(lang, "Retorno económico-social CBA", "Socio-economic surplus (if PPP/Public)", "Surplus socio-économique (si PPP/Public)"), False),
        ]
        for idx, (lbl, val, num_fmt, note, editable) in enumerate(rows_1, start=3):
            ws1.append([lbl, val, ccy if num_fmt == "#,##0.00" else num_fmt, note])
            c_val = ws1.cell(row=idx, column=2)
            c_val.number_format = num_fmt
            if editable:
                c_val.fill = inp_fill
            elif idx % 2 == 0:
                c_val.fill = alt_fill
            for col_i in range(1, 5):
                cell = ws1.cell(row=idx, column=col_i)
                cell.font = bold_font if col_i in (1, 2) else norm_font
                cell.border = border

        # ── Folha 2: CAPM Soberano & Equação de Fisher ──────────────────────
        ws2 = wb.create_sheet("2_CAPM_WACC_Fisher")
        ws2.append(
            trilingue(
                lang,
                ["DERIVAÇÃO CAPM SOBERANO & EQUAÇÃO DE FISHER", "VALOR", "FÓRMULA / EXPLICAÇÃO"],
                ["SOVEREIGN CAPM & FISHER PARITY DERIVATION", "VALUE", "EXCEL FORMULA / EXPLANATION"],
                ["DÉRIVATION MEDAF SOUVERAIN & PARITÉ DE FISHER", "VALEUR", "FORMULE EXCEL / EXPLICATION"],
            )
        )
        style_header(ws2, 1, 3, sub_fill)
        inp_sheet = f"'{ws1.title}'"
        capm_rows = [
            (trilingue(lang, "Taxa Sem Risco (Rf)", "Risk-Free Rate (Rf, US 10Y)", "Taux Sans Risque (Rf, US 10A)"), capm["rf_pct"] / 100.0, "0.00%", trilingue(lang, "Referência Tesouro EUA 10A", "US Treasury 10Y benchmark", "Référence Trésor US 10 ans")),
            (trilingue(lang, "Beta Desalavancado (βU)", "Unlevered Asset Beta (βU)", "Bêta Désendetté (βU)"), capm["beta_unlevered"], "0.00", trilingue(lang, "Risco sistemático do sector", "Sector systematic business risk", "Risque systématique sectoriel")),
            (trilingue(lang, "Prémio Risco Mercado (ERP)", "Equity Risk Premium (ERP)", "Prime de Risque Marché (ERP)"), capm["erp_pct"] / 100.0, "0.00%", trilingue(lang, "Prémio de mercado maduro (Damodaran)", "Damodaran mature equity risk premium", "Prime de marché mature (Damodaran)")),
            (trilingue(lang, "Prémio Risco País (CRP)", "Country Risk Premium (CRP)", "Prime de Risque Pays (CRP)"), capm["crp_pct"] / 100.0, "0.00%", trilingue(lang, f"Spread soberano ({capm['country_label']})", f"Sovereign spread ({capm['country_label']})", f"Spread souverain ({capm['country_label']})")),
            (trilingue(lang, "Beta Alavancado (βL)", "Levered Beta (βL = βU × [1 + (1-T)×D/E])", "Bêta Endetté (βL = βU × [1 + (1-T)×D/E])"), f"=B3*(1+(1-{inp_sheet}!B13)*({inp_sheet}!B12/(1-{inp_sheet}!B12)))", "0.00", trilingue(lang, "Ajuste de alavancagem de Hamada", "Hamada debt leverage adjustment", "Ajustement de levier financier de Hamada")),
            (trilingue(lang, "Custo Capital Próprio Ke (USD)", "Cost of Equity Ke (USD = Rf + βL×ERP + CRP)", "Coût des Fonds Propres Ke (USD)"), "=B2+B6*B4+B5", "0.00%", trilingue(lang, "Fórmula CAPM Soberano em tempo real", "Live CAPM Sovereign Formula", "Formule MEDAF Souverain dynamique")),
            (trilingue(lang, "WACC Nominal do Projecto", "Nominal Project WACC", "CMPC Nominal du Projet"), f"={inp_sheet}!B6", "0.00%", trilingue(lang, "Ligado à folha de Inputs", "Linked from Inputs sheet", "Lié à la feuille de données")),
            (trilingue(lang, "WACC Real de Fisher", "Real WACC (Fisher: (1+WACC)/(1+π) - 1)", "CMPC Réel de Fisher"), f"=((1+B8)/(1+{inp_sheet}!B7))-1", "0.00%", trilingue(lang, "Taxa de desconto real consistente", "Consistent real discount rate", "Taux d'actualisation réel cohérent")),
        ]
        for r_idx, (lbl, val, nfmt, note) in enumerate(capm_rows, start=2):
            ws2.append([lbl, val, note])
            c = ws2.cell(row=r_idx, column=2)
            c.number_format = nfmt
            c.font = bold_font
            for ci in range(1, 4):
                ws2.cell(row=r_idx, column=ci).border = border

        # ── Folha 3: FCFF & Prova de Actualização (1+WACC)^-t ───────────────
        ws3 = wb.create_sheet(trilingue(lang, "3_Actualizacao_FCFF", "3_FCFF_Discounting", "3_Actualisation_FCFF"))
        ws3.append(
            trilingue(
                lang,
                ["ANO (t)", "FCFF_t", "FACTOR (1+r)^-t", "VALOR ACTUAL VA_t", "VA ACUMULADO"],
                ["YEAR (t)", "FCFF_t", "FACTOR (1+r)^-t", "PRESENT VALUE PV_t", "CUMULATIVE PV"],
                ["ANNÉE (t)", "FCFF_t", "FACTEUR (1+r)^-t", "VALEUR ACTUELLE VA_t", "VA CUMULÉE"],
            )
        )
        style_header(ws3, 1, 5)
        sched = pack["discounting_schedule"]
        last_sched_row = 1 + len(sched)
        for idx, row in enumerate(sched, start=2):
            yr = int(row["year"])
            fcff_val = round(float(row["fcff"]) * fx, 2)
            df_formula = f"=1/((1+{inp_sheet}!$B$6)^A{idx})"
            pv_formula = f"=B{idx}*C{idx}"
            cum_formula = f"=SUM($D$2:D{idx})"
            ws3.append([yr, fcff_val, df_formula, pv_formula, cum_formula])
            ws3.cell(row=idx, column=2).number_format = "#,##0.00"
            ws3.cell(row=idx, column=3).number_format = "0.0000"
            ws3.cell(row=idx, column=4).number_format = "#,##0.00"
            ws3.cell(row=idx, column=5).number_format = "#,##0.00"
            for ci in range(1, 6):
                ws3.cell(row=idx, column=ci).border = border

        check_row = last_sched_row + 2
        ws3.cell(row=check_row, column=1, value=trilingue(lang, "Verificação Excel VAL (=NPV)", "Live Excel NPV Check", "Vérification Excel VAN (=NPV)")).font = bold_font
        ws3.cell(row=check_row, column=2, value=f"=B2+NPV({inp_sheet}!$B$6,B3:B{last_sched_row})").number_format = "#,##0.00"
        ws3.cell(row=check_row + 1, column=1, value=trilingue(lang, "Verificação Excel TIR (=IRR)", "Live Excel IRR Check", "Vérification Excel TRI (=IRR)")).font = bold_font
        ws3.cell(row=check_row + 1, column=2, value=f"=IRR(B2:B{last_sched_row})").number_format = "0.00%"

        # ── Folha 4: DSCR & Serviço da Dívida ───────────────────────────────
        ws4 = wb.create_sheet(trilingue(lang, "4_DSCR_Divida", "4_DSCR_Debt", "4_DSCR_Dette"))
        ws4.append(
            trilingue(
                lang,
                ["ANO", "RECEITA", "EBITDA", "CFADS", "AMORTIZAÇÃO", "JUROS", "SERVIÇO DÍVIDA", "DSCR (EXCEL)"],
                ["YEAR", "REVENUE", "EBITDA", "CFADS", "PRINCIPAL", "INTEREST", "DEBT SERVICE", "DSCR (LIVE)"],
                ["ANNÉE", "CHIFFRE D'AFF.", "EBITDA", "CFADS", "PRINCIPAL", "INTÉRÊTS", "SERVICE DETTE", "DSCR (EXCEL)"],
            )
        )
        style_header(ws4, 1, 8, sub_fill)
        years_cf = cf.get("years") or list(range(pack["horizon"] + 1))
        for idx, y in enumerate(years_cf):
            r_num = idx + 2
            rev_t = round(float((cf.get("revenue") or [0.0] * len(years_cf))[idx]) * fx, 2)
            eb_t = round(float((cf.get("ebitda") or [0.0] * len(years_cf))[idx]) * fx, 2)
            cfads_t = round(float((cf.get("cfads") or [0.0] * len(years_cf))[idx]) * fx, 2)
            prin_t = round(float((cf.get("debt_principal") or [0.0] * len(years_cf))[idx]) * fx, 2)
            int_t = round(float((cf.get("interest") or [0.0] * len(years_cf))[idx]) * fx, 2)
            ws4.append([int(y), rev_t, eb_t, cfads_t, prin_t, int_t, f"=E{r_num}+F{r_num}", f'=IF(G{r_num}>0,D{r_num}/G{r_num},"N/A")'])
            for ci in range(2, 8):
                ws4.cell(row=r_num, column=ci).number_format = "#,##0.00"
            ws4.cell(row=r_num, column=8).number_format = "0.00x"
            for ci in range(1, 9):
                ws4.cell(row=r_num, column=ci).border = border

        # ── Folha 5: Matriz Bivariada de Sensibilidade (WACC vs Fluxos) ──────
        ws5 = wb.create_sheet(trilingue(lang, "5_Matriz_Sensibilidade", "5_Sensitivity_Matrix", "5_Matrice_Sensibilité"))
        ws5["A1"] = trilingue(
            lang,
            "MATRIZ BIVARIADA DO VAL (CHOQUE WACC vs CHOQUE FLUXOS)",
            "NPV BIVARIATE STRESS GRID (WACC DELTA vs CASH FLOW SHOCK)",
            "MATRICE BIVARIÉE DE LA VAN (CHOC CMPC vs CHOC FLUX)",
        )
        ws5["A1"].font = bold_font
        cf_shocks = [-0.20, -0.10, 0.0, 0.10, 0.20]
        wacc_deltas = [-0.04, -0.02, 0.0, 0.02, 0.04]
        ws5.append([trilingue(lang, "WACC \\ CHOQUE FLUXO", "WACC \\ CF SHOCK", "CMPC \\ CHOC FLUX")] + [f"{int(sh * 100):+d}%" for sh in cf_shocks])
        style_header(ws5, 2, 1 + len(cf_shocks))
        for wi, dw in enumerate(wacc_deltas, start=3):
            w_eff = max(0.01, pack["wacc_pct"] / 100.0 + dw)
            row_vals: list[Any] = [w_eff]
            for sh in cf_shocks:
                npv_val = round(float(sched[0]["fcff"]) * fx + sum((float(r["fcff"]) * fx * (1.0 + sh)) / ((1.0 + w_eff) ** int(r["year"])) for r in sched if int(r["year"]) > 0), 2)
                row_vals.append(npv_val)
            ws5.append(row_vals)
            ws5.cell(row=wi, column=1).number_format = "0.00%"
            ws5.cell(row=wi, column=1).font = bold_font
            for ci in range(2, 2 + len(cf_shocks)):
                cell = ws5.cell(row=wi, column=ci)
                cell.number_format = "#,##0.00"
                cell.border = border

        # ── Folha 6: Questões de Caso de Estudo & Gabarito Condicional ──────
        ws6 = wb.create_sheet(trilingue(lang, "6_Questoes_Caso", "6_Case_Questions", "6_Questions_Cas"))
        hdrs_6 = trilingue(
            lang,
            ["N.º", "QUESTÃO DE SEMINÁRIO / EXAME", "OBJECTIVO PEDAGÓGICO"],
            ["NO.", "SEMINAR / EXAM QUESTION", "LEARNING OBJECTIVE"],
            ["N°", "QUESTION DE SÉMINAIRE / EXAMEN", "OBJECTIF PÉDAGOGIQUE"],
        )
        if include_guide:
            hdrs_6 = [*hdrs_6, trilingue(lang, "GABARITO DO DOCENTE", "INSTRUCTOR SOLUTION KEY", "CORRIGÉ ENSEIGNANT")]
        ws6.append(hdrs_6)
        style_header(ws6, 1, len(hdrs_6))
        for q_idx, q in enumerate(pack["case_study_questions"], start=2):
            row_q = [f"Q{q['num']}", q["question"], q["objective"]]
            if include_guide:
                row_q.append(q["teacher_answer"])
            ws6.append(row_q)
            for ci in range(1, len(hdrs_6) + 1):
                c = ws6.cell(row=q_idx, column=ci)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.border = border

        for ws in wb.worksheets:
            autosize(ws)

        out = io.BytesIO()
        wb.save(out)
        return out.getvalue()
