"""Exportador Excel Didáctico (.xlsx) para Aulas Universitárias de Finanças (PT/EN)."""

from __future__ import annotations

import io
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack


class AcademicExcelExporter:
    """Gera folha de cálculo pedagógica (.xlsx) com fórmulas vivas e guia docente opcional."""

    _NAVY = "0F2942"
    _TEAL = "0F766E"
    _ALT = "F8FAFC"
    _INPUT_BG = "FEFCE8"

    def export(self, data: ReportDataBundle) -> bytes:
        include_guide = bool(getattr(data, "include_teacher_guide", True))
        pack = build_academic_pedagogical_pack(data, include_teacher_guide=include_guide)
        is_en = pack.get("language") == "en"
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
        ws1.title = "1_Case_Inputs" if is_en else "1_Inputs_Caso"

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
        ws1["A1"] = (
            f"VIABILIZA+ ACADEMIA — UNIVERSITY TEACHING SPREADSHEET ({p.name})"
            if is_en
            else f"VIABILIZA+ ACADEMIA — CADERNO EXCEL DIDÁCTICO ({p.name})"
        )
        ws1["A1"].font = Font(name="Calibri", size=13, bold=True, color=self._NAVY)
        ws1.merge_cells("A1:D1")

        ws1.append(
            ["PARAMETER" if is_en else "PARÂMETRO", "VALUE" if is_en else "VALOR", "UNIT" if is_en else "UNIDADE", "PEDAGOGICAL NOTE" if is_en else "NOTA DIDÁCTICA"]
        )
        style_header(ws1, 2, 4)

        rows_1: list[tuple[str, Any, str, str, bool]] = [
            ("Project Name" if is_en else "Nome do Projecto", p.name, "text", "Case study entity" if is_en else "Entidade do estudo de caso", False),
            ("Country" if is_en else "País", capm["country_label"], "text", "Host jurisdiction" if is_en else "Jurisdição do projecto", False),
            ("Currency" if is_en else "Moeda", ccy, "text", "Reporting currency" if is_en else "Moeda de relato", False),
            ("WACC (Nominal Discount Rate)" if is_en else "WACC (Taxa Desconto Nominal)", round(pack["wacc_pct"] / 100.0, 6), "0.00%", "Input hurdle rate (yellow cell editable in lab)" if is_en else "Taxa mínima nominal (célula editável em aula)", True),
            ("Inflation Rate (π)" if is_en else "Taxa de Inflação (π)", round(capm["inflation_pct"] / 100.0, 6), "0.00%", "Used in Fisher parity" if is_en else "Usada na equação de Fisher", True),
            ("CAPEX Initial" if is_en else "CAPEX Inicial", round(pack["capex"] * fx, 2), "#,##0.00", "Fixed capital expenditure" if is_en else "Imobilizado inicial", True),
            ("NWC Initial (NFM0)" if is_en else "NFM Inicial (NFM0)", round(pack["nfm0"] * fx, 2), "#,##0.00", "Working capital at Year 0" if is_en else "Capital circulante no Ano 0", True),
            ("Global Outlay I0 (= CAPEX + NWC0)" if is_en else "Investimento Global I0 (= CAPEX + NFM0)", "=B8+B9", "#,##0.00", "Live Excel Sum formula" if is_en else "Fórmula Excel SSoT", False),
            ("Horizon (Years)" if is_en else "Horizonte (Anos)", pack["horizon"], "0", "Projection period" if is_en else "Horizonte de avaliação", False),
            ("Debt Ratio (%)" if is_en else "Rácio Dívida (%)", round(float(s.get("debt_ratio") or assump.get("debt_ratio") or 0.0) / 100.0, 4), "0.0%", "Leverage share" if is_en else "Alavancagem financeira", True),
            ("Corporate Tax Rate" if is_en else "Imposto Industrial / CIT", round(float(assump.get("tax_rate") or 25.0) / 100.0, 4), "0.0%", "Effective statutory tax" if is_en else "Taxa fiscal nominal", True),
            ("Economic NPV (CBA 10%)" if is_en else "VAL Económico Social (ENPV 10%)", round(float(s.get("enpv") or 0.0) * fx, 2), "#,##0.00", "Socio-economic surplus (if PPP/Public)" if is_en else "Retorno económico-social CBA", False),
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
        ws2.append(["SOVEREIGN CAPM & FISHER PARITY DERIVATION" if is_en else "DERIVAÇÃO CAPM SOBERANO & EQUAÇÃO DE FISHER", "VALUE" if is_en else "VALOR", "EXCEL FORMULA / EXPLANATION" if is_en else "FÓRMULA / EXPLICAÇÃO"])
        style_header(ws2, 1, 3, sub_fill)
        capm_rows = [
            ("Risk-Free Rate (Rf, US 10Y)" if is_en else "Taxa Sem Risco (Rf)", capm["rf_pct"] / 100.0, "0.00%", "US Treasury 10Y benchmark" if is_en else "Referência Tesouro EUA 10A"),
            ("Unlevered Asset Beta (βU)" if is_en else "Beta Desalavancado (βU)", capm["beta_unlevered"], "0.00", "Sector systematic business risk" if is_en else "Risco sistemático do sector"),
            ("Equity Risk Premium (ERP)" if is_en else "Prémio Risco Mercado (ERP)", capm["erp_pct"] / 100.0, "0.00%", "Damodaran mature equity risk premium" if is_en else "Prémio de mercado maduro (Damodaran)"),
            ("Country Risk Premium (CRP)" if is_en else "Prémio Risco País (CRP)", capm["crp_pct"] / 100.0, "0.00%", f"Sovereign spread ({capm['country_label']})" if is_en else f"Spread soberano ({capm['country_label']})"),
            ("Levered Beta (βL = βU × [1 + (1-T)×D/E])" if is_en else "Beta Alavancado (βL)", "=B3*(1+(1-'1_Case_Inputs'!B13)*('1_Case_Inputs'!B12/(1-'1_Case_Inputs'!B12)))" if is_en else "=B3*(1+(1-'1_Inputs_Caso'!B13)*('1_Inputs_Caso'!B12/(1-'1_Inputs_Caso'!B12)))", "0.00", "Hamada debt leverage adjustment" if is_en else "Ajuste de alavancagem de Hamada"),
            ("Cost of Equity Ke (USD = Rf + βL×ERP + CRP)" if is_en else "Custo Capital Próprio Ke (USD)", "=B2+B6*B4+B5", "0.00%", "Live CAPM Sovereign Formula" if is_en else "Fórmula CAPM Soberano em tempo real"),
            ("Nominal Project WACC" if is_en else "WACC Nominal do Projecto", f"='{ws1.title}'!B6", "0.00%", "Linked from Inputs sheet" if is_en else "Ligado à folha de Inputs"),
            ("Real WACC (Fisher: (1+WACC)/(1+π) - 1)" if is_en else "WACC Real de Fisher", f"=((1+B8)/(1+'{ws1.title}'!B7))-1", "0.00%", "Consistent real discount rate" if is_en else "Taxa de desconto real consistente"),
        ]
        for r_idx, (lbl, val, nfmt, note) in enumerate(capm_rows, start=2):
            ws2.append([lbl, val, note])
            c = ws2.cell(row=r_idx, column=2)
            c.number_format = nfmt
            c.font = bold_font
            for ci in range(1, 4):
                ws2.cell(row=r_idx, column=ci).border = border

        # ── Folha 3: FCFF & Prova de Actualização (1+WACC)^-t ───────────────
        ws3 = wb.create_sheet("3_FCFF_Discounting" if is_en else "3_Actualizacao_FCFF")
        ws3.append(
            ["YEAR (t)", "FCFF_t", "FACTOR (1+r)^-t", "PRESENT VALUE PV_t", "CUMULATIVE PV"]
            if is_en
            else ["ANO (t)", "FCFF_t", "FACTOR (1+r)^-t", "VALOR ACTUAL VA_t", "VA ACUMULADO"]
        )
        style_header(ws3, 1, 5)
        inp_sheet = f"'{ws1.title}'"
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
        ws3.cell(row=check_row, column=1, value="Live Excel NPV Check" if is_en else "Verificação Excel VAL (=NPV)").font = bold_font
        ws3.cell(row=check_row, column=2, value=f"=B2+NPV({inp_sheet}!$B$6,B3:B{last_sched_row})").number_format = "#,##0.00"
        ws3.cell(row=check_row + 1, column=1, value="Live Excel IRR Check" if is_en else "Verificação Excel TIR (=IRR)").font = bold_font
        ws3.cell(row=check_row + 1, column=2, value=f"=IRR(B2:B{last_sched_row})").number_format = "0.00%"

        # ── Folha 4: DSCR & Serviço da Dívida ───────────────────────────────
        ws4 = wb.create_sheet("4_DSCR_Debt" if is_en else "4_DSCR_Divida")
        ws4.append(
            ["YEAR", "REVENUE", "EBITDA", "CFADS", "PRINCIPAL", "INTEREST", "DEBT SERVICE", "DSCR (LIVE)"]
            if is_en
            else ["ANO", "RECEITA", "EBITDA", "CFADS", "AMORTIZAÇÃO", "JUROS", "SERVIÇO DÍVIDA", "DSCR (EXCEL)"]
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
        ws5 = wb.create_sheet("5_Sensitivity_Matrix" if is_en else "5_Matriz_Sensibilidade")
        ws5["A1"] = "NPV BIVARIATE STRESS GRID (WACC DELTA vs CASH FLOW SHOCK)" if is_en else "MATRIZ BIVARIADA DO VAL (CHOQUE WACC vs CHOQUE FLUXOS)"
        ws5["A1"].font = bold_font
        cf_shocks = [-0.20, -0.10, 0.0, 0.10, 0.20]
        wacc_deltas = [-0.04, -0.02, 0.0, 0.02, 0.04]
        ws5.append(["WACC \\ CF SHOCK"] + [f"{int(sh * 100):+d}%" for sh in cf_shocks])
        style_header(ws5, 2, 1 + len(cf_shocks))
        fcff_sheet = f"'{ws3.title}'"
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
        ws6 = wb.create_sheet("6_Case_Questions" if is_en else "6_Questoes_Caso")
        hdrs_6 = (
            ["NO.", "SEMINAR / EXAM QUESTION", "LEARNING OBJECTIVE"]
            if is_en
            else ["N.º", "QUESTÃO DE SEMINÁRIO / EXAME", "OBJECTIVO PEDAGÓGICO"]
        )
        if include_guide:
            hdrs_6.append("INSTRUCTOR SOLUTION KEY" if is_en else "GABARITO DO DOCENTE")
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
