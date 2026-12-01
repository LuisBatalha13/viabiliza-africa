from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.application.interfaces.financial_calculator import FinancialAnalysisResult


class IndicatorsExcelExporter:
    """Exportação Excel no modelo institucional ViabilizA+ (11 planilhas).

    Estrutura alinhada a ViabilizA_Estudo_Viabilidade:
    Índice · CAPEX · OPEX · DRE · Cash Flow · Balanço · KPIs ·
    Viabilidade · Sensibilidade · Financiamento · Premissas
    """

    BRAND = "VIABILIZA+ ÁFRICA"
    # Paleta do modelo de referência
    NAVY = "0A1A2E"
    BLUE = "1A3A5C"
    GOLD = "C6A43F"
    WHITE = "FFFFFF"
    ALT = "FAFBFD"
    TOTAL_BG = "E8EDF4"
    MUTED = "6B7A8A"
    SUCCESS = "166534"
    DANGER = "B91C1C"
    BORDER = "E2E8F0"

    def export(
        self,
        analysis: FinancialAnalysisResult,
        *,
        project_name: str,
        company_name: str | None = None,
        sector: str | None = None,
        country: str | None = None,
        currency: str = "AOA",
        assumptions: dict | None = None,
        calculation_hash: str | None = None,
        analysis_date: datetime | None = None,
        indicators_count: int | None = None,
        language: str = "pt",
        cost_items: list[dict] | None = None,
        sensitivity: dict | None = None,
        investment_amount: float | None = None,
        horizon_years: int | None = None,
        reconciliation: dict | None = None,
    ) -> bytes:
        self.lang = "en" if language == "en" else "pt"
        self.currency = currency or "AOA"
        self.assumptions = assumptions or {}
        self.cost_items = cost_items or []
        self.sensitivity = sensitivity or {}
        self.reconciliation = reconciliation or {}
        self.generated_at = analysis_date or datetime.now(timezone.utc)
        self.project_name = project_name
        self.company_name = company_name or "—"
        self.raw_sector = (sector or "").lower().strip()
        self.sector = (sector or "—").replace("_", " ").title()
        self.country = country or "—"
        self.hash = calculation_hash
        self.analysis = analysis
        self.summary = analysis.summary or {}
        cf = getattr(analysis, "cash_flows", None)
        self.horizon = int(
            horizon_years
            or self.summary.get("horizon_years")
            or max(len(getattr(cf, "years", []) or []) - 1, 5)
        )
        self.capex_initial = (
            self._opt_num(getattr(cf, "capex_initial", None))
            or self._opt_num(self.summary.get("capex_total"))
            or self._opt_num(self.assumptions.get("capex_total"))
            or self._num(investment_amount)
        )
        self.nfm_initial = (
            self._opt_num(getattr(cf, "nfm_initial", None))
            if getattr(cf, "nfm_initial", None) is not None
            else (self._opt_num(self.summary.get("nfm_initial")) or 0.0)
        )
        self.global_i0 = (
            self._opt_num(getattr(cf, "global_investment_i0", None))
            or self._opt_num(self.summary.get("initial_investment"))
            or round((self.capex_initial or 0.0) + (self.nfm_initial or 0.0), 2)
        )
        self.investment = float(self.global_i0 or investment_amount or 0.0)

        self._styles = self._build_styles()
        wb = Workbook()

        self._sheet_index(wb.active)
        self._sheet_capex(wb.create_sheet("CAPEX"))
        self._sheet_opex(wb.create_sheet("OPEX"))
        self._sheet_dre(wb.create_sheet("DRE"))
        self._sheet_cash_flow(wb.create_sheet("Cash Flow"))
        self._sheet_balance(wb.create_sheet("Balanço" if self.lang == "pt" else "Balance"))
        self._sheet_kpis(wb.create_sheet("KPIs"))
        self._sheet_viability(wb.create_sheet("Viabilidade" if self.lang == "pt" else "Feasibility"))
        self._sheet_sensitivity(wb.create_sheet("Sensibilidade" if self.lang == "pt" else "Sensitivity"))
        self._sheet_financing(wb.create_sheet("Financiamento" if self.lang == "pt" else "Financing"))
        self._sheet_assumptions(wb.create_sheet("Premissas" if self.lang == "pt" else "Assumptions"))
        self._sheet_reconciliation(wb.create_sheet("Reconciliação" if self.lang == "pt" else "Reconciliation"))

        buffer = BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    # ── styles ──────────────────────────────────────────────────────────

    def _build_styles(self) -> dict[str, Any]:
        thin = Border(
            left=Side(style="thin", color=self.BORDER),
            right=Side(style="thin", color=self.BORDER),
            top=Side(style="thin", color=self.BORDER),
            bottom=Side(style="thin", color=self.BORDER),
        )
        return {
            "thin": thin,
            "brand": Font(name="Calibri", size=14, bold=True, color=self.WHITE),
            "header_bar": Font(name="Calibri", size=11, color=self.WHITE),
            "title": Font(name="Calibri", size=16, bold=True, color=self.NAVY),
            "subtitle": Font(name="Calibri", size=11, color=self.MUTED),
            "section": Font(name="Calibri", size=12, bold=True, color=self.BLUE),
            "th": Font(name="Calibri", size=10, bold=True, color=self.WHITE),
            "body": Font(name="Calibri", size=10, color="1A2A3A"),
            "body_bold": Font(name="Calibri", size=10, bold=True, color="1A2A3A"),
            "money": Font(name="Consolas", size=10, bold=True, color="1A2A3A"),
            "muted": Font(name="Calibri", size=9, color=self.MUTED),
            "ok": Font(name="Calibri", size=10, bold=True, color=self.SUCCESS),
            "fill_navy": PatternFill("solid", fgColor=self.NAVY),
            "fill_blue": PatternFill("solid", fgColor=self.BLUE),
            "fill_gold": PatternFill("solid", fgColor=self.GOLD),
            "fill_alt": PatternFill("solid", fgColor=self.ALT),
            "fill_total": PatternFill("solid", fgColor=self.TOTAL_BG),
            "fill_white": PatternFill("solid", fgColor=self.WHITE),
            "left": Alignment(horizontal="left", vertical="center", wrap_text=True),
            "center": Alignment(horizontal="center", vertical="center", wrap_text=True),
            "right": Alignment(horizontal="right", vertical="center"),
        }

    def _t(self, pt: str, en: str) -> str:
        return en if self.lang == "en" else pt

    def _opt_num(self, value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _num(self, value: Any) -> float:
        res = self._opt_num(value)
        return res if res is not None else 0.0

    def _money_fmt(self) -> str:
        return "#,##0.00"

    def _pct_fmt(self) -> str:
        return "0.00"

    def _set_widths(self, ws, widths: dict[str, float]) -> None:
        for col, width in widths.items():
            ws.column_dimensions[col].width = width

    def _paint_header(self, ws, last_col: int = 8) -> None:
        s = self._styles
        for col in range(1, last_col + 1):
            for row in (1, 2):
                cell = ws.cell(row=row, column=col)
                cell.fill = s["fill_navy"]
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
        brand = ws.cell(row=1, column=1, value=self.BRAND)
        brand.font = s["brand"]
        brand.alignment = s["left"]
        ws.row_dimensions[1].height = 22

        date_str = self.generated_at.strftime("%d/%m/%Y")
        meta = self._t(
            f"Modelo Excel · {self.project_name} · {date_str}",
            f"Excel Model · {self.project_name} · {date_str}",
        )
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
        meta_cell = ws.cell(row=2, column=1, value=meta)
        meta_cell.font = s["header_bar"]
        meta_cell.alignment = s["left"]
        ws.row_dimensions[2].height = 18

        # Gold accent line
        for col in range(1, last_col + 1):
            ws.cell(row=3, column=col).fill = s["fill_gold"]
        ws.row_dimensions[3].height = 4

        promo = self._t(
            f"Projecto: {self.project_name}  |  Promotor: {self.company_name}  |  Moeda: {self.currency}",
            f"Project: {self.project_name}  |  Promoter: {self.company_name}  |  Currency: {self.currency}",
        )
        ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=last_col)
        p = ws.cell(row=4, column=1, value=promo)
        p.font = s["subtitle"]
        p.alignment = s["left"]
        ws.row_dimensions[4].height = 18

    def _sheet_title(self, ws, title: str, row: int = 6, *, cols: int = 6) -> int:
        s = self._styles
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=cols)
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = s["title"]
        cell.alignment = s["left"]
        for col in range(1, cols + 1):
            ws.cell(row=row + 1, column=col).fill = s["fill_gold"]
        ws.row_dimensions[row + 1].height = 3
        return row + 3

    def _intro(self, ws, row: int, text: str, *, cols: int = 6) -> int:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=cols)
        cell = ws.cell(row=row, column=1, value=text)
        cell.font = self._styles["subtitle"]
        cell.alignment = self._styles["left"]
        ws.row_dimensions[row].height = 32
        return row + 2

    def _write_headers(self, ws, row: int, headers: list[str]) -> None:
        s = self._styles
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=h)
            cell.fill = s["fill_blue"]
            cell.font = s["th"]
            cell.alignment = s["center"]
            cell.border = s["thin"]
        ws.row_dimensions[row].height = 20

    def _style_body_row(self, ws, row: int, cols: int, *, total: bool = False, section: bool = False) -> None:
        s = self._styles
        for col in range(1, cols + 1):
            cell = ws.cell(row=row, column=col)
            cell.border = s["thin"]
            if section:
                cell.fill = s["fill_blue"]
                cell.font = s["th"]
            elif total:
                cell.fill = s["fill_total"]
                cell.font = s["body_bold"]
            else:
                if row % 2 == 0:
                    cell.fill = s["fill_alt"]
                cell.font = s["body"]

    def _year_headers(self, include_year0: bool = False, *, with_desc: bool = True) -> list[str]:
        label = self._t("Rubrica", "Item")
        years = []
        start = 0 if include_year0 else 1
        for y in range(start, self.horizon + 1):
            years.append(self._t(f"Ano {y}", f"Year {y}"))
        if with_desc:
            return [label, self._t("Descrição / Significado", "Description / Meaning"), *years]
        return [label, *years]

    def _year_value_col(self, year_index: int, *, with_desc: bool = True) -> int:
        """1-based column for year_index (0 = first year column in the series)."""
        return (3 if with_desc else 2) + year_index

    def _item_label(self, item: dict) -> tuple[str, str, str]:
        """Return (category, description, meaning) for a cost item."""
        category = (item.get("category") or "").strip() or self._t("Sem categoria", "Uncategorised")
        description = (item.get("description") or "").strip()
        if not description:
            description = category
        unit = (item.get("unit") or "").strip()
        meaning = self._capex_opex_meaning(category, description, item.get("item_type"))
        if unit:
            meaning = f"{meaning} · {self._t('Unidade', 'Unit')}: {unit}"
        return category, description, meaning

    def _capex_opex_meaning(self, category: str, description: str, item_type: Any) -> str:
        text = f"{category} {description}".lower()
        is_capex = str(item_type or "").lower() == "capex"

        rules_pt = [
            (("venda", "receita", "faturação"), "Receita / venda associada à operação do projecto."),
            (("matéria", "materia", "insumo", "raw"), "Custo de matéria-prima ou insumos de produção."),
            (("pessoal", "salár", "salar", "mão de obra", "mao de obra", "payroll"), "Custo com pessoal / mão de obra."),
            (("energia", "água", "agua", "electric", "combust"), "Custo de utilidades (energia, água, combustível)."),
            (("manuten", "repar"), "Custo de manutenção e reparação de activos."),
            (("transporte", "logíst", "logist", "frete"), "Custo de transporte e logística."),
            (("market", "publicid", "promo"), "Despesa de marketing e promoção comercial."),
            (("seguro",), "Prémio de seguro do projecto/activos."),
            (("admin", "escritór", "escritor", "escritorio"), "Despesa administrativa / de suporte."),
            (("terreno", "edific", "obra", "construção", "construcao"), "Investimento em terrenos, obras ou edificações."),
            (("equip", "máquina", "maquina", "tractor", "trator"), "Investimento em equipamentos produtivos."),
            (("viatura", "veículo", "veiculo", "frota"), "Investimento em viaturas / transporte."),
            (("ti", "software", "sistema", "tecnolog"), "Investimento em tecnologia e sistemas."),
            (("licen", "estudo", "projecto", "projeto"), "Licenças, estudos ou serviços pré-operacionais."),
        ]
        rules_en = [
            (("sale", "revenue", "invoice"), "Revenue / sales linked to project operations."),
            (("raw", "material", "input", "insumo"), "Raw materials or production inputs cost."),
            (("payroll", "salary", "staff", "labour", "labor"), "Personnel / labour cost."),
            (("energy", "water", "electric", "fuel"), "Utilities cost (energy, water, fuel)."),
            (("maintain", "repair"), "Asset maintenance and repair cost."),
            (("transport", "logistic", "freight"), "Transport and logistics cost."),
            (("market", "advert", "promo"), "Marketing and commercial promotion expense."),
            (("insur",), "Insurance premium for project/assets."),
            (("admin", "office"), "Administrative / support expense."),
            (("land", "build", "construct", "works"), "Investment in land, works or buildings."),
            (("equip", "machine", "tractor"), "Investment in productive equipment."),
            (("vehicle", "fleet"), "Investment in vehicles / transport."),
            (("it", "software", "system", "tech"), "Investment in technology and systems."),
            (("licen", "study", "permit"), "Licences, studies or pre-operating services."),
        ]
        rules = rules_en if self.lang == "en" else rules_pt
        for keys, meaning in rules:
            if any(k in text for k in keys):
                return meaning

        if is_capex:
            return self._t(
                f"Investimento CAPEX na rubrica «{category}»: {description}.",
                f"CAPEX investment under «{category}»: {description}.",
            )
        return self._t(
            f"Custo operacional OPEX na rubrica «{category}»: {description}.",
            f"Operating OPEX cost under «{category}»: {description}.",
        )

    def _financial_meaning(self, key: str) -> str:
        meanings = {
            "receita": self._t(
                "Vendas / receitas operacionais do projecto (preço × volume projetado).",
                "Project operating sales / revenue (price × projected volume).",
            ),
            "custos_var": self._t(
                "Custos que variam com a produção/vendas (ex.: matérias-primas, comissões).",
                "Costs that vary with production/sales (e.g. raw materials, commissions).",
            ),
            "margem_bruta": self._t(
                "Receita menos custos variáveis — capacidade de cobrir custos fixos.",
                "Revenue minus variable costs — ability to cover fixed costs.",
            ),
            "custos_fixos": self._t(
                "Custos estáveis no curto prazo (pessoal base, rendas, seguros fixos).",
                "Short-term stable costs (base payroll, rents, fixed insurance).",
            ),
            "desp_op": self._t(
                "Despesas de suporte à operação (admin, marketing, serviços gerais).",
                "Operating support expenses (admin, marketing, general services).",
            ),
            "ebitda": self._t(
                "Resultado operacional antes de juros, impostos, depreciação e amortização.",
                "Operating result before interest, tax, depreciation and amortisation.",
            ),
            "amort": self._t(
                "Depreciação/amortização dos activos CAPEX ao longo da vida útil.",
                "Depreciation/amortisation of CAPEX assets over useful life.",
            ),
            "ebit": self._t(
                "Resultado operacional após depreciação (antes de juros e impostos).",
                "Operating result after depreciation (before interest and tax).",
            ),
            "juros": self._t(
                "Encargos financeiros da dívida / financiamento bancário.",
                "Financial charges from debt / bank financing.",
            ),
            "ebt": self._t(
                "Resultado antes de impostos.",
                "Earnings before tax.",
            ),
            "impostos": self._t(
                "Imposto industrial / IRC estimado sobre o resultado tributável.",
                "Estimated corporate tax on taxable income.",
            ),
            "liquido": self._t(
                "Lucro (ou prejuízo) líquido do exercício após impostos.",
                "Net profit (or loss) for the period after tax.",
            ),
            "fco": self._t(
                "Caixa gerado pela operação corrente.",
                "Cash generated by ongoing operations.",
            ),
            "capex_cf": self._t(
                "Saída de caixa para investimento em activos fixos (CAPEX).",
                "Cash outflow for fixed-asset investment (CAPEX).",
            ),
            "wc": self._t(
                "Variação do fundo de maneio (clientes, stocks, fornecedores).",
                "Working-capital change (receivables, inventory, payables).",
            ),
            "equity": self._t(
                "Entrada de capital próprio dos promotores/accionistas.",
                "Equity injection from promoters/shareholders.",
            ),
            "divida": self._t(
                "Entrada de financiamento bancário ou de terceiros.",
                "Inflow from bank or third-party financing.",
            ),
            "amort_divida": self._t(
                "Reembolso do capital da dívida (não inclui juros).",
                "Debt principal repayment (excludes interest).",
            ),
            "fcf": self._t(
                "Fluxo de caixa livre disponível após investimentos e financiamento.",
                "Free cash flow available after investing and financing.",
            ),
            "ativo_fixo": self._t(
                "Valor bruto dos activos de investimento (CAPEX).",
                "Gross value of investment assets (CAPEX).",
            ),
            "amort_acum": self._t(
                "Depreciação acumulada dos activos fixos.",
                "Accumulated depreciation of fixed assets.",
            ),
            "caixa": self._t(
                "Disponibilidades de caixa e equivalentes.",
                "Cash and cash equivalents.",
            ),
            "passivo": self._t(
                "Obrigações financeiras de médio/longo prazo (dívida).",
                "Medium/long-term financial obligations (debt).",
            ),
            "pl": self._t(
                "Capital próprio + resultados acumulados.",
                "Equity capital + retained earnings.",
            ),
            "wacc": self._t(
                "Custo médio ponderado de capital usado para descontar fluxos futuros.",
                "Weighted average cost of capital used to discount future cash flows.",
            ),
            "vpl": self._t(
                "Valor presente líquido dos fluxos de caixa menos o investimento inicial. >0 cria valor.",
                "Net present value of cash flows minus initial investment. >0 creates value.",
            ),
            "tir": self._t(
                "Taxa interna de retorno do projecto; deve superar o WACC.",
                "Internal rate of return; should exceed WACC.",
            ),
            "payback": self._t(
                "Anos necessários para recuperar o investimento inicial.",
                "Years needed to recover the initial investment.",
            ),
            "roi": self._t(
                "Retorno sobre o investimento (lucro relativo ao capital aplicado).",
                "Return on investment (profit relative to capital employed).",
            ),
            "pi": self._t(
                "Índice de lucratividade: valor criado por unidade investida (>1 é favorável).",
                "Profitability index: value created per unit invested (>1 is favourable).",
            ),
            "veredicto": self._t(
                "Conclusão automática com base em VPL, TIR e coerência com o WACC.",
                "Automatic conclusion based on NPV, IRR and consistency with WACC.",
            ),
            "margem_bruta_pct": self._t(
                "Percentagem da receita que resta após custos variáveis (ex.: matérias-primas).",
                "Share of revenue left after variable costs (e.g. raw materials).",
            ),
            "margem_ebitda_pct": self._t(
                "Percentagem da receita convertida em EBITDA — eficiência operacional.",
                "Share of revenue converted into EBITDA — operating efficiency.",
            ),
            "margem_liq_pct": self._t(
                "Percentagem da receita que se transforma em lucro líquido.",
                "Share of revenue that becomes net profit.",
            ),
            "roe": self._t(
                "Retorno sobre o capital próprio (lucro / património líquido).",
                "Return on equity (profit / shareholders' equity).",
            ),
            "ativo_circ": self._t(
                "Activos de curto prazo (caixa, clientes, stocks).",
                "Short-term assets (cash, receivables, inventory).",
            ),
            "sens_vpl": self._t(
                "Como o VPL reage a variações percentuais nas premissas (receita/custos).",
                "How NPV reacts to percentage shocks in assumptions (revenue/costs).",
            ),
            "sens_tir": self._t(
                "Como a TIR reage às mesmas variações — mede robustez do retorno.",
                "How IRR reacts to the same shocks — measures return robustness.",
            ),
            "cenario": self._t(
                "Simulação optimista/base/pessimista sobre receita e custos.",
                "Optimistic/base/pessimistic simulation on revenue and costs.",
            ),
            "fonte_equity": self._t(
                "Capital dos promotores — não gera juros, mas exige retorno adequado.",
                "Promoters' capital — no interest, but requires adequate return.",
            ),
            "fonte_divida": self._t(
                "Empréstimo bancário — gera juros e amortização do capital.",
                "Bank loan — generates interest and principal repayment.",
            ),
            "fonte_invest": self._t(
                "Capital de investidores estratégicos (quando aplicável).",
                "Strategic investor capital (when applicable).",
            ),
            "fonte_incentivo": self._t(
                "Benefícios fiscais ou apoios públicos que reduzem o esforço de capital.",
                "Tax benefits or public support that reduce capital effort.",
            ),
        }
        return meanings.get(key, "")

    def _cf_series(self, attr: str) -> list[float]:
        cf = self.analysis.cash_flows
        raw = getattr(cf, attr, None) or []
        return [self._num(v) for v in raw]

    def _years_operating(self) -> list[int]:
        years = list(getattr(self.analysis.cash_flows, "years", None) or [])
        if not years:
            return list(range(0, self.horizon + 1))
        return [int(y) for y in years]

    # ── 1. Índice ───────────────────────────────────────────────────────

    def _sheet_index(self, ws) -> None:
        ws.title = self._t("Índice", "Index")
        self._set_widths(ws, {"A": 8, "B": 22, "C": 62, "D": 14, "E": 14, "F": 14})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ÍNDICE – PLANILHAS EXCEL", "INDEX – EXCEL SHEETS"),
        )
        ws.cell(
            row=row,
            column=1,
            value=self._t(
                "Este documento contém 12 planilhas para o Estudo de Viabilidade Económico-Financeira (SSOT).",
                "This workbook contains 12 sheets for the Economic-Financial Feasibility Study (SSOT).",
            ),
        ).font = self._styles["subtitle"]
        row += 2

        sheets = [
            ("1", "CAPEX", self._t(
                "Investimentos em ativos fixos (equipamentos, obras, viaturas)",
                "Fixed asset investments (equipment, works, vehicles)",
            )),
            ("2", "OPEX", self._t(
                "Custos operacionais (matéria-prima, pessoal, despesas gerais)",
                "Operating costs (raw materials, payroll, overhead)",
            )),
            ("3", "DRE", self._t(
                "Demonstração do Resultado do Exercício",
                "Income Statement (P&L)",
            )),
            ("4", "Cash Flow", self._t(
                "Fluxo de Caixa Projetado (FCFF, FCFE, CFADS e DSCR)",
                "Projected Cash Flow (FCFF, FCFE, CFADS and DSCR)",
            )),
            ("5", self._t("Balanço", "Balance"), self._t(
                "Balanço Patrimonial Previsional (IFRS / PGC)",
                "Projected Balance Sheet (IFRS / Local GAAP)",
            )),
            ("6", "KPIs", self._t(
                "Indicadores de Desempenho (Financeiros, Operacionais, ESG)",
                "Performance Indicators (Financial, Operational, ESG)",
            )),
            ("7", self._t("Viabilidade", "Feasibility"), self._t(
                "VPL, TIR, Payback, ROI, DSCR, Investimento Global (I0)",
                "NPV, IRR, Payback, ROI, DSCR, Global Investment (I0)",
            )),
            ("8", self._t("Sensibilidade", "Sensitivity"), self._t(
                "Análise de Sensibilidade Tornado",
                "Tornado Sensitivity Analysis",
            )),
            ("9", self._t("Financiamento", "Financing"), self._t(
                "Estrutura de Capital, Amortização Bancária (Price/SAC)",
                "Capital Structure, Bank Amortization Schedule (Price/SAC)",
            )),
            ("10", self._t("Premissas", "Assumptions"), self._t(
                "Premissas macroeconómicas, fiscais, NFM e metodologia",
                "Macroeconomic, tax, NFM assumptions and methodology",
            )),
            ("11", self._t("Reconciliação", "Reconciliation"), self._t(
                "20 Controlos Automáticos de Reconciliação e Auditoria SSOT",
                "20 Automated Reconciliation Controls & SSOT Audit",
            )),
        ]
        self._write_headers(
            ws,
            row,
            ["#", self._t("Planilha", "Sheet"), self._t("Descrição", "Description"), "Status"],
        )
        row += 1
        for num, name, desc in sheets:
            ws.cell(row=row, column=1, value=num).alignment = self._styles["center"]
            ws.cell(row=row, column=2, value=name)
            ws.cell(row=row, column=3, value=desc)
            status = ws.cell(row=row, column=4, value="OK")
            status.font = self._styles["ok"]
            status.alignment = self._styles["center"]
            self._style_body_row(ws, row, 4)
            row += 1

        row += 2
        conf = ws.cell(
            row=row,
            column=1,
            value=self._t(
                "CONFIDENCIAL — Uso interno e apresentação a investidores/bancos.",
                "CONFIDENTIAL — Internal use and presentation to investors/banks.",
            ),
        )
        conf.font = Font(name="Calibri", size=10, bold=True, color=self.DANGER)

    # ── 2. CAPEX ────────────────────────────────────────────────────────

    def _sheet_capex(self, ws) -> None:
        self._set_widths(
            ws,
            {"A": 28, "B": 36, "C": 12, "D": 10, "E": 14, "F": 14, "G": 14, "H": 16, "I": 48},
        )
        self._paint_header(ws, 9)
        row = self._sheet_title(
            ws,
            self._t("PLANO DE INVESTIMENTO (CAPEX)", "INVESTMENT PLAN (CAPEX)"),
            cols=9,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Cada linha é um investimento em activo fixo. A coluna «Descrição» identifica o bem; "
                "«O que representa» explica o papel económico do valor (equipamento, obra, viatura, etc.).",
                "Each row is a fixed-asset investment. «Description» identifies the asset; "
                "«What it means» explains the economic role of the amount (equipment, works, vehicle, etc.).",
            ),
            cols=9,
        )
        headers = [
            self._t("Categoria", "Category"),
            self._t("Descrição do item", "Item description"),
            self._t("Unidade", "Unit"),
            self._t("Qtd", "Qty"),
            self._t("Preço Unitário", "Unit Price"),
            self._t("Valor Total", "Total Value"),
            self._t("Vida Útil (anos)", "Useful Life (years)"),
            self._t("Amortização Anual", "Annual Depreciation"),
            self._t("O que representa", "What it means"),
        ]
        self._write_headers(ws, row, headers)
        row += 1

        dep_years = int(self._num(self.assumptions.get("depreciation_years")) or 5)
        capex_items = [i for i in self.cost_items if str(i.get("item_type", "")).lower() == "capex"]
        total = 0.0
        amort_total = 0.0
        salvage_pct = max(0.0, self._opt_num(self.assumptions.get("salvage_value_pct")) or 10.0) / 100.0
        data_start_row = row

        if not capex_items:
            cap_base = round(float(self.capex_initial or 0.0), 2)
            dep_base = max(0.0, round(cap_base * (1.0 - salvage_pct), 2))
            amort = round(dep_base / dep_years, 2) if dep_years else 0.0
            total = cap_base
            amort_total = amort
            vals = [
                self._t("Investimento Global CAPEX", "Global CAPEX Investment"),
                self._t(
                    "CAPEX consolidado do estudo (sem itens detalhados na tabela de custos)",
                    "Consolidated study CAPEX (no itemized cost lines provided)",
                ),
                "un",
                1 if cap_base else 0,
                cap_base,
                cap_base,
                dep_years,
                amort,
                self._t("Base imobilizada oficial do motor financeiro (SSOT)", "Authoritative fixed-asset base (SSOT)"),
            ]
            for c, v in enumerate(vals, 1):
                cell = ws.cell(row=row, column=c, value=v)
                if c in (5, 6, 8) and isinstance(v, (int, float)):
                    cell.number_format = self._money_fmt()
                    cell.alignment = self._styles["right"]
            self._style_body_row(ws, row, 9)
            row += 1
        else:
            for item in capex_items:
                cat, desc, meaning = self._item_label({**item, "item_type": "capex"})
                qty = self._num(item.get("quantity")) or 1
                unit_price = self._num(item.get("unit_price"))
                amount = self._num(item.get("total_amount")) or qty * unit_price
                dep_base = max(0.0, round(amount * (1.0 - salvage_pct), 2))
                amort = round(dep_base / dep_years, 2) if dep_years else 0.0
                total += amount
                amort_total += amort
                vals = [
                    cat,
                    desc,
                    item.get("unit") or "un",
                    qty,
                    unit_price,
                    f"=D{row}*E{row}" if qty and unit_price and abs(qty * unit_price - amount) < 0.02 else amount,
                    dep_years,
                    amort,
                    meaning,
                ]
                for c, v in enumerate(vals, 1):
                    cell = ws.cell(row=row, column=c, value=v)
                    if c in (5, 6, 8):
                        cell.number_format = self._money_fmt()
                        cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 9)
                row += 1

        data_end_row = max(data_start_row, row - 1)
        ws.cell(row=row, column=1, value=self._t("TOTAL CAPEX", "TOTAL CAPEX"))
        ws.cell(
            row=row,
            column=2,
            value=self._t(
                "Soma de todos os investimentos em activos fixos do projecto",
                "Sum of all fixed-asset investments of the project",
            ),
        )
        ws.cell(row=row, column=6, value=f"=SUM(F{data_start_row}:F{data_end_row})").number_format = self._money_fmt()
        ws.cell(row=row, column=8, value=f"=SUM(H{data_start_row}:H{data_end_row})").number_format = self._money_fmt()
        self._style_body_row(ws, row, 9, total=True)
        self._capex_total = round(float(self.capex_initial or total), 2)
        self._amort_annual = round(float(amort_total), 2)

        # Tabela Legal de Reintegrações & Amortizações por Classe de Activo (DP 207/15 + SADC)
        from app.domain.catalog.depreciation_schedule import compute_legal_depreciation_schedule

        dep_sched = compute_legal_depreciation_schedule(
            self.cost_items,
            horizon_years=self.horizon,
            construction_years=int(self._num(self.assumptions.get("construction_years"))),
            salvage_value_pct=self._opt_num(self.assumptions.get("salvage_value_pct")) or 10.0,
            fallback_capex=self._capex_total,
            fallback_depreciation_years=dep_years,
            country=self.country,
            language=self.lang,
        )
        if dep_sched.get("classes"):
            row += 2
            ws.cell(
                row=row,
                column=1,
                value=self._t(
                    f"TABELA LEGAL DE REINTEGRAÇÕES E AMORTIZAÇÕES ({dep_sched['statute']})",
                    f"STATUTORY DEPRECIATION SCHEDULE ({dep_sched['statute']})",
                ),
            ).font = Font(name="Calibri", size=11, bold=True, color=self.NAVY)
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Conta / Classe Legal", "Account / Asset Class"),
                    self._t("Itens", "Items"),
                    self._t("Taxa Legal (%)", "Legal Rate (%)"),
                    self._t("Vida Útil (Anos)", "Useful Life (Yrs)"),
                    self._t("Valor Bruto CAPEX", "Gross CAPEX"),
                    self._t("Valor Residual", "Residual Value"),
                    self._t("Base Depreciável", "Depreciable Basis"),
                    self._t("Quota Anual Legal", "Annual Legal Dep."),
                    self._t("Enquadramento Legal", "Statutory Note"),
                ],
            )
            row += 1
            for cls_row in dep_sched["classes"]:
                vals = [
                    f"{cls_row['pgc_account']} · {cls_row['label']}",
                    cls_row["items_count"],
                    f"{cls_row['rate_pct']:.2f}%",
                    cls_row["useful_life_years"] if cls_row["depreciable"] else 0,
                    cls_row["gross_value_base"],
                    cls_row["residual_value_base"],
                    cls_row["depreciable_base_aoa"],
                    cls_row["annual_depreciation_base"],
                    cls_row["legal_note"],
                ]
                for c, v in enumerate(vals, 1):
                    cell = ws.cell(row=row, column=c, value=v)
                    if c in (5, 6, 7, 8):
                        cell.number_format = self._money_fmt()
                        cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 9)
                row += 1

    # ── 3. OPEX ─────────────────────────────────────────────────────────

    def _sheet_opex(self, ws) -> None:
        n_years = self.horizon
        cols = 3 + n_years  # categoria, descrição, significado + anos
        widths = {"A": 24, "B": 34, "C": 44}
        for i in range(4, cols + 1):
            widths[get_column_letter(i)] = 12
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 6))
        row = self._sheet_title(
            ws,
            self._t("CUSTOS OPERACIONAIS (OPEX)", "OPERATING COSTS (OPEX)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Custos recorrentes da operação. «Descrição do item» identifica o gasto concreto "
                "(ex.: matéria-prima, salários, energia). Os anos seguintes aplicam a taxa de crescimento do OPEX.",
                "Recurring operating costs. «Item description» identifies the concrete expense "
                "(e.g. raw materials, wages, energy). Later years apply the OPEX growth rate.",
            ),
            cols=cols,
        )
        headers = [
            self._t("Categoria", "Category"),
            self._t("Descrição do item", "Item description"),
            self._t("O que representa", "What it means"),
            *[self._t(f"Ano {y}", f"Year {y}") for y in range(1, n_years + 1)],
        ]
        self._write_headers(ws, row, headers)
        row += 1

        opex_items = [i for i in self.cost_items if str(i.get("item_type", "")).lower() == "opex"]
        growth = self._num(self.assumptions.get("opex_growth_rate")) / 100.0
        totals = [0.0] * n_years

        if opex_items:
            for item in opex_items:
                cat, desc, meaning = self._item_label({**item, "item_type": "opex"})
                year1 = self._num(item.get("total_amount"))
                ws.cell(row=row, column=1, value=cat)
                ws.cell(row=row, column=2, value=desc)
                ws.cell(row=row, column=3, value=meaning)
                for y in range(n_years):
                    val = year1 * ((1 + growth) ** y)
                    totals[y] += val
                    cell = ws.cell(row=row, column=4 + y, value=val)
                    cell.number_format = self._money_fmt()
                    cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, cols)
                row += 1
        else:
            base = self._num(self.assumptions.get("opex_annual")) or (
                self._cf_series("opex")[1] if len(self._cf_series("opex")) > 1 else 0
            )
            defaults = [
                (
                    self._t("Matéria-Prima e Insumos", "Raw Materials"),
                    self._t("Compra de matérias-primas para produção/venda", "Purchase of raw materials for production/sales"),
                ),
                (
                    self._t("Custos com Pessoal", "Payroll"),
                    self._t("Salários, encargos e benefícios da equipa", "Salaries, charges and staff benefits"),
                ),
                (
                    self._t("Energia e Água", "Energy & Water"),
                    self._t("Consumo de electricidade, água e combustíveis", "Electricity, water and fuel consumption"),
                ),
                (
                    self._t("Manutenção e Reparação", "Maintenance"),
                    self._t("Manutenção preventiva e corretiva de activos", "Preventive and corrective asset maintenance"),
                ),
                (
                    self._t("Transporte e Logística", "Transport & Logistics"),
                    self._t("Distribuição, fretes e logística operacional", "Distribution, freight and operating logistics"),
                ),
                (
                    self._t("Marketing e Publicidade", "Marketing"),
                    self._t("Promoção comercial e aquisição de clientes", "Commercial promotion and customer acquisition"),
                ),
                (
                    self._t("Seguros", "Insurance"),
                    self._t("Prémios de seguro de activos e actividade", "Asset and activity insurance premiums"),
                ),
                (
                    self._t("Despesas Administrativas", "Admin Expenses"),
                    self._t("Despesas gerais de gestão e escritório", "General management and office expenses"),
                ),
                (
                    self._t("Outros Custos", "Other Costs"),
                    self._t("Demais custos operacionais não classificados", "Other unclassified operating costs"),
                ),
            ]
            share = base / len(defaults) if defaults else 0
            for cat, desc in defaults:
                meaning = self._capex_opex_meaning(cat, desc, "opex")
                ws.cell(row=row, column=1, value=cat)
                ws.cell(row=row, column=2, value=desc)
                ws.cell(row=row, column=3, value=meaning)
                for y in range(n_years):
                    val = share * ((1 + growth) ** y)
                    totals[y] += val
                    cell = ws.cell(row=row, column=4 + y, value=val)
                    cell.number_format = self._money_fmt()
                    cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, cols)
                row += 1

        ws.cell(row=row, column=1, value=self._t("TOTAL OPEX", "TOTAL OPEX"))
        ws.cell(
            row=row,
            column=2,
            value=self._t(
                "Soma de todos os custos operacionais do ano",
                "Sum of all operating costs for the year",
            ),
        )
        ws.cell(
            row=row,
            column=3,
            value=self._t(
                "Base de custos da DRE e do fluxo de caixa operacional",
                "Cost base for P&L and operating cash flow",
            ),
        )
        for y, val in enumerate(totals):
            cell = ws.cell(row=row, column=4 + y, value=val)
            cell.number_format = self._money_fmt()
        self._style_body_row(ws, row, cols, total=True)
        self._opex_by_year = totals

        # Contabilidade Analítica por Centros de Custos
        from app.domain.catalog.cost_centers import compute_cost_center_analytics

        rev_y1 = self._num(self.assumptions.get("annual_revenue_year1"))
        cc_data = compute_cost_center_analytics(
            self.cost_items,
            annual_revenue_y1=rev_y1,
            fallback_capex=float(self.capex_initial or 0.0),
            fallback_opex=totals[0] if totals else base,
            language=self.lang,
        )
        if cc_data.get("centers"):
            row += 2
            ws.cell(
                row=row,
                column=1,
                value=self._t(
                    "CONTABILIDADE ANALÍTICA — CENTROS DE CUSTOS & MARGEM DE CONTRIBUIÇÃO",
                    "ANALYTICAL ACCOUNTING — COST CENTERS & CONTRIBUTION MARGIN",
                ),
            ).font = Font(name="Calibri", size=11, bold=True, color=self.NAVY)
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Centro de Custos", "Cost Center"),
                    self._t("Natureza Analítica", "Analytical Nature"),
                    self._t("Nº Itens", "Items"),
                    "CAPEX",
                    "CAPEX (%)",
                    self._t("OPEX Ano 1", "Year-1 OPEX"),
                    "OPEX (%)",
                ],
            )
            row += 1
            for cc in cc_data["centers"]:
                vals = [
                    cc["label"],
                    cc["nature_label"],
                    cc["items_count"],
                    cc["capex_base"],
                    cc["capex_share_pct"] / 100.0,
                    cc["opex_base"],
                    cc["opex_share_pct"] / 100.0,
                ]
                for c, v in enumerate(vals, 1):
                    cell = ws.cell(row=row, column=c, value=v)
                    if c in (4, 6):
                        cell.number_format = self._money_fmt()
                        cell.alignment = self._styles["right"]
                    elif c in (5, 7):
                        cell.number_format = "0.0%"
                        cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 7)
                row += 1

    # ── 4. DRE ──────────────────────────────────────────────────────────

    def _sheet_dre(self, ws) -> None:
        cols = 2 + self.horizon  # rubrica + desc + anos
        widths = {"A": 32, "B": 52}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 12
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 6))
        row = self._sheet_title(
            ws,
            self._t("DEMONSTRAÇÃO DE RESULTADOS (DRE)", "INCOME STATEMENT (P&L)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "A DRE mostra como a receita (vendas) se transforma em resultado líquido. "
                "Leia a coluna «Descrição / Significado» para compreender cada rubrica.",
                "The P&L shows how revenue (sales) turns into net income. "
                "Read the «Description / Meaning» column to understand each line.",
            ),
            cols=cols,
        )
        self._write_headers(ws, row, self._year_headers(False, with_desc=True))
        row += 1

        revenue = self._cf_series("revenue")
        opex = self._cf_series("opex")
        ebitda = self._cf_series("ebitda")
        dep = self._cf_series("depreciation")
        ebit = self._cf_series("ebit")
        interest = self._cf_series("interest")
        ebt = self._cf_series("ebt")
        tax = self._cf_series("tax")
        net = self._cf_series("net_income")

        def slice_op(series: list[float]) -> list[float]:
            years = self._years_operating()
            if years and years[0] == 0 and len(series) > self.horizon:
                return [float(v) for v in series[1 : self.horizon + 1]]
            return [float(v) for v in (series + [0.0] * self.horizon)[: self.horizon]]

        rev = slice_op(revenue)
        opx = slice_op(opex)
        dep_s = slice_op(dep)
        int_s = slice_op(interest)
        tax_rate_opt = self._opt_num(self.assumptions.get("tax_rate"))
        tax_rate = tax_rate_opt if tax_rate_opt is not None else 25.0
        tax_s = slice_op(tax)
        ebitda_s = slice_op(ebitda)
        ebit_s = slice_op(ebit)
        ebt_s = slice_op(ebt)
        net_s = slice_op(net)

        rev_r = row
        opx_r = row + 1
        ebitda_r = row + 2
        dep_r = row + 3
        ebit_r = row + 4
        int_r = row + 5
        ebt_r = row + 6
        tax_r = row + 7

        lines = [
            (self._t("Receita Total (Vendas)", "Total Revenue (Sales)"), self._financial_meaning("receita"), rev, False, None),
            (self._t("(-) Custos Operacionais (OPEX)", "(-) Operating Costs (OPEX)"), self._financial_meaning("custos_fixos"), opx, False, None),
            ("EBITDA", self._financial_meaning("ebitda"), ebitda_s, True, lambda col: f"={col}{rev_r}-{col}{opx_r}"),
            (self._t("(-) Amortizações", "(-) Depreciation"), self._financial_meaning("amort"), dep_s, False, None),
            ("EBIT", self._financial_meaning("ebit"), ebit_s, True, lambda col: f"={col}{ebitda_r}-{col}{dep_r}"),
            (self._t("(-) Juros (Financiamento)", "(-) Interest (Financing)"), self._financial_meaning("juros"), int_s, False, None),
            ("EBT", self._financial_meaning("ebt"), ebt_s, True, lambda col: f"={col}{ebit_r}-{col}{int_r}"),
            (self._t(f"(-) Impostos ({tax_rate:g}%)", f"(-) Taxes ({tax_rate:g}%)"), self._financial_meaning("impostos"), tax_s, False, None),
            (self._t("Resultado Líquido", "Net Income"), self._financial_meaning("liquido"), net_s, True, lambda col: f"={col}{ebt_r}-{col}{tax_r}"),
        ]
        for label, meaning, series, is_total, formula_fn in lines:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            for y, val in enumerate(series):
                col_idx = 3 + y
                col_ltr = get_column_letter(col_idx)
                cell_val = formula_fn(col_ltr) if formula_fn is not None else val
                cell = ws.cell(row=row, column=col_idx, value=cell_val)
                cell.number_format = self._money_fmt()
                cell.alignment = self._styles["right"]
            self._style_body_row(ws, row, cols, total=is_total)
            row += 1

        self._dre = {
            "revenue": rev,
            "opex": opx,
            "ebitda": ebitda_s,
            "tax": tax_s,
            "net": net_s,
            "ebit": ebit_s,
            "interest": int_s,
            "depreciation": dep_s,
        }

    # ── 5. Cash Flow ────────────────────────────────────────────────────

    def _sheet_cash_flow(self, ws) -> None:
        cols = 2 + self.horizon + 1  # rubrica + desc + ano0..N
        widths = {"A": 38, "B": 48}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 13
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 6))
        row = self._sheet_title(
            ws,
            self._t("FLUXO DE CAIXA PROJETADO (SSOT)", "PROJECTED CASH FLOW (SSOT)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Consome directamente o motor financeiro oficial (FCFF, FCFE, CFADS, Serviço da Dívida, DSCR e Saldo de Caixa).",
                "Consumes directly from the authoritative financial engine (FCFF, FCFE, CFADS, Debt Service, DSCR, Closing Cash).",
            ),
            cols=cols,
        )
        self._write_headers(ws, row, self._year_headers(True, with_desc=True))
        row += 1

        n_pts = self.horizon + 1

        def pad0(attr: str) -> list[float]:
            s = self._cf_series(attr)
            if len(s) >= n_pts:
                return [float(v) for v in s[:n_pts]]
            return [float(v) for v in s] + [0.0] * (n_pts - len(s))

        capex0 = float(self.capex_initial or 0.0)
        nfm0 = float(self.nfm_initial or 0.0)
        i0 = float(self.global_i0 or (capex0 + nfm0))

        cf_obj = self.analysis.cash_flows
        bs_list = list(getattr(cf_obj, "balance_sheet", None) or [])
        if bs_list and ("share_capital" in bs_list[0] or "debt_long_term" in bs_list[0]):
            equity0 = float(bs_list[0].get("share_capital", 0.0))
            debt0 = float(bs_list[0].get("debt_long_term", 0.0))
        else:
            debt0 = self._opt_num(self.summary.get("debt_amount"))
            equity0 = self._opt_num(self.summary.get("equity_amount"))
            if debt0 is None or equity0 is None:
                dr = (self._opt_num(self.assumptions.get("debt_ratio")) or 40.0) / 100.0
                debt0 = round(i0 * dr, 2)
                equity0 = round(i0 - debt0, 2)

        ebitda = pad0("ebitda")
        tax = pad0("tax")
        delta_wc = pad0("delta_working_capital")
        cfads = pad0("cfads")
        fcf_ssot = pad0("free_cash_flow")
        fcfe_ssot = pad0("fcfe")
        cum_fcf = pad0("cumulative_fcf")
        prin = pad0("debt_principal")
        intr = pad0("interest")
        ds_ssot = pad0("debt_service")
        closing_cash = pad0("closing_cash")
        dscr_raw = list(getattr(cf_obj, "dscr_annual", None) or [])
        dscr = (dscr_raw + [None] * n_pts)[:n_pts]

        capex_series = [-capex0] + [0.0] * self.horizon
        nfm_inv_series = [-nfm0] + [0.0] * self.horizon
        eq_in_series = [equity0] + [0.0] * self.horizon
        debt_in_series = [debt0] + [0.0] * self.horizon
        prin_out_series = [0.0] + [-v for v in prin[1:]]

        sections = [
            (self._t("FLUXO OPERACIONAL & CFADS", "OPERATING FLOW & CFADS"), "", True, None, "money"),
            ("EBITDA", self._financial_meaning("ebitda"), False, ebitda, "money"),
            (self._t("(-) Impostos", "(-) Taxes"), self._financial_meaning("impostos"), False, [-v for v in tax], "money"),
            (
                self._t("(-) Variação de Fundo de Maneio (ΔNFM)", "(-) Working Capital Change (ΔNFM)"),
                self._financial_meaning("wc"),
                False,
                [0.0] + [-v for v in delta_wc[1:]],
                "money",
            ),
            (
                self._t("CFADS (Disponível p/ Serviço da Dívida)", "CFADS (Cash Available for Debt Service)"),
                self._t("EBITDA - Impostos - ΔNFM (Ano 1..N)", "EBITDA - Taxes - ΔNFM (Year 1..N)"),
                True,
                cfads,
                "money",
            ),
            (self._t("INVESTIMENTO INICIAL (I₀ = CAPEX + NFM₀)", "INITIAL INVESTMENT (I₀ = CAPEX + NFM₀)"), "", True, None, "money"),
            (self._t("(-) CAPEX Imobilizado", "(-) Fixed CAPEX"), self._financial_meaning("capex_cf"), False, capex_series, "money"),
            (self._t("(-) NFM Inicial (NFM₀)", "(-) Initial Working Capital (NFM₀)"), self._t("Fundo de maneio + reserva inicial de tesouraria", "Initial working capital + cash reserve"), False, nfm_inv_series, "money"),
            (self._t("FINANCIAMENTO & SERVIÇO DA DÍVIDA", "FINANCING & DEBT SERVICE"), "", True, None, "money"),
            (self._t("Entrada Capital Próprio", "Equity Inflow"), self._financial_meaning("equity"), False, eq_in_series, "money"),
            (self._t("Desembolso Dívida Bancária", "Debt Drawdown"), self._financial_meaning("divida"), False, debt_in_series, "money"),
            (self._t("(-) Amortização Capital", "(-) Principal Repayment"), self._financial_meaning("amort_divida"), False, prin_out_series, "money"),
            (self._t("(-) Juros Bancários", "(-) Debt Interest"), self._financial_meaning("juros"), False, [-v for v in intr], "money"),
            (self._t("Serviço Total da Dívida", "Total Debt Service"), self._t("Amortização + Juros", "Principal + Interest"), True, ds_ssot, "money"),
            (self._t("DSCR Anual (x)", "Annual DSCR (x)"), self._t("Rácio de cobertura: CFADS / Serviço da Dívida", "Coverage ratio: CFADS / Debt Service"), False, dscr, "ratio"),
            (self._t("FLUXOS LIVRES & TESOURARIA", "FREE CASH FLOWS & CLOSING CASH"), "", True, None, "money"),
            (self._t("FCFF (Fluxo Livre do Projecto)", "FCFF (Unlevered Project FCF)"), self._financial_meaning("fcf"), True, fcf_ssot, "money"),
            (self._t("FCFF Acumulado", "Cumulative FCFF"), self._t("Evolução acumulada desde -I₀", "Cumulative cash balance from -I₀"), False, cum_fcf, "money"),
            (self._t("FCFE (Fluxo do Accionista)", "FCFE (Free Cash Flow to Equity)"), self._t("Fluxo após imposto, ΔNFM e serviço da dívida", "Cash flow after tax, ΔNFM and debt service"), True, fcfe_ssot, "money"),
            (self._t("Saldo de Caixa de Fecho (Tesouraria)", "Closing Cash Balance (Treasury)"), self._t("Reconcilia com Caixa líquido do Balanço", "Reconciles with Balance Sheet net cash"), True, closing_cash, "money"),
        ]

        for label, meaning, is_section, series, fmt_kind in sections:
            if is_section and series is None:
                ws.cell(row=row, column=1, value=label)
                ws.cell(row=row, column=2, value=meaning or self._t("Secção", "Section"))
                self._style_body_row(ws, row, cols, section=True)
                row += 1
                continue

            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            for y, val in enumerate(series or []):
                cell = ws.cell(row=row, column=3 + y, value="—" if val is None else float(val))
                if val is not None:
                    cell.number_format = "0.00" if fmt_kind == "ratio" else self._money_fmt()
                cell.alignment = self._styles["right"] if val is not None else self._styles["center"]
            self._style_body_row(ws, row, cols, total=is_section)
            row += 1

        self._debt0 = debt0
        self._equity0 = equity0
        self._net_cf = fcf_ssot

    # ── 6. Balanço ──────────────────────────────────────────────────────

    def _sheet_balance(self, ws) -> None:
        cols = 2 + self.horizon + 1  # rubrica + desc + ano0..N
        widths = {"A": 36, "B": 48}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 13
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 6))
        row = self._sheet_title(
            ws,
            self._t("BALANÇO PATRIMONIAL PREVISIONAL (IFRS / PGC)", "PROJECTED BALANCE SHEET (IFRS / LOCAL GAAP)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Balanço patrimonial ano a ano derivado directamente do motor financeiro oficial (Activo = Capital Próprio + Passivo).",
                "Year-by-year balance sheet from the authoritative financial engine (Assets = Equity + Liabilities).",
            ),
            cols=cols,
        )
        self._write_headers(ws, row, self._year_headers(True, with_desc=True))
        row += 1

        bs_rows = list(getattr(self.analysis.cash_flows, "balance_sheet", None) or [])
        n_pts = self.horizon + 1

        if not bs_rows:
            ws.cell(
                row=row,
                column=1,
                value=self._t(
                    "Sem Balanço na análise armazenada — recalcule os indicadores.",
                    "No Balance Sheet in stored analysis — recalculate indicators.",
                ),
            )
            self._style_body_row(ws, row, cols)
            return

        bs_rows = bs_rows[:n_pts]

        def series_of(key: str, sign: float = 1.0) -> list[float]:
            return [round(float(r.get(key, 0.0)) * sign, 2) for r in bs_rows]

        blocks = [
            (self._t("ACTIVO", "ASSETS"), self._t("Bens e direitos do projecto", "Project assets and rights"), True, None, False, None),
            (self._t("Activo Não Corrente Bruto", "Non-Current Assets (Gross)"), self._financial_meaning("ativo_fixo"), False, series_of("non_current_gross"), False, None),
            (self._t("(-) Amortizações Acumuladas", "(-) Accumulated Depreciation"), self._financial_meaning("amort_acum"), False, series_of("accumulated_depreciation", -1.0), False, None),
            (self._t("Activo Não Corrente Líquido", "Non-Current Assets (Net)"), self._t("Activo bruto menos amortizações acumuladas", "Gross fixed assets net of depreciation"), True, series_of("non_current_net"), True, lambda c, r0: f"={c}{r0 - 2}+{c}{r0 - 1}"),
            (self._t("Existências / Stocks", "Inventory"), self._t("Stocks operacionais por dias de cobertura", "Operating inventory by coverage days"), False, series_of("inventory"), False, None),
            (self._t("Clientes / Contas a Receber", "Accounts Receivable"), self._t("Vendas a prazo (PMR)", "Receivables (DSO)"), False, series_of("receivables"), False, None),
            (self._t("Disponibilidades / Caixa", "Cash & Equivalents"), self._financial_meaning("caixa"), False, series_of("cash"), False, None),
            (self._t("Activo Corrente Total", "Total Current Assets"), self._financial_meaning("ativo_circ"), True, series_of("current_assets"), True, lambda c, r0: f"=SUM({c}{r0 - 3}:{c}{r0 - 1})"),
            (self._t("TOTAL DO ACTIVO", "TOTAL ASSETS"), self._t("Activo Não Corrente Líquido + Activo Corrente", "Net Non-Current + Current Assets"), True, series_of("total_assets"), True, lambda c, r0: f"={c}{r0 - 5}+{c}{r0 - 1}"),
            (self._t("CAPITAL PRÓPRIO & PASSIVO", "EQUITY & LIABILITIES"), self._t("Origens de financiamento e obrigações", "Funding sources and obligations"), True, None, False, None),
            (self._t("Capital Social / Próprio Inicial", "Share Capital"), self._financial_meaning("fonte_equity"), False, series_of("share_capital"), False, None),
            (self._t("Resultados Transitados", "Retained Earnings"), self._t("Lucros/prejuízos acumulados de anos anteriores", "Accumulated earnings from prior years"), False, series_of("retained_earnings"), False, None),
            (self._t("Resultado Líquido do Exercício", "Current Year Net Income"), self._financial_meaning("liquido"), False, series_of("net_income_yr"), False, None),
            (self._t("Total Capital Próprio", "Total Equity"), self._financial_meaning("pl"), True, series_of("total_equity"), True, lambda c, r0: f"=SUM({c}{r0 - 3}:{c}{r0 - 1})"),
            (self._t("Passivo Não Corrente (Dívida L/P)", "Long-Term Debt"), self._financial_meaning("passivo"), False, series_of("debt_long_term"), False, None),
            (self._t("Fornecedores / Contas a Pagar", "Accounts Payable"), self._t("Compras a prazo (PMP)", "Payables (DPO)"), False, series_of("payables"), False, None),
            (self._t("Descoberto Bancário", "Bank Overdraft"), self._t("Necessidade de financiamento de tesouraria se caixa < 0", "Short-term overdraft when cash < 0"), False, series_of("bank_overdraft"), False, None),
            (self._t("Total Passivo Corrente", "Total Current Liabilities"), self._t("Fornecedores + Descoberto", "Payables + Overdraft"), True, series_of("current_liabilities"), True, lambda c, r0: f"={c}{r0 - 2}+{c}{r0 - 1}"),
            (self._t("TOTAL CAPITAL PRÓPRIO + PASSIVO", "TOTAL EQUITY + LIABILITIES"), self._t("Total de origens de fundos", "Total funding"), True, series_of("total_equity_and_liabilities"), True, lambda c, r0: f"={c}{r0 - 5}+{c}{r0 - 4}+{c}{r0 - 1}"),
            (self._t("Diferença (Activo - CP+Passivo)", "Balance Check Diff"), self._t("Controlo contabilístico (deve ser 0,00)", "Accounting identity check (must equal 0.00)"), True, series_of("balance_diff"), True, lambda c, r0: f"={c}{r0 - 11}-{c}{r0 - 1}"),
        ]

        for label, meaning, is_bold, series, is_total_row, formula_fn in blocks:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            if is_bold and series is None:
                self._style_body_row(ws, row, cols, section=True)
            else:
                for y, val in enumerate(series or []):
                    col_idx = 3 + y
                    col_ltr = get_column_letter(col_idx)
                    val_to_write = formula_fn(col_ltr, row) if formula_fn is not None else val
                    cell = ws.cell(row=row, column=col_idx, value=val_to_write)
                    cell.number_format = self._money_fmt()
                    cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, cols, total=is_total_row)
            row += 1

    # ── 7. KPIs ─────────────────────────────────────────────────────────

    def _sheet_kpis(self, ws) -> None:
        cols = 2 + self.horizon + 1  # rubrica + desc + anos + benchmark
        widths = {"A": 28, "B": 48}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 11
        widths[get_column_letter(cols)] = 12
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 7))
        row = self._sheet_title(
            ws,
            self._t("INDICADORES DE DESEMPENHO (KPIs)", "PERFORMANCE INDICATORS (KPIs)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "KPIs traduzem os valores financeiros em percentagens e rácios. "
                "A descrição indica o que cada indicador mede (margem, retorno, etc.).",
                "KPIs translate financial values into percentages and ratios. "
                "The description states what each indicator measures (margin, return, etc.).",
            ),
            cols=cols,
        )
        headers = self._year_headers(False, with_desc=True) + ["Benchmark"]
        self._write_headers(ws, row, headers)
        row += 1

        rev = self._dre.get("revenue", [0.0] * self.horizon)
        opx = self._dre.get("opex", [0.0] * self.horizon)
        ebitda = self._dre.get("ebitda", [0.0] * self.horizon)
        net = self._dre.get("net", [0.0] * self.horizon)
        inv = self.global_i0 or self.investment or 1.0

        def pct(vals, base):
            return [(v / b * 100 if b else 0.0) for v, b in zip(vals, base)]

        gross_m = pct([r - o for r, o in zip(rev, opx)], rev)
        ebitda_m = pct(ebitda, rev)
        net_m = pct(net, rev)
        roi = [(n / inv * 100.0) for n in net]
        summary_roe = self._opt_num(self.summary.get("roe"))
        summary_roi = self._opt_num(self.summary.get("roi"))
        summary_ebitda = self._opt_num(self.summary.get("ebitda_margin"))

        rows_data = [
            (self._t("Margem Operacional Bruta (%)", "Gross Operating Margin (%)"), self._financial_meaning("margem_bruta_pct"), gross_m, "—"),
            (
                self._t("Margem EBITDA (%)", "EBITDA Margin (%)"),
                self._financial_meaning("margem_ebitda_pct"),
                ebitda_m if any(ebitda_m) else [summary_ebitda or 0.0] * self.horizon,
                "—",
            ),
            (self._t("Margem Líquida (%)", "Net Margin (%)"), self._financial_meaning("margem_liq_pct"), net_m, "—"),
            (self._t("ROE Acumulado (%)", "Cumulative ROE (%)"), self._financial_meaning("roe"), [summary_roe or 0.0] * self.horizon, "—"),
            (self._t("ROI Anual s/ I₀ (%)", "Annual ROI on I₀ (%)"), self._financial_meaning("roi"), roi if any(roi) else [summary_roi or 0.0] * self.horizon, "—"),
        ]
        for label, meaning, series, bench in rows_data:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            for y, val in enumerate(series[: self.horizon]):
                cell = ws.cell(row=row, column=3 + y, value=round(float(val), 4))
                cell.number_format = self._pct_fmt()
                cell.alignment = self._styles["right"]
            ws.cell(row=row, column=cols, value=bench).alignment = self._styles["center"]
            self._style_body_row(ws, row, cols)
            row += 1

        # Indicator catalog from analysis (ALL indicators, no truncation)
        row += 1
        ws.cell(row=row, column=1, value=self._t("Indicadores calculados", "Calculated indicators")).font = self._styles["section"]
        row += 2
        self._write_headers(
            ws,
            row,
            [
                self._t("Código", "Code"),
                self._t("Indicador", "Indicator"),
                self._t("Descrição / Significado", "Description / Meaning"),
                self._t("Valor", "Value"),
                self._t("Unidade", "Unit"),
                self._t("Categoria", "Category"),
            ],
        )
        row += 1
        for ind in self.analysis.indicators:
            label = ind.label or ind.key
            meaning = self._financial_meaning(str(ind.key or "").lower()) or self._t(
                f"Indicador «{label}» da análise do projecto.",
                f"Project analysis indicator «{label}».",
            )
            ws.cell(row=row, column=1, value=ind.key)
            ws.cell(row=row, column=2, value=label)
            ws.cell(row=row, column=3, value=meaning)
            cell = ws.cell(row=row, column=4, value=ind.value if ind.value is not None else "—")
            if isinstance(ind.value, (int, float)):
                cell.number_format = self._money_fmt() if ind.unit in (self.currency, "AOA", "USD", "EUR") else self._pct_fmt()
            ws.cell(row=row, column=5, value=ind.unit)
            ws.cell(row=row, column=6, value=ind.category)
            self._style_body_row(ws, row, 6)
            row += 1

    # ── 8. Viabilidade ──────────────────────────────────────────────────

    def _sheet_viability(self, ws) -> None:
        self._set_widths(ws, {"A": 34, "B": 52, "C": 20, "D": 18, "E": 12})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ANÁLISE DE VIABILIDADE ECONÓMICA", "ECONOMIC FEASIBILITY ANALYSIS"),
            cols=5,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Indicadores-chave oficiais (SSOT). Valores não convergentes (TIR/Payback) são sinalizados claramente sem mascarar como 0.",
                "Official SSOT decision metrics. Non-convergent values (IRR/Payback) are flagged explicitly without masking as 0.",
            ),
            cols=5,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Indicador", "Indicator"),
                self._t("Descrição / Significado", "Description / Meaning"),
                self._t("Valor", "Value"),
                "Benchmark",
                "Status",
            ],
        )
        row += 1

        wacc_opt = self._opt_num(self.assumptions.get("discount_rate"))
        if wacc_opt is None:
            wacc_opt = self._opt_num(self.summary.get("discount_rate"))
        wacc = wacc_opt if wacc_opt is not None else 12.0
        vpl = self._num(self.summary.get("vpl"))
        tir = self._opt_num(self.summary.get("tir"))
        payback = self._opt_num(self.summary.get("payback_years"))
        dpayback = self._opt_num(self.summary.get("payback_discounted_years"))
        roi = self._num(self.summary.get("roi"))
        pi_opt = self._opt_num(self.summary.get("pi"))
        dscr_min = self._opt_num(self.summary.get("dscr_min"))
        dscr_avg = self._opt_num(self.summary.get("dscr_avg"))
        is_viable = bool(self.summary.get("is_viable"))
        i0_val = float(self.global_i0 or self.investment or 0.0)
        pi_val = pi_opt if pi_opt is not None else ((1.0 + vpl / i0_val) if i0_val else 0.0)

        def status_ok(cond: bool) -> str:
            return "OK" if cond else self._t("Rever", "Review")

        tir_disp = (
            f"{tir:.2f}%"
            if tir is not None
            else self._t("Inviável (< 0% / n.c.)", "Unviable (< 0% / n.c.)")
        )
        pb_disp = (
            f"{payback:.2f} {self._t('anos', 'years')}"
            if payback is not None
            else f"> {self.horizon} {self._t('anos', 'years')}"
        )
        dpb_disp = (
            f"{dpayback:.2f} {self._t('anos', 'years')}"
            if dpayback is not None
            else f"> {self.horizon} {self._t('anos', 'years')}"
        )

        rows = [
            (self._t("CAPEX Inicial (4.1)", "Initial CAPEX"), self._t("Soma dos activos fixos", "Sum of fixed assets"), float(self.capex_initial or 0.0), "—", "OK"),
            (self._t("NFM Inicial (NFM₀)", "Initial Working Capital (NFM₀)"), self._t("Fundo de maneio + reserva tesouraria", "Working capital + reserve"), float(self.nfm_initial or 0.0), "—", "OK"),
            (self._t("Investimento Global (I₀ = CAPEX + NFM₀)", "Global Investment (I₀)"), self._t("Base descontada no Ano 0 (FCFF[0])", "Discounted Year-0 capital outflow"), i0_val, "—", "OK"),
            (self._t("WACC (Custo de Capital)", "WACC (Cost of Capital)"), self._financial_meaning("wacc"), f"{wacc:.2f}%", f"{wacc:.2f}%", "OK"),
            ("VPL" if self.lang == "pt" else "NPV", self._financial_meaning("vpl"), vpl, "> 0", status_ok(vpl > 0)),
            ("TIR" if self.lang == "pt" else "IRR", self._financial_meaning("tir"), tir_disp, f"> WACC ({wacc:.2f}%)", status_ok(tir is not None and tir > wacc)),
            (self._t("Payback Simples", "Simple Payback"), self._financial_meaning("payback"), pb_disp, f"<= {self.horizon} {self._t('anos', 'years')}", status_ok(payback is not None and payback <= self.horizon)),
            (self._t("Payback Descontado", "Discounted Payback"), self._t("Recuperação do investimento a valor actual (WACC)", "Present-value investment recovery"), dpb_disp, f"<= {self.horizon} {self._t('anos', 'years')}", status_ok(dpayback is not None and dpayback <= self.horizon)),
            (self._t("ROI Acumulado", "Cumulative ROI"), self._financial_meaning("roi"), f"{roi:.2f}%", "> 0%", status_ok(roi > 0)),
            (self._t("Índice de Lucratividade (IL/PI)", "Profitability Index (PI)"), self._financial_meaning("pi"), f"{pi_val:.2f}x", "> 1.00x", status_ok(pi_val > 1.0)),
            (self._t("DSCR Mínimo / Médio", "Min / Avg DSCR"), self._t("Cobertura mínima do serviço da dívida", "Minimum debt service coverage ratio"), f"{dscr_min:.2f}x / {dscr_avg:.2f}x" if dscr_min is not None and dscr_avg is not None else "—", ">= 1.20x", status_ok(dscr_min is None or dscr_min >= 1.20)),
            (self._t("Veredicto", "Verdict"), self._financial_meaning("veredicto"), self._t("VIÁVEL", "VIABLE") if is_viable else self._t("NÃO VIÁVEL", "NOT VIABLE"), self._t("VPL>0, TIR>WACC, DSCR>=1.2", "NPV>0, IRR>WACC, DSCR>=1.2"), status_ok(is_viable)),
        ]
        for label, meaning, value, bench, st in rows:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            cell = ws.cell(row=row, column=3, value=value)
            if isinstance(value, (int, float)):
                cell.number_format = self._money_fmt()
            ws.cell(row=row, column=4, value=bench)
            st_cell = ws.cell(row=row, column=5, value=st)
            st_cell.font = self._styles["ok"] if st == "OK" else Font(name="Calibri", size=10, bold=True, color=self.DANGER)
            st_cell.alignment = self._styles["center"]
            self._style_body_row(ws, row, 5)
            row += 1

        if self.hash:
            row += 2
            ws.cell(row=row, column=1, value="Hash SHA-256").font = self._styles["muted"]
            ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=5)
            ws.cell(row=row + 1, column=1, value=self.hash).font = Font(name="Consolas", size=8, color=self.MUTED)

    # ── 9. Sensibilidade ────────────────────────────────────────────────

    def _sheet_sensitivity(self, ws) -> None:
        self._set_widths(ws, {"A": 28, "B": 42, "C": 16, "D": 16, "E": 16, "F": 16})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ANÁLISE DE SENSIBILIDADE TORNADO (SSOT)", "TORNADO SENSITIVITY ANALYSIS (SSOT)"),
            cols=6,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Resultados reais recalculados pelo motor Tornado sobre as premissas do projecto (sem multiplicadores fictícios).",
                "Real Tornado sensitivity results recalculated from project assumptions (no synthetic multipliers).",
            ),
            cols=6,
        )

        tornado_npv = (self.sensitivity or {}).get("tornado_npv") or []
        tornado_irr = (self.sensitivity or {}).get("tornado_irr") or []
        sens_items = (self.sensitivity or {}).get("items") or (self.sensitivity or {}).get("variables") or []

        if tornado_npv:
            self._write_headers(
                ws,
                row,
                [
                    self._t("Variável", "Variable"),
                    self._t("Descrição / Significado", "Description / Meaning"),
                    self._t(f"VPL Choque Baixo ({self.currency})", f"Low Shock NPV ({self.currency})"),
                    self._t(f"VPL Base ({self.currency})", f"Base NPV ({self.currency})"),
                    self._t(f"VPL Choque Alto ({self.currency})", f"High Shock NPV ({self.currency})"),
                    self._t(f"Impacto VPL ({self.currency})", f"NPV Impact ({self.currency})"),
                ],
            )
            row += 1
            for item in tornado_npv:
                label = item.get("label") or item.get("key") or "—"
                ws.cell(row=row, column=1, value=label)
                ws.cell(row=row, column=2, value=self._t(f"Sensibilidade recalculada do VPL face a variação em {label}.", f"Recalculated NPV sensitivity to {label}."))
                for c_idx, k in enumerate(("low_npv", "base_npv", "high_npv", "impact"), 3):
                    val = item.get(k)
                    cell = ws.cell(row=row, column=c_idx, value=float(val) if val is not None else "—")
                    if val is not None:
                        cell.number_format = self._money_fmt()
                        cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 6)
                row += 1

        if tornado_irr:
            row += 1
            ws.cell(row=row, column=1, value=self._t("Impacto na TIR (%)", "IRR Impact (%)")).font = self._styles["section"]
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Variável", "Variable"),
                    self._t("Descrição", "Description"),
                    self._t("TIR Choque Baixo (%)", "Low Shock IRR (%)"),
                    self._t("TIR Base (%)", "Base IRR (%)"),
                    self._t("TIR Choque Alto (%)", "High Shock IRR (%)"),
                    self._t("Impacto TIR (pp)", "IRR Impact (pp)"),
                ],
            )
            row += 1
            for item in tornado_irr:
                label = item.get("label") or item.get("key") or "—"
                ws.cell(row=row, column=1, value=label)
                ws.cell(row=row, column=2, value=self._t(f"Sensibilidade da TIR a variação em {label}.", f"IRR sensitivity to {label}."))
                for c_idx, k in enumerate(("low_irr", "base_irr", "high_irr", "impact"), 3):
                    val = item.get(k)
                    cell = ws.cell(row=row, column=c_idx, value=float(val) if val is not None else "—")
                    if val is not None:
                        cell.number_format = self._pct_fmt()
                        cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 6)
                row += 1

        if not tornado_npv and not tornado_irr and not sens_items:
            ws.cell(
                row=row,
                column=1,
                value=self._t(
                    "Nenhuma análise de sensibilidade Tornado registada para esta versão do estudo — execute Sensibilidade na plataforma.",
                    "No Tornado sensitivity analysis recorded for this study version — run Sensitivity in the platform.",
                ),
            )
            self._style_body_row(ws, row, 6)
            row += 1

        if sens_items:
            row += 2
            ws.cell(row=row, column=1, value=self._t("Variáveis analisadas", "Analysed variables")).font = self._styles["section"]
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Variável", "Variable"),
                    self._t("Descrição / Significado", "Description / Meaning"),
                    self._t("Choque baixo", "Low shock"),
                    self._t("Choque alto", "High shock"),
                ],
            )
            row += 1
            for item in sens_items[:20]:
                if isinstance(item, dict):
                    name = item.get("label") or item.get("key") or "—"
                    meaning = item.get("description") or self._financial_meaning("cenario") or self._t(
                        f"Variável de sensibilidade: {name}.",
                        f"Sensitivity variable: {name}.",
                    )
                    ws.cell(row=row, column=1, value=name)
                    ws.cell(row=row, column=2, value=meaning)
                    ws.cell(row=row, column=3, value=str(item.get("shock_low_pct", "")))
                    ws.cell(row=row, column=4, value=str(item.get("shock_high_pct", "")))
                    self._style_body_row(ws, row, 4)
                    row += 1

    # ── 10. Financiamento ───────────────────────────────────────────────

    def _sheet_financing(self, ws) -> None:
        self._set_widths(ws, {"A": 28, "B": 48, "C": 16, "D": 12, "E": 14, "F": 16})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ESTRUTURA DE FINANCIAMENTO E DÍVIDA (SSOT)", "FINANCING STRUCTURE & DEBT (SSOT)"),
            cols=6,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Origem dos fundos sobre o Investimento Global (I₀) e tabela oficial de serviço da dívida (Price/SAC).",
                "Capital structure over Global Investment (I₀) and authoritative debt service schedule (Price/SAC).",
            ),
            cols=6,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Fonte", "Source"),
                self._t("Descrição / Significado", "Description / Meaning"),
                self._t(f"Valor ({self.currency})", f"Amount ({self.currency})"),
                "%",
                self._t("Custo (%)", "Cost (%)"),
            ],
        )
        row += 1

        int_opt = self._opt_num(self.assumptions.get("interest_rate"))
        interest = int_opt if int_opt is not None else 15.0
        wacc_opt = self._opt_num(self.assumptions.get("discount_rate")) or self._opt_num(self.summary.get("discount_rate"))
        wacc = wacc_opt if wacc_opt is not None else 12.0

        equity_amt = getattr(self, "_equity0", None)
        debt_amt = getattr(self, "_debt0", None)
        if equity_amt is None or debt_amt is None:
            dr_opt = self._opt_num(self.summary.get("debt_ratio"))
            if dr_opt is None:
                dr_opt = self._opt_num(self.assumptions.get("debt_ratio"))
            dr = (dr_opt if dr_opt is not None else 40.0) / 100.0
            i0_val = float(self.global_i0 or self.investment or 0.0)
            debt_amt = round(i0_val * dr, 2)
            equity_amt = round(i0_val - debt_amt, 2)

        total = (equity_amt or 0.0) + (debt_amt or 0.0)
        amort_sys = str(self.assumptions.get("amortization_system") or self.summary.get("amortization_system") or "price").upper()

        sources = [
            (self._t("Capital Próprio", "Equity"), self._financial_meaning("fonte_equity"), equity_amt, wacc),
            (self._t(f"Dívida Bancária ({amort_sys})", f"Bank Debt ({amort_sys})"), self._financial_meaning("fonte_divida"), debt_amt, interest),
        ]
        src_start = row
        for name, meaning, amount, cost in sources:
            pct = (amount / total * 100.0) if total else 0.0
            ws.cell(row=row, column=1, value=name)
            ws.cell(row=row, column=2, value=meaning)
            cell = ws.cell(row=row, column=3, value=round(float(amount), 2))
            cell.number_format = self._money_fmt()
            ws.cell(row=row, column=4, value=round(pct, 2)).number_format = self._pct_fmt()
            ws.cell(row=row, column=5, value=round(float(cost), 2)).number_format = self._pct_fmt()
            self._style_body_row(ws, row, 5)
            row += 1
        src_end = row - 1
        ws.cell(row=row, column=1, value=self._t("TOTAL FINANCIAMENTO (I₀)", "TOTAL FINANCING (I₀)"))
        ws.cell(row=row, column=2, value=self._t("Igual ao Investimento Global (CAPEX + NFM₀)", "Equals Global Investment (CAPEX + NFM₀)"))
        c_tot = ws.cell(row=row, column=3, value=f"=SUM(C{src_start}:C{src_end})")
        c_tot.number_format = self._money_fmt()
        c_pct = ws.cell(row=row, column=4, value=f"=SUM(D{src_start}:D{src_end})")
        c_pct.number_format = self._pct_fmt()
        ws.cell(row=row, column=5, value="—").alignment = self._styles["center"]
        self._style_body_row(ws, row, 5, total=True)
        row += 1

        row += 2
        ws.cell(row=row, column=1, value=self._t(f"Tabela de Amortização Bancária ({amort_sys})", f"Debt Amortization Schedule ({amort_sys})")).font = self._styles["section"]
        row += 1
        row = self._intro(
            ws,
            row,
            self._t(
                "Valores exactos do motor financeiro oficial: Saldo Inicial − Amortização = Saldo Final; Prestação = Amortização + Juros.",
                "Exact authoritative engine schedule: Opening − Principal = Closing; Payment = Principal + Interest.",
            ),
            cols=6,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Ano", "Year"),
                self._t("Saldo Inicial", "Opening Balance"),
                self._t("Amortização (capital)", "Principal repayment"),
                self._t("Juros", "Interest"),
                self._t("Prestação", "Payment"),
                self._t("Saldo Final", "Closing Balance"),
            ],
        )
        row += 1

        cf_prin = self._cf_series("debt_principal")
        cf_int = self._cf_series("interest")
        cf_bal = self._cf_series("debt_balance")
        open_bal = float(cf_bal[0]) if cf_bal else float(debt_amt or 0.0)

        for y in range(1, self.horizon + 1):
            prin_y = float(cf_prin[y]) if y < len(cf_prin) else 0.0
            int_y = float(cf_int[y]) if y < len(cf_int) else 0.0
            close_y = float(cf_bal[y]) if y < len(cf_bal) else max(0.0, round(open_bal - prin_y, 2))
            ws.cell(row=row, column=1, value=self._t(f"Ano {y}", f"Year {y}"))
            c_open = ws.cell(row=row, column=2, value=round(open_bal, 2))
            c_prin = ws.cell(row=row, column=3, value=round(prin_y, 2))
            c_int = ws.cell(row=row, column=4, value=round(int_y, 2))
            c_pay = ws.cell(row=row, column=5, value=f"=C{row}+D{row}")
            c_cls = ws.cell(row=row, column=6, value=f"=B{row}-C{row}")
            for cell in (c_open, c_prin, c_int, c_pay, c_cls):
                cell.number_format = self._money_fmt()
            self._style_body_row(ws, row, 6)
            open_bal = close_y
            row += 1

    # ── 11. Premissas ───────────────────────────────────────────────────

    def _sheet_assumptions(self, ws) -> None:
        self._set_widths(ws, {"A": 38, "B": 20, "C": 55})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("PREMISSAS E METODOLOGIA", "ASSUMPTIONS AND METHODOLOGY"),
            cols=3,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Parâmetros exactos utilizados pelo motor financeiro oficial (sem coerção de valores 0%).",
                "Exact parameters consumed by the authoritative financial engine (no 0% coercion).",
            ),
            cols=3,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Premissa", "Assumption"),
                self._t("Valor", "Value"),
                self._t("Fonte / Metodologia", "Source / Methodology"),
            ],
        )
        row += 1

        a = self.assumptions

        def pct_disp(k: str, default_v: float) -> str:
            v = self._opt_num(a.get(k))
            return f"{(v if v is not None else default_v):g}%"

        def int_disp(k: str, default_v: int, unit: str) -> str:
            v = self._opt_num(a.get(k))
            return f"{int(v if v is not None else default_v)} {unit}"

        wacc_v = self._opt_num(a.get("discount_rate"))
        if wacc_v is None:
            wacc_v = self._opt_num(self.summary.get("discount_rate"))

        stock_d = self._opt_num(a.get("nfm_stock_days"))
        pmr_d = self._opt_num(a.get("nfm_receivable_days"))
        pmp_d = self._opt_num(a.get("nfm_payable_days"))
        res_m = self._opt_num(a.get("treasury_reserve_months"))
        rows = [
            (self._t("Inflação Anual", "Annual Inflation"), pct_disp("inflation_rate", 10.0), self._t("Pressuposto macroeconómico", "Macroeconomic assumption")),
            (self._t("Taxa de Juro (Financiamento)", "Interest Rate (Financing)"), pct_disp("interest_rate", 15.0), self._t("Taxa contratual anual da dívida", "Contractual annual debt interest rate")),
            (self._t("Taxa de Imposto Industrial", "Corporate Tax Rate"), pct_disp("tax_rate", 25.0), self._t("Imposto sobre lucros tributáveis", "Tax on EBT")),
            (self._t("Taxa de Desconto (WACC)", "Discount Rate (WACC)"), f"{(wacc_v if wacc_v is not None else 12.0):g}%", self._t("Custo médio ponderado de capital", "Weighted average cost of capital")),
            (self._t("Crescimento da Receita", "Revenue Growth"), pct_disp("revenue_growth_rate", 8.0), self._t("Taxa de crescimento anual das vendas", "Annual revenue growth rate")),
            (self._t("Crescimento do OPEX", "OPEX Growth"), pct_disp("opex_growth_rate", 5.0), self._t("Taxa de crescimento anual dos custos", "Annual OPEX growth rate")),
            (self._t("Peso da Dívida", "Debt Weight"), pct_disp("debt_ratio", 40.0), self._t("Estrutura de capital alvo", "Target capital structure")),
            (self._t("Sistema de Amortização Bancária", "Debt Amortization System"), str(a.get("amortization_system") or "price").upper(), self._t("Sistema Price (prestações constantes) ou SAC", "Price or Constant Amortization (SAC)")),
            (self._t("Prazo / Carência do Empréstimo", "Loan Term / Grace Period"), f"{int_disp('loan_term_years', self.horizon, self._t('anos', 'yrs'))} / {int_disp('grace_period_years', 0, self._t('anos', 'yrs'))}", self._t("Condições contratuais do financiamento", "Debt contract terms")),
            (self._t("Vida Útil / Valor Residual", "Useful Life / Salvage Value"), f"{int_disp('depreciation_years', 5, self._t('anos', 'yrs'))} / {pct_disp('salvage_value_pct', 10.0)}", self._t("Depreciação linear sobre base depreciável", "Straight-line over depreciable basis")),
            (self._t("Dias NFM (Stock / PMR / PMP)", "WC Days (Inv / AR / AP)"), f"{int(stock_d if stock_d is not None else 30)} / {int(pmr_d if pmr_d is not None else 15)} / {int(pmp_d if pmp_d is not None else 30)}", self._t("Parametrização de Fundo de Maneio", "Working capital cycle parameters")),
            (self._t("Reserva de Tesouraria", "Treasury Reserve"), f"{(res_m if res_m is not None else 1.5):g} {self._t('meses OPEX', 'months OPEX')}", self._t("Reserva mínima integrada na NFM₀", "Minimum cash reserve in initial WC")),
            (self._t("Horizonte de Projecção", "Projection Horizon"), f"{self.horizon} {self._t('anos', 'years')}", self._t("Período de avaliação do projecto", "Project evaluation period")),
            (self._t("Moeda / Sector / País", "Currency / Sector / Country"), f"{self.currency} · {self.sector} · {self.country}", self._t("Identificação do projecto", "Project metadata")),
        ]
        for label, value, source in rows:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=value)
            ws.cell(row=row, column=3, value=source)
            self._style_body_row(ws, row, 3)
            row += 1

        op_drivers = a.get("operational_drivers")
        if isinstance(op_drivers, dict) and op_drivers:
            from app.domain.catalog.sector_templates import SectorTemplateRegistry

            spec = SectorTemplateRegistry.resolve(str(a.get("sector") or self.raw_sector or self.sector))
            row += 1
            ws.cell(
                row=row,
                column=1,
                value=self._t(
                    f"Modelo Operacional Sectorial ({spec.template_id} · {spec.label_pt})",
                    f"Sector Operational Model ({spec.template_id} · {spec.label_en})",
                ),
            ).font = self._styles["section"]
            row += 1
            for fspec in spec.operational_fields:
                raw_v = op_drivers.get(fspec.key)
                if raw_v is None:
                    continue
                ws.cell(row=row, column=1, value=fspec.label_en if self.lang == "en" else fspec.label_pt)
                ws.cell(row=row, column=2, value=f"{raw_v} {fspec.unit}")
                ws.cell(
                    row=row,
                    column=3,
                    value=spec.revenue_formula_en if self.lang == "en" else spec.revenue_formula_pt,
                )
                self._style_body_row(ws, row, 3)
                row += 1

        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
        op_drivers = (self.assumptions or {}).get("operational_drivers") if isinstance(self.assumptions, dict) else None
        cf_obj = getattr(self.analysis, "cash_flows", None)
        cf_dict = (
            cf_obj.to_dict()
            if hasattr(cf_obj, "to_dict")
            else (cf_obj if isinstance(cf_obj, dict) else None)
        )
        sec_kpis = compute_sector_specific_kpis(
            self.raw_sector or self.sector,
            op_drivers,
            cash_flows=cf_dict,
            indicators_summary=self.summary,
            currency=self.currency,
            language=self.lang,
        ) or self.summary.get("sector_kpis") or []
        if sec_kpis:
            row += 1
            ws.cell(row=row, column=1, value=self._t("KPIs ESPECÍFICOS DO SECTOR (MANUAL BANCÁVEL)", "SECTOR-SPECIFIC KPIs")).font = self._styles["section"]
            row += 1
            self._write_headers(ws, row, [self._t("KPI Sectorial", "Sector KPI"), self._t("Valor Apurado", "Value"), self._t("Fórmula", "Formula")])
            row += 1
            for sk in sec_kpis:
                val = sk.get("value")
                unit = str(sk.get("unit") or "")
                val_txt = f"{val:,.2f} {unit}".strip() if isinstance(val, (int, float)) else str(val or "—")
                ws.cell(row=row, column=1, value=sk.get("label_en") if self.lang == "en" else sk.get("label_pt"))
                ws.cell(row=row, column=2, value=val_txt)
                ws.cell(row=row, column=3, value=sk.get("formula") or "")
                self._style_body_row(ws, row, 3)
                row += 1

        row += 2
        note = self._t(
            "Documento gerado automaticamente pela plataforma ViabilizA+ África. "
            "Confidencial — uso interno e apresentação a investidores/bancos.",
            "Document automatically generated by ViabilizA+ África. "
            "Confidential — internal use and presentation to investors/banks.",
        )
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
        ws.cell(row=row, column=1, value=note).font = self._styles["muted"]

    # ── 12. Reconciliação ───────────────────────────────────────────────

    def _sheet_reconciliation(self, ws) -> None:
        self._set_widths(ws, {"A": 8, "B": 38, "C": 18, "D": 18, "E": 12, "F": 36})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("CONTROLOS DE RECONCILIAÇÃO E AUDITORIA (SSOT)", "RECONCILIATION & AUDIT CONTROLS (SSOT)"),
            cols=6,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Verifica automaticamente a coerência matemática e contabilística entre CAPEX, NFM, Financiamento, DRE, Fluxos de Caixa e Balanço.",
                "Automatically verifies mathematical and accounting consistency across CAPEX, WC, Financing, P&L, Cash Flow and Balance Sheet.",
            ),
            cols=6,
        )
        self._write_headers(
            ws,
            row,
            [
                "#",
                self._t("Controlo de Reconciliação", "Reconciliation Control"),
                self._t("Esperado", "Expected"),
                self._t("Obtido", "Actual"),
                "Status",
                self._t("Detalhe", "Detail"),
            ],
        )
        row += 1

        checks = (self.reconciliation or {}).get("checks") or []
        if not checks:
            ws.cell(row=row, column=1, value="—")
            ws.cell(
                row=row,
                column=2,
                value=self._t(
                    "Sem matriz de reconciliação armazenada (análise anterior à auditoria).",
                    "No stored reconciliation matrix (legacy analysis).",
                ),
            )
            self._style_body_row(ws, row, 6)
            return

        for chk in checks:
            passed = bool(chk.get("passed"))
            ws.cell(row=row, column=1, value=chk.get("control_id")).alignment = self._styles["center"]
            ws.cell(row=row, column=2, value=chk.get("name"))
            ws.cell(row=row, column=3, value=str(chk.get("expected", "")))
            ws.cell(row=row, column=4, value=str(chk.get("actual", "")))
            st_cell = ws.cell(row=row, column=5, value="PASS" if passed else "FAIL")
            st_cell.font = self._styles["ok"] if passed else Font(name="Calibri", size=10, bold=True, color=self.DANGER)
            st_cell.alignment = self._styles["center"]
            ws.cell(row=row, column=6, value=str(chk.get("detail", "")))
            self._style_body_row(ws, row, 6)
            row += 1
