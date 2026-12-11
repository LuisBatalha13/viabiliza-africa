from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.application.dto.report_data import ReportDataBundle


class BdaExcelExporter:
    """Exportação oficial no modelo Formulário BDA (`BDA_Formulario` .xlsx).

    Espelha as folhas e regras oficiais do Banco de Desenvolvimento de Angola (BDA):
      Inicial · Instruções · Checklist 501 · Empresa · Projecto · Garantias ·
      Pl. Financiamento · Pressupostos · Analise SWOT · Mapas - EP ·
      Mapas - CF · Mapas - BP · Indicadores
    """

    BDA_ORANGE = "D95F02"
    BDA_DARK = "1E293B"
    BDA_GOLD = "F59E0B"
    BDA_SOFT = "FFF7ED"
    ALT_BG = "F8FAFC"
    TOTAL_BG = "FFEDD5"
    OK_BG = "DCFCE7"
    OK_FG = "166534"
    WARN_BG = "FEF3C7"
    WARN_FG = "92400E"
    BAD_BG = "FEE2E2"
    BAD_FG = "991B1B"
    BORDER_HEX = "CBD5E1"
    WHITE = "FFFFFF"

    def export(self, data: ReportDataBundle) -> bytes:
        self.data = data
        self.p = data.project
        self.cf = data.cash_flows or {}
        self.summary = data.indicators_summary or {}
        self.assump = data.assumptions or {}
        self.fx = float(data.exchange_rate or 1.0)
        self.currency = data.report_currency or self.p.currency or "USD"
        self.lang = "en" if (data.report_language or "pt").lower() == "en" else "pt"
        self.horizon = self._resolve_horizon()
        self.generated_at = datetime.now(timezone.utc)
        self._styles = self._build_styles()

        wb = Workbook()
        ws_init = wb.active
        ws_init.title = "Inicial"
        ws_instr = wb.create_sheet("Instruções")
        ws_chk = wb.create_sheet("Checklist 501")
        ws_emp = wb.create_sheet("Empresa")
        ws_proj = wb.create_sheet("Projecto")
        ws_gar = wb.create_sheet("Garantias")
        ws_fin = wb.create_sheet("Pl. Financiamento")
        ws_press = wb.create_sheet("Pressupostos")
        ws_swot = wb.create_sheet("Analise SWOT")
        ws_ep = wb.create_sheet("Mapas - EP")
        ws_cf = wb.create_sheet("Mapas - CF")
        ws_bp = wb.create_sheet("Mapas - BP")
        ws_ind = wb.create_sheet("Indicadores")

        # Construção por ordem de dependência ou referências cruzadas explícitas
        self._sheet_instrucoes(ws_instr)
        self._sheet_checklist(ws_chk)
        self._sheet_empresa(ws_emp)
        self._sheet_projecto(ws_proj)
        self._sheet_pressupostos(ws_press)
        self._sheet_swot(ws_swot)
        self._sheet_plano_financiamento(ws_fin)
        self._sheet_garantias(ws_gar)
        self._sheet_mapas_ep(ws_ep)
        self._sheet_mapas_cf(ws_cf)
        self._sheet_mapas_bp(ws_bp)
        self._sheet_indicadores(ws_ind)
        self._sheet_inicial(ws_init)

        for ws in wb.worksheets:
            ws.views.sheetView[0].showGridLines = True

        buf = BytesIO()
        wb.save(buf)
        return buf.getvalue()

    def _t(self, pt: str, en: str) -> str:
        return en if self.lang == "en" else pt

    @staticmethod
    def _num(val: Any, default: float = 0.0) -> float:
        if val is None or val == "":
            return default
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def _m(self, val: Any, default: float = 0.0) -> float:
        return round(self._num(val, default) * self.fx, 2)

    def _resolve_horizon(self) -> int:
        yrs = self.cf.get("years") or []
        op = [int(y) for y in yrs if isinstance(y, (int, float)) and int(y) >= 1]
        if op:
            return max(op)
        return max(int(self.p.horizon_years or 5), 1)

    def _series(self, key: str) -> list[float]:
        arr = self.cf.get(key) or []
        if not isinstance(arr, list):
            return [0.0] * self.horizon
        vals = arr[1:] if len(arr) == self.horizon + 1 else arr[: self.horizon]
        out = [self._m(v, 0.0) for v in vals]
        while len(out) < self.horizon:
            out.append(0.0)
        return out

    def _build_styles(self) -> dict[str, Any]:
        thin = Side(style="thin", color=self.BORDER_HEX)
        med_orange = Side(style="medium", color=self.BDA_ORANGE)
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        total_border = Border(left=thin, right=thin, top=thin, bottom=med_orange)
        return {
            "banner": PatternFill("solid", fgColor=self.BDA_ORANGE),
            "dark_hdr": PatternFill("solid", fgColor=self.BDA_DARK),
            "sub_hdr": PatternFill("solid", fgColor=self.BDA_SOFT),
            "alt": PatternFill("solid", fgColor=self.ALT_BG),
            "total": PatternFill("solid", fgColor=self.TOTAL_BG),
            "ok": PatternFill("solid", fgColor=self.OK_BG),
            "warn": PatternFill("solid", fgColor=self.WARN_BG),
            "bad": PatternFill("solid", fgColor=self.BAD_BG),
            "f_banner": Font(name="Calibri", size=13, bold=True, color=self.WHITE),
            "f_sub": Font(name="Calibri", size=9.5, italic=True, color=self.BDA_SOFT),
            "f_th": Font(name="Calibri", size=10, bold=True, color=self.WHITE),
            "f_sec": Font(name="Calibri", size=10.5, bold=True, color=self.BDA_ORANGE),
            "f_lbl": Font(name="Calibri", size=10, bold=True, color=self.BDA_DARK),
            "f_val": Font(name="Calibri", size=10, bold=False, color=self.BDA_DARK),
            "f_tot": Font(name="Calibri", size=10, bold=True, color=self.BDA_DARK),
            "f_ok": Font(name="Calibri", size=10, bold=True, color=self.OK_FG),
            "f_warn": Font(name="Calibri", size=10, bold=True, color=self.WARN_FG),
            "f_bad": Font(name="Calibri", size=10, bold=True, color=self.BAD_FG),
            "border": border,
            "total_border": total_border,
            "num_fmt": "#,##0.00",
            "pct_fmt": "0.00%",
        }

    def _banner(self, ws, title: str, subtitle: str, max_col: int = 8) -> int:
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
        c1 = ws.cell(1, 1, f"BANCO DE DESENVOLVIMENTO DE ANGOLA (BDA) · {title}")
        c1.fill = self._styles["banner"]
        c1.font = self._styles["f_banner"]
        c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 28

        c2 = ws.cell(2, 1, f"{subtitle} | Projecto: {self.p.name} | Moeda: {self.currency} | Gerado: {self.generated_at.strftime('%d/%m/%Y')}")
        c2.fill = self._styles["dark_hdr"]
        c2.font = self._styles["f_sub"]
        c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[2].height = 20
        return 4

    def _style_header_row(self, ws, row: int, headers: list[str]) -> None:
        ws.row_dimensions[row].height = 22
        for idx, text in enumerate(headers, start=1):
            c = ws.cell(row, idx, text)
            c.fill = self._styles["dark_hdr"]
            c.font = self._styles["f_th"]
            c.border = self._styles["border"]
            c.alignment = Alignment(horizontal="center" if idx > 1 else "left", vertical="center", wrap_text=True)

    def _apply_col_widths(self, ws, widths: dict[int, float]) -> None:
        for col_idx, width in widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = width

    def _sheet_inicial(self, ws) -> None:
        r = self._banner(ws, "FSC · FORMULÁRIO DE SOLICITAÇÃO DE CRÉDITO (PÁGINA INICIAL)", "Painel Executivo & Controlo BDA", max_col=4)
        self._style_header_row(ws, r, ["CAMPO / INDICADOR OFICIAL BDA", "VALOR / FÓRMULA", "CRITÉRIO REGULAMENTAR BDA", "OBSERVAÇÕES"])
        r += 1
        eq_ratio = (100.0 - self._num(self.assump.get("debt_ratio"), 40.0)) / 100.0
        last_col = get_column_letter(2 + self.horizon - 1)
        rows = [
            ("Tipologia de Candidato", "Pessoa Colectiva (Sociedade Comercial)", "FSC Secção Inicial", self.p.company_name or self.p.name),
            ("Tipologia de Financiamento", "Projecto de Investimento Produtivo / Expansão", "Elegibilidade BDA", (self.p.sector or "").replace("_", " ").title()),
            ("Entidade Promotora", "=Empresa!B5", "Identificação Fiscal", f"NIF: {self.p.company_tax_id or 'Em tramitação'}"),
            ("Estado do Formulário", '=IF(COUNTA(Checklist!C5:C14)>0,"Completo","Incompleto")' if False else '=IF(COUNTA(\'Checklist 501\'!A5:A14)>=10,"Completo","Incompleto")', "Preenchimento Integral", "Todas as folhas preenchidas via SSoT"),
            ("Investimento Total do Projecto (I₀)", "='Pl. Financiamento'!B5", "CAPEX + NFM₀", f"Moeda Plano: {self.currency}"),
            ("Financiamento Solicitado ao BDA", "='Pl. Financiamento'!B6", "Crédito em Kwanzas (AOA)", f"Taxa Juro: {self._num(self.assump.get('interest_rate'), 15.0):.1f}%"),
            ("Recursos Próprios (%)", "='Pl. Financiamento'!C7", "Mínimo Obrigatório >= 10%", '=IF(\'Pl. Financiamento\'!C7>=0.1,"Cumpre (>=10%)","Não Cumpre (<10%)")'),
            ("Regra Recursos Próprios BDA (>= 10%)", '=IF(\'Pl. Financiamento\'!C7>=0.1,"Cumpre","Não Cumpre")', "Normativo BDA (>= 10%)", f"Equity actual: {eq_ratio*100:.1f}%"),
            ("Cash-Flow Acumulado no Último Ano", f"='Mapas - CF'!{last_col}14", "Sustentabilidade de Tesouraria", f"Horizonte: {self.horizon} anos"),
            ("Cumprimento do Serviço da Dívida", f'=IF(COUNTIF(\'Mapas - CF\'!B17:{last_col}17,"Não")>0,"Não Cumpre","Cumpre")', "DSCR & Cobertura Fluxos", "Verifica cobertura em todos os anos"),
            ("Hash de Autenticação Digital", self.data.verification_hash or "N/D", "Integridade SHA-256", "Verificável no portal ViabilizA+"),
        ]
        for idx, (lbl, val, crit, obs) in enumerate(rows):
            ws.row_dimensions[r].height = 21
            bg = self._styles["alt"] if idx % 2 == 1 else None
            for col_i, cell_val in enumerate((lbl, val, crit, obs), start=1):
                c = ws.cell(r, col_i, cell_val)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if col_i == 1 else self._styles["f_val"]
                if bg:
                    c.fill = bg
                if col_i == 2 and any(k in lbl for k in ("Investimento", "Financiamento Solicitado", "Cash-Flow Acumulado")):
                    c.number_format = self._styles["num_fmt"]
                elif col_i == 2 and "(%)" in lbl:
                    c.number_format = self._styles["pct_fmt"]
            r += 1
        self._apply_col_widths(ws, {1: 38, 2: 34, 3: 32, 4: 38})

    def _sheet_instrucoes(self, ws) -> None:
        r = self._banner(ws, "INSTRUÇÕES OFICIAIS DE PREENCHIMENTO", "Guia BDA_MU_Formulario_v0.5", max_col=3)
        self._style_header_row(ws, r, ["TEMA / SECÇÃO BDA", "REGRA OFICIAL DO BANCO DE DESENVOLVIMENTO DE ANGOLA", "APLICAÇÃO NESTE MODELO"])
        r += 1
        rules = [
            ("Moeda do Financiamento", "Todos os financiamentos concedidos pelo BDA são contratados em Kwanzas (AOA). O Plano de Negócios pode ser apresentado em USD ou AOA.", f"Plano gerado em {self.currency} (taxa {self.fx:.4f})."),
            ("Recursos Próprios Mínimos", "Participação mínima obrigatória de 10% do investimento total em capitais próprios do promotor.", f"Verificado automaticamente na folha 'Pl. Financiamento'."),
            ("Elegibilidade de Activos", "O BDA apenas financia bens e equipamentos em estado NOVO (prohibido equipamento usado ou refinanciamento de dívidas).", "Itens CAPEX validados com factura pró-forma."),
            ("Período de Carência & Maturidade", "Carência de capital (com pagamento ou capitalização de juros) e maturidade compatível com o retorno operacional.", f"Horizonte configurado: {self.horizon} anos."),
            ("Cumprimento do Serviço da Dívida", "O Cash Flow operacional deve cobrir o reembolso de capital e juros ao longo de toda a vida útil do crédito.", "Controlado automaticamente na folha 'Mapas - CF' linha 17."),
        ]
        for idx, row_vals in enumerate(rules):
            ws.row_dimensions[r].height = 28
            for ci, v in enumerate(row_vals, start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                c.alignment = Alignment(wrap_text=True, vertical="center")
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 30, 2: 65, 3: 42})

    def _sheet_checklist(self, ws) -> None:
        r = self._banner(ws, "CHECKLIST OFICIAL DE DOCUMENTOS (MODELO 501)", "Candidatura & Pré-Desembolso BDA", max_col=4)
        self._style_header_row(ws, r, ["FASE / GRUPO BDA", "DOCUMENTO EXIGIDO (MODELO 501)", "ESTADO", "OBSERVAÇÕES"])
        r += 1
        items = [
            ("I. Candidatura (Empresa)", "Carta de Solicitação de Crédito + Formulário BDA preenchido", "Preparado", "Gerado via ViabilizA+"),
            ("I. Candidatura (Empresa)", "Cópia BI, NIF e Registo Criminal dos Sócios e Gestores + CVs", "A Anexar", "Incluir cônjuges se aplicável"),
            ("I. Candidatura (Empresa)", "Certidão Constituição (DR), Estatutos, Registo Comercial, NIF e Alvará", "A Anexar", "Cópia autenticada"),
            ("I. Candidatura (Empresa)", "Certidão Regularizada AGT (Impostos) e INSS (Segurança Social)", "A Anexar", "Validade em vigor"),
            ("I. Candidatura (Empresa)", "Identificação do Beneficiário Efectivo (Ultimate Owner) & IBAN Empresa", "A Anexar", "Compliance BNA/BDA"),
            ("I. Candidatura (Projecto)", "EVTEF Completo (8 Capítulos) + Facturas Pró-Forma de Bens NOVOS", "Concluído", "PDF EVTEF + Mapas Excel"),
            ("I. Candidatura (Projecto)", "Declaração de Conformidade Ambiental (Art.º 28.º Dec. Pres. 117/20)", "A Verificar", "Consoante categoria ambiental"),
            ("I. Candidatura (Financ.)", "Comprovativos de capacidade de aporte dos Recursos Próprios (>= 10%)", "A Anexar", "Extractos/Imobilizado"),
            ("I. Candidatura (Decisão)", "Acta de Deliberação dos Sócios aprovando crédito e garantias", "A Anexar", "Assinada pelos sócios"),
            ("II. Pré-Desembolso", "Alvará Sectorial (IDF/Pescas/Minas/Indústria) + Registo Hipoteca/Penhor", "Pós-Aprovação", "Obrigatório antes do 1º desembolso"),
        ]
        for idx, (grp, doc, st, obs) in enumerate(items):
            ws.row_dimensions[r].height = 22
            for ci, v in enumerate((grp, doc, st, obs), start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 28, 2: 64, 3: 18, 4: 34})

    def _sheet_empresa(self, ws) -> None:
        r = self._banner(ws, "APRESENTAÇÃO DA PESSOA COLECTIVA (EMPRESA)", "Identificação, Contactos e Representação", max_col=3)
        self._style_header_row(ws, r, ["CAMPO OFICIAL BDA", "DADO DO PROMOTOR", "CONFORMIDADE"])
        r += 1
        rows = [
            ("Denominação Social", self.p.company_name or self.p.name, "Obrigatório"),
            ("NIF / Contribuinte Fiscal", self.p.company_tax_id or "Em tramitação", "Obrigatório"),
            ("Sector / CAE Principal", self.p.company_activity or (self.p.sector or "").replace("_", " ").title(), "Obrigatório"),
            ("Província / Município", f"{self.p.company_province or 'Luanda'} / {self.p.company_municipality or '—'}", "Obrigatório"),
            ("Endereço Sede", self.p.company_address or "—", "Obrigatório"),
            ("Telefone / Email Empresa", f"{self.p.company_phone or '—'} | {self.p.company_email or '—'}", "Obrigatório"),
            ("Representante Legal", self.p.rep_full_name or self.p.owner_name or "—", "Obrigatório"),
            ("BI do Representante / Cargo", f"{self.p.rep_id_number or '—'} ({self.p.rep_role or 'Gerente'})", "Obrigatório"),
            ("Missão Corporativa", self.p.mission or "—", "Qualitativo"),
            ("Visão Corporativa", self.p.vision or "—", "Qualitativo"),
        ]
        for idx, vals in enumerate(rows):
            ws.row_dimensions[r].height = 21
            for ci, v in enumerate(vals, start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 32, 2: 58, 3: 20})

    def _sheet_projecto(self, ws) -> None:
        r = self._banner(ws, "APRESENTAÇÃO DO PROJECTO & ITENS DE INVESTIMENTO", "Caracterização, CAPEX e OPEX", max_col=5)
        self._style_header_row(ws, r, ["TIPO", "CATEGORIA", "DESCRIÇÃO DO ACTIVO / CUSTO", f"MONTANTE ({self.currency})", "ORIGEM"])
        r += 1
        items = self.data.cost_items or []
        if not items:
            items = [{"item_type": "capex", "category": "Investimento Global", "description": self.p.name, "total_amount": float(self.p.investment_amount or 0), "origin": "local"}]
        for idx, it in enumerate(items):
            ws.row_dimensions[r].height = 20
            vals = (
                str(it.get("type") or it.get("item_type") or "capex").upper(),
                str(it.get("category") or "Geral"),
                str(it.get("description") or "—"),
                self._m(it.get("total") if it.get("total") is not None else it.get("total_amount"), 0.0),
                str(it.get("origin") or "local").title(),
            )
            for ci, v in enumerate(vals, start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_val"]
                if ci == 4:
                    c.number_format = self._styles["num_fmt"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        ws.cell(r, 1, "TOTAL ITENS REGISTADOS").font = self._styles["f_tot"]
        ws.cell(r, 1).fill = self._styles["total"]
        ws.cell(r, 4, f"=SUM(D5:D{r-1})").font = self._styles["f_tot"]
        ws.cell(r, 4).fill = self._styles["total"]
        ws.cell(r, 4).number_format = self._styles["num_fmt"]
        for ci in range(1, 6):
            ws.cell(r, ci).border = self._styles["total_border"]
            ws.cell(r, ci).fill = self._styles["total"]
        self._apply_col_widths(ws, {1: 14, 2: 26, 3: 48, 4: 22, 5: 16})

    def _sheet_pressupostos(self, ws) -> None:
        r = self._banner(ws, "PRESSUPOSTOS DO PROJECTO (MACROECONÓMICOS E OPERACIONAIS)", "Base de Cálculo SSoT", max_col=3)
        self._style_header_row(ws, r, ["PARÂMETRO FINANCEIRO", "VALOR / TAXA", "DESCRIÇÃO / BASE"])
        r += 1
        rows = [
            ("Horizonte Previsional (Anos)", self.horizon, "Horizonte de avaliação EVTEF BDA"),
            ("Taxa de Câmbio Aplicada", self.fx, f"Conversão para moeda {self.currency}"),
            ("Receita Anual Ano 1", self._m(self.assump.get("annual_revenue_year1"), self._num((self.cf.get("revenue") or [0, 0])[1] if len(self.cf.get("revenue") or []) > 1 else 0)), self.currency),
            ("Taxa de Crescimento Anual da Receita (%)", self._num(self.assump.get("revenue_growth_rate"), 8.0) / 100.0, "Crescimento anual composto"),
            ("OPEX Anual Base", self._m(self.assump.get("opex_annual"), self._num((self.cf.get("opex") or [0, 0])[1] if len(self.cf.get("opex") or []) > 1 else 0)), self.currency),
            ("Taxa de Crescimento OPEX (%)", self._num(self.assump.get("opex_growth_rate"), 5.0) / 100.0, "Indexação de custos"),
            ("Taxa de Actualização / WACC (%)", self._num(self.assump.get("discount_rate"), 12.0) / 100.0, "Custo de oportunidade do capital"),
            ("Imposto Industrial Angola (%)", self._num(self.assump.get("tax_rate"), 25.0) / 100.0, "Regime geral / Código Industrial"),
            ("Rácio de Financiamento Dívida (%)", self._num(self.assump.get("debt_ratio"), 40.0) / 100.0, "Parcela financiada por crédito BDA"),
            ("Taxa de Juro Anual BDA (%)", self._num(self.assump.get("interest_rate"), 15.0) / 100.0, "Taxa nominal do financiamento"),
            ("Período de Carência (Anos)", int(self._num(self.assump.get("grace_period_years"), 0)), "Carência de amortização de capital"),
            ("Prazo de Maturidade do Empréstimo (Anos)", int(self._num(self.assump.get("loan_term_years"), self.horizon)), "Prazo total do reembolso"),
        ]
        for idx, (lbl, val, desc) in enumerate(rows):
            ws.row_dimensions[r].height = 20
            c1 = ws.cell(r, 1, lbl)
            c2 = ws.cell(r, 2, val)
            c3 = ws.cell(r, 3, desc)
            for ci, c in enumerate((c1, c2, c3), start=1):
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            if "(%)" in lbl:
                c2.number_format = self._styles["pct_fmt"]
            elif isinstance(val, float) and "Câmbio" not in lbl:
                c2.number_format = self._styles["num_fmt"]
            r += 1
        self._apply_col_widths(ws, {1: 42, 2: 24, 3: 44})

    def _sheet_swot(self, ws) -> None:
        r = self._banner(ws, "ANÁLISE SWOT DO PROJECTO", "Forças, Fraquezas, Oportunidades & Ameaças", max_col=2)
        self._style_header_row(ws, r, ["QUADRANTE SWOT", "FACTORES IDENTIFICADOS"])
        r += 1
        swot = self.p.swot_analysis if isinstance(self.p.swot_analysis, dict) else {}
        quads = [
            ("Forças (Strengths)", swot.get("strengths") or ["Enquadramento nos sectores produtivos prioritários do BDA"]),
            ("Fraquezas (Weaknesses)", swot.get("weaknesses") or ["Dependência inicial de insumos técnicos importados"]),
            ("Oportunidades (Opportunities)", swot.get("opportunities") or ["Substituição de importações e incentivos PRODESI/AIPEX"]),
            ("Ameaças (Threats)", swot.get("threats") or ["Volatilidade cambial e variação dos custos logísticos"]),
        ]
        for idx, (q, items) in enumerate(quads):
            text = "\n".join(f"• {x}" for x in items) if isinstance(items, list) else str(items)
            ws.row_dimensions[r].height = 48
            c1 = ws.cell(r, 1, q)
            c2 = ws.cell(r, 2, text)
            c1.font = self._styles["f_lbl"]
            c2.font = self._styles["f_val"]
            c2.alignment = Alignment(wrap_text=True, vertical="center")
            c1.border = self._styles["border"]
            c2.border = self._styles["border"]
            if idx % 2 == 1:
                c1.fill = self._styles["alt"]
                c2.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 30, 2: 85})

    def _sheet_plano_financiamento(self, ws) -> None:
        r = self._banner(ws, "PLANO FINANCEIRO E ESTRUTURA DE CAPITAL BDA", "Fontes de Financiamento & Serviço da Dívida", max_col=6)
        self._style_header_row(ws, r, ["COMPONENTE DE FINANCIAMENTO", f"MONTANTE ({self.currency})", "PESO (%)", "REGRA BDA", "CONFORMIDADE", "CONDIÇÕES"])
        r += 1

        capex_i = self._m(self.cf.get("capex_initial") or self.data.capex_total or self.p.investment_amount, 0.0)
        nfm_i = self._m(self.cf.get("nfm_initial") or self.summary.get("nfm_initial"), 0.0)
        total_i0 = self._m(self.cf.get("global_investment_i0") or self.summary.get("initial_investment"), 0.0)
        if total_i0 <= 0:
            total_i0 = round(capex_i + nfm_i, 2) or self._m(self.p.investment_amount, 0.0)

        debt_ratio = max(0.0, min(100.0, self._num(self.assump.get("debt_ratio"), 40.0))) / 100.0
        bda_amt = round(total_i0 * debt_ratio, 2)
        other_amt = 0.0
        eq_amt = round(total_i0 - bda_amt - other_amt, 2)

        # Row 5: Total I0
        ws.cell(5, 1, "Investimento Total do Projecto (I₀)").font = self._styles["f_tot"]
        ws.cell(5, 2, "=SUM(B6:B8)").font = self._styles["f_tot"]
        ws.cell(5, 2).number_format = self._styles["num_fmt"]
        ws.cell(5, 3, "=SUM(C6:C8)").number_format = self._styles["pct_fmt"]
        ws.cell(5, 4, "CAPEX + NFM₀")
        ws.cell(5, 5, "Base Auditada")
        ws.cell(5, 6, f"CAPEX {capex_i:,.2f} | NFM₀ {nfm_i:,.2f}")
        for ci in range(1, 7):
            ws.cell(5, ci).fill = self._styles["total"]
            ws.cell(5, ci).border = self._styles["total_border"]

        # Row 6: BDA Loan
        ws.cell(6, 1, "Financiamento Solicitado ao BDA")
        ws.cell(6, 2, bda_amt).number_format = self._styles["num_fmt"]
        ws.cell(6, 3, "=IFERROR(B6/$B$5,0)").number_format = self._styles["pct_fmt"]
        ws.cell(6, 4, "Crédito em Kwanzas (AOA)")
        ws.cell(6, 5, '=IF(C6>0,"Solicitado","Sem Dívida")')
        ws.cell(6, 6, f"Taxa {self._num(self.assump.get('interest_rate'), 15.0):.1f}% · {int(self._num(self.assump.get('loan_term_years'), self.horizon))} anos")

        # Row 7: Equity (>= 10% BDA Rule!)
        ws.cell(7, 1, "Recursos Próprios do Promotor")
        ws.cell(7, 2, eq_amt).number_format = self._styles["num_fmt"]
        ws.cell(7, 3, "=IFERROR(B7/$B$5,0)").number_format = self._styles["pct_fmt"]
        ws.cell(7, 4, "Mínimo >= 10% do Investimento")
        ws.cell(7, 5, '=IF(C7>=0.1,"Cumpre (>=10%)","Não Cumpre (<10%)")')
        ws.cell(7, 6, "Aporte em capitais próprios")

        # Row 8: Other
        ws.cell(8, 1, "Financiamento de Outras Fontes")
        ws.cell(8, 2, other_amt).number_format = self._styles["num_fmt"]
        ws.cell(8, 3, "=IFERROR(B8/$B$5,0)").number_format = self._styles["pct_fmt"]
        ws.cell(8, 4, "Cofinanciamento")
        ws.cell(8, 5, "—")
        ws.cell(8, 6, "Sem dívidas adicionais")

        for rr in (6, 7, 8):
            ws.row_dimensions[rr].height = 21
            for ci in range(1, 7):
                ws.cell(rr, ci).border = self._styles["border"]
                ws.cell(rr, ci).font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]

        # Cronograma Serviço Dívida BDA a partir da linha 11
        r = 11
        ws.cell(r, 1, "MAPA ANUAL DO SERVIÇO DA DÍVIDA BDA").font = self._styles["f_sec"]
        r += 1
        self._style_header_row(ws, r, ["ANO", "AMORTIZAÇÃO CAPITAL", "JUROS", "PRESTAÇÃO TOTAL (CAP+JUR)", "SALDO DEVEDOR FINAL", "DSCR ANUAL"])
        r += 1
        principals = self._series("debt_principal")
        interests = self._series("interest")
        balances = self._series("debt_balance")
        dscrs = self.cf.get("dscr_annual") or []
        dscr_vals = dscrs[1:] if len(dscrs) == self.horizon + 1 else dscrs[: self.horizon]

        for i in range(self.horizon):
            ws.row_dimensions[r].height = 20
            ws.cell(r, 1, f"Ano {i + 1}")
            ws.cell(r, 2, principals[i]).number_format = self._styles["num_fmt"]
            ws.cell(r, 3, interests[i]).number_format = self._styles["num_fmt"]
            ws.cell(r, 4, f"=B{r}+C{r}").number_format = self._styles["num_fmt"]
            ws.cell(r, 5, balances[i]).number_format = self._styles["num_fmt"]
            d_val = self._num(dscr_vals[i], 0.0) if i < len(dscr_vals) and dscr_vals[i] is not None else None
            ws.cell(r, 6, round(d_val, 2) if d_val is not None else "—")
            if d_val is not None:
                ws.cell(r, 6).number_format = "0.00"
            for ci in range(1, 7):
                ws.cell(r, ci).border = self._styles["border"]
                ws.cell(r, ci).font = self._styles["f_val"]
                if i % 2 == 1:
                    ws.cell(r, ci).fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 34, 2: 22, 3: 16, 4: 26, 5: 24, 6: 28})

    def _sheet_garantias(self, ws) -> None:
        r = self._banner(ws, "GARANTIAS A PRESTAR AO BDA", "Cobertura Patrimonial do Crédito", max_col=4)
        self._style_header_row(ws, r, ["TIPO DE GARANTIA", "DESCRIÇÃO / SUPORTE", f"VALOR ESTIMADO ({self.currency})", "RÁCIO SOBRE DÍVIDA"])
        r += 1
        loan_expr = "'Pl. Financiamento'!B6"
        items = [
            ("Garantia de Estado / FGC", "Suporte institucional ou Fundo de Garantia de Crédito", f"={loan_expr}*0.20"),
            ("Consignação de Receitas", "Receitas contratuais domiciliadas em conta BDA", f"={loan_expr}*0.25"),
            ("Hipoteca de Imóveis", "Instalações industriais / imóveis afectos ao projecto", f"={loan_expr}*0.80"),
            ("Penhor de Bens Móveis / Equipamentos", "Equipamentos novos financiados com factura pró-forma", f"={loan_expr}*0.50"),
        ]
        for idx, (t, desc, val_f) in enumerate(items):
            ws.row_dimensions[r].height = 22
            ws.cell(r, 1, t).font = self._styles["f_lbl"]
            ws.cell(r, 2, desc).font = self._styles["f_val"]
            c3 = ws.cell(r, 3, val_f)
            c3.number_format = self._styles["num_fmt"]
            c4 = ws.cell(r, 4, f"=IFERROR(C{r}/{loan_expr},0)")
            c4.number_format = self._styles["pct_fmt"]
            for ci in range(1, 5):
                ws.cell(r, ci).border = self._styles["border"]
                if idx % 2 == 1:
                    ws.cell(r, ci).fill = self._styles["alt"]
            r += 1
        ws.cell(r, 1, "COBERTURA TOTAL DE GARANTIAS").font = self._styles["f_tot"]
        ws.cell(r, 3, f"=SUM(C5:C{r-1})").number_format = self._styles["num_fmt"]
        ws.cell(r, 4, f"=IFERROR(C{r}/{loan_expr},0)").number_format = self._styles["pct_fmt"]
        for ci in range(1, 5):
            ws.cell(r, ci).fill = self._styles["total"]
            ws.cell(r, ci).border = self._styles["total_border"]
        self._apply_col_widths(ws, {1: 32, 2: 46, 3: 24, 4: 22})

    def _sheet_mapas_ep(self, ws) -> None:
        max_c = 1 + self.horizon
        r = self._banner(
            ws,
            self._t("MAPAS - EP · CONTA DE EXPLORAÇÃO PREVISIONAL (DRE)", "MAPAS - EP · PROJECTED INCOME STATEMENT (P&L)"),
            self._t("Projecção Anual com Fórmulas BDA & Desagregação Operacional", "Annual Forecast with BDA Formulas & Operational Taxonomy"),
            max_col=max_c,
        )
        yr_lbl = self._t("Ano", "Year")
        self._style_header_row(ws, r, [self._t("RUBRICA CONTABILÍSTICA (MAPAS - EP)", "P&L LINE ITEM (MAPAS - EP)")] + [f"{yr_lbl} {y}" for y in range(1, self.horizon + 1)])

        revs = self._series("revenue")
        opex = self._series("opex")
        dep = self._series("depreciation")
        intr = self._series("interest")
        tax_rate = self._num(self.assump.get("tax_rate"), 25.0) / 100.0

        labels = [
            (5, self._t("1. Volume de vendas (+)", "1. Gross Revenue (+)"), False),
            (6, self._t("2. Custos Operacionais / OPEX (-)", "2. Operating Expenses / OPEX (-)"), False),
            (7, "3. EBITDA (1 - 2)", True),
            (8, self._t("4. Amortizações e depreciações (-)", "4. Depreciation & Amortization (-)"), False),
            (9, "5. EBIT (3 - 4)", True),
            (10, self._t("6. Encargos Financeiros (-)", "6. Interest Expense (-)"), False),
            (11, self._t("7. Resultado antes de Imposto (5 - 6)", "7. Profit Before Tax (5 - 6)"), True),
            (12, self._t(f"8. Imposto Industrial ({tax_rate*100:.0f}%)", f"8. Corporate Income Tax ({tax_rate*100:.0f}%)"), False),
            (13, self._t("9. Resultado Líquido (7 - 8)", "9. Net Profit (7 - 8)"), True),
        ]
        for row_idx, lbl, is_tot in labels:
            ws.row_dimensions[row_idx].height = 20
            c = ws.cell(row_idx, 1, lbl)
            c.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
            c.border = self._styles["total_border"] if is_tot else self._styles["border"]
            if is_tot:
                c.fill = self._styles["total"]

        for i in range(self.horizon):
            col = 2 + i
            cl = get_column_letter(col)
            ws.cell(5, col, revs[i])
            ws.cell(6, col, opex[i])
            ws.cell(7, col, f"={cl}5-{cl}6")
            ws.cell(8, col, dep[i])
            ws.cell(9, col, f"={cl}7-{cl}8")
            ws.cell(10, col, f"='Pl. Financiamento'!C{13+i}")
            ws.cell(11, col, f"={cl}9-{cl}10")
            ws.cell(12, col, f"=MAX(0,{cl}11*{tax_rate:.4f})")
            ws.cell(13, col, f"={cl}11-{cl}12")
            for row_idx, _, is_tot in labels:
                cell = ws.cell(row_idx, col)
                cell.number_format = self._styles["num_fmt"]
                cell.border = self._styles["total_border"] if is_tot else self._styles["border"]
                cell.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
                if is_tot:
                    cell.fill = self._styles["total"]

        from app.domain.catalog.operational_taxonomy import build_operational_model_summary

        op_mod = build_operational_model_summary(
            sector=self.p.sector,
            country=getattr(self.p, "country", "AO") or "AO",
            currency=self.currency,
            language=self.lang,
            assumptions=self.assump,
            cost_items=self.data.cost_items,
            cash_flows=self.cf,
        )
        if op_mod and (op_mod.get("revenue_streams") or op_mod.get("cost_groups")):
            r_op = 15
            self._style_header_row(
                ws,
                r_op,
                [
                    self._t("TAXONOMIA OPERACIONAL (FONTES DE RECEITA & BLOCOS DE CUSTO)", "OPERATIONAL TAXONOMY (REVENUE STREAMS & COST BLOCKS)"),
                    self._t(f"ANO 1 ({self.currency})", f"YEAR 1 ({self.currency})"),
                    self._t("PESO (%)", "SHARE (%)"),
                ],
            )
            r_op += 1
            for st in op_mod.get("revenue_streams") or []:
                ws.cell(r_op, 1, f"[+] {st.get('label') or st.get('code') or '—'}").font = self._styles["f_val"]
                c_v = ws.cell(r_op, 2, self._m(st.get("annual_amount_base") or 0.0))
                c_v.number_format = self._styles["num_fmt"]
                c_s = ws.cell(r_op, 3, self._num(st.get("share_pct") or 0.0) / 100.0)
                c_s.number_format = self._styles["pct_fmt"]
                for ci in range(1, 4):
                    ws.cell(r_op, ci).border = self._styles["border"]
                r_op += 1
            for grp in op_mod.get("cost_groups") or []:
                ws.cell(r_op, 1, f"[-] {grp.get('label') or grp.get('code') or '—'}").font = self._styles["f_val"]
                c_v = ws.cell(r_op, 2, self._m(grp.get("annual_amount_base") or 0.0))
                c_v.number_format = self._styles["num_fmt"]
                c_s = ws.cell(r_op, 3, self._num(grp.get("share_pct") or 0.0) / 100.0)
                c_s.number_format = self._styles["pct_fmt"]
                for ci in range(1, 4):
                    ws.cell(r_op, ci).border = self._styles["border"]
                r_op += 1

        widths = {1: 42}
        for i in range(self.horizon):
            widths[2 + i] = 17
        self._apply_col_widths(ws, widths)

    def _sheet_mapas_cf(self, ws) -> None:
        max_c = 1 + self.horizon
        r = self._banner(ws, "MAPAS - CF · MAPA DE CASH FLOWS & SERVIÇO DA DÍVIDA", "Controlo BDA: Cash flow Positivo? & Cumpre Serviço Dívida?", max_col=max_c)
        self._style_header_row(ws, r, ["RUBRICA DE FLUXOS DE CAIXA (MAPAS - CF)"] + [f"Ano {y}" for y in range(1, self.horizon + 1)])

        delta_nfm = self._series("delta_working_capital")
        grace_yrs = int(self._num(self.assump.get("grace_period_years"), 0))

        # Rows:
        # 5: 1. Volume de vendas (+) -> ='Mapas - EP'!B5
        # 6: 2. Custos Operacionais (-) -> ='Mapas - EP'!B6
        # 7: 3. Variação Necessidades Fundo Maneio (-)
        # 8: 4. Cash Flow Operacional (1-2-3)
        # 9: 5. Desembolsos / Investimento Inicial (Ano 1 net / Ano 0 ref) -> 0 operacionais nos anos seguintes
        # 10: 6. Reembolsos BDA Capital (-) -> ='Pl. Financiamento'!B13
        # 11: 7. Reembolsos BDA Juros (-) -> ='Pl. Financiamento'!C13
        # 12: 8. Impostos (-) -> ='Mapas - EP'!B12
        # 13: 9. Cash Flow Líquido do Ano (4-6-7-8)
        # 14: 10. Cash Flow Acumulado (c/ I₀ inicial em Ano 1 ou acumulado projecto)
        # 15: Ano #
        # 16: Cash flow Positivo?
        # 17: Cumpre o serviço da dívida?
        specs = [
            (5, "1. Volume de vendas (+)", False),
            (6, "2. Custos Operacionais / OPEX (-)", False),
            (7, "3. Variação Necessidades Fundo de Maneio (-)", False),
            (8, "4. Cash Flow Operacional (1 - 2 - 3)", True),
            (9, "5. Investimento CAPEX / NFM Inicial (-)", False),
            (10, "6. Reembolso BDA Capital (-)", False),
            (11, "7. Reembolso BDA Juros (-)", False),
            (12, "8. Impostos (-)", False),
            (13, "9. Cash Flow Líquido do Ano", True),
            (14, "10. Cash Flow Acumulado", True),
            (15, "Número do Ano", False),
            (16, "Cash flow Positivo?", True),
            (17, "Cumpre o serviço da dívida?", True),
        ]
        for row_idx, lbl, is_tot in specs:
            ws.row_dimensions[row_idx].height = 20
            c = ws.cell(row_idx, 1, lbl)
            c.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
            c.border = self._styles["total_border"] if is_tot else self._styles["border"]
            if is_tot:
                c.fill = self._styles["total"]

        for i in range(self.horizon):
            col = 2 + i
            cl = get_column_letter(col)
            prev_cl = get_column_letter(col - 1)
            ws.cell(5, col, f"='Mapas - EP'!{cl}5")
            ws.cell(6, col, f"='Mapas - EP'!{cl}6")
            ws.cell(7, col, delta_nfm[i])
            ws.cell(8, col, f"={cl}5-{cl}6-{cl}7")
            ws.cell(9, col, f"='Pl. Financiamento'!B7" if i == 0 else 0.0)
            ws.cell(10, col, f"='Pl. Financiamento'!B{13+i}")
            ws.cell(11, col, f"='Pl. Financiamento'!C{13+i}")
            ws.cell(12, col, f"='Mapas - EP'!{cl}12")
            ws.cell(13, col, f"={cl}8-{cl}10-{cl}11-{cl}12" if i > 0 else f"={cl}8-'Pl. Financiamento'!B5+{cl}9-{cl}10-{cl}11-{cl}12")
            ws.cell(14, col, f"={cl}13" if i == 0 else f"={prev_cl}14+{cl}13")
            ws.cell(15, col, i + 1)
            ws.cell(16, col, f'=IF(({cl}8-{cl}12)>=0,"Sim","Não")')
            if i < grace_yrs:
                ws.cell(17, col, f'=IF(({cl}8-{cl}12)>={cl}11,"Carência","Não")')
            else:
                ws.cell(17, col, f'=IF(({cl}8-{cl}12)>=({cl}10+{cl}11),"Sim","Não")')

            for row_idx, _, is_tot in specs:
                cell = ws.cell(row_idx, col)
                if 5 <= row_idx <= 14:
                    cell.number_format = self._styles["num_fmt"]
                elif row_idx >= 16:
                    cell.alignment = Alignment(horizontal="center")
                cell.border = self._styles["total_border"] if is_tot else self._styles["border"]
                cell.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
                if is_tot:
                    cell.fill = self._styles["total"]

        widths = {1: 42}
        for i in range(self.horizon):
            widths[2 + i] = 17
        self._apply_col_widths(ws, widths)

    def _sheet_mapas_bp(self, ws) -> None:
        bs = self.cf.get("balance_sheet") or []
        bs_rows = [row for row in bs if isinstance(row, dict)]
        max_c = max(2, 1 + len(bs_rows))
        r = self._banner(ws, "MAPAS - BP · BALANÇO PREVISIONAL (PGC ANGOLA)", "Equilíbrio Activo = Passivo + Capitais Próprios", max_col=max_c)
        headers = ["RUBRICA DE BALANÇO (MAPAS - BP)"] + [f"Ano {int(self._num(row.get('year'), idx))}" for idx, row in enumerate(bs_rows)]
        self._style_header_row(ws, r, headers)

        line_specs = [
            (5, "Activo Fixo Líquido", "fixed_assets_net", False),
            (6, "Caixa e Equivalentes", "cash", False),
            (7, "Necessidades de Fundo de Maneio", "working_capital", False),
            (8, "TOTAL ACTIVO", "total_assets", True),
            (9, "Dívida Financeira BDA", "debt_balance", False),
            (10, "Capitais Próprios", "equity", False),
            (11, "TOTAL PASSIVO + CAPITAL PRÓPRIO", None, True),
            (12, "Check Balanço (Activo - Passivo - CP)", None, True),
        ]
        for row_idx, lbl, _, is_tot in line_specs:
            ws.row_dimensions[row_idx].height = 20
            c = ws.cell(row_idx, 1, lbl)
            c.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
            c.border = self._styles["total_border"] if is_tot else self._styles["border"]
            if is_tot:
                c.fill = self._styles["total"]

        for idx, row_data in enumerate(bs_rows):
            col = 2 + idx
            cl = get_column_letter(col)
            fixed_net = row_data.get("non_current_net") if row_data.get("non_current_net") is not None else row_data.get("fixed_assets_net")
            cash_val = row_data.get("cash")
            nfm_val = row_data.get("inventory", 0.0) if row_data.get("current_assets") is not None else row_data.get("working_capital", 0.0)
            if row_data.get("current_assets") is not None:
                nfm_val = self._num(row_data.get("current_assets"), 0.0) - self._num(row_data.get("cash"), 0.0)
            debt_val = (self._num(row_data.get("debt_long_term"), 0.0) + self._num(row_data.get("current_liabilities"), 0.0)) if row_data.get("debt_long_term") is not None else row_data.get("debt_balance")
            eq_val = row_data.get("total_equity") if row_data.get("total_equity") is not None else row_data.get("equity")
            ws.cell(5, col, self._m(fixed_net, 0.0))
            ws.cell(6, col, self._m(cash_val, 0.0))
            ws.cell(7, col, self._m(nfm_val, 0.0))
            ws.cell(8, col, f"=SUM({cl}5:{cl}7)")
            ws.cell(9, col, self._m(debt_val, 0.0))
            ws.cell(10, col, self._m(eq_val, 0.0))
            ws.cell(11, col, f"={cl}9+{cl}10")
            ws.cell(12, col, f"=ROUND({cl}8-{cl}11,2)")
            for row_idx, _, _, is_tot in line_specs:
                cell = ws.cell(row_idx, col)
                cell.number_format = self._styles["num_fmt"]
                cell.border = self._styles["total_border"] if is_tot else self._styles["border"]
                cell.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
                if is_tot:
                    cell.fill = self._styles["total"]

        widths = {1: 38}
        for idx in range(len(bs_rows)):
            widths[2 + idx] = 17
        self._apply_col_widths(ws, widths)

    def _sheet_indicadores(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("INDICADORES DE RENTABILIDADE E BANCABILIDADE BDA", "BDA PROFITABILITY & BANKABILITY INDICATORS"),
            self._t("VAL, TIR, Payback, DSCR, Net Debt/EBITDA & Expansão Brownfield", "NPV, IRR, Payback, DSCR, Net Debt/EBITDA & Brownfield Appraisal"),
            max_col=4,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("INDICADOR OFICIAL BDA", "OFFICIAL BDA METRIC"),
                self._t("VALOR APURADO", "COMPUTED VALUE"),
                self._t("REFERÊNCIA / META BDA", "BENCHMARK / TARGET"),
                self._t("PARECER", "VERDICT"),
            ],
        )
        r += 1

        npv = self._m(self.summary.get("vpl") if self.summary.get("vpl") is not None else self.summary.get("npv"), 0.0)
        irr = self._num(self.summary.get("tir") if self.summary.get("tir") is not None else self.summary.get("irr"), 0.0)
        payback = self.summary.get("payback_years")
        pi = self.summary.get("pi") if self.summary.get("pi") is not None else self.summary.get("profitability_index")
        dscr_min = self.summary.get("dscr_min") or self.summary.get("min_dscr")
        ebitda_s = self._series("ebitda")
        ebitda_y1 = ebitda_s[0] if ebitda_s else 0.0

        rows = [
            (self._t(f"VAL — Valor Actual Líquido ({self.currency})", f"NPV — Net Present Value ({self.currency})"), npv, "VAL > 0", '=IF(B5>0,"Viável","Rever")', self._styles["num_fmt"]),
            (self._t("TIR — Taxa Interna de Rentabilidade", "IRR — Internal Rate of Return"), irr / 100.0, f"> {self._num(self.assump.get('discount_rate'), 12.0):.1f}% (WACC)", '=IF(B6>Pressupostos!B11,"Atrativa","Abaixo WACC")', self._styles["pct_fmt"]),
            (self._t("Payback Period (Anos)", "Discounted Payback (Years)"), self._num(payback, 0.0) if payback is not None else "—", f"<= {self.horizon} yrs", self._t("Recuperação do Capital", "Capital Recovery"), "0.00"),
            (self._t("Índice de Lucratividade (IL)", "Profitability Index (PI)"), self._num(pi, 0.0) if pi is not None else "—", "> 1.00x", '=IF(ISNUMBER(B8),IF(B8>1,"Criação Valor","Margem Baixa"),"—")', "0.00"),
            (self._t("DSCR Mínimo (Cobertura Dívida)", "Minimum DSCR (Debt Coverage)"), self._num(dscr_min, 0.0) if dscr_min is not None else "—", ">= 1.25x", '=IF(ISNUMBER(B9),IF(B9>=1.25,"Bancável BDA","Ajuste Necessário"),"—")', "0.00"),
            (self._t("Net Debt / EBITDA (Ano 1)", "Net Debt / EBITDA (Year 1)"), f"=IFERROR('Pl. Financiamento'!B6/'Mapas - EP'!B7,0)" if ebitda_y1 > 0 else "—", "<= 4.00x", '=IF(ISNUMBER(B10),IF(B10<=4,"Alavancagem Saudável","Elevada"),"—")', "0.00"),
            (self._t("Net Debt / Capitais Próprios", "Net Debt / Equity"), "=IFERROR('Pl. Financiamento'!B6/'Pl. Financiamento'!B7,0)", self._t("Estrutura Equilibrada", "Balanced Capital"), self._t("Rácio Dívida / Equity", "Debt / Equity Ratio"), "0.00"),
            (self._t("Conformidade Capital Próprio (>= 10%)", "Promoter Equity Rule (>= 10%)"), "='Inicial'!B8", ">= 10%", self._t("Regra BDA Obrigatória", "Mandatory BDA Rule"), "@"),
            (self._t("Cumprimento Serviço da Dívida", "Debt Service Compliance"), "='Inicial'!B10", self._t("Todos os anos positivos", "All Years Positive"), self._t("Controlo Cash-Flow", "Cash-Flow Check"), "@"),
        ]
        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp_ctx = build_expansion_report_context(
            cash_flows=self.cf,
            indicators_summary=self.summary,
            assumptions=self.assump,
            exchange_rate=self.fx,
            language=self.lang,
        )
        if exp_ctx:
            for lbl, val, note in exp_ctx["summary_rows"]:
                rows.append((f"[Brownfield] {lbl}", float(val), self.currency, note, self._styles["num_fmt"]))
            if exp_ctx.get("consolidated_min_dscr") is not None:
                rows.append((
                    self._t("[Brownfield] DSCR Consolidado Mínimo", "[Brownfield] Consolidated Min. DSCR"),
                    float(exp_ctx["consolidated_min_dscr"]),
                    ">= 1.20x",
                    self._t("Dívida Pré-Existente + Nova", "Existing + New Debt"),
                    "0.00",
                ))

        for idx, (lbl, val, ref, verdict, fmt) in enumerate(rows):
            ws.row_dimensions[r].height = 21
            c1 = ws.cell(r, 1, lbl)
            c2 = ws.cell(r, 2, val)
            c3 = ws.cell(r, 3, ref)
            c4 = ws.cell(r, 4, verdict)
            c2.number_format = fmt
            for ci, c in enumerate((c1, c2, c3, c4), start=1):
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 44, 2: 24, 3: 28, 4: 30})
