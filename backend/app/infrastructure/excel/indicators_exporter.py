from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.application.interfaces.financial_calculator import FinancialAnalysisResult
from app.domain.catalog.report_i18n_fr import (
    normalize_report_lang,
    translate_en_to_fr_report_text,
    trilingue,
)
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)
from app.infrastructure.security.input_sanitizers import (
    sanitize_spreadsheet_cell,
    sanitize_workbook_dangerous_formulas,
)


class IndicatorsExcelExporter:
    """Exportação Excel no modelo institucional ViabilizA+ (12 planilhas).

    Estrutura alinhada a ViabilizA_Estudo_Viabilidade:
    Índice · CAPEX · OPEX · DRE · Cash Flow · Balanço · KPIs ·
    Viabilidade · Sensibilidade · Financiamento · Premissas · Reconciliação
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

    @staticmethod
    def _scale_analysis_for_fx(
        analysis: FinancialAnalysisResult,
        fx: float,
        cost_items: list[dict],
        sensitivity: dict,
        assumptions: dict,
        investment_amount: float | None,
    ) -> tuple[FinancialAnalysisResult, list[dict], dict, dict, float | None]:
        """Escala valores monetários para a moeda do relatório quando exchange_rate != 1."""
        if abs(fx - 1.0) <= 1e-9:
            return analysis, cost_items, sensitivity, assumptions, investment_amount

        from copy import deepcopy
        from app.application.interfaces.financial_calculator import IndicatorResult

        cf_copy = deepcopy(analysis.cash_flows)
        money_cf_lists = (
            "revenue", "opex", "ebitda", "depreciation", "ebit", "interest",
            "ebt", "tax", "net_income", "free_cash_flow", "cumulative_fcf",
            "fcfe", "cfads", "debt_principal", "debt_service", "debt_balance",
            "working_capital", "delta_working_capital", "closing_cash",
        )
        for attr in money_cf_lists:
            arr = getattr(cf_copy, attr, None)
            if isinstance(arr, list):
                setattr(cf_copy, attr, [round(float(v) * fx, 2) for v in arr])
        for scalar in ("capex_initial", "nfm_initial", "global_investment_i0", "salvage_terminal"):
            val = getattr(cf_copy, scalar, None)
            if val is not None:
                setattr(cf_copy, scalar, round(float(val) * fx, 2))
        if isinstance(getattr(cf_copy, "balance_sheet", None), list):
            scaled_bs = []
            for row in cf_copy.balance_sheet:
                if isinstance(row, dict):
                    nr = {
                        k: (round(float(v) * fx, 2) if k != "year" and isinstance(v, (int, float)) else v)
                        for k, v in row.items()
                    }
                    scaled_bs.append(nr)
                else:
                    scaled_bs.append(row)
            cf_copy.balance_sheet = scaled_bs

        sum_copy = dict(analysis.summary or {})
        for k in (
            "vpl", "npv", "initial_investment", "capex_total", "opex_y1", "opex_annual",
            "total_revenue_y1", "ebitda_y1", "debt_amount", "equity_amount", "nfm_initial",
            "global_investment_i0", "working_capital_y1",
        ):
            if sum_copy.get(k) is not None:
                try:
                    sum_copy[k] = round(float(sum_copy[k]) * fx, 2)
                except (TypeError, ValueError):
                    pass

        _AFRICA_CCY_TOKENS = (
            "AOA", "KZ", "USD", "EUR", "ZAR", "MZN", "NAD", "BWP", "ZMW",
            "XOF", "XAF", "KES", "NGN", "GHS", "EGP", "MAD", "TZS", "UGX",
            "RWF", "CDF", "CVE", "STN", "SZL", "LSL", "SCR", "MWK", "MGA",
            "KMF", "ETB",
        )
        scaled_inds = []
        for ind in analysis.indicators:
            u = str(getattr(ind, "unit", "") or "").upper()
            v = getattr(ind, "value", None)
            if v is not None and any(cur in u for cur in _AFRICA_CCY_TOKENS):
                try:
                    v = round(float(v) * fx, 2)
                except (TypeError, ValueError):
                    pass
            scaled_inds.append(
                IndicatorResult(
                    key=ind.key,
                    label=ind.label,
                    value=v,
                    unit=ind.unit,
                    category=ind.category,
                )
            )

        scaled_by_cat: dict[str, list[IndicatorResult]] = {}
        for ind in scaled_inds:
            cat = str(getattr(ind, "category", "") or "other")
            scaled_by_cat.setdefault(cat, []).append(ind)

        scaled_analysis = FinancialAnalysisResult(
            indicators=scaled_inds,
            indicators_by_category=scaled_by_cat if scaled_by_cat else dict(analysis.indicators_by_category or {}),
            cash_flows=cf_copy,
            summary=sum_copy,
        )
        scaled_items = []
        for it in cost_items:
            nit = dict(it)
            for k in ("unit_price", "total_amount", "total"):
                if nit.get(k) is not None:
                    try:
                        nit[k] = round(float(nit[k]) * fx, 2)
                    except (TypeError, ValueError):
                        pass
            scaled_items.append(nit)

        scaled_assump = dict(assumptions or {})
        for k in ("initial_working_capital", "capex_total", "annual_revenue_y1"):
            if scaled_assump.get(k) is not None:
                try:
                    scaled_assump[k] = round(float(scaled_assump[k]) * fx, 2)
                except (TypeError, ValueError):
                    pass

        _SENS_MONEY_KEYS = {"base_npv", "low_npv", "high_npv", "impact", "npv_low", "npv_high", "npv", "delta_npv"}

        def _scale_sens(obj: Any) -> Any:
            if isinstance(obj, dict):
                out_d = {}
                for sk, sv in obj.items():
                    if sk in _SENS_MONEY_KEYS and isinstance(sv, (int, float)):
                        out_d[sk] = round(float(sv) * fx, 2)
                    else:
                        out_d[sk] = _scale_sens(sv)
                return out_d
            if isinstance(obj, list):
                return [_scale_sens(el) for el in obj]
            return obj

        scaled_sens = _scale_sens(sensitivity or {}) if sensitivity else {}
        scaled_inv = round(float(investment_amount) * fx, 2) if investment_amount is not None else None
        return scaled_analysis, scaled_items, scaled_sens, scaled_assump, scaled_inv

    def export(
        self,
        analysis: FinancialAnalysisResult,
        *,
        project_name: str,
        company_name: str | None = None,
        sector: str | None = None,
        country: str | None = None,
        currency: str = "AOA",
        exchange_rate: float = 1.0,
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
        branding: dict | None = None,
        project_mode: str | None = None,
    ) -> bytes:
        fx = float(exchange_rate or 1.0)
        analysis, eff_items, eff_sens, eff_assump, eff_inv = self._scale_analysis_for_fx(
            analysis, fx, cost_items or [], sensitivity or {}, assumptions or {}, investment_amount
        )
        self.lang = normalize_report_lang(language)
        self.currency = currency or "AOA"
        self.exchange_rate = fx
        self.assumptions = eff_assump
        self.cost_items = [
            {
                k: (
                    sanitize_spreadsheet_cell(v)
                    if isinstance(v, str)
                    and k
                    in (
                        "name",
                        "description",
                        "category",
                        "subcategory",
                        "supplier",
                        "unit",
                        "notes",
                        "cost_center",
                        "asset_class",
                        "code",
                    )
                    else v
                )
                for k, v in it.items()
            }
            if isinstance(it, dict)
            else it
            for it in eff_items
        ]
        self.sensitivity = eff_sens
        self.reconciliation = reconciliation or {}
        self.branding = dict(branding) if isinstance(branding, dict) else {}
        self.project_mode = project_mode or "greenfield"
        self.generated_at = analysis_date or datetime.now(timezone.utc)
        self.project_name = str(sanitize_spreadsheet_cell(project_name))
        self.company_name = str(sanitize_spreadsheet_cell(company_name or "—"))
        self.raw_sector = (sector or "").lower().strip()
        self.sector = str(sanitize_spreadsheet_cell((sector or "—").replace("_", " ").title()))
        self.country = str(sanitize_spreadsheet_cell(country or "—"))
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

        idx_ws = wb.active
        capex_ws = wb.create_sheet("CAPEX")
        opex_ws = wb.create_sheet("OPEX")
        dre_ws = wb.create_sheet(self._t("DRE", "DRE", "Compte de Résultat"))
        cf_ws = wb.create_sheet(self._t("Cash Flow", "Cash Flow", "Flux de Trésorerie"))
        bal_ws = wb.create_sheet(self._t("Balanço", "Balance", "Bilan"))
        kpi_ws = wb.create_sheet("KPIs")
        viab_ws = wb.create_sheet(self._t("Viabilidade", "Feasibility", "Faisabilité"))
        sens_ws = wb.create_sheet(self._t("Sensibilidade", "Sensitivity", "Sensibilité"))
        fin_ws = wb.create_sheet(self._t("Financiamento", "Financing", "Financement"))
        assump_ws = wb.create_sheet(self._t("Premissas", "Assumptions", "Hypothèses"))
        rec_ws = wb.create_sheet(self._t("Reconciliação", "Reconciliation", "Réconciliation"))

        # Populate Premissas/Assumptions first so DRE, Cash Flow and Viabilidade can reference live parameter cells
        self._sheet_assumptions(assump_ws)
        self._sheet_capex(capex_ws)
        self._sheet_opex(opex_ws)
        self._sheet_dre(dre_ws)
        self._sheet_cash_flow(cf_ws)
        self._sheet_balance(bal_ws)
        self._sheet_kpis(kpi_ws)
        self._sheet_viability(viab_ws)
        self._sheet_sensitivity(sens_ws)
        self._sheet_financing(fin_ws)
        self._sheet_reconciliation(rec_ws)
        self._sheet_index(idx_ws)
        # Institucionalização de impressão & navegação nas 12 folhas (landscape fit-to-width + footer Pág X/N + cores de separador)
        _tab_colors = {
            idx_ws: "0F2B46",
            assump_ws: "1E3A5F",
            capex_ws: "059669",
            opex_ws: "0D9488",
            dre_ws: "0F2B46",
            cf_ws: "047857",
            bal_ws: "0F2B46",
            kpi_ws: "C6A43F",
            viab_ws: "C6A43F",
            sens_ws: "D97706",
            fin_ws: "334155",
            rec_ws: "059669",
        }
        _page_lbl = self._t("Página &P de &N", "Page &P of &N", "Page &P sur &N")
        for _ws in wb.worksheets:
            _ws.sheet_properties.tabColor = _tab_colors.get(_ws, "475569")
            _ws.page_setup.orientation = _ws.ORIENTATION_LANDSCAPE
            _ws.page_setup.paperSize = _ws.PAPERSIZE_A4
            _ws.sheet_properties.pageSetUpPr.fitToPage = True
            _ws.page_setup.fitToWidth = 1
            _ws.page_setup.fitToHeight = 0
            _ws.oddFooter.left.text = f"ViabilizA+ — {project_name}"
            _ws.oddFooter.center.text = _page_lbl
            _ws.oddFooter.right.text = f"{currency}"
        sanitize_workbook_dangerous_formulas(wb)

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

    def _t(self, pt: str, en: str, fr: str | None = None) -> str:
        return trilingue(self.lang, pt, en, fr)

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
            f"Modèle Excel · {self.project_name} · {date_str}",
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
            f"Projet : {self.project_name}  |  Promoteur : {self.company_name}  |  Devise : {self.currency}",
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
        label = self._t("Rubrica", "Item", "Poste")
        years = []
        start = 0 if include_year0 else 1
        for y in range(start, self.horizon + 1):
            years.append(self._t(f"Ano {y}", f"Year {y}", f"Année {y}"))
        if with_desc:
            return [label, self._t("Descrição / Significado", "Description / Meaning", "Description / Signification"), *years]
        return [label, *years]

    def _year_value_col(self, year_index: int, *, with_desc: bool = True) -> int:
        """1-based column for year_index (0 = first year column in the series)."""
        return (3 if with_desc else 2) + year_index

    def _item_label(self, item: dict) -> tuple[str, str, str]:
        """Return (category, description, meaning) for a cost item."""
        category = (item.get("category") or "").strip() or self._t("Sem categoria", "Uncategorised", "Sans catégorie")
        description = (item.get("description") or "").strip()
        if not description:
            description = category
        unit = (item.get("unit") or "").strip()
        meaning = self._capex_opex_meaning(category, description, item.get("item_type"))
        if unit:
            meaning = f"{meaning} · {self._t('Unidade', 'Unit', 'Unité')}: {unit}"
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
        rules_fr = [
            (("vente", "recette", "chiffre", "sale", "revenue"), "Chiffre d’affaires / vente liée à l’exploitation du projet."),
            (("matière", "matiere", "intrant", "raw", "material"), "Coût des matières premières ou intrants de production."),
            (("personnel", "salaire", "main", "payroll", "salary"), "Charges de personnel / main-d’œuvre."),
            (("énergie", "energie", "eau", "carbur", "energy", "water"), "Coût des fluides et utilités (énergie, eau, carburant)."),
            (("mainten", "entret", "répar", "repair"), "Coût de maintenance et de réparation des actifs."),
            (("transport", "logist", "fret", "freight"), "Coût de transport et de logistique."),
            (("market", "publicit", "promo"), "Dépenses de marketing et promotion commerciale."),
            (("assur", "insur"), "Prime d’assurance du projet et des actifs."),
            (("admin", "bureau", "office"), "Frais administratifs et de support."),
            (("terrain", "bâtiment", "batiment", "travaux", "construc", "land", "build"), "Investissement en terrains, génie civil ou bâtiments."),
            (("équip", "equip", "machine", "tracteur", "tractor"), "Investissement en équipements productifs."),
            (("véhicule", "vehicule", "flotte", "vehicle", "fleet"), "Investissement en véhicules / transport."),
            (("it", "logiciel", "système", "system", "tech"), "Investissement en technologies et systèmes."),
            (("licen", "étude", "etude", "permis", "study"), "Licences, études ou frais pré-opérationnels."),
        ]
        if self.lang == "en":
            rules = rules_en
        elif self.lang == "fr":
            rules = rules_fr
        else:
            rules = rules_pt
        for keys, meaning in rules:
            if any(k in text for k in keys):
                return meaning

        if is_capex:
            return self._t(
                f"Investimento CAPEX na rubrica «{category}»: {description}.",
                f"CAPEX investment under «{category}»: {description}.",
                f"Investissement CAPEX sous «{category}» : {description}.",
            )
        return self._t(
            f"Custo operacional OPEX na rubrica «{category}»: {description}.",
            f"Operating OPEX cost under «{category}»: {description}.",
            f"Coût opérationnel OPEX sous «{category}» : {description}.",
        )

    def _financial_meaning(self, key: str) -> str:
        meanings = {
            "receita": self._t(
                "Vendas / receitas operacionais do projecto (preço × volume projetado).",
                "Project operating sales / revenue (price × projected volume).",
                "Ventes / chiffre d’affaires d’exploitation du projet (prix × volume projeté).",
            ),
            "custos_var": self._t(
                "Custos que variam com a produção/vendas (ex.: matérias-primas, comissões).",
                "Costs that vary with production/sales (e.g. raw materials, commissions).",
                "Coûts variant avec la production/les ventes (ex. : matières premières, commissions).",
            ),
            "margem_bruta": self._t(
                "Receita menos custos variáveis — capacidade de cobrir custos fixos.",
                "Revenue minus variable costs — ability to cover fixed costs.",
                "Chiffre d’affaires moins coûts variables — capacité à couvrir les coûts fixes.",
            ),
            "custos_fixos": self._t(
                "Custos estáveis no curto prazo (pessoal base, rendas, seguros fixos).",
                "Short-term stable costs (base payroll, rents, fixed insurance).",
                "Coûts stables à court terme (salaires de base, loyers, assurances fixes).",
            ),
            "desp_op": self._t(
                "Despesas de suporte à operação (admin, marketing, serviços gerais).",
                "Operating support expenses (admin, marketing, general services).",
                "Dépenses de support à l’exploitation (administration, marketing, services généraux).",
            ),
            "ebitda": self._t(
                "Resultado operacional antes de juros, impostos, depreciação e amortização.",
                "Operating result before interest, tax, depreciation and amortisation.",
                "Résultat d’exploitation avant intérêts, impôts, dépréciations et amortissements.",
            ),
            "amort": self._t(
                "Depreciação/amortização dos activos CAPEX ao longo da vida útil.",
                "Depreciation/amortisation of CAPEX assets over useful life.",
                "Dotations aux amortissements des actifs CAPEX sur leur durée de vie utile.",
            ),
            "ebit": self._t(
                "Resultado operacional após depreciação (antes de juros e impostos).",
                "Operating result after depreciation (before interest and tax).",
                "Résultat d’exploitation après amortissements (avant intérêts et impôts).",
            ),
            "juros": self._t(
                "Encargos financeiros da dívida / financiamento bancário.",
                "Financial charges from debt / bank financing.",
                "Charges financières de la dette / du financement bancaire.",
            ),
            "ebt": self._t(
                "Resultado antes de impostos.",
                "Earnings before tax.",
                "Résultat avant impôts.",
            ),
            "impostos": self._t(
                "Imposto industrial / IRC estimado sobre o resultado tributável.",
                "Estimated corporate tax on taxable income.",
                "Impôt sur les sociétés estimé sur le résultat imposable.",
            ),
            "liquido": self._t(
                "Lucro (ou prejuízo) líquido do exercício após impostos.",
                "Net profit (or loss) for the period after tax.",
                "Bénéfice (ou perte) net de l’exercice après impôts.",
            ),
            "fco": self._t(
                "Caixa gerado pela operação corrente.",
                "Cash generated by ongoing operations.",
                "Trésorerie générée par l’exploitation courante.",
            ),
            "capex_cf": self._t(
                "Saída de caixa para investimento em activos fixos (CAPEX).",
                "Cash outflow for fixed-asset investment (CAPEX).",
                "Sortie de trésorerie pour l’investissement en immobilisations (CAPEX).",
            ),
            "wc": self._t(
                "Variação do fundo de maneio (clientes, stocks, fornecedores).",
                "Working-capital change (receivables, inventory, payables).",
                "Variation du besoin en fonds de roulement (clients, stocks, fournisseurs).",
            ),
            "equity": self._t(
                "Entrada de capital próprio dos promotores/accionistas.",
                "Equity injection from promoters/shareholders.",
                "Apport en capitaux propres des promoteurs/actionnaires.",
            ),
            "divida": self._t(
                "Entrada de financiamento bancário ou de terceiros.",
                "Inflow from bank or third-party financing.",
                "Entrée de financement bancaire ou de tiers.",
            ),
            "amort_divida": self._t(
                "Reembolso do capital da dívida (não inclui juros).",
                "Debt principal repayment (excludes interest).",
                "Remboursement du principal de la dette (hors intérêts).",
            ),
            "fcf": self._t(
                "Fluxo de caixa livre disponível após investimentos e financiamento.",
                "Free cash flow available after investing and financing.",
                "Flux de trésorerie disponible après investissements et financement.",
            ),
            "ativo_fixo": self._t(
                "Valor bruto dos activos de investimento (CAPEX).",
                "Gross value of investment assets (CAPEX).",
                "Valeur brute des actifs d’investissement (CAPEX).",
            ),
            "amort_acum": self._t(
                "Depreciação acumulada dos activos fixos.",
                "Accumulated depreciation of fixed assets.",
                "Amortissements cumulés des immobilisations.",
            ),
            "caixa": self._t(
                "Disponibilidades de caixa e equivalentes.",
                "Cash and cash equivalents.",
                "Disponibilités de trésorerie et équivalents.",
            ),
            "passivo": self._t(
                "Obrigações financeiras de médio/longo prazo (dívida).",
                "Medium/long-term financial obligations (debt).",
                "Obligations financières à moyen/long terme (dette).",
            ),
            "pl": self._t(
                "Capital próprio + resultados acumulados.",
                "Equity capital + retained earnings.",
                "Capital social + résultats cumulés.",
            ),
            "wacc": self._t(
                "Custo médio ponderado de capital usado para descontar fluxos futuros.",
                "Weighted average cost of capital used to discount future cash flows.",
                "Coût moyen pondéré du capital utilisé pour actualiser les flux futurs.",
            ),
            "vpl": self._t(
                "Valor presente líquido dos fluxos de caixa menos o investimento inicial. >0 cria valor.",
                "Net present value of cash flows minus initial investment. >0 creates value.",
                "Valeur actuelle nette des flux de trésorerie moins l’investissement initial. >0 crée de la valeur.",
            ),
            "tir": self._t(
                "Taxa interna de retorno do projecto; deve superar o WACC.",
                "Internal rate of return; should exceed WACC.",
                "Taux de rentabilité interne du projet ; doit dépasser le WACC.",
            ),
            "payback": self._t(
                "Anos necessários para recuperar o investimento inicial.",
                "Years needed to recover the initial investment.",
                "Années nécessaires pour récupérer l’investissement initial.",
            ),
            "roi": self._t(
                "Retorno sobre o investimento (lucro relativo ao capital aplicado).",
                "Return on investment (profit relative to capital employed).",
                "Retour sur investissement (bénéfice par rapport aux capitaux investis).",
            ),
            "pi": self._t(
                "Índice de lucratividade: valor criado por unidade investida (>1 é favorável).",
                "Profitability index: value created per unit invested (>1 is favourable).",
                "Indice de profitabilité : valeur créée par unité investie (>1 est favorable).",
            ),
            "veredicto": self._t(
                "Conclusão automática com base em VPL, TIR e coerência com o WACC.",
                "Automatic conclusion based on NPV, IRR and consistency with WACC.",
                "Conclusion automatique basée sur la VAN, le TRI et la cohérence avec le WACC.",
            ),
            "margem_bruta_pct": self._t(
                "Percentagem da receita que resta após custos variáveis (ex.: matérias-primas).",
                "Share of revenue left after variable costs (e.g. raw materials).",
                "Pourcentage du chiffre d’affaires restant après coûts variables (ex. : matières premières).",
            ),
            "margem_ebitda_pct": self._t(
                "Percentagem da receita convertida em EBITDA — eficiência operacional.",
                "Share of revenue converted into EBITDA — operating efficiency.",
                "Part du chiffre d’affaires convertie en EBITDA — efficacité opérationnelle.",
            ),
            "margem_liq_pct": self._t(
                "Percentagem da receita que se transforma em lucro líquido.",
                "Share of revenue that becomes net profit.",
                "Part du chiffre d’affaires transformée en bénéfice net.",
            ),
            "roe": self._t(
                "Retorno sobre o capital próprio (lucro / património líquido).",
                "Return on equity (profit / shareholders' equity).",
                "Rentabilité des capitaux propres (bénéfice / capitaux propres).",
            ),
            "ativo_circ": self._t(
                "Activos de curto prazo (caixa, clientes, stocks).",
                "Short-term assets (cash, receivables, inventory).",
                "Actifs à court terme (trésorerie, créances, stocks).",
            ),
            "sens_vpl": self._t(
                "Como o VPL reage a variações percentuais nas premissas (receita/custos).",
                "How NPV reacts to percentage shocks in assumptions (revenue/costs).",
                "Réaction de la VAN aux variations en pourcentage des hypothèses (revenus/coûts).",
            ),
            "sens_tir": self._t(
                "Como a TIR reage às mesmas variações — mede robustez do retorno.",
                "How IRR reacts to the same shocks — measures return robustness.",
                "Réaction du TRI aux mêmes variations — mesure la robustesse du rendement.",
            ),
            "cenario": self._t(
                "Simulação optimista/base/pessimista sobre receita e custos.",
                "Optimistic/base/pessimistic simulation on revenue and costs.",
                "Simulation optimiste/de base/pessimiste sur les revenus et les coûts.",
            ),
            "fonte_equity": self._t(
                "Capital dos promotores — não gera juros, mas exige retorno adequado.",
                "Promoters' capital — no interest, but requires adequate return.",
                "Capital des promoteurs — sans intérêts, mais exige un rendement adéquat.",
            ),
            "fonte_divida": self._t(
                "Empréstimo bancário — gera juros e amortização do capital.",
                "Bank loan — generates interest and principal repayment.",
                "Emprunt bancaire — génère des intérêts et un remboursement du principal.",
            ),
            "fonte_invest": self._t(
                "Capital de investidores estratégicos (quando aplicável).",
                "Strategic investor capital (when applicable).",
                "Capitaux d’investisseurs stratégiques (le cas échéant).",
            ),
            "fonte_incentivo": self._t(
                "Benefícios fiscais ou apoios públicos que reduzem o esforço de capital.",
                "Tax benefits or public support that reduce capital effort.",
                "Avantages fiscaux ou aides publiques réduisant l’effort en capital.",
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

    def _style_chart(
        self,
        chart,
        *,
        title: str,
        width: float = 16.5,
        height: float = 9.2,
        palette: tuple[str, ...] = ("0B1F3A", "C6973F", "2E75D3", "94A3B8", "166534", "475569"),
        legend_pos: str = "b",
        is_line: bool = False,
        is_pie: bool = False,
    ) -> None:
        """Aplica estética minimalista institucional aos gráficos nativos Excel."""
        chart.title = title
        chart.style = 2
        chart.width = width
        chart.height = height
        if hasattr(chart, "legend") and chart.legend is not None:
            chart.legend.position = "r" if is_pie else legend_pos
        if is_pie:
            return
        for idx, s in enumerate(getattr(chart, "series", []) or []):
            clr = palette[idx % len(palette)]
            if is_line:
                s.graphicalProperties.line.solidFill = clr
                s.graphicalProperties.line.width = 24000
            else:
                s.graphicalProperties.solidFill = clr
                s.graphicalProperties.line.solidFill = clr

    def _kpi_formula_hint(self, key: str) -> str:
        k = (key or "").lower().strip()
        hints = {
            "wacc": "Ke × (E/V) + Kd × (1 - T) × (D/V)",
            "vpl": "NPV(WACC, FCFF_1..N) - I0",
            "tir": "IRR(FCFF_0..N)",
            "mirr": "MIRR(FCFF_0..N, WACC, Reinvest)",
            "pi": "(VPL + I0) / I0",
            "payback": "min t : Sum(FCFF_1..t) >= I0",
            "payback_simple": "min t : Sum(FCFF_1..t) >= I0",
            "payback_discounted": "min t : Sum(PV_FCFF_1..t) >= I0",
            "discounted_payback": "min t : Sum(PV_FCFF_1..t) >= I0",
            "dscr": "CFADS_t / Servico_Divida_t",
            "npv_investment_ratio": "VPL / I0 * 100",
            "break_even_revenue": "(OPEX + Deprec) / Horizon",
            "margin_of_safety": "(Receita_N - BreakEven) / Receita_N * 100",
            "viability_score": "min(100, TIR*2 + 15*[VPL>0])",
            "roi": "Lucro_Liquido_Total / I0 * 100",
            "roe": "Lucro_Liquido_Medio / Equity * 100",
            "roa": "Lucro_Liquido_Medio / Activo_Medio * 100",
            "roic": "SUM(NOPAT) / I0 * 100",
            "ebitda": "SUM(DRE!EBITDA_1..N)",
            "ebitda_margin": "EBITDA_Total / Receita_Total * 100",
            "ebitda_margin_year_n": "EBITDA_N / Receita_N * 100",
            "net_margin": "Lucro_Liquido_Total / Receita_Total * 100",
            "gross_margin": "(Receita - OPEX) / Receita * 100",
            "operating_margin": "(EBITDA - Deprec) / Receita * 100",
            "net_income_total": "SUM(DRE!NetIncome_1..N)",
            "avg_annual_profit": "AVERAGE(DRE!NetIncome_1..N)",
            "current_ratio": "Activo_Corrente / Passivo_Corrente",
            "quick_ratio": "(Activo_Corrente - Existencias) / Passivo_Corrente",
            "cash_ratio": "Caixa / Passivo_Corrente",
            "working_capital": "Existencias + Clientes - Fornecedores",
            "debt_ratio": "Divida / I0 * 100",
            "equity_ratio": "100 - Debt_Ratio",
            "debt_to_equity": "Divida / Capital_Proprio",
            "interest_coverage": "EBITDA_Total / Juros_Totais",
            "asset_turnover": "Receita_Total / I0",
            "revenue_per_investment": "Receita_Total / I0",
            "opex_efficiency": "Receita_Total / OPEX_Total",
            "capex_intensity": "CAPEX / Receita_Total * 100",
            "revenue_growth_cagr": "Revenue_Growth_Rate (%)",
            "opex_ratio": "OPEX_Total / Receita_Total * 100",
            "depreciation_ratio": "Deprec_Total / Receita_Total * 100",
            "tax_burden": "Imposto_Total / EBT_Total * 100",
            "fcf_total": "SUM(FCFF_1..N)",
            "fcf_avg": "AVERAGE(FCFF_1..N)",
            "fcf_year_n": "FCFF_Ano_N",
            "operating_cash_flow": "SUM(CFADS_1..N)",
            "capex_total": "SUM(CAPEX!Total)",
            "opex_annual_avg": "AVERAGE(OPEX!Total_1..N)",
            "revenue_annual_avg": "AVERAGE(DRE!Receita_1..N)",
            "fcf_margin": "SUM(FCFF_1..N) / Receita_Total * 100",
            "cumulative_fcf_final": "FCFF_Acumulado_Ano_N",
            "discounted_fcf_total": "VPL + I0",
            "debt_service_coverage": "AVERAGE(DSCR_1..N)",
            "debt_service_coverage_min": "MIN(DSCR_1..N)",
            "financial_leverage": "I0 / Capital_Proprio",
            "operating_leverage": "EBITDA_Total / Lucro_Liquido",
            "breakeven_units_pct": "BreakEven_Rev / Receita_Media * 100",
            "sensitivity_discount_1pct": "NPV(WACC+1%) - VPL",
            "sensitivity_revenue_minus_10": "NPV(Rev*-10%) - VPL",
            "inflation_adjusted_npv": "VPL / (1 + pi)^N",
            "enpv": "NPV(10%, Econ_CF_1..N) - I0",
            "eirr": "IRR(Econ_CF_0..N)",
            "bcr": "PV_Beneficios / PV_Custos",
            "llcr": "PV_CFADS / Divida_Inicial",
            "icr_min": "MIN(EBIT_t / Juros_t)",
            "debt_capacity": "PV_CFADS / 1.25",
            "collateral_coverage": "Activo_Nao_Corrente / Divida",
            "eva_avg": "AVERAGE(Lucro_Liquido_t - I0*WACC)",
        }
        if k in hints:
            return hints[k]
        if k.startswith("revenue_year_"):
            return f"DRE!Ano_{k.split('_')[-1]}_Receita"
        if k.startswith("ebitda_year_"):
            return f"DRE!Ano_{k.split('_')[-1]}_EBITDA"
        if k.startswith("fcf_year_"):
            return f"CashFlow!Ano_{k.split('_')[-1]}_FCFF"
        return self._t("Motor SSoT (ViabilizA+)", "SSoT Engine (ViabilizA+)", "Moteur SSoT (ViabilizA+)")

    # ── 1. Índice ───────────────────────────────────────────────────────

    def _sheet_index(self, ws) -> None:
        ws.title = self._t("Índice", "Index", "Sommaire")
        self._set_widths(ws, {"A": 8, "B": 22, "C": 62, "D": 14, "E": 14, "F": 14})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ÍNDICE – PLANILHAS EXCEL", "INDEX – EXCEL SHEETS", "SOMMAIRE – FEUILLES EXCEL"),
        )
        ws.cell(
            row=row,
            column=1,
            value=self._t(
                "Este documento contém 12 planilhas para o Estudo de Viabilidade Económico-Financeira (SSOT).",
                "This workbook contains 12 sheets for the Economic-Financial Feasibility Study (SSOT).",
                "Ce classeur contient 12 feuilles pour l’Étude de Faisabilité Économico-Financière (SSOT).",
            ),
        ).font = self._styles["subtitle"]
        row += 2

        sheets = [
            ("1", "CAPEX", self._t(
                "Investimentos em ativos fixos (equipamentos, obras, viaturas)",
                "Fixed asset investments (equipment, works, vehicles)",
                "Investissements en immobilisations (équipements, travaux, véhicules)",
            )),
            ("2", "OPEX", self._t(
                "Custos operacionais (matéria-prima, pessoal, despesas gerais)",
                "Operating costs (raw materials, payroll, overhead)",
                "Coûts d’exploitation (matières premières, personnel, frais généraux)",
            )),
            ("3", self._t("DRE", "DRE", "Compte de Résultat"), self._t(
                "Demonstração do Resultado do Exercício",
                "Income Statement (P&L)",
                "Compte de Résultat Prévisionnel (P&L)",
            )),
            ("4", self._t("Cash Flow", "Cash Flow", "Flux de Trésorerie"), self._t(
                "Fluxo de Caixa Projetado (FCFF, FCFE, CFADS e DSCR)",
                "Projected Cash Flow (FCFF, FCFE, CFADS and DSCR)",
                "Flux de Trésorerie Projetés (FCFF, FCFE, CFADS et DSCR)",
            )),
            ("5", self._t("Balanço", "Balance", "Bilan"), self._t(
                "Balanço Patrimonial Previsional (IFRS / PGC)",
                "Projected Balance Sheet (IFRS / Local GAAP)",
                "Bilan Prévisionnel (IFRS / Plan Comptable)",
            )),
            ("6", "KPIs", self._t(
                "Indicadores de Desempenho (Financeiros, Operacionais, ESG)",
                "Performance Indicators (Financial, Operational, ESG)",
                "Indicateurs de Performance (Financiers, Opérationnels, ESG)",
            )),
            ("7", self._t("Viabilidade", "Feasibility", "Faisabilité"), self._t(
                "VPL, TIR, Payback, ROI, DSCR, Investimento Global (I0)",
                "NPV, IRR, Payback, ROI, DSCR, Global Investment (I0)",
                "VAN, TRI, Payback, ROI, DSCR, Investissement Global (I0)",
            )),
            ("8", self._t("Sensibilidade", "Sensitivity", "Sensibilité"), self._t(
                "Análise de Sensibilidade Tornado",
                "Tornado Sensitivity Analysis",
                "Analyse de Sensibilité Tornado",
            )),
            ("9", self._t("Financiamento", "Financing", "Financement"), self._t(
                "Estrutura de Capital, Amortização Bancária (Price/SAC)",
                "Capital Structure, Bank Amortization Schedule (Price/SAC)",
                "Structure du Capital, Tableau d’Amortissement (Price/SAC)",
            )),
            ("10", self._t("Premissas", "Assumptions", "Hypothèses"), self._t(
                "Premissas macroeconómicas, fiscais, NFM e metodologia",
                "Macroeconomic, tax, NFM assumptions and methodology",
                "Hypothèses macroéconomiques, fiscales, BFR et méthodologie",
            )),
            ("11", self._t("Reconciliação", "Reconciliation", "Réconciliation"), self._t(
                "20 Controlos Automáticos de Reconciliação e Auditoria SSOT",
                "20 Automated Reconciliation Controls & SSOT Audit",
                "20 Contrôles Automatiques de Réconciliation et Audit SSOT",
            )),
        ]
        self._write_headers(
            ws,
            row,
            ["#", self._t("Planilha", "Sheet", "Feuille"), self._t("Descrição", "Description", "Description"), self._t("Status", "Status", "Statut")],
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
        # Executive KPI Summary Scorecard + Dashboard Charts (referencing computed sheets)
        ws.cell(
            row=row,
            column=1,
            value=self._t("PAINEL EXECUTIVO DE KPIs & VEREDICTO (SSOT)", "EXECUTIVE KPI SCORECARD & VERDICT (SSOT)", "TABLEAU DE BORD EXÉCUTIF DES KPI & VERDICT (SSOT)"),
        ).font = self._styles["section"]
        row += 1
        self._write_headers(
            ws,
            row,
            [
                self._t("Dimensão", "Dimension", "Dimension"),
                self._t("KPI Principal", "Key KPI", "KPI Principal"),
                self._t("Valor / Fórmula", "Value / Formula", "Valeur / Formule"),
                self._t("Meta / Critério", "Target / Criterion", "Cible / Critère"),
            ],
        )
        row += 1

        dre_t = self._dre_coords.get("ws_title", self._t("DRE", "DRE", "Compte de Résultat"))
        cf_t = self._cf_coords.get("ws_title", self._t("Cash Flow", "Cash Flow", "Flux de Trésorerie"))
        viab_t = self._t("Viabilidade", "Feasibility", "Faisabilité")
        wacc_v = self._opt_num(self.assumptions.get("discount_rate"))
        if wacc_v is None:
            wacc_v = self._opt_num(self.summary.get("discount_rate"))
        wacc_val = wacc_v if wacc_v is not None else 12.0
        vpl_val = self._num(self.summary.get("vpl"))
        tir_val = self._opt_num(self.summary.get("tir"))
        i0_val = float(self.global_i0 or self.investment or 0.0)
        pi_opt = self._opt_num(self.summary.get("pi"))
        pi_val = pi_opt if pi_opt is not None else ((1.0 + vpl_val / i0_val) if i0_val else 0.0)
        rev_sum = sum(self._dre.get("revenue", [0.0]))
        ebt_sum = sum(self._dre.get("ebitda", [0.0]))
        dscr_min = self._opt_num(self.summary.get("dscr_min"))
        is_viable = bool(self.summary.get("is_viable"))

        exec_cards = [
            (self._t("Viabilidade", "Feasibility", "Faisabilité"), self._t(f"VPL ({self.currency})", f"NPV ({self.currency})", f"VAN ({self.currency})"), f"='{viab_t}'!C{getattr(self, '_viab_vpl_row', 9)}" if hasattr(self, "_viab_vpl_row") else vpl_val, "> 0", "money"),
            (self._t("Viabilidade", "Feasibility", "Faisabilité"), self._t("TIR vs WACC", "IRR vs WACC", "TRI vs WACC"), f"{tir_val:.2f}% / {wacc_val:.2f}%" if tir_val is not None else self._t(f"Inviável vs {wacc_val:.2f}%", f"Unviable vs {wacc_val:.2f}%", f"Non viable vs {wacc_val:.2f}%"), f"> {wacc_val:.2f}%", "text"),
            (self._t("Valor / EVA", "Value / EVA", "Valeur / EVA"), self._t("Índice de Rentabilidade (IL)", "Profitability Index (PI)", "Indice de Profitabilité (IP)"), f"='{viab_t}'!C{getattr(self, '_viab_pi_row', 14)}" if hasattr(self, "_viab_pi_row") else round(pi_val, 2), "> 1.00x", "ratio"),
            (self._t("Rentabilidade", "Profitability", "Rentabilité"), self._t("Receita Total / EBITDA Acum.", "Total Revenue / Cum. EBITDA", "Chiffre d’Affaires / EBITDA Cum."), f"='{dre_t}'!{get_column_letter(3 + self.horizon)}{self._dre_coords['rev']}" if self._dre_coords.get("rev") else rev_sum, f"EBITDA: {ebt_sum:,.0f}", "money"),
            (self._t("Liquidez & Dívida", "Liquidity & Debt", "Liquidité & Dette"), self._t("DSCR Mínimo", "Minimum DSCR", "DSCR Minimum"), round(float(dscr_min), 2) if dscr_min is not None else "—", ">= 1.20x", "ratio"),
            (self._t("Decisão SSOT", "SSOT Verdict", "Verdict SSOT"), self._t("Veredicto do Projecto", "Project Verdict", "Verdict du Projet"), self._t("VIÁVEL", "VIABLE", "VIABLE") if is_viable else self._t("NÃO VIÁVEL", "NOT VIABLE", "NON VIABLE"), self._t("Critérios Banco / UNIDO", "Bank / UNIDO Criteria", "Critères Banque / ONUDI"), "text"),
        ]
        for dim_name, kpi_lbl, val, target_lbl, kind in exec_cards:
            ws.cell(row=row, column=1, value=dim_name)
            ws.cell(row=row, column=2, value=kpi_lbl)
            vc = ws.cell(row=row, column=3, value=val)
            if kind == "money" and (isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("="))):
                vc.number_format = self._money_fmt()
                vc.alignment = self._styles["right"]
            elif kind == "ratio" and (isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("="))):
                vc.number_format = '0.00"x"'
                vc.alignment = self._styles["right"]
            else:
                vc.alignment = self._styles["center"]
            ws.cell(row=row, column=4, value=target_lbl).alignment = self._styles["center"]
            self._style_body_row(ws, row, 4)
            row += 1

        chart_row = row + 2
        if self._dre_coords.get("rev") and self._dre_coords.get("ebitda"):
            dre_ws = ws.parent[dre_t]
            idx_bar = BarChart()
            idx_bar.type = "col"
            idx_bar.grouping = "clustered"
            for r_idx in (self._dre_coords["rev"], self._dre_coords["ebitda"], self._dre_coords["net"]):
                idx_bar.add_data(
                    Reference(dre_ws, min_col=3, max_col=2 + self.horizon, min_row=r_idx, max_row=r_idx),
                    from_rows=True,
                )
                if idx_bar.series:
                    idx_bar.series[-1].name = str(dre_ws.cell(row=r_idx, column=1).value or "")
            idx_bar.set_categories(Reference(dre_ws, min_col=3, max_col=2 + self.horizon, min_row=self._dre_coords["hdr_row"], max_row=self._dre_coords["hdr_row"]))
            self._style_chart(
                idx_bar,
                title=self._t("1. Evolução Financeira Anual: Receita, EBITDA & Resultado", "1. Annual Financial Evolution: Revenue, EBITDA & Net Income", "1. Évolution Financière Annuelle : CA, EBITDA & Résultat Net"),
                width=16.5,
                height=9.2,
            )
            ws.add_chart(idx_bar, f"A{chart_row}")

        if self._cf_coords.get("fcff") and self._cf_coords.get("cum_fcf"):
            cf_ws = ws.parent[cf_t]
            idx_line = LineChart()
            for k_r in ("fcff", "cum_fcf"):
                r_idx = self._cf_coords[k_r]
                idx_line.add_data(
                    Reference(cf_ws, min_col=self._cf_coords["first_col"], max_col=self._cf_coords["last_col"], min_row=r_idx, max_row=r_idx),
                    from_rows=True,
                )
                if idx_line.series:
                    idx_line.series[-1].name = str(cf_ws.cell(row=r_idx, column=1).value or "")
            idx_line.set_categories(
                Reference(cf_ws, min_col=self._cf_coords["first_col"], max_col=self._cf_coords["last_col"], min_row=self._cf_coords["hdr_row"], max_row=self._cf_coords["hdr_row"])
            )
            self._style_chart(
                idx_line,
                title=self._t("2. Tendência de Liquidez & Valor: FCFF vs FCFF Acumulado", "2. Liquidity & Value Trend: FCFF vs Cumulative FCFF", "2. Tendance de Liquidité & Valeur : FCFF vs FCFF Cumulé"),
                width=16.5,
                height=9.2,
                is_line=True,
            )
            ws.add_chart(idx_line, f"D{chart_row}")

        row = chart_row + 19
        conf = ws.cell(
            row=row,
            column=1,
            value=self._t(
                "CONFIDENCIAL — Uso interno e apresentação a investidores/bancos.",
                "CONFIDENTIAL — Internal use and presentation to investors/banks.",
                "CONFIDENTIEL — Usage interne et présentation aux investisseurs/banques.",
            ),
        )
        conf.font = Font(name="Calibri", size=10, bold=True, color=self.DANGER)
        self._write_signatory_block(ws, statement_kind="termo", max_col=4, start_row=row + 2)

    def _write_signatory_block(
        self,
        ws,
        *,
        statement_kind: str = "dre",
        max_col: int = 6,
        start_row: int | None = None,
    ) -> None:
        sig = extract_signatory_profile(
            getattr(self, "branding", None),
            country_code=self.country if self.country and self.country != "—" else "AO",
            project_mode=getattr(self, "project_mode", "greenfield"),
            lang=self.lang,
        )
        rows = build_statement_signatory_rows(sig, lang=self.lang, statement_kind=statement_kind)
        r = start_row if start_row is not None else ((ws.max_row or 1) + 2)
        cols = max(2, max_col)
        s = self._styles
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=cols)
        hdr = ws.cell(row=r, column=1, value=rows["scope_label"])
        hdr.fill = s["fill_blue"]
        hdr.font = s["th"]
        ws.row_dimensions[r].height = 20
        r += 1
        entries = [
            (self._t("Responsável Técnico", "Technical Lead", "Responsable Technique"), rows["tech_title"]),
            (self._t("Ordem & Cédula Profissional", "Body & License No.", "Ordre & Licence N°"), rows["reg_line"]),
        ]
        if rows.get("eng_line"):
            entries.append((self._t("Co-Assinatura Engenharia", "Engineering Co-Signatory", "Co-Signature Ingénierie"), rows["eng_line"]))
        if rows.get("joint_seal_badge"):
            entries.append((self._t("Selo Certificado", "Certified Seal", "Label Certifié"), rows["joint_seal_badge"]))
        if rows.get("hist_line"):
            entries.append((self._t("Contabilista Histórico", "Historical Accountant", "Comptable Historique"), rows["hist_line"]))
        entries.append((self._t("Enquadramento Legal", "Legal Compliance", "Conformité Légale"), rows["legal_note"]))
        for lbl, val in entries:
            ws.cell(row=r, column=1, value=lbl).font = s["body_bold"]
            ws.cell(row=r, column=1).border = s["thin"]
            if cols > 2:
                ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=cols)
            c = ws.cell(row=r, column=2, value=val)
            c.font = s["body"]
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            for ci in range(2, cols + 1):
                ws.cell(row=r, column=ci).border = s["thin"]
            ws.row_dimensions[r].height = 34 if lbl == entries[-1][0] else 20
            r += 1

    # ── 2. CAPEX ────────────────────────────────────────────────────────

    def _sheet_capex(self, ws) -> None:
        self._set_widths(
            ws,
            {"A": 28, "B": 36, "C": 12, "D": 10, "E": 14, "F": 14, "G": 14, "H": 16, "I": 48},
        )
        self._paint_header(ws, 9)
        row = self._sheet_title(
            ws,
            self._t("PLANO DE INVESTIMENTO (CAPEX)", "INVESTMENT PLAN (CAPEX)", "PLAN D’INVESTISSEMENT (CAPEX)"),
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
                "Chaque ligne correspond à un investissement en immobilisation. «Description» identifie le bien ; "
                "«Signification» explique le rôle économique du montant (équipement, travaux, véhicule, etc.).",
            ),
            cols=9,
        )
        headers = [
            self._t("Categoria", "Category", "Catégorie"),
            self._t("Descrição do item", "Item description", "Description du poste"),
            self._t("Unidade", "Unit", "Unité"),
            self._t("Qtd", "Qty", "Qté"),
            self._t("Preço Unitário", "Unit Price", "Prix Unitaire"),
            self._t("Valor Total", "Total Value", "Valeur Totale"),
            self._t("Vida Útil (anos)", "Useful Life (years)", "Durée de Vie (ans)"),
            self._t("Amortização Anual", "Annual Depreciation", "Amortissement Annuel"),
            self._t("O que representa", "What it means", "Signification"),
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
            amort_formula = f"=IF(G{row}>0,F{row}*(1-{salvage_pct:.4f})/G{row},0)"
            vals = [
                self._t("Investimento Global CAPEX", "Global CAPEX Investment", "Investissement Global CAPEX"),
                self._t(
                    "CAPEX consolidado do estudo (sem itens detalhados na tabela de custos)",
                    "Consolidated study CAPEX (no itemized cost lines provided)",
                    "CAPEX consolidé de l’étude (aucune ligne de coût détaillée fournie)",
                ),
                "un",
                1 if cap_base else 0,
                cap_base,
                cap_base,
                dep_years,
                amort_formula if cap_base else amort,
                self._t("Base imobilizada oficial do motor financeiro (SSOT)", "Authoritative fixed-asset base (SSOT)", "Base d’immobilisations officielle du moteur financier (SSOT)"),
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
                    f"=IF(G{row}>0,F{row}*(1-{salvage_pct:.4f})/G{row},0)",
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
        ws.cell(row=row, column=1, value="TOTAL CAPEX")
        ws.cell(
            row=row,
            column=2,
            value=self._t(
                "Soma de todos os investimentos em activos fixos do projecto",
                "Sum of all fixed-asset investments of the project",
                "Somme de tous les investissements en immobilisations du projet",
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
                    f"TABLEAU LÉGAL DES AMORTISSEMENTS ({dep_sched['statute']})",
                ),
            ).font = Font(name="Calibri", size=11, bold=True, color=self.NAVY)
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Conta / Classe Legal", "Account / Asset Class", "Compte / Classe d’Actifs"),
                    self._t("Itens", "Items", "Éléments"),
                    self._t("Taxa Legal (%)", "Legal Rate (%)", "Taux Légal (%)"),
                    self._t("Vida Útil (Anos)", "Useful Life (Yrs)", "Durée de Vie (Ans)"),
                    self._t("Valor Bruto CAPEX", "Gross CAPEX", "CAPEX Brut"),
                    self._t("Valor Residual", "Residual Value", "Valeur Résiduelle"),
                    self._t("Base Depreciável", "Depreciable Basis", "Base Amortissable"),
                    self._t("Quota Anual Legal", "Annual Legal Dep.", "Dotation Annuelle Légale"),
                    self._t("Enquadramento Legal", "Statutory Note", "Cadre Légal"),
                ],
            )
            row += 1
            dep_start = row
            for cls_row in dep_sched["classes"]:
                vals = [
                    f"{cls_row['pgc_account']} · {cls_row['label']}",
                    cls_row["items_count"],
                    f"{cls_row['rate_pct']:.2f}%",
                    cls_row["useful_life_years"] if cls_row["depreciable"] else 0,
                    cls_row["gross_value_base"],
                    f"=E{row}*{salvage_pct:.4f}" if cls_row["depreciable"] else cls_row["residual_value_base"],
                    f"=MAX(0,E{row}-F{row})" if cls_row["depreciable"] else 0.0,
                    f"=IF(D{row}>0,G{row}/D{row},0)",
                    cls_row["legal_note"],
                ]
                for c, v in enumerate(vals, 1):
                    cell = ws.cell(row=row, column=c, value=v)
                    if c in (5, 6, 7, 8):
                        cell.number_format = self._money_fmt()
                        cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 9)
                row += 1
            dep_end = row - 1
            ws.cell(row=row, column=1, value=self._t("TOTAL DEPRECIAÇÃO LEGAL", "TOTAL STATUTORY DEPRECIATION", "TOTAL AMORTISSEMENT LÉGAL"))
            ws.cell(row=row, column=2, value=f"=SUM(B{dep_start}:B{dep_end})")
            for col_i in (5, 6, 7, 8):
                c_ltr = get_column_letter(col_i)
                cell = ws.cell(row=row, column=col_i, value=f"=SUM({c_ltr}{dep_start}:{c_ltr}{dep_end})")
                cell.number_format = self._money_fmt()
                cell.alignment = self._styles["right"]
            ws.cell(
                row=row,
                column=9,
                value=self._t(
                    "Fórmula: Quota Anual = (Bruto − Residual) / Vida Útil",
                    "Formula: Annual Quota = (Gross − Residual) / Useful Life",
                    "Formule : Dotation Annuelle = (Brut − Résiduelle) / Durée de Vie",
                ),
            )
            self._style_body_row(ws, row, 9, total=True)
            self._capex_chart_coords = (dep_start, dep_end)

            chart_cap = DoughnutChart()
            chart_cap.add_data(Reference(ws, min_col=5, min_row=dep_start - 1, max_row=dep_end), titles_from_data=True)
            chart_cap.set_categories(Reference(ws, min_col=1, min_row=dep_start, max_row=dep_end))
            self._style_chart(
                chart_cap,
                title=self._t("Estrutura Sectorial do CAPEX por Classe Legal", "CAPEX Breakdown by Statutory Asset Class", "Répartition du CAPEX par Classe d’Actifs Légale"),
                width=16.0,
                height=9.0,
                legend_pos="r",
            )
            ws.add_chart(chart_cap, f"A{row + 2}")
        else:
            self._capex_chart_coords = None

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
            self._t("CUSTOS OPERACIONAIS (OPEX)", "OPERATING COSTS (OPEX)", "COÛTS D’EXPLOITATION (OPEX)"),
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
                "Coûts récurrents d’exploitation. «Description du poste» identifie la dépense concrète "
                "(ex. : matières premières, salaires, énergie). Les années suivantes appliquent le taux de croissance de l’OPEX.",
            ),
            cols=cols,
        )
        headers = [
            self._t("Categoria", "Category", "Catégorie"),
            self._t("Descrição do item", "Item description", "Description du poste"),
            self._t("O que representa", "What it means", "Signification"),
            *[self._t(f"Ano {y}", f"Year {y}", f"Année {y}") for y in range(1, n_years + 1)],
        ]
        self._write_headers(ws, row, headers)
        opex_hdr_row = row
        row += 1

        opex_items = [i for i in self.cost_items if str(i.get("item_type", "")).lower() == "opex"]
        growth = self._num(self.assumptions.get("opex_growth_rate")) / 100.0
        totals = [0.0] * n_years
        opex_start = row
        dre_opex_series = self._cf_series("opex")
        dre_opex_op = (
            [float(v) for v in dre_opex_series[1 : 1 + n_years]]
            if len(dre_opex_series) > 1
            else []
        )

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
            # Single OPEX SSoT: garante igualdade estrita entre folha OPEX e (-) OPEX na DRE
            if dre_opex_op and abs(totals[0] - dre_opex_op[0]) > 1.0:
                ws.cell(
                    row=row,
                    column=1,
                    value=self._t("Reconciliação OPEX (Drivers DRE)", "OPEX Reconciliation (P&L Drivers)", "Réconciliation OPEX (Inducteurs Compte de Résultat)"),
                )
                ws.cell(
                    row=row,
                    column=2,
                    value=self._t(
                        "Ajuste operacional face ao inventário detalhado de itens",
                        "Operational adjustment vs detailed item inventory",
                        "Ajustement opérationnel par rapport à l’inventaire détaillé des postes",
                    ),
                )
                ws.cell(
                    row=row,
                    column=3,
                    value=self._t(
                        "Alinha TOTAL OPEX ao fluxo operacional oficial da DRE",
                        "Aligns TOTAL OPEX with official P&L operating cost base",
                        "Aligne le TOTAL OPEX sur la base officielle des coûts d’exploitation",
                    ),
                )
                for y in range(n_years):
                    adj = (dre_opex_op[y] if y < len(dre_opex_op) else dre_opex_op[-1]) - totals[y]
                    totals[y] += adj
                    cell = ws.cell(row=row, column=4 + y, value=adj)
                    cell.number_format = self._money_fmt()
                    cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, cols)
                row += 1
        else:
            base = (
                dre_opex_op[0]
                if dre_opex_op
                else self._num(self.assumptions.get("opex_annual"))
            )
            defaults = [
                (
                    self._t("Matéria-Prima e Insumos", "Raw Materials", "Matières Premières & Intrants"),
                    self._t("Compra de matérias-primas para produção/venda", "Purchase of raw materials for production/sales", "Achat de matières premières pour la production/vente"),
                ),
                (
                    self._t("Custos com Pessoal", "Payroll", "Charges de Personnel"),
                    self._t("Salários, encargos e benefícios da equipa", "Salaries, charges and staff benefits", "Salaires, charges sociales et avantages de l’équipe"),
                ),
                (
                    self._t("Energia e Água", "Energy & Water", "Énergie & Eau"),
                    self._t("Consumo de electricidade, água e combustíveis", "Electricity, water and fuel consumption", "Consommation d’électricité, d’eau et de carburants"),
                ),
                (
                    self._t("Manutenção e Reparação", "Maintenance", "Maintenance & Réparations"),
                    self._t("Manutenção preventiva e corretiva de activos", "Preventive and corrective asset maintenance", "Maintenance préventive et corrective des actifs"),
                ),
                (
                    self._t("Transporte e Logística", "Transport & Logistics", "Transport & Logistique"),
                    self._t("Distribuição, fretes e logística operacional", "Distribution, freight and operating logistics", "Distribution, fret et logistique opérationnelle"),
                ),
                (
                    self._t("Marketing e Publicidade", "Marketing", "Marketing & Publicité"),
                    self._t("Promoção comercial e aquisição de clientes", "Commercial promotion and customer acquisition", "Promotion commerciale et acquisition de clients"),
                ),
                (
                    self._t("Seguros", "Insurance", "Assurances"),
                    self._t("Prémios de seguro de activos e actividade", "Asset and activity insurance premiums", "Primes d’assurance des actifs et de l’activité"),
                ),
                (
                    self._t("Despesas Administrativas", "Admin Expenses", "Frais Administratifs"),
                    self._t("Despesas gerais de gestão e escritório", "General management and office expenses", "Frais généraux de gestion et de bureau"),
                ),
                (
                    self._t("Outros Custos", "Other Costs", "Autres Coûts"),
                    self._t("Demais custos operacionais não classificados", "Other unclassified operating costs", "Autres coûts d’exploitation non classés"),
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

        opex_end = max(opex_start, row - 1)
        ws.cell(row=row, column=1, value="TOTAL OPEX")
        ws.cell(
            row=row,
            column=2,
            value=self._t(
                "Soma de todos os custos operacionais do ano",
                "Sum of all operating costs for the year",
                "Somme de tous les coûts d’exploitation de l’année",
            ),
        )
        ws.cell(
            row=row,
            column=3,
            value=self._t(
                "Base de custos da DRE e do fluxo de caixa operacional",
                "Cost base for P&L and operating cash flow",
                "Base de coûts du compte de résultat et des flux d’exploitation",
            ),
        )
        for y in range(len(totals)):
            col_ltr = get_column_letter(4 + y)
            cell = ws.cell(row=row, column=4 + y, value=f"=SUM({col_ltr}{opex_start}:{col_ltr}{opex_end})")
            cell.number_format = self._money_fmt()
        self._style_body_row(ws, row, cols, total=True)
        opex_tot_row = row
        self._opex_by_year = totals
        self._opex_coords = {
            "ws_title": ws.title,
            "hdr_row": opex_hdr_row,
            "total_row": opex_tot_row,
            "first_col": 4,
        }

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
                    "COMPTABILITÉ ANALYTIQUE — CENTRES DE COÛTS & MARGE SUR COÛTS",
                ),
            ).font = Font(name="Calibri", size=11, bold=True, color=self.NAVY)
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Centro de Custos", "Cost Center", "Centre de Coûts"),
                    self._t("Natureza Analítica", "Analytical Nature", "Nature Analytique"),
                    self._t("Nº Itens", "Items", "Nb Postes"),
                    "CAPEX",
                    "CAPEX (%)",
                    self._t("OPEX Ano 1", "Year-1 OPEX", "OPEX Année 1"),
                    "OPEX (%)",
                ],
            )
            row += 1
            cc_start = row
            cc_tot_row = cc_start + len(cc_data["centers"])
            for cc in cc_data["centers"]:
                vals = [
                    cc["label"],
                    cc["nature_label"],
                    cc["items_count"],
                    cc["capex_base"],
                    f"=IF($D${cc_tot_row}>0,D{row}/$D${cc_tot_row},0)",
                    cc["opex_base"],
                    f"=IF($F${cc_tot_row}>0,F{row}/$F${cc_tot_row},0)",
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
            cc_end = row - 1
            ws.cell(row=row, column=1, value=self._t("TOTAL CENTROS DE CUSTOS", "TOTAL COST CENTERS", "TOTAL CENTRES DE COÛTS"))
            ws.cell(row=row, column=2, value=self._t("Contabilidade Analítica SSoT", "Analytical Accounting SSoT", "Comptabilité Analytique SSoT"))
            ws.cell(row=row, column=3, value=f"=SUM(C{cc_start}:C{cc_end})")
            ws.cell(row=row, column=4, value=f"=SUM(D{cc_start}:D{cc_end})").number_format = self._money_fmt()
            ws.cell(row=row, column=5, value=f"=SUM(E{cc_start}:E{cc_end})").number_format = "0.0%"
            ws.cell(row=row, column=6, value=f"=SUM(F{cc_start}:F{cc_end})").number_format = self._money_fmt()
            ws.cell(row=row, column=7, value=f"=SUM(G{cc_start}:G{cc_end})").number_format = "0.0%"
            self._style_body_row(ws, row, 7, total=True)

            # Minimalist Cost Center CAPEX vs OPEX BarChart + OPEX Trend LineChart
            cc_chart = BarChart()
            cc_chart.type = "col"
            cc_chart.grouping = "clustered"
            cc_chart.add_data(Reference(ws, min_col=4, min_row=cc_start - 1, max_row=cc_end), titles_from_data=True)
            cc_chart.add_data(Reference(ws, min_col=6, min_row=cc_start - 1, max_row=cc_end), titles_from_data=True)
            cc_chart.set_categories(Reference(ws, min_col=1, min_row=cc_start, max_row=cc_end))
            self._style_chart(
                cc_chart,
                title=self._t("CAPEX vs OPEX Ano 1 por Centro de Custos", "CAPEX vs Year-1 OPEX by Cost Center", "CAPEX vs OPEX Année 1 par Centre de Coûts"),
                width=16.5,
                height=9.0,
            )
            ws.add_chart(cc_chart, f"A{row + 2}")

            opex_trend = LineChart()
            opex_trend.add_data(Reference(ws, min_col=4, max_col=3 + n_years, min_row=opex_tot_row, max_row=opex_tot_row), from_rows=True)
            opex_trend.set_categories(Reference(ws, min_col=4, max_col=3 + n_years, min_row=opex_hdr_row, max_row=opex_hdr_row))
            if opex_trend.series:
                opex_trend.series[0].name = "TOTAL OPEX"
            self._style_chart(
                opex_trend,
                title=self._t("Tendência Anual do OPEX Total", "Annual Total OPEX Trend", "Tendance Annuelle de l’OPEX Total"),
                width=15.5,
                height=9.0,
                is_line=True,
            )
            ws.add_chart(opex_trend, f"F{row + 2}")

    # ── 4. DRE ──────────────────────────────────────────────────────────

    def _sheet_dre(self, ws) -> None:
        cols = 2 + self.horizon + 1  # rubrica + desc + anos + Total
        widths = {"A": 32, "B": 52}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 13
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 7))
        row = self._sheet_title(
            ws,
            self._t("DEMONSTRAÇÃO DE RESULTADOS (DRE)", "INCOME STATEMENT (P&L)", "COMPTE DE RÉSULTAT PRÉVISIONNEL (P&L)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "A DRE mostra como a receita (vendas) se transforma em resultado líquido. "
                "Cada linha apresenta fórmulas dinâmicas e totalização no horizonte.",
                "The P&L shows how revenue (sales) turns into net income with live Excel formulas and horizon totals.",
                "Le compte de résultat montre comment le chiffre d’affaires se transforme en résultat net avec des formules Excel dynamiques et des totaux sur l’horizon.",
            ),
            cols=cols,
        )
        dre_hdr_row = row
        self._write_headers(ws, row, self._year_headers(False, with_desc=True) + [self._t("Total Horizonte", "Horizon Total", "Total Horizon")])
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

        a_coords = getattr(self, "_assump_coords", None) or {}
        a_ws = a_coords.get("ws_title")
        rev_g_opt = self._opt_num(self.assumptions.get("revenue_growth_rate"))
        rev_g_dec = (rev_g_opt / 100.0) if rev_g_opt is not None else 0.0
        constr_yrs = int(self._opt_num(self.assumptions.get("construction_years")) or 0)
        ramp_m = int(self._opt_num(self.assumptions.get("year1_ramp_months")) or 0)
        uniform_rev_growth = (
            bool(a_ws and a_coords.get("rev_g"))
            and constr_yrs == 0
            and ramp_m == 0
            and len(rev) >= 2
            and rev[0] > 0
            and all(
                abs(rev[y] - rev[0] * ((1.0 + rev_g_dec) ** y)) <= max(1.0, 1e-4 * abs(rev[y]))
                for y in range(1, len(rev))
            )
        )
        rev_link_fn = None
        if uniform_rev_growth:
            rev_g_r = a_coords["rev_g"]
            def rev_link_fn(col: str, y_idx: int | None = None, _r=rev_r, _aws=a_ws, _ar=rev_g_r, _v0=rev[0]):
                if not y_idx:
                    return _v0
                prev_col = get_column_letter(2 + y_idx)
                return f"={prev_col}{_r}*(1+'{_aws}'!$D${_ar})"

        no_nol_tax_shield = bool(a_ws and a_coords.get("tax")) and all(
            abs(t - max(0.0, e * tax_rate / 100.0)) <= max(1.0, 1e-3 * max(1.0, abs(t)))
            for e, t in zip(ebt_s, tax_s)
        )
        tax_link_fn = None
        if no_nol_tax_shield:
            tax_a_r = a_coords["tax"]
            tax_link_fn = lambda col, _ebt_r=ebt_r, _aws=a_ws, _tr=tax_a_r: f"=MAX(0,{col}{_ebt_r}*'{_aws}'!$D${_tr})"

        opex_coords = getattr(self, "_opex_coords", None)
        opex_link_fn = None
        if isinstance(opex_coords, dict) and opex_coords.get("total_row"):
            opx_ws = opex_coords["ws_title"]
            opx_r_src = opex_coords["total_row"]
            opx_fc = int(opex_coords.get("first_col", 4))
            opex_link_fn = lambda _col, y_idx=None, _ws=opx_ws, _r=opx_r_src, _fc=opx_fc: f"='{_ws}'!{get_column_letter(_fc + (y_idx or 0))}{_r}"
        elif a_ws and a_coords.get("opex_g") and len(opx) >= 2 and opx[0] > 0 and all(
            abs(opx[y] - opx[0] * ((1.0 + (self._opt_num(self.assumptions.get("opex_growth_rate")) or 0.0) / 100.0) ** y)) <= max(1.0, 1e-4 * abs(opx[y]))
            for y in range(1, len(opx))
        ):
            opx_g_r = a_coords["opex_g"]
            def opex_link_fn(col: str, y_idx: int | None = None, _r=opx_r, _aws=a_ws, _ar=opx_g_r, _v0=opx[0]):
                if not y_idx:
                    return _v0
                prev_col = get_column_letter(2 + y_idx)
                return f"={prev_col}{_r}*(1+'{_aws}'!$D${_ar})"

        lines = [
            (self._t("Receita Total (Vendas)", "Total Revenue (Sales)", "Chiffre d’Affaires Total (Ventes)"), self._financial_meaning("receita"), rev, False, rev_link_fn),
            (self._t("(-) Custos Operacionais (OPEX)", "(-) Operating Costs (OPEX)", "(-) Coûts d’Exploitation (OPEX)"), self._financial_meaning("custos_fixos"), opx, False, opex_link_fn),
            ("EBITDA", self._financial_meaning("ebitda"), ebitda_s, True, lambda col: f"={col}{rev_r}-{col}{opx_r}"),
            (self._t("(-) Amortizações", "(-) Depreciation", "(-) Dotations aux Amortissements"), self._financial_meaning("amort"), dep_s, False, None),
            ("EBIT", self._financial_meaning("ebit"), ebit_s, True, lambda col: f"={col}{ebitda_r}-{col}{dep_r}"),
            (self._t("(-) Juros (Financiamento)", "(-) Interest (Financing)", "(-) Charges d’Intérêts"), self._financial_meaning("juros"), int_s, False, None),
            ("EBT", self._financial_meaning("ebt"), ebt_s, True, lambda col: f"={col}{ebit_r}-{col}{int_r}"),
            (self._t(f"(-) Impostos ({tax_rate:g}%)", f"(-) Taxes ({tax_rate:g}%)", f"(-) Impôts ({tax_rate:g}%)"), self._financial_meaning("impostos"), tax_s, False, tax_link_fn),
            (self._t("Resultado Líquido", "Net Income", "Résultat Net"), self._financial_meaning("liquido"), net_s, True, lambda col: f"={col}{ebt_r}-{col}{tax_r}"),
        ]
        last_yr_ltr = get_column_letter(2 + self.horizon)
        for label, meaning, series, is_total, formula_fn in lines:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            for y, val in enumerate(series):
                col_idx = 3 + y
                col_ltr = get_column_letter(col_idx)
                if formula_fn is not None:
                    try:
                        cell_val = formula_fn(col_ltr, y_idx=y)
                    except TypeError:
                        cell_val = formula_fn(col_ltr)
                else:
                    cell_val = val
                cell = ws.cell(row=row, column=col_idx, value=cell_val)
                cell.number_format = self._money_fmt()
                cell.alignment = self._styles["right"]
            tot_cell = ws.cell(row=row, column=cols, value=f"=SUM(C{row}:{last_yr_ltr}{row})")
            tot_cell.number_format = self._money_fmt()
            tot_cell.alignment = self._styles["right"]
            self._style_body_row(ws, row, cols, total=is_total)
            row += 1

        net_r = row - 1
        self._dre_coords = {
            "ws_title": ws.title,
            "hdr_row": dre_hdr_row,
            "rev": rev_r,
            "opx": opx_r,
            "ebitda": ebitda_r,
            "ebit": ebit_r,
            "int": int_r,
            "ebt": ebt_r,
            "tax": tax_r,
            "net": net_r,
            "last_col": 2 + self.horizon,
        }

        # Skip col 2 (Description) by referencing years row for categories (col 3..last)
        dre_chart = BarChart()
        dre_chart.type = "col"
        dre_chart.grouping = "clustered"
        for r_idx in (rev_r, ebitda_r, net_r):
            dre_chart.add_data(
                Reference(ws, min_col=3, max_col=2 + self.horizon, min_row=r_idx, max_row=r_idx),
                from_rows=True,
            )
            if dre_chart.series:
                dre_chart.series[-1].name = str(ws.cell(row=r_idx, column=1).value or "")
        dre_chart.set_categories(Reference(ws, min_col=3, max_col=2 + self.horizon, min_row=dre_hdr_row, max_row=dre_hdr_row))
        self._style_chart(
            dre_chart,
            title=self._t("Evolução Anual DRE: Receita, EBITDA & Resultado Líquido", "Annual P&L Trend: Revenue, EBITDA & Net Income", "Évolution Annuelle : Chiffre d’Affaires, EBITDA & Résultat Net"),
            width=18.0,
            height=9.5,
        )
        ws.add_chart(dre_chart, f"A{row + 2}")

        # Bloco Estruturado SSoT: Fontes de Receita & OPEX Agrupado por Bloco Funcional
        from app.domain.catalog.operational_taxonomy import build_operational_model_summary

        op_mod = build_operational_model_summary(
            sector=self.raw_sector or self.sector,
            country=self.country,
            currency=self.currency,
            language=self.lang,
            assumptions=self.assumptions,
            cost_items=self.cost_items,
            cash_flows={"revenue": [0.0, *rev], "opex": [0.0, *opx]},
        )
        if op_mod.get("has_explicit_revenue_streams") or op_mod.get("has_explicit_opex_items") or op_mod.get("macro_tier") == "quaternary":
            mr = row + 23
            ws.cell(
                row=mr,
                column=1,
                value=self._t(
                    "MODELO FINANCEIRO OPERACIONAL — FONTES DE RECEITA & OPEX ESTRUTURADO",
                    "OPERATIONAL FINANCIAL MODEL — REVENUE STREAMS & STRUCTURED OPEX",
                    "MODÈLE FINANCIER OPÉRATIONNEL — SOURCES DE REVENUS & OPEX STRUCTURÉ",
                ),
            ).font = Font(name="Calibri", size=11, bold=True, color=self.NAVY)
            mr += 1
            self._write_headers(
                ws,
                mr,
                [
                    self._t("Fonte de Receita", "Revenue Stream", "Source de Revenus"),
                    self._t("Modelo / Enquadramento", "Billing / Compliance", "Modèle / Conformité"),
                    *[self._t(f"Ano {y}", f"Year {y}", f"Année {y}") for y in range(1, self.horizon + 1)],
                    self._t("Total Horizonte", "Horizon Total", "Total Horizon"),
                ],
            )
            mr += 1
            rev_g = self._num(self.assumptions.get("revenue_growth_rate")) / 100.0
            cf_streams = getattr(self.analysis.cash_flows, "revenue_by_stream", None) or []
            if cf_streams:
                for st_cf in cf_streams:
                    ws.cell(row=mr, column=1, value=st_cf.get("name") or self._t("Receita", "Revenue", "Revenu"))
                    g_lbl = st_cf.get("growth_rate_pct")
                    bm_lbl = str(st_cf.get("billing_model") or self._t("Recorrente", "Recurring", "Récurrent"))
                    ws.cell(row=mr, column=2, value=f"{bm_lbl} (CAGR {g_lbl:.1f}%)" if g_lbl is not None else bm_lbl)
                    s_arr = st_cf.get("series") or []
                    for y in range(self.horizon):
                        val_st = float(s_arr[y + 1]) if (y + 1) < len(s_arr) else 0.0
                        c_st = ws.cell(row=mr, column=3 + y, value=val_st)
                        c_st.number_format = self._money_fmt()
                        c_st.alignment = self._styles["right"]
                    tot_st = ws.cell(row=mr, column=3 + self.horizon, value=f"=SUM(C{mr}:{get_column_letter(2 + self.horizon)}{mr})")
                    tot_st.number_format = self._money_fmt()
                    tot_st.alignment = self._styles["right"]
                    self._style_body_row(ws, mr, cols)
                    mr += 1
            else:
                for st in op_mod.get("revenue_streams") or []:
                    ws.cell(row=mr, column=1, value=st["name"])
                    ws.cell(
                        row=mr,
                        column=2,
                        value=st["billing_model"] if st["enabled"] else self._t("EXCLUÍDA POR NORMA", "EXCLUDED BY REGULATION", "EXCLUE PAR LA RÉGLEMENTATION"),
                    )
                    base_st = float(st["annual_amount_base"] or 0.0)
                    for y in range(self.horizon):
                        val_st = base_st * ((1.0 + rev_g) ** y) if st["enabled"] else 0.0
                        c_st = ws.cell(row=mr, column=3 + y, value=val_st)
                        c_st.number_format = self._money_fmt()
                        c_st.alignment = self._styles["right"]
                    tot_st = ws.cell(row=mr, column=3 + self.horizon, value=f"=SUM(C{mr}:{get_column_letter(2 + self.horizon)}{mr})")
                    tot_st.number_format = self._money_fmt()
                    tot_st.alignment = self._styles["right"]
                    self._style_body_row(ws, mr, cols)
                    mr += 1
            for note in op_mod.get("regulatory_notes") or []:
                ws.cell(row=mr, column=1, value=self._t("Nota Regulatória", "Regulatory Note", "Note Réglementaire")).font = Font(name="Calibri", size=9, bold=True, color=self.DANGER)
                ws.cell(row=mr, column=2, value=note)
                mr += 1

            mr += 1
            self._write_headers(
                ws,
                mr,
                [
                    self._t("Bloco Funcional OPEX", "OPEX Functional Group", "Bloc Fonctionnel OPEX"),
                    self._t("Sub-rubrica / Natureza", "Operating Sub-item / Nature", "Sous-poste / Nature"),
                    *[self._t(f"Ano {y}", f"Year {y}", f"Année {y}") for y in range(1, self.horizon + 1)],
                    self._t("Total Horizonte", "Horizon Total", "Total Horizon"),
                ],
            )
            mr += 1
            opx_g = self._num(self.assumptions.get("opex_growth_rate")) / 100.0
            cf_opex_grps = getattr(self.analysis.cash_flows, "opex_by_group", None) or []
            for grp in op_mod.get("opex_groups") or []:
                ws.cell(row=mr, column=1, value=grp["label"])
                ws.cell(row=mr, column=2, value=self._t("Subtotal do bloco", "Group subtotal", "Sous-total du bloc"))
                matched_grps = [cg for cg in cf_opex_grps if cg.get("group_code") == grp.get("code")]
                for y in range(self.horizon):
                    if matched_grps:
                        val_g = sum(float((cg.get("series") or [])[y + 1]) for cg in matched_grps if (y + 1) < len(cg.get("series") or []))
                    else:
                        val_g = float(grp["total_base"]) * ((1.0 + opx_g) ** y)
                    c_g = ws.cell(row=mr, column=3 + y, value=val_g)
                    c_g.number_format = self._money_fmt()
                    c_g.alignment = self._styles["right"]
                t_g = ws.cell(row=mr, column=3 + self.horizon, value=f"=SUM(C{mr}:{get_column_letter(2 + self.horizon)}{mr})")
                t_g.number_format = self._money_fmt()
                t_g.alignment = self._styles["right"]
                self._style_body_row(ws, mr, cols, total=True)
                mr += 1
                for si in grp.get("items") or []:
                    ws.cell(row=mr, column=1, value="")
                    ws.cell(row=mr, column=2, value=f"• {si['label']}")
                    for y in range(self.horizon):
                        val_si = float(si["annual_amount_base"]) * ((1.0 + opx_g) ** y)
                        c_si = ws.cell(row=mr, column=3 + y, value=val_si)
                        c_si.number_format = self._money_fmt()
                        c_si.alignment = self._styles["right"]
                    t_si = ws.cell(row=mr, column=3 + self.horizon, value=f"=SUM(C{mr}:{get_column_letter(2 + self.horizon)}{mr})")
                    t_si.number_format = self._money_fmt()
                    t_si.alignment = self._styles["right"]
                    self._style_body_row(ws, mr, cols)
                    mr += 1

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
        self._write_signatory_block(
            ws,
            statement_kind="dre",
            max_col=cols,
            start_row=max((ws.max_row or 1) + 2, row + 23),
        )

    # ── 5. Cash Flow ────────────────────────────────────────────────────

    def _sheet_cash_flow(self, ws) -> None:
        n_pts = self.horizon + 1
        cols = 2 + n_pts + 1  # rubrica + desc + ano0..N + Total
        widths = {"A": 38, "B": 48}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 13
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 7))
        row = self._sheet_title(
            ws,
            self._t("FLUXO DE CAIXA PROJETADO (SSOT)", "PROJECTED CASH FLOW (SSOT)", "FLUX DE TRÉSORERIE PROJETÉS (SSOT)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Consome directamente o motor financeiro oficial com fórmulas dinâmicas Excel (FCFF, FCFE, CFADS, Serviço da Dívida, DSCR e Saldo de Caixa).",
                "Consumes directly from the authoritative financial engine with live Excel formulas (FCFF, FCFE, CFADS, Debt Service, DSCR, Closing Cash).",
                "Alimenté directement par le moteur financier officiel avec formules Excel dynamiques (FCFF, FCFE, CFADS, Service de la Dette, DSCR et Trésorerie de Clôture).",
            ),
            cols=cols,
        )
        cf_hdr_row = row
        self._write_headers(ws, row, self._year_headers(True, with_desc=True) + [self._t("Total / Média", "Total / Avg", "Total / Moy.")])
        row += 1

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
            ("sec_op", self._t("FLUXO OPERACIONAL & CFADS", "OPERATING FLOW & CFADS", "FLUX OPÉRATIONNEL & CFADS"), "", True, None, "money"),
            ("ebitda", "EBITDA", self._financial_meaning("ebitda"), False, ebitda, "money"),
            ("tax", self._t("(-) Impostos", "(-) Taxes", "(-) Impôts"), self._financial_meaning("impostos"), False, [-v for v in tax], "money"),
            (
                "dwc",
                self._t("(-) Variação de Fundo de Maneio (ΔNFM)", "(-) Working Capital Change (ΔNFM)", "(-) Variation du BFR (ΔBFR)"),
                self._financial_meaning("wc"),
                False,
                [0.0] + [-v for v in delta_wc[1:]],
                "money",
            ),
            (
                "cfads",
                self._t("CFADS (Disponível p/ Serviço da Dívida)", "CFADS (Cash Available for Debt Service)", "CFADS (Disponible p/ Service de la Dette)"),
                self._t("EBITDA - Impostos - ΔNFM (Ano 1..N)", "EBITDA - Taxes - ΔNFM (Year 1..N)", "EBITDA - Impôts - ΔBFR (Année 1..N)"),
                True,
                cfads,
                "money",
            ),
            ("sec_inv", self._t("INVESTIMENTO INICIAL (I₀ = CAPEX + NFM₀)", "INITIAL INVESTMENT (I₀ = CAPEX + NFM₀)", "INVESTISSEMENT INITIAL (I₀ = CAPEX + BFR₀)"), "", True, None, "money"),
            ("capex0", self._t("(-) CAPEX Imobilizado", "(-) Fixed CAPEX", "(-) CAPEX Immobilisé"), self._financial_meaning("capex_cf"), False, capex_series, "money"),
            ("nfm0", self._t("(-) NFM Inicial (NFM₀)", "(-) Initial Working Capital (NFM₀)", "(-) BFR Initial (BFR₀)"), self._t("Fundo de maneio + reserva inicial de tesouraria", "Initial working capital + cash reserve", "Besoin en fonds de roulement + réserve initiale de trésorerie"), False, nfm_inv_series, "money"),
            ("sec_fin", self._t("FINANCIAMENTO & SERVIÇO DA DÍVIDA", "FINANCING & DEBT SERVICE", "FINANCEMENT & SERVICE DE LA DETTE"), "", True, None, "money"),
            ("eq_in", self._t("Entrada Capital Próprio", "Equity Inflow", "Apport en Fonds Propres"), self._financial_meaning("equity"), False, eq_in_series, "money"),
            ("debt_in", self._t("Desembolso Dívida Bancária", "Debt Drawdown", "Tirage Dette Bancaire"), self._financial_meaning("divida"), False, debt_in_series, "money"),
            ("prin", self._t("(-) Amortização Capital", "(-) Principal Repayment", "(-) Remboursement du Principal"), self._financial_meaning("amort_divida"), False, prin_out_series, "money"),
            ("intr", self._t("(-) Juros Bancários", "(-) Debt Interest", "(-) Intérêts Bancaires"), self._financial_meaning("juros"), False, [-v for v in intr], "money"),
            ("ds", self._t("Serviço Total da Dívida", "Total Debt Service", "Service Total de la Dette"), self._t("Amortização + Juros", "Principal + Interest", "Principal + Intérêts"), True, ds_ssot, "money"),
            ("dscr", self._t("DSCR Anual (x)", "Annual DSCR (x)", "DSCR Annuel (x)"), self._t("Rácio de cobertura: CFADS / Serviço da Dívida", "Coverage ratio: CFADS / Debt Service", "Ratio de couverture : CFADS / Service de la Dette"), False, dscr, "ratio"),
            ("sec_fcf", self._t("FLUXOS LIVRES & TESOURARIA", "FREE CASH FLOWS & CLOSING CASH", "FLUX LIBRES & TRÉSORERIE"), "", True, None, "money"),
            ("fcff", self._t("FCFF (Fluxo Livre do Projecto)", "FCFF (Unlevered Project FCF)", "FCFF (Flux Libre du Projet)"), self._financial_meaning("fcf"), True, fcf_ssot, "money"),
            ("cum_fcf", self._t("FCFF Acumulado", "Cumulative FCFF", "FCFF Cumulé"), self._t("Evolução acumulada desde -I₀", "Cumulative cash balance from -I₀", "Évolution cumulée depuis -I₀"), False, cum_fcf, "money"),
            ("fcfe", self._t("FCFE (Fluxo do Accionista)", "FCFE (Free Cash Flow to Equity)", "FCFE (Flux pour l’Actionnaire)"), self._financial_meaning("fcfe") or self._t("Fluxo após imposto, ΔNFM e serviço da dívida", "Cash flow after tax, ΔNFM and debt service", "Flux après impôts, ΔBFR et service de la dette"), True, fcfe_ssot, "money"),
            ("closing", self._t("Saldo de Caixa de Fecho (Tesouraria)", "Closing Cash Balance (Treasury)", "Solde de Trésorerie de Clôture"), self._t("Reconcilia com Caixa líquido do Balanço", "Reconciles with Balance Sheet net cash", "Réconcilié avec la trésorerie nette du Bilan"), True, closing_cash, "money"),
        ]

        row_map: dict[str, int] = {}
        last_cf_col = get_column_letter(2 + n_pts)
        dre_coords = getattr(self, "_dre_coords", None) or {}
        dre_ws = dre_coords.get("ws_title")
        dre_ebitda_r = dre_coords.get("ebitda")
        dre_tax_r = dre_coords.get("tax")
        dre_tax_vals = (getattr(self, "_dre", None) or {}).get("tax") or []
        for key, label, meaning, is_section, series, fmt_kind in sections:
            if is_section and series is None:
                ws.cell(row=row, column=1, value=label)
                ws.cell(row=row, column=2, value=meaning or self._t("Secção", "Section", "Section"))
                self._style_body_row(ws, row, cols, section=True)
                row += 1
                continue

            row_map[key] = row
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            for y, val in enumerate(series or []):
                col_idx = 3 + y
                col_ltr = get_column_letter(col_idx)
                cell_val: object
                if key == "ebitda" and y >= 1 and dre_ws and dre_ebitda_r:
                    dre_col = get_column_letter(2 + y)
                    cell_val = f"='{dre_ws}'!{dre_col}{dre_ebitda_r}"
                elif key == "tax" and y >= 1 and dre_ws and dre_tax_r and (y - 1) < len(dre_tax_vals) and abs(float(tax[y]) - float(dre_tax_vals[y - 1])) <= 0.5:
                    dre_col = get_column_letter(2 + y)
                    cell_val = f"=-'{dre_ws}'!{dre_col}{dre_tax_r}"
                elif key == "cfads" and y >= 1:
                    cell_val = f"={col_ltr}{row_map['ebitda']}+{col_ltr}{row_map['tax']}+{col_ltr}{row_map['dwc']}"
                elif key == "ds":
                    cell_val = f"=-({col_ltr}{row_map['prin']}+{col_ltr}{row_map['intr']})"
                elif key == "dscr" and y >= 1:
                    cell_val = f'=IF({col_ltr}{row_map["ds"]}>0,{col_ltr}{row_map["cfads"]}/{col_ltr}{row_map["ds"]},"—")'
                elif key == "fcff":
                    if y == 0 and abs(float(val or 0.0) - (-capex0 - nfm0)) <= 1.0:
                        cell_val = f"={col_ltr}{row_map['capex0']}+{col_ltr}{row_map['nfm0']}"
                    elif y >= 1:
                        delta_fcf = round(float(val or 0.0) - float(cfads[y] or 0.0), 2)
                        if abs(delta_fcf) <= 0.01:
                            cell_val = f"={col_ltr}{row_map['cfads']}"
                        else:
                            sign_str = f"+{delta_fcf:g}" if delta_fcf > 0 else f"{delta_fcf:g}"
                            cell_val = f"={col_ltr}{row_map['cfads']}{sign_str}"
                    else:
                        cell_val = float(val or 0.0)
                elif key == "cum_fcf":
                    if y == 0:
                        cell_val = f"={col_ltr}{row_map['fcff']}"
                    else:
                        prev_ltr = get_column_letter(col_idx - 1)
                        cell_val = f"={prev_ltr}{row}+{col_ltr}{row_map['fcff']}"
                else:
                    cell_val = "—" if val is None else float(val)

                cell = ws.cell(row=row, column=col_idx, value=cell_val)
                if isinstance(cell_val, str) and cell_val.startswith("="):
                    cell.number_format = "0.00" if fmt_kind == "ratio" else self._money_fmt()
                    cell.alignment = self._styles["right"]
                elif val is not None:
                    cell.number_format = "0.00" if fmt_kind == "ratio" else self._money_fmt()
                    cell.alignment = self._styles["right"]
                else:
                    cell.alignment = self._styles["center"]

            # Horizon total / average column
            tot_cell = ws.cell(row=row, column=cols)
            if fmt_kind == "ratio":
                tot_cell.value = f'=IFERROR(AVERAGE(D{row}:{last_cf_col}{row}),"—")'
                tot_cell.number_format = "0.00"
                tot_cell.alignment = self._styles["right"]
            elif key in ("cum_fcf", "closing"):
                tot_cell.value = f"={last_cf_col}{row}"
                tot_cell.number_format = self._money_fmt()
                tot_cell.alignment = self._styles["right"]
            else:
                tot_cell.value = f"=SUM(C{row}:{last_cf_col}{row})"
                tot_cell.number_format = self._money_fmt()
                tot_cell.alignment = self._styles["right"]

            self._style_body_row(ws, row, cols, total=is_section)
            row += 1

        self._cf_coords = {
            "ws_title": ws.title,
            "hdr_row": cf_hdr_row,
            "first_col": 3,
            "yr1_col": 4,
            "last_col": 2 + n_pts,
            **row_map,
        }

        # Minimalist Cash Flow Trend & Debt Coverage Charts
        cf_trend = LineChart()
        for k_row in ("fcff", "cum_fcf", "fcfe"):
            r_idx = row_map[k_row]
            cf_trend.add_data(
                Reference(ws, min_col=3, max_col=2 + n_pts, min_row=r_idx, max_row=r_idx),
                from_rows=True,
            )
            if cf_trend.series:
                cf_trend.series[-1].name = str(ws.cell(row=r_idx, column=1).value or "")
        cf_trend.set_categories(Reference(ws, min_col=3, max_col=2 + n_pts, min_row=cf_hdr_row, max_row=cf_hdr_row))
        self._style_chart(
            cf_trend,
            title=self._t("Tendência de Fluxos: FCFF, FCFF Acumulado & FCFE", "Cash Flow Trend: FCFF, Cumulative FCFF & FCFE", "Tendance des Flux : FCFF, FCFF Cumulé & FCFE"),
            width=16.5,
            height=9.2,
            is_line=True,
        )
        ws.add_chart(cf_trend, f"A{row + 2}")

        if self.horizon >= 1:
            ds_chart = BarChart()
            ds_chart.type = "col"
            ds_chart.grouping = "clustered"
            for k_row in ("cfads", "ds"):
                r_idx = row_map[k_row]
                ds_chart.add_data(
                    Reference(ws, min_col=4, max_col=2 + n_pts, min_row=r_idx, max_row=r_idx),
                    from_rows=True,
                )
                if ds_chart.series:
                    ds_chart.series[-1].name = str(ws.cell(row=r_idx, column=1).value or "")
            ds_chart.set_categories(Reference(ws, min_col=4, max_col=2 + n_pts, min_row=cf_hdr_row, max_row=cf_hdr_row))
            self._style_chart(
                ds_chart,
                title=self._t("Cobertura da Dívida: CFADS vs Serviço da Dívida", "Debt Coverage: CFADS vs Total Debt Service", "Couverture de la Dette : CFADS vs Service de la Dette"),
                width=15.5,
                height=9.2,
            )
            ws.add_chart(ds_chart, f"G{row + 2}")

        self._debt0 = debt0
        self._equity0 = equity0
        self._net_cf = fcf_ssot

        monthly_y1 = list(getattr(cf_obj, "monthly_year1", None) or [])
        if monthly_y1:
            mr = row + 21
            ws.cell(
                row=mr,
                column=1,
                value=self._t(
                    "TESOURARIA MENSAL — ANO 1 (M1..M12 · RAMPA & PRM/PMP)",
                    "MONTHLY TREASURY SCHEDULE — YEAR 1 (M1..M12 · RAMP & AR/AP LAG)",
                    "TRÉSORERIE MENSUELLE — ANNÉE 1 (M1..M12 · MONTÉE & DÉLAIS)",
                ),
            ).font = Font(name="Calibri", size=11, bold=True, color=self.NAVY)
            mr += 1
            self._write_headers(
                ws,
                mr,
                [
                    self._t("Mês", "Month", "Mois"),
                    self._t("Receita Mensal", "Monthly Revenue", "Revenu Mensuel"),
                    self._t("OPEX Mensal", "Monthly OPEX", "OPEX Mensuel"),
                    "EBITDA",
                    self._t("Serviço Dívida", "Debt Service", "Service Dette"),
                    self._t("Fluxo Líquido", "Net Cash Flow", "Flux Net"),
                    self._t("Caixa Acumulado", "Closing Cash", "Trésorerie Clôture"),
                ],
            )
            mr += 1
            for mrow in monthly_y1:
                ws.cell(row=mr, column=1, value=mrow.get("month") or "")
                for c_idx, mk in enumerate(("revenue", "opex", "ebitda", "debt_service", "net_cash_flow", "closing_cash"), 2):
                    cell = ws.cell(row=mr, column=c_idx, value=round(float(mrow.get(mk) or 0.0), 2))
                    cell.number_format = self._money_fmt()
                    cell.alignment = self._styles["right"]
                self._style_body_row(ws, mr, 7)
                mr += 1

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
            self._t("BALANÇO PATRIMONIAL PREVISIONAL (IFRS / PGC)", "PROJECTED BALANCE SHEET (IFRS / LOCAL GAAP)", "BILAN PRÉVISIONNEL (IFRS / PLAN COMPTABLE)"),
            cols=cols,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Balanço patrimonial ano a ano derivado directamente do motor financeiro oficial (Activo = Capital Próprio + Passivo).",
                "Year-by-year balance sheet from the authoritative financial engine (Assets = Equity + Liabilities).",
                "Bilan année par année issu du moteur financier officiel (Actif = Capitaux Propres + Passif).",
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
                    "Aucun bilan dans l’analyse enregistrée — recalculez les indicateurs.",
                ),
            )
            self._style_body_row(ws, row, cols)
            return

        bs_rows = bs_rows[:n_pts]

        def series_of(key: str, sign: float = 1.0) -> list[float]:
            return [round(float(r.get(key, 0.0)) * sign, 2) for r in bs_rows]

        blocks = [
            (self._t("ACTIVO", "ASSETS", "ACTIF"), self._t("Bens e direitos do projecto", "Project assets and rights", "Biens et droits du projet"), True, None, False, None),
            (self._t("Activo Não Corrente Bruto", "Non-Current Assets (Gross)", "Actifs Non Courants Bruts"), self._financial_meaning("ativo_fixo"), False, series_of("non_current_gross"), False, None),
            (self._t("(-) Amortizações Acumuladas", "(-) Accumulated Depreciation", "(-) Amortissements Cumulés"), self._financial_meaning("amort_acum"), False, series_of("accumulated_depreciation", -1.0), False, None),
            (self._t("Activo Não Corrente Líquido", "Non-Current Assets (Net)", "Actifs Non Courants Nets"), self._t("Activo bruto menos amortizações acumuladas", "Gross fixed assets net of depreciation", "Immobilisations brutes nettes d’amortissements"), True, series_of("non_current_net"), True, lambda c, r0: f"={c}{r0 - 2}+{c}{r0 - 1}"),
            (self._t("Existências / Stocks", "Inventory", "Stocks"), self._t("Stocks operacionais por dias de cobertura", "Operating inventory by coverage days", "Stocks opérationnels selon les jours de couverture"), False, series_of("inventory"), False, None),
            (self._t("Clientes / Contas a Receber", "Accounts Receivable", "Créances Clients"), self._t("Vendas a prazo (PMR)", "Receivables (DSO)", "Créances à terme (Délai clients)"), False, series_of("receivables"), False, None),
            (self._t("Disponibilidades / Caixa", "Cash & Equivalents", "Trésorerie et Équivalents"), self._financial_meaning("caixa"), False, series_of("cash"), False, None),
            (self._t("Activo Corrente Total", "Total Current Assets", "Total Actif Courant"), self._financial_meaning("ativo_circ"), True, series_of("current_assets"), True, lambda c, r0: f"=SUM({c}{r0 - 3}:{c}{r0 - 1})"),
            (self._t("TOTAL DO ACTIVO", "TOTAL ASSETS", "TOTAL DE L’ACTIF"), self._t("Activo Não Corrente Líquido + Activo Corrente", "Net Non-Current + Current Assets", "Actifs Non Courants Nets + Actif Courant"), True, series_of("total_assets"), True, lambda c, r0: f"={c}{r0 - 5}+{c}{r0 - 1}"),
            (self._t("CAPITAL PRÓPRIO & PASSIVO", "EQUITY & LIABILITIES", "CAPITAUX PROPRES & PASSIF"), self._t("Origens de financiamento e obrigações", "Funding sources and obligations", "Sources de financement et obligations"), True, None, False, None),
            (self._t("Capital Social / Próprio Inicial", "Share Capital", "Capital Social"), self._financial_meaning("fonte_equity"), False, series_of("share_capital"), False, None),
            (self._t("Resultados Transitados", "Retained Earnings", "Report à Nouveau"), self._t("Lucros/prejuízos acumulados de anos anteriores", "Accumulated earnings from prior years", "Résultats cumulés des exercices antérieurs"), False, series_of("retained_earnings"), False, None),
            (self._t("Resultado Líquido do Exercício", "Current Year Net Income", "Résultat Net de l’Exercice"), self._financial_meaning("liquido"), False, series_of("net_income_yr"), False, None),
            (self._t("Total Capital Próprio", "Total Equity", "Total Capitaux Propres"), self._financial_meaning("pl"), True, series_of("total_equity"), True, lambda c, r0: f"=SUM({c}{r0 - 3}:{c}{r0 - 1})"),
            (self._t("Passivo Não Corrente (Dívida L/P)", "Long-Term Debt", "Passif Non Courant (Dette L/T)"), self._financial_meaning("passivo"), False, series_of("debt_long_term"), False, None),
            (self._t("Fornecedores / Contas a Pagar", "Accounts Payable", "Dettes Fournisseurs"), self._t("Compras a prazo (PMP)", "Payables (DPO)", "Dettes à terme (Délai fournisseurs)"), False, series_of("payables"), False, None),
            (self._t("Descoberto Bancário", "Bank Overdraft", "Découvert Bancaire"), self._t("Necessidade de financiamento de tesouraria se caixa < 0", "Short-term overdraft when cash < 0", "Besoin de financement de trésorerie si trésorerie < 0"), False, series_of("bank_overdraft"), False, None),
            (self._t("Total Passivo Corrente", "Total Current Liabilities", "Total Passif Courant"), self._t("Fornecedores + Descoberto", "Payables + Overdraft", "Fournisseurs + Découvert"), True, series_of("current_liabilities"), True, lambda c, r0: f"={c}{r0 - 2}+{c}{r0 - 1}"),
            (self._t("TOTAL CAPITAL PRÓPRIO + PASSIVO", "TOTAL EQUITY + LIABILITIES", "TOTAL CAPITAUX PROPRES + PASSIF"), self._t("Total de origens de fundos", "Total funding", "Total des ressources"), True, series_of("total_equity_and_liabilities"), True, lambda c, r0: f"={c}{r0 - 5}+{c}{r0 - 4}+{c}{r0 - 1}"),
            (self._t("Diferença (Activo - CP+Passivo)", "Balance Check Diff", "Écart Bilan (Actif - CP+Passif)"), self._t("Controlo contabilístico (deve ser 0,00)", "Accounting identity check (must equal 0.00)", "Contrôle comptable (doit être égal à 0,00)"), True, series_of("balance_diff"), True, lambda c, r0: f"={c}{r0 - 11}-{c}{r0 - 1}"),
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
        self._write_signatory_block(ws, statement_kind="balanco", max_col=cols, start_row=row + 2)

    # ── 7. KPIs ─────────────────────────────────────────────────────────

    def _sheet_kpis(self, ws) -> None:
        cols = 2 + self.horizon + 2  # rubrica + desc + anos + media + benchmark
        widths = {"A": 30, "B": 46}
        for i in range(3, cols + 1):
            widths[get_column_letter(i)] = 11
        widths[get_column_letter(cols - 1)] = 12
        widths[get_column_letter(cols)] = 13
        self._set_widths(ws, widths)
        self._paint_header(ws, max(cols, 7))
        row = self._sheet_title(
            ws,
            self._t("INDICADORES DE DESEMPENHO (KPIs)", "PERFORMANCE INDICATORS (KPIs)", "INDICATEURS DE PERFORMANCE (KPI)"),
            cols=max(cols, 7),
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "KPIs organizados por tendência, comparação sectorial e arquitectura por dimensão, com fórmulas dinâmicas ligadas à DRE.",
                "KPIs structured by trend, sector benchmark, and dimension architecture with live formulas linked to the P&L.",
                "KPI structurés par tendance, référence sectorielle et architecture par dimension avec des formules dynamiques liées au compte de résultat.",
            ),
            cols=max(cols, 7),
        )
        kpi_hdr_row = row
        headers = self._year_headers(False, with_desc=True) + [
            self._t("Média", "Average", "Moyenne"),
            "Benchmark (%)",
        ]
        self._write_headers(ws, row, headers)
        row += 1

        rev = self._dre.get("revenue", [0.0] * self.horizon)
        ebitda = self._dre.get("ebitda", [0.0] * self.horizon)
        net = self._dre.get("net", [0.0] * self.horizon)
        inv = self.global_i0 or self.investment or 1.0
        summary_roe = self._opt_num(self.summary.get("roe"))
        summary_roi = self._opt_num(self.summary.get("roi"))
        summary_ebitda = self._opt_num(self.summary.get("ebitda_margin"))

        dre_title = self._dre_coords.get("ws_title", "DRE")
        dre_rev = self._dre_coords.get("rev")
        dre_opx = self._dre_coords.get("opx")
        dre_ebt = self._dre_coords.get("ebitda")
        dre_net = self._dre_coords.get("net")
        last_yr_ltr = get_column_letter(2 + self.horizon)

        rows_data = [
            (
                "gross_m",
                self._t("Margem Operacional Bruta (%)", "Gross Operating Margin (%)", "Marge Opérationnelle Brute (%)"),
                self._financial_meaning("margem_bruta_pct"),
                [round(((r - o) / r * 100.0) if r else 0.0, 2) for r, o in zip(rev, self._dre.get("opex", [0.0] * self.horizon))],
                40.0,
            ),
            (
                "ebitda_m",
                self._t("Margem EBITDA (%)", "EBITDA Margin (%)", "Marge EBITDA (%)"),
                self._financial_meaning("margem_ebitda_pct"),
                [round((e / r * 100.0) if r else 0.0, 2) for e, r in zip(ebitda, rev)] if any(rev) else [summary_ebitda or 0.0] * self.horizon,
                25.0,
            ),
            (
                "net_m",
                self._t("Margem Líquida (%)", "Net Margin (%)", "Marge Nette (%)"),
                self._financial_meaning("margem_liq_pct"),
                [round((n / r * 100.0) if r else 0.0, 2) for n, r in zip(net, rev)],
                10.0,
            ),
            (
                "roi",
                self._t("ROI Anual s/ I₀ (%)", "Annual ROI on I₀ (%)", "ROI Annuel s/ I₀ (%)"),
                self._financial_meaning("roi"),
                [round((n / inv * 100.0), 2) for n in net] if any(net) else [summary_roi or 0.0] * self.horizon,
                20.0,
            ),
            (
                "roe",
                self._t("ROE Acumulado (%)", "Cumulative ROE (%)", "ROE Cumulé (%)"),
                self._financial_meaning("roe"),
                [summary_roe or 0.0] * self.horizon,
                18.0,
            ),
        ]

        kpi_start = row
        kpi_row_map: dict[str, int] = {}
        for key, label, meaning, series, bench in rows_data:
            kpi_row_map[key] = row
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            for y, val in enumerate(series[: self.horizon]):
                col_idx = 3 + y
                col_ltr = get_column_letter(col_idx)
                cell_val: object = round(float(val), 2)
                if key == "gross_m" and dre_rev and dre_opx:
                    cell_val = f"=IF('{dre_title}'!{col_ltr}{dre_rev}>0,('{dre_title}'!{col_ltr}{dre_rev}-'{dre_title}'!{col_ltr}{dre_opx})/'{dre_title}'!{col_ltr}{dre_rev}*100,0)"
                elif key == "ebitda_m" and dre_rev and dre_ebt:
                    cell_val = f"=IF('{dre_title}'!{col_ltr}{dre_rev}>0,'{dre_title}'!{col_ltr}{dre_ebt}/'{dre_title}'!{col_ltr}{dre_rev}*100,0)"
                elif key == "net_m" and dre_rev and dre_net:
                    cell_val = f"=IF('{dre_title}'!{col_ltr}{dre_rev}>0,'{dre_title}'!{col_ltr}{dre_net}/'{dre_title}'!{col_ltr}{dre_rev}*100,0)"
                elif key == "roi" and dre_net and inv > 0:
                    cell_val = f"='{dre_title}'!{col_ltr}{dre_net}/{inv:.2f}*100"
                cell = ws.cell(row=row, column=col_idx, value=cell_val)
                cell.number_format = self._pct_fmt()
                cell.alignment = self._styles["right"]

            avg_cell = ws.cell(row=row, column=cols - 1, value=f"=AVERAGE(C{row}:{last_yr_ltr}{row})")
            avg_cell.number_format = self._pct_fmt()
            avg_cell.alignment = self._styles["right"]

            bench_cell = ws.cell(row=row, column=cols, value=float(bench))
            bench_cell.number_format = self._pct_fmt()
            bench_cell.alignment = self._styles["right"]
            self._style_body_row(ws, row, cols)
            row += 1
        kpi_end = row - 1

        # Sectoral KPI Architecture Summary by Dimension (live COUNTIF over full catalog below)
        row += 2
        ws.cell(row=row, column=1, value=self._t("Arquitectura Sectorial dos KPIs por Dimensão", "KPI Architecture by Dimension", "Architecture Sectorielle des KPI par Dimension")).font = self._styles["section"]
        row += 1
        dim_hdr = row
        self._write_headers(
            ws,
            row,
            [
                self._t("Dimensão", "Dimension", "Dimension"),
                self._t("Chave Categoria", "Category Key", "Clé Catégorie"),
                self._t("Qtd KPIs", "KPI Count", "Nb KPI"),
                self._t("Peso (%)", "Weight (%)", "Poids (%)"),
            ],
        )
        row += 1

        seen_cats: list[str] = []
        for ind in self.analysis.indicators:
            cat = str(ind.category or "outros")
            if cat not in seen_cats:
                seen_cats.append(cat)
        if not seen_cats:
            seen_cats = ["viabilidade", "rentabilidade", "eficiencia", "liquidez", "fluxo_caixa", "risco"]

        dim_labels = {
            "viabilidade": self._t("Viabilidade", "Viability", "Faisabilité"),
            "rentabilidade": self._t("Rentabilidade", "Profitability", "Rentabilité"),
            "eficiencia": self._t("Eficiência", "Efficiency", "Efficience"),
            "liquidez": self._t("Liquidez & Dívida", "Liquidity & Debt", "Liquidité & Dette"),
            "fluxo_caixa": self._t("Fluxo de Caixa", "Cash Flow", "Flux de Trésorerie"),
            "risco": self._t("Risco & Sensibilidade", "Risk & Sensitivity", "Risque & Sensibilité"),
            "valor": self._t("Valor / EVA", "Value / EVA", "Valeur / EVA"),
            "operacional": self._t("Operacional", "Operational", "Opérationnel"),
            "esg": "ESG",
            "outros": self._t("Outros", "Others", "Autres"),
        }
        dim_start = row
        dim_tot_row = dim_start + len(seen_cats)
        # Catalog starts cleanly below the 2-row dashboard chart block
        chart_anchor_top = dim_start
        chart_bottom_row = max(dim_tot_row + 20, chart_anchor_top + 36)
        cat_hdr_row = chart_bottom_row + 2
        cat_start = cat_hdr_row + 1
        cat_end = max(cat_start, cat_start + len(self.analysis.indicators) - 1)

        for cat_key in seen_cats:
            ws.cell(row=row, column=1, value=dim_labels.get(cat_key, cat_key.replace("_", " ").title()))
            ws.cell(row=row, column=2, value=cat_key)
            cnt_cell = ws.cell(row=row, column=3, value=f'=COUNTIF($F${cat_start}:$F${cat_end},B{row})')
            cnt_cell.alignment = self._styles["right"]
            pct_cell = ws.cell(row=row, column=4, value=f"=IF($C${dim_tot_row}>0,C{row}/$C${dim_tot_row},0)")
            pct_cell.number_format = "0.0%"
            pct_cell.alignment = self._styles["right"]
            self._style_body_row(ws, row, 4)
            row += 1
        dim_end = row - 1
        ws.cell(row=row, column=1, value="TOTAL KPIs")
        ws.cell(row=row, column=2, value=self._t(f"{len(seen_cats)} Dimensões", f"{len(seen_cats)} Dimensions", f"{len(seen_cats)} Dimensions"))
        ws.cell(row=row, column=3, value=f"=SUM(C{dim_start}:C{dim_end})").alignment = self._styles["right"]
        tot_pct = ws.cell(row=row, column=4, value=f"=SUM(D{dim_start}:D{dim_end})")
        tot_pct.number_format = "0.0%"
        tot_pct.alignment = self._styles["right"]
        self._style_body_row(ws, row, 4, total=True)

        # Chart 1: Horizontal Grouped Bar (Margins & ROI: Year 1 vs Year N vs Benchmark)
        bench_bar = BarChart()
        bench_bar.type = "bar"
        bench_bar.grouping = "clustered"
        for col_pick in (3, 2 + self.horizon, cols):
            bench_bar.add_data(
                Reference(ws, min_col=col_pick, max_col=col_pick, min_row=kpi_start, max_row=kpi_row_map["roi"]),
                from_rows=False,
            )
            if bench_bar.series:
                bench_bar.series[-1].name = str(ws.cell(row=kpi_hdr_row, column=col_pick).value or "")
        bench_bar.set_categories(Reference(ws, min_col=1, max_col=1, min_row=kpi_start, max_row=kpi_row_map["roi"]))
        self._style_chart(
            bench_bar,
            title=self._t(f"Margens & Retorno (%): Ano 1 vs Ano {self.horizon} vs Benchmark", f"Margins & Return (%): Year 1 vs Year {self.horizon} vs Benchmark", f"Marges & Rendement (%) : Année 1 vs Année {self.horizon} vs Référence"),
            width=16.5,
            height=8.8,
        )
        ws.add_chart(bench_bar, f"F{chart_anchor_top}")

        # Chart 2: Doughnut (Sectoral KPI Architecture by Dimension)
        dim_donut = DoughnutChart()
        dim_donut.holeSize = 58
        dim_donut.add_data(Reference(ws, min_col=3, min_row=dim_hdr, max_row=dim_end), titles_from_data=True)
        dim_donut.set_categories(Reference(ws, min_col=1, min_row=dim_start, max_row=dim_end))
        self._style_chart(
            dim_donut,
            title=self._t("Arquitectura dos KPIs por Dimensão", "KPI Architecture by Dimension", "Architecture des KPI par Dimension"),
            width=13.5,
            height=9.2,
            is_pie=True,
        )
        ws.add_chart(dim_donut, f"A{dim_tot_row + 2}")

        # Chart 3: Line Trend (Gross, EBITDA, Net Margin & ROI Trajectory)
        if self.horizon >= 2:
            kpi_line = LineChart()
            for r_idx in range(kpi_start, kpi_row_map["roi"] + 1):
                kpi_line.add_data(
                    Reference(ws, min_col=3, max_col=2 + self.horizon, min_row=r_idx, max_row=r_idx),
                    from_rows=True,
                )
                if kpi_line.series:
                    kpi_line.series[-1].name = str(ws.cell(row=r_idx, column=1).value or "")
            kpi_line.set_categories(Reference(ws, min_col=3, max_col=2 + self.horizon, min_row=kpi_hdr_row, max_row=kpi_hdr_row))
            self._style_chart(
                kpi_line,
                title=self._t("Tendência Anual de Margens & ROI (%)", "Annual Margin & ROI Trend (%)", "Tendance Annuelle des Marges & ROI (%)"),
                width=16.5,
                height=9.2,
                is_line=True,
            )
            ws.add_chart(kpi_line, f"F{dim_tot_row + 2}")

        # Indicator catalog from analysis (ALL indicators, no truncation + Formula column)
        row = chart_bottom_row
        ws.cell(row=row, column=1, value=self._t("Catálogo Completo de Indicadores Calculados (SSOT)", "Full Calculated Indicators Catalog (SSOT)", "Catalogue Complet des Indicateurs Calculés (SSOT)")).font = self._styles["section"]
        row = cat_hdr_row
        self._write_headers(
            ws,
            row,
            [
                self._t("Código", "Code", "Code"),
                self._t("Indicador", "Indicator", "Indicateur"),
                self._t("Descrição / Significado", "Description / Meaning", "Description / Signification"),
                self._t("Valor", "Value", "Valeur"),
                self._t("Unidade", "Unit", "Unité"),
                self._t("Categoria", "Category", "Catégorie"),
                self._t("Fórmula / Base de Cálculo", "Formula / Calculation Basis", "Formule / Base de Calcul"),
            ],
        )
        row += 1
        for ind in self.analysis.indicators:
            label = ind.label or ind.key
            meaning = self._financial_meaning(str(ind.key or "").lower()) or self._t(
                f"Indicador «{label}» da análise do projecto.",
                f"Project analysis indicator «{label}».",
                f"Indicateur «{label}» de l’analyse du projet.",
            )
            ws.cell(row=row, column=1, value=ind.key)
            ws.cell(row=row, column=2, value=label)
            ws.cell(row=row, column=3, value=meaning)
            cell = ws.cell(row=row, column=4, value=ind.value if ind.value is not None else "—")
            if isinstance(ind.value, (int, float)):
                u_str = str(ind.unit or "").strip()
                if u_str in (self.currency, "AOA", "USD", "EUR", "ZAR", "MZN", "NAD", "BWP", "ZMW"):
                    cell.number_format = self._money_fmt()
                elif u_str == "%":
                    cell.number_format = self._pct_fmt()
                elif u_str == "x":
                    cell.number_format = '0.00"x"'
                else:
                    cell.number_format = "#,##0.00"
                cell.alignment = self._styles["right"]
            ws.cell(row=row, column=5, value=ind.unit)
            ws.cell(row=row, column=6, value=ind.category)
            ws.cell(row=row, column=7, value=self._kpi_formula_hint(str(ind.key or "")))
            self._style_body_row(ws, row, 7)
            row += 1

    # ── 8. Viabilidade ──────────────────────────────────────────────────

    def _sheet_viability(self, ws) -> None:
        self._set_widths(ws, {"A": 34, "B": 48, "C": 20, "D": 18, "E": 12, "F": 44})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ANÁLISE DE VIABILIDADE ECONÓMICA", "ECONOMIC FEASIBILITY ANALYSIS", "ANALYSE DE VIABILITÉ ÉCONOMIQUE"),
            cols=6,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Indicadores-chave oficiais (SSOT) com fórmulas dinâmicas ligadas ao Fluxo de Caixa. Valores não convergentes (TIR/Payback) são sinalizados claramente sem mascarar como 0.",
                "Official SSOT decision metrics with live Excel formulas linked to Cash Flow. Non-convergent values (IRR/Payback) are flagged explicitly without masking as 0.",
                "Indicateurs décisionnels officiels (SSOT) avec formules Excel dynamiques liées aux flux de trésorerie. Les valeurs non convergentes (TRI/Payback) sont signalées explicitement sans être masquées par 0.",
            ),
            cols=6,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Indicador", "Indicator", "Indicateur"),
                self._t("Descrição / Significado", "Description / Meaning", "Description / Signification"),
                self._t("Valor", "Value", "Valeur"),
                "Benchmark",
                self._t("Status", "Status", "Statut"),
                self._t("Fórmula Excel / Regra", "Excel Formula / Rule", "Formule Excel / Règle"),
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
            return "OK" if cond else self._t("Rever", "Review", "À revoir")

        tir_disp = (
            round(float(tir), 2)
            if tir is not None
            else self._t("Inviável (< 0% / n.c.)", "Unviable (< 0% / n.c.)", "Non viable (< 0% / n.c.)")
        )
        yr_unit = self._t("anos", "years", "ans")
        pb_disp = (
            f"{payback:.2f} {yr_unit}"
            if payback is not None
            else f"> {self.horizon} {yr_unit}"
        )
        dpb_disp = (
            f"{dpayback:.2f} {yr_unit}"
            if dpayback is not None
            else f"> {self.horizon} {yr_unit}"
        )

        capex_r = row
        nfm_r = row + 1
        i0_r = row + 2
        wacc_r = row + 3
        vpl_r = row + 4
        pi_r = row + 9
        self._viab_vpl_row = vpl_r
        self._viab_pi_row = pi_r

        cf_t = self._cf_coords.get("ws_title", "Cash Flow")
        fcff_r = self._cf_coords.get("fcff")
        cf_capex0_r = self._cf_coords.get("capex0")
        cf_nfm0_r = self._cf_coords.get("nfm0")
        cf_yr1_ltr = get_column_letter(self._cf_coords.get("yr1_col", 4))
        cf_last_ltr = get_column_letter(self._cf_coords.get("last_col", 3 + self.horizon))
        a_coords = getattr(self, "_assump_coords", None) or {}
        a_ws = a_coords.get("ws_title")
        a_wacc_r = a_coords.get("wacc")
        capex_link = f"=-'{cf_t}'!C{cf_capex0_r}" if cf_capex0_r else float(self.capex_initial or 0.0)
        nfm_link = f"=-'{cf_t}'!C{cf_nfm0_r}" if cf_nfm0_r else float(self.nfm_initial or 0.0)
        wacc_link = f"='{a_ws}'!$D${a_wacc_r}*100" if (a_ws and a_wacc_r) else round(float(wacc), 2)
        vpl_formula = (
            f"=NPV(C{wacc_r}/100,'{cf_t}'!{cf_yr1_ltr}{fcff_r}:{cf_last_ltr}{fcff_r})+'{cf_t}'!C{fcff_r}"
            if fcff_r
            else vpl
        )
        tir_formula = (
            f"=IFERROR(IRR('{cf_t}'!C{fcff_r}:{cf_last_ltr}{fcff_r})*100,\"n.c.\")"
            if fcff_r
            else tir_disp
        )

        ke_pct_val = self._opt_num(self.summary.get("cost_of_equity_ke_pct"))
        vpl_eq_val = self._opt_num(self.summary.get("vpl_equity"))
        y1_trough_val = self._opt_num(self.summary.get("year1_cash_trough"))
        y1_trough_m = self.summary.get("year1_trough_month") or "M1"

        rows = [
            (self._t("CAPEX Inicial (4.1)", "Initial CAPEX", "CAPEX Initial (4.1)"), self._t("Soma dos activos fixos", "Sum of fixed assets", "Somme des immobilisations"), capex_link, "money", "—", "OK", self._t("Ligado a Cash Flow (CAPEX)", "Linked to Cash Flow (CAPEX)", "Lié aux Flux de Trésorerie (CAPEX)")),
            (self._t("NFM Inicial (NFM₀)", "Initial Working Capital (NFM₀)", "BFR Initial (BFR₀)"), self._t("Fundo de maneio + reserva tesouraria", "Working capital + reserve", "Fonds de roulement + réserve de trésorerie"), nfm_link, "money", "—", "OK", self._t("Ligado a Cash Flow (NFM₀)", "Linked to Cash Flow (NFM₀)", "Lié aux Flux de Trésorerie (BFR₀)")),
            (self._t("Investimento Global (I₀ = CAPEX + NFM₀)", "Global Investment (I₀)", "Investissement Global (I₀ = CAPEX + BFR₀)"), self._t("Base descontada no Ano 0 (FCFF[0])", "Discounted Year-0 capital outflow", "Sortie de capital actualisée à l’Année 0 (FCFF[0])"), f"=C{capex_r}+C{nfm_r}", "money", "—", "OK", f"C{capex_r} + C{nfm_r}"),
            (self._t("WACC (Custo de Capital)", "WACC (Cost of Capital)", "WACC (Coût du Capital)"), self._financial_meaning("wacc"), wacc_link, "pct", f"{wacc:.2f}%", "OK", self._kpi_formula_hint("wacc")),
            (self._t("VPL", "NPV", "VAN"), self._financial_meaning("vpl"), vpl_formula, "money", "> 0", status_ok(vpl > 0), self._kpi_formula_hint("vpl")),
            (self._t("TIR", "IRR", "TRI"), self._financial_meaning("tir"), tir_formula, "pct", f"> WACC ({wacc:.2f}%)", status_ok(tir is not None and tir > wacc), self._kpi_formula_hint("tir")),
            (self._t("Payback Simples", "Simple Payback", "Délai de Récupération Simple"), self._financial_meaning("payback"), pb_disp, "text", f"<= {self.horizon} {yr_unit}", status_ok(payback is not None and payback <= self.horizon), self._kpi_formula_hint("payback")),
            (self._t("Payback Descontado", "Discounted Payback", "Délai de Récupération Actualisé"), self._t("Recuperação do investimento a valor actual (WACC)", "Present-value investment recovery", "Récupération de l’investissement en valeur actuelle (WACC)"), dpb_disp, "text", f"<= {self.horizon} {yr_unit}", status_ok(dpayback is not None and dpayback <= self.horizon), self._kpi_formula_hint("payback_discounted")),
            (self._t("ROI Acumulado", "Cumulative ROI", "ROI Cumulé"), self._financial_meaning("roi"), round(float(roi), 2), "pct", "> 0%", status_ok(roi > 0), self._kpi_formula_hint("roi")),
            (self._t("Índice de Lucratividade (IL/PI)", "Profitability Index (PI)", "Indice de Profitabilité (IP)"), self._financial_meaning("pi"), f"=IF(C{i0_r}>0,1+C{vpl_r}/C{i0_r},0)" if i0_val > 0 else round(float(pi_val), 2), "ratio", "> 1.00x", status_ok(pi_val > 1.0), f"1 + C{vpl_r} / C{i0_r}"),
            (self._t("DSCR Mínimo / Médio", "Min / Avg DSCR", "DSCR Minimum / Moyen"), self._t("Cobertura mínima do serviço da dívida", "Minimum debt service coverage ratio", "Ratio minimal de couverture du service de la dette"), f"{dscr_min:.2f}x / {dscr_avg:.2f}x" if dscr_min is not None and dscr_avg is not None else "—", "text", ">= 1.20x", status_ok(dscr_min is None or dscr_min >= 1.20), self._kpi_formula_hint("dscr")),
            (self._t("Veredicto", "Verdict", "Verdict"), self._financial_meaning("veredicto"), self._t("VIÁVEL", "VIABLE", "VIABLE") if is_viable else self._t("NÃO VIÁVEL", "NOT VIABLE", "NON VIABLE"), "text", self._t("VPL>0, TIR>WACC, DSCR>=1.2", "NPV>0, IRR>WACC, DSCR>=1.2", "VAN>0, TRI>WACC, DSCR>=1.2"), status_ok(is_viable), self._t("VPL>0 AND TIR>WACC AND DSCR>=1.2", "NPV>0 AND IRR>WACC AND DSCR>=1.2", "VAN>0 ET TRI>WACC ET DSCR>=1.2")),
        ]
        if ke_pct_val is not None:
            rows.append((self._t("Custo Capital Próprio (Ke CAPM)", "Cost of Equity (Ke CAPM)", "Coût des Fonds Propres (Ke MEDAF)"), self._t("Taxa de desconto própria aplicável ao FCFE", "Equity discount rate applied to FCFE", "Taux d’actualisation des fonds propres appliqué au FCFE"), round(float(ke_pct_val), 2), "pct", f">= {wacc:.2f}%", "OK", "CAPM: Rf + βL·ERP + CRP"))
        if vpl_eq_val is not None:
            rows.append((self._t("VPL do Accionista (FCFE @ Ke)", "Equity NPV (FCFE @ Ke)", "VAN Actionnaire (FCFE @ Ke)"), self._t("Valor actual líquido dos fluxos dos accionistas", "Net present value of shareholder cash flows", "Valeur actuelle nette des flux pour les actionnaires"), float(vpl_eq_val), "money", "> 0", status_ok(vpl_eq_val > 0), "NPV(Ke, FCFE)"))
        if y1_trough_val is not None:
            rows.append((self._t(f"Vale de Tesouraria Ano 1 ({y1_trough_m})", f"Year-1 Cash Trough ({y1_trough_m})", f"Point Bas de Trésorerie Année 1 ({y1_trough_m})"), self._t("Saldo mensal mais baixo nos primeiros 12 meses", "Lowest monthly cash balance in Year 1", "Solde mensuel le plus bas au cours des 12 premiers mois"), float(y1_trough_val), "money", ">= 0", status_ok(y1_trough_val >= 0), "MIN(M1..M12 Cash)"))
        viab_start = row
        for label, meaning, value, fmt_kind, bench, st, f_hint in rows:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=meaning)
            cell = ws.cell(row=row, column=3, value=value)
            if fmt_kind == "money":
                cell.number_format = self._money_fmt()
                cell.alignment = self._styles["right"]
            elif fmt_kind == "pct":
                cell.number_format = self._pct_fmt()
                cell.alignment = self._styles["right"]
            elif fmt_kind == "ratio":
                cell.number_format = '0.00"x"'
                cell.alignment = self._styles["right"]
            ws.cell(row=row, column=4, value=bench)
            st_cell = ws.cell(row=row, column=5, value=st)
            st_cell.font = self._styles["ok"] if st == "OK" else Font(name="Calibri", size=10, bold=True, color=self.DANGER)
            st_cell.alignment = self._styles["center"]
            ws.cell(row=row, column=6, value=f_hint).font = self._styles["muted"]
            self._style_body_row(ws, row, 6)
            row += 1

        # Minimalist Feasibility Capital vs VPL Chart
        viab_chart = BarChart()
        viab_chart.type = "col"
        viab_chart.add_data(Reference(ws, min_col=3, min_row=viab_start - 1, max_row=viab_start + 2), titles_from_data=True)
        viab_chart.set_categories(Reference(ws, min_col=1, min_row=viab_start, max_row=viab_start + 2))
        self._style_chart(
            viab_chart,
            title=self._t("Composição do Investimento Global (I₀)", "Global Investment Composition (I₀)", "Composition de l’Investissement Global (I₀)"),
            width=15.0,
            height=8.6,
        )
        ws.add_chart(viab_chart, f"A{row + 2}")
        row += 19

        from app.domain.catalog.expansion_helper import build_expansion_report_context

        cf_obj_exp = getattr(self.analysis, "cash_flows", None)
        cf_dict_exp = (
            cf_obj_exp.to_dict()
            if hasattr(cf_obj_exp, "to_dict")
            else (cf_obj_exp if isinstance(cf_obj_exp, dict) else {})
        )
        exp_ctx = build_expansion_report_context(
            cash_flows=cf_dict_exp,
            indicators_summary=self.summary,
            assumptions=self.assumptions,
            exchange_rate=1.0,
            language=self.lang,
        )
        if exp_ctx:
            row = self._append_expansion_to_viability(ws, row + 1, exp_ctx)

        if self.hash:
            row += 1
            ws.cell(row=row, column=1, value="Hash SHA-256").font = self._styles["muted"]
            ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=5)
            ws.cell(row=row + 1, column=1, value=self.hash).font = Font(name="Consolas", size=8, color=self.MUTED)

    # ── 9. Sensibilidade ────────────────────────────────────────────────

    def _sheet_sensitivity(self, ws) -> None:
        self._set_widths(ws, {"A": 28, "B": 42, "C": 16, "D": 16, "E": 16, "F": 16})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("ANÁLISE DE SENSIBILIDADE TORNADO (SSOT)", "TORNADO SENSITIVITY ANALYSIS (SSOT)", "ANALYSE DE SENSIBILITÉ TORNADO (SSOT)"),
            cols=6,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Resultados reais recalculados pelo motor Tornado sobre as premissas do projecto (sem multiplicadores fictícios).",
                "Real Tornado sensitivity results recalculated from project assumptions (no synthetic multipliers).",
                "Résultats réels de sensibilité Tornado recalculés à partir des hypothèses du projet (sans multiplicateurs fictifs).",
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
                    self._t("Variável", "Variable", "Variable"),
                    self._t("Descrição / Significado", "Description / Meaning", "Description / Signification"),
                    self._t(f"VPL Choque Baixo ({self.currency})", f"Low Shock NPV ({self.currency})", f"VAN Choc Bas ({self.currency})"),
                    self._t(f"VPL Base ({self.currency})", f"Base NPV ({self.currency})", f"VAN Base ({self.currency})"),
                    self._t(f"VPL Choque Alto ({self.currency})", f"High Shock NPV ({self.currency})", f"VAN Choc Haut ({self.currency})"),
                    self._t(f"Impacto VPL ({self.currency})", f"NPV Impact ({self.currency})", f"Impact VAN ({self.currency})"),
                ],
            )
            row += 1
            t_npv_hdr = row - 1
            t_npv_start = row
            for item in tornado_npv:
                label = item.get("label") or item.get("key") or "—"
                ws.cell(row=row, column=1, value=label)
                ws.cell(row=row, column=2, value=self._t(f"Sensibilidade recalculada do VPL face a variação em {label}.", f"Recalculated NPV sensitivity to {label}.", f"Sensibilité recalculée de la VAN à une variation de {label}."))
                for c_idx, k in enumerate(("low_npv", "base_npv", "high_npv", "impact"), 3):
                    val = item.get(k)
                    if k == "impact" and item.get("low_npv") is not None and item.get("high_npv") is not None:
                        cell = ws.cell(row=row, column=c_idx, value=f"=ABS(E{row}-C{row})")
                        cell.number_format = self._money_fmt()
                        cell.alignment = self._styles["right"]
                    else:
                        cell = ws.cell(row=row, column=c_idx, value=float(val) if val is not None else "—")
                        if val is not None:
                            cell.number_format = self._money_fmt()
                            cell.alignment = self._styles["right"]
                self._style_body_row(ws, row, 6)
                row += 1
            t_npv_end = row - 1
            if t_npv_end >= t_npv_start:
                torn_chart = BarChart()
                torn_chart.type = "bar"
                torn_chart.grouping = "clustered"
                torn_chart.add_data(Reference(ws, min_col=3, min_row=t_npv_hdr, max_row=t_npv_end), titles_from_data=True)
                torn_chart.add_data(Reference(ws, min_col=5, min_row=t_npv_hdr, max_row=t_npv_end), titles_from_data=True)
                torn_chart.set_categories(Reference(ws, min_col=1, min_row=t_npv_start, max_row=t_npv_end))
                self._style_chart(
                    torn_chart,
                    title=self._t("Gráfico Tornado: Impacto no VPL (Choque Baixo vs Alto)", "Tornado Chart: NPV Impact (Low vs High Shock)", "Graphique Tornado : Impact sur la VAN (Choc Bas vs Haut)"),
                    width=16.5,
                    height=8.8,
                )
                ws.add_chart(torn_chart, f"A{row + 1}")
                row += 19

        if tornado_irr:
            row += 1
            ws.cell(row=row, column=1, value=self._t("Impacto na TIR (%)", "IRR Impact (%)", "Impact sur le TRI (%)")).font = self._styles["section"]
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Variável", "Variable", "Variable"),
                    self._t("Descrição", "Description", "Description"),
                    self._t("TIR Choque Baixo (%)", "Low Shock IRR (%)", "TRI Choc Bas (%)"),
                    self._t("TIR Base (%)", "Base IRR (%)", "TRI Base (%)"),
                    self._t("TIR Choque Alto (%)", "High Shock IRR (%)", "TRI Choc Haut (%)"),
                    self._t("Impacto TIR (pp)", "IRR Impact (pp)", "Impact TRI (pp)"),
                ],
            )
            row += 1
            for item in tornado_irr:
                label = item.get("label") or item.get("key") or "—"
                ws.cell(row=row, column=1, value=label)
                ws.cell(row=row, column=2, value=self._t(f"Sensibilidade da TIR a variação em {label}.", f"IRR sensitivity to {label}.", f"Sensibilité du TRI à une variation de {label}."))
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
                    "Aucune analyse de sensibilité Tornado enregistrée pour cette version de l’étude — lancez la Sensibilité sur la plateforme.",
                ),
            )
            self._style_body_row(ws, row, 6)
            row += 1

        if sens_items:
            row += 2
            ws.cell(row=row, column=1, value=self._t("Variáveis analisadas", "Analysed variables", "Variables analysées")).font = self._styles["section"]
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Variável", "Variable", "Variable"),
                    self._t("Descrição / Significado", "Description / Meaning", "Description / Signification"),
                    self._t("Choque baixo", "Low shock", "Choc bas"),
                    self._t("Choque alto", "High shock", "Choc haut"),
                ],
            )
            row += 1
            sens_list = (
                list(sens_items)
                if isinstance(sens_items, (list, tuple))
                else [
                    {"key": k, **(v if isinstance(v, dict) else {"description": str(v)})}
                    for k, v in sens_items.items()
                ]
                if isinstance(sens_items, dict)
                else []
            )
            for item in sens_list[:20]:
                if isinstance(item, dict):
                    name = item.get("label") or item.get("key") or "—"
                    meaning = item.get("description") or self._financial_meaning("cenario") or self._t(
                        f"Variável de sensibilidade: {name}.",
                        f"Sensitivity variable: {name}.",
                        f"Variable de sensibilité : {name}.",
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
            self._t("ESTRUTURA DE FINANCIAMENTO E DÍVIDA (SSOT)", "FINANCING STRUCTURE & DEBT (SSOT)", "STRUCTURE DE FINANCEMENT & DETTE (SSOT)"),
            cols=6,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Origem dos fundos sobre o Investimento Global (I₀) e tabela oficial de serviço da dívida (Price/SAC).",
                "Capital structure over Global Investment (I₀) and authoritative debt service schedule (Price/SAC).",
                "Structure des capitaux sur l’Investissement Global (I₀) et échéancier officiel de la dette (Price/SAC).",
            ),
            cols=6,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Fonte", "Source", "Source"),
                self._t("Descrição / Significado", "Description / Meaning", "Description / Signification"),
                self._t(f"Valor ({self.currency})", f"Amount ({self.currency})", f"Montant ({self.currency})"),
                "%",
                self._t("Custo (%)", "Cost (%)", "Coût (%)"),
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
            (self._t("Capital Próprio", "Equity", "Fonds Propres"), self._financial_meaning("fonte_equity"), equity_amt, wacc),
            (self._t(f"Dívida Bancária ({amort_sys})", f"Bank Debt ({amort_sys})", f"Dette Bancaire ({amort_sys})"), self._financial_meaning("fonte_divida"), debt_amt, interest),
        ]
        src_hdr = row - 1
        src_start = row
        src_tot_row = src_start + len(sources)
        for name, meaning, amount, cost in sources:
            ws.cell(row=row, column=1, value=name)
            ws.cell(row=row, column=2, value=meaning)
            cell = ws.cell(row=row, column=3, value=round(float(amount), 2))
            cell.number_format = self._money_fmt()
            pct_c = ws.cell(row=row, column=4, value=f"=IF($C${src_tot_row}>0,C{row}/$C${src_tot_row}*100,0)")
            pct_c.number_format = self._pct_fmt()
            ws.cell(row=row, column=5, value=round(float(cost), 2)).number_format = self._pct_fmt()
            self._style_body_row(ws, row, 5)
            row += 1
        src_end = row - 1
        ws.cell(row=row, column=1, value=self._t("TOTAL FINANCIAMENTO (I₀)", "TOTAL FINANCING (I₀)", "TOTAL FINANCEMENT (I₀)"))
        ws.cell(row=row, column=2, value=self._t("Igual ao Investimento Global (CAPEX + NFM₀)", "Equals Global Investment (CAPEX + NFM₀)", "Égal à l’Investissement Global (CAPEX + BFR₀)"))
        c_tot = ws.cell(row=row, column=3, value=f"=SUM(C{src_start}:C{src_end})")
        c_tot.number_format = self._money_fmt()
        c_pct = ws.cell(row=row, column=4, value=f"=SUM(D{src_start}:D{src_end})")
        c_pct.number_format = self._pct_fmt()
        ws.cell(row=row, column=5, value="—").alignment = self._styles["center"]
        self._style_body_row(ws, row, 5, total=True)
        row += 1

        cap_donut = DoughnutChart()
        cap_donut.holeSize = 58
        cap_donut.add_data(Reference(ws, min_col=3, min_row=src_hdr, max_row=src_end), titles_from_data=True)
        cap_donut.set_categories(Reference(ws, min_col=1, min_row=src_start, max_row=src_end))
        self._style_chart(
            cap_donut,
            title=self._t("Estrutura de Capital (Capital Próprio vs Dívida)", "Capital Structure (Equity vs Bank Debt)", "Structure du Capital (Fonds Propres vs Dette Bancaire)"),
            width=13.5,
            height=8.4,
            is_pie=True,
        )
        ws.add_chart(cap_donut, f"A{row + 1}")
        row += 18

        ws.cell(row=row, column=1, value=self._t(f"Tabela de Amortização Bancária ({amort_sys})", f"Debt Amortization Schedule ({amort_sys})", f"Tableau d’Amortissement Bancaire ({amort_sys})")).font = self._styles["section"]
        row += 1
        row = self._intro(
            ws,
            row,
            self._t(
                "Valores exactos do motor financeiro oficial: Saldo Inicial − Amortização = Saldo Final; Prestação = Amortização + Juros.",
                "Exact authoritative engine schedule: Opening − Principal = Closing; Payment = Principal + Interest.",
                "Valeurs exactes du moteur financier officiel : Solde Initial − Amortissement = Solde Final ; Échéance = Capital + Intérêts.",
            ),
            cols=6,
        )
        am_hdr = row
        self._write_headers(
            ws,
            row,
            [
                self._t("Ano", "Year", "Année"),
                self._t("Saldo Inicial", "Opening Balance", "Solde Initial"),
                self._t("Amortização (capital)", "Principal repayment", "Amortissement (capital)"),
                self._t("Juros", "Interest", "Intérêts"),
                self._t("Prestação", "Payment", "Échéance"),
                self._t("Saldo Final", "Closing Balance", "Solde Final"),
            ],
        )
        row += 1

        cf_prin = self._cf_series("debt_principal")
        cf_int = self._cf_series("interest")
        cf_bal = self._cf_series("debt_balance")
        open_bal = float(cf_bal[0]) if cf_bal else float(debt_amt or 0.0)

        am_start = row
        for y in range(1, self.horizon + 1):
            prin_y = float(cf_prin[y]) if y < len(cf_prin) else 0.0
            int_y = float(cf_int[y]) if y < len(cf_int) else 0.0
            close_y = float(cf_bal[y]) if y < len(cf_bal) else max(0.0, round(open_bal - prin_y, 2))
            ws.cell(row=row, column=1, value=self._t(f"Ano {y}", f"Year {y}", f"Année {y}"))
            c_open = ws.cell(row=row, column=2, value=round(open_bal, 2) if y == 1 else f"=F{row - 1}")
            c_prin = ws.cell(row=row, column=3, value=round(prin_y, 2))
            c_int = ws.cell(row=row, column=4, value=round(int_y, 2))
            c_pay = ws.cell(row=row, column=5, value=f"=C{row}+D{row}")
            c_cls = ws.cell(row=row, column=6, value=f"=B{row}-C{row}")
            for cell in (c_open, c_prin, c_int, c_pay, c_cls):
                cell.number_format = self._money_fmt()
            self._style_body_row(ws, row, 6)
            open_bal = close_y
            row += 1
        am_end = row - 1
        ws.cell(row=row, column=1, value=self._t("TOTAL SERVIÇO DA DÍVIDA", "TOTAL DEBT SERVICE", "TOTAL SERVICE DE LA DETTE"))
        ws.cell(row=row, column=2, value="—").alignment = self._styles["center"]
        for c_i in (3, 4, 5):
            col_l = get_column_letter(c_i)
            tot_c = ws.cell(row=row, column=c_i, value=f"=SUM({col_l}{am_start}:{col_l}{am_end})")
            tot_c.number_format = self._money_fmt()
        ws.cell(row=row, column=6, value=f"=F{am_end}").number_format = self._money_fmt()
        self._style_body_row(ws, row, 6, total=True)

        if am_end >= am_start:
            ds_bar = BarChart()
            ds_bar.type = "col"
            ds_bar.grouping = "stacked"
            ds_bar.add_data(Reference(ws, min_col=3, max_col=4, min_row=am_hdr, max_row=am_end), titles_from_data=True)
            ds_bar.set_categories(Reference(ws, min_col=1, min_row=am_start, max_row=am_end))
            self._style_chart(
                ds_bar,
                title=self._t("Serviço Anual da Dívida: Amortização + Juros", "Annual Debt Service: Principal + Interest", "Service Annuel de la Dette : Capital + Intérêts"),
                width=15.5,
                height=8.8,
            )
            ws.add_chart(ds_bar, f"A{row + 2}")

            bal_line = LineChart()
            bal_line.add_data(Reference(ws, min_col=6, min_row=am_hdr, max_row=am_end), titles_from_data=True)
            bal_line.set_categories(Reference(ws, min_col=1, min_row=am_start, max_row=am_end))
            self._style_chart(
                bal_line,
                title=self._t("Evolução do Saldo Devedor Bancário", "Bank Debt Closing Balance Trend", "Évolution du Solde Restant Dû"),
                width=15.5,
                height=8.8,
                is_line=True,
            )
            ws.add_chart(bal_line, f"D{row + 2}")

    # ── 11. Premissas ───────────────────────────────────────────────────

    def _sheet_assumptions(self, ws) -> None:
        self._set_widths(ws, {"A": 38, "B": 20, "C": 52, "D": 22})
        self._paint_header(ws, 6)
        row = self._sheet_title(
            ws,
            self._t("PREMISSAS E METODOLOGIA", "ASSUMPTIONS AND METHODOLOGY", "HYPOTHÈSES ET MÉTHODOLOGIE"),
            cols=4,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Parâmetros exactos utilizados pelo motor financeiro oficial (sem coerção de valores 0%). A Coluna D fornece células numéricas dinâmicas ligadas à DRE, Cash Flow e Viabilidade.",
                "Exact parameters consumed by the authoritative financial engine (no 0% coercion). Column D exposes live numeric cells referenced by DRE, Cash Flow and Feasibility.",
                "Paramètres exacts utilisés par le moteur financier officiel (sans coercition à 0%). La Colonne D expose des cellules numériques dynamiques liées au Compte de Résultat, aux Flux et à la Faisabilité.",
            ),
            cols=4,
        )
        self._write_headers(
            ws,
            row,
            [
                self._t("Premissa", "Assumption", "Hypothèse"),
                self._t("Valor", "Value", "Valeur"),
                self._t("Fonte / Metodologia", "Source / Methodology", "Source / Méthodologie"),
                self._t("Input Numérico (Link)", "Numeric Input (Link)", "Entrée Numérique (Lien)"),
            ],
        )
        row += 1

        a = self.assumptions

        def pct_disp(k: str, default_v: float) -> str:
            v = self._opt_num(a.get(k))
            return f"{(v if v is not None else default_v):g}%"

        def pct_val(k: str, default_v: float) -> float:
            v = self._opt_num(a.get(k))
            return float(v if v is not None else default_v) / 100.0

        def int_disp(k: str, default_v: int, unit: str) -> str:
            v = self._opt_num(a.get(k))
            return f"{int(v if v is not None else default_v)} {unit}"

        wacc_v = self._opt_num(a.get("discount_rate"))
        if wacc_v is None:
            wacc_v = self._opt_num(self.summary.get("discount_rate"))
        wacc_eff = float(wacc_v if wacc_v is not None else 12.0)

        stock_d = self._opt_num(a.get("nfm_stock_days"))
        pmr_d = self._opt_num(a.get("nfm_receivable_days"))
        pmp_d = self._opt_num(a.get("nfm_payable_days"))
        res_m = self._opt_num(a.get("treasury_reserve_months"))
        from app.domain.catalog.country_packs import get_country_pack

        c_pack = get_country_pack(self.country)
        yr_short = self._t("anos", "yrs", "ans")
        yr_long = self._t("anos", "years", "ans")
        rows = [
            (self._t("Inflação Anual", "Annual Inflation", "Inflation Annuelle"), pct_disp("inflation_rate", c_pack["inflation_ref_pct"]), self._t("Pressuposto macroeconómico", "Macroeconomic assumption", "Hypothèse macroéconomique"), ("inflation", pct_val("inflation_rate", c_pack["inflation_ref_pct"]))),
            (self._t("Taxa de Juro (Financiamento)", "Interest Rate (Financing)", "Taux d’Intérêt (Financement)"), pct_disp("interest_rate", c_pack["prime_rate_pct"]), self._t("Taxa contratual anual da dívida", "Contractual annual debt interest rate", "Taux d’intérêt contractuel annuel de la dette"), ("interest", pct_val("interest_rate", c_pack["prime_rate_pct"]))),
            (self._t(f"Taxa de {c_pack['corporate_tax_name_pt']}", c_pack["corporate_tax_name_en"], f"Taux : {translate_en_to_fr_report_text(c_pack['corporate_tax_name_en'])}"), pct_disp("tax_rate", c_pack["corporate_tax_rate_pct"]), f"{c_pack['tax_authority']} · " + self._t("Imposto sobre lucros tributáveis", "Tax on EBT", "Impôt sur le résultat imposable"), ("tax", pct_val("tax_rate", c_pack["corporate_tax_rate_pct"]))),
            (self._t("Taxa de Desconto (WACC)", "Discount Rate (WACC)", "Taux d’Actualisation (WACC)"), f"{wacc_eff:g}%", self._t("Custo médio ponderado de capital", "Weighted average cost of capital", "Coût moyen pondéré du capital"), ("wacc", wacc_eff / 100.0)),
            (self._t("Crescimento da Receita", "Revenue Growth", "Croissance du Chiffre d’Affaires"), pct_disp("revenue_growth_rate", 8.0), self._t("Taxa de crescimento anual das vendas", "Annual revenue growth rate", "Taux de croissance annuel des ventes"), ("rev_g", pct_val("revenue_growth_rate", 8.0))),
            (self._t("Crescimento do OPEX", "OPEX Growth", "Croissance de l’OPEX"), pct_disp("opex_growth_rate", 5.0), self._t("Taxa de crescimento anual dos custos", "Annual OPEX growth rate", "Taux de croissance annuel des coûts"), ("opex_g", pct_val("opex_growth_rate", 5.0))),
            (self._t("Peso da Dívida", "Debt Weight", "Poids de la Dette"), pct_disp("debt_ratio", 40.0), self._t("Estrutura de capital alvo", "Target capital structure", "Structure de capital cible"), ("debt_ratio", pct_val("debt_ratio", 40.0))),
            (self._t("Sistema de Amortização Bancária", "Debt Amortization System", "Système d’Amortissement Bancaire"), str(a.get("amortization_system") or "price").upper(), self._t("Sistema Price (prestações constantes) ou SAC", "Price or Constant Amortization (SAC)", "Système Price (annuités constantes) ou SAC"), None),
            (self._t("Prazo / Carência do Empréstimo", "Loan Term / Grace Period", "Durée / Différé du Prêt"), f"{int_disp('loan_term_years', self.horizon, yr_short)} / {int_disp('grace_period_years', 0, yr_short)}", self._t("Condições contratuais do financiamento", "Debt contract terms", "Conditions contractuelles du financement"), None),
            (self._t("Vida Útil / Valor Residual", "Useful Life / Salvage Value", "Durée de Vie / Valeur Résiduelle"), f"{int_disp('depreciation_years', 5, yr_short)} / {pct_disp('salvage_value_pct', 10.0)}", self._t("Depreciação linear sobre base depreciável", "Straight-line over depreciable basis", "Amortissement linéaire sur la base amortissable"), None),
            (self._t("Dias NFM (Stock / PMR / PMP)", "WC Days (Inv / AR / AP)", "Jours BFR (Stocks / Clients / Fourn.)"), f"{int(stock_d if stock_d is not None else 30)} / {int(pmr_d if pmr_d is not None else 15)} / {int(pmp_d if pmp_d is not None else 30)}", self._t("Parametrização de Fundo de Maneio", "Working capital cycle parameters", "Paramétrage du cycle de besoin en fonds de roulement"), None),
            (self._t("Reserva de Tesouraria", "Treasury Reserve", "Réserve de Trésorerie"), f"{(res_m if res_m is not None else 1.5):g} {self._t('meses OPEX', 'months OPEX', 'mois d’OPEX')}", self._t("Reserva mínima integrada na NFM₀", "Minimum cash reserve in initial WC", "Réserve minimale de trésorerie intégrée dans le BFR₀"), None),
            (self._t("Horizonte de Projecção", "Projection Horizon", "Horizon de Prévision"), f"{self.horizon} {yr_long}", self._t("Período de avaliação do projecto", "Project evaluation period", "Période d’évaluation du projet"), None),
            (self._t("Moeda / Sector / País", "Currency / Sector / Country", "Devise / Secteur / Pays"), f"{self.currency} · {self.sector} · {self.country}", self._t("Identificação do projecto", "Project metadata", "Métadonnées du projet"), None),
        ]
        assump_coords: dict[str, Any] = {"ws_title": ws.title}
        for label, value, source, num_meta in rows:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=value)
            ws.cell(row=row, column=3, value=source)
            d_cell = ws.cell(row=row, column=4, value=num_meta[1] if num_meta else "—")
            if num_meta:
                assump_coords[num_meta[0]] = row
                d_cell.number_format = "0.00%"
                d_cell.alignment = self._styles["right"]
            else:
                d_cell.alignment = self._styles["center"]
            self._style_body_row(ws, row, 4)
            row += 1
        self._assump_coords = assump_coords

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
                    f"Modèle Opérationnel Sectoriel ({spec.template_id} · {translate_en_to_fr_report_text(spec.label_en)})",
                ),
            ).font = self._styles["section"]
            row += 1
            for fspec in spec.operational_fields:
                raw_v = op_drivers.get(fspec.key)
                if raw_v is None:
                    continue
                fspec_unit = str(fspec.unit or "").replace("AOA", self.currency) if self.currency != "AOA" else fspec.unit
                ws.cell(row=row, column=1, value=self._t(fspec.label_pt, fspec.label_en, translate_en_to_fr_report_text(fspec.label_en)))
                ws.cell(row=row, column=2, value=f"{raw_v} {fspec_unit}")
                ws.cell(
                    row=row,
                    column=3,
                    value=self._t(spec.revenue_formula_pt, spec.revenue_formula_en, translate_en_to_fr_report_text(spec.revenue_formula_en)),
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
            ws.cell(row=row, column=1, value=self._t("KPIs ESPECÍFICOS DO SECTOR (MANUAL BANCÁVEL)", "SECTOR-SPECIFIC KPIs", "KPI SECTORIELS SPÉCIFIQUES (MANUEL BANCABLE)")).font = self._styles["section"]
            row += 1
            self._write_headers(ws, row, [self._t("KPI Sectorial", "Sector KPI", "KPI Sectoriel"), self._t("Valor Apurado", "Value", "Valeur"), self._t("Fórmula", "Formula", "Formule")])
            row += 1
            for sk in sec_kpis:
                val = sk.get("value")
                unit = str(sk.get("unit") or "")
                val_txt = f"{val:,.2f} {unit}".strip() if isinstance(val, (int, float)) else str(val or "—")
                ws.cell(
                    row=row,
                    column=1,
                    value=self._t(
                        sk.get("label_pt") or "",
                        sk.get("label_en") or "",
                        sk.get("label_fr") or translate_en_to_fr_report_text(sk.get("label_en") or ""),
                    ),
                )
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
            "Document généré automatiquement par la plateforme ViabilizA+ África. "
            "Confidentiel — usage interne et présentation aux investisseurs/banques.",
        )
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
        ws.cell(row=row, column=1, value=note).font = self._styles["muted"]

    # ── 12. Reconciliação ───────────────────────────────────────────────

    def _sheet_reconciliation(self, ws) -> None:
        self._set_widths(ws, {"A": 8, "B": 38, "C": 18, "D": 18, "E": 12, "F": 36, "G": 16})
        self._paint_header(ws, 7)
        row = self._sheet_title(
            ws,
            self._t("CONTROLOS DE RECONCILIAÇÃO E AUDITORIA (SSOT)", "RECONCILIATION & AUDIT CONTROLS (SSOT)", "CONTRÔLES DE RÉCONCILIATION ET D’AUDIT (SSOT)"),
            cols=7,
        )
        row = self._intro(
            ws,
            row,
            self._t(
                "Verifica automaticamente a coerência matemática e contabilística entre CAPEX, OPEX, CAPM/WACC, DRE, Fluxos de Caixa e Balanço.",
                "Automatically verifies mathematical and accounting consistency across CAPEX, OPEX, CAPM/WACC, P&L, Cash Flow and Balance Sheet.",
                "Vérifie automatiquement la cohérence mathématique et comptable entre CAPEX, OPEX, MEDAF/WACC, Compte de Résultat, Flux de Trésorerie et Bilan.",
            ),
            cols=7,
        )
        self._write_headers(
            ws,
            row,
            [
                "#",
                self._t("Controlo de Reconciliação", "Reconciliation Control", "Contrôle de Réconciliation"),
                self._t("Esperado", "Expected", "Attendu"),
                self._t("Obtido", "Actual", "Obtenu"),
                self._t("Status", "Status", "Statut"),
                self._t("Detalhe", "Detail", "Détail"),
                self._t("Fórmula Excel", "Excel Check", "Contrôle Excel"),
            ],
        )
        row += 1

        checks = (self.reconciliation or {}).get("checks") or []
        adv_checks = (self.reconciliation or {}).get("advisory_checks") or []
        if not checks and not adv_checks:
            ws.cell(row=row, column=1, value="—")
            ws.cell(
                row=row,
                column=2,
                value=self._t(
                    "Sem matriz de reconciliação armazenada (análise anterior à auditoria).",
                    "No stored reconciliation matrix (legacy analysis).",
                    "Aucune matrice de réconciliation enregistrée (analyse antérieure à l’audit).",
                ),
            )
            self._style_body_row(ws, row, 7)
            return

        def _write_rec_row(chk: dict, r_idx: int) -> None:
            passed = bool(chk.get("passed"))
            ws.cell(row=r_idx, column=1, value=chk.get("control_id")).alignment = self._styles["center"]
            ws.cell(row=r_idx, column=2, value=chk.get("name"))
            exp_raw = chk.get("expected", "")
            act_raw = chk.get("actual", "")
            exp_num = self._opt_num(exp_raw)
            act_num = self._opt_num(act_raw)
            if exp_num is not None and act_num is not None:
                c_exp = ws.cell(row=r_idx, column=3, value=round(exp_num, 2))
                c_exp.number_format = "#,##0.00"
                c_exp.alignment = self._styles["right"]
                c_act = ws.cell(row=r_idx, column=4, value=round(act_num, 2))
                c_act.number_format = "#,##0.00"
                c_act.alignment = self._styles["right"]
                tol = max(1.0, abs(exp_num) * 0.005)
                f_cell = ws.cell(row=r_idx, column=7, value=f'=IF(ABS(C{r_idx}-D{r_idx})<={tol:.2f},"PASS","FAIL")')
            else:
                ws.cell(row=r_idx, column=3, value=str(exp_raw))
                ws.cell(row=r_idx, column=4, value=str(act_raw))
                f_cell = ws.cell(row=r_idx, column=7, value="PASS" if passed else "ALERT")
            is_adv = chk.get("severity") == "advisory"
            st_val = ("OK" if passed else "ALERT") if is_adv else ("PASS" if passed else "FAIL")
            st_cell = ws.cell(row=r_idx, column=5, value=st_val)
            status_font = self._styles["ok"] if passed else Font(name="Calibri", size=10, bold=True, color=self.DANGER)
            ws.cell(row=r_idx, column=6, value=str(chk.get("detail", "")))
            self._style_body_row(ws, r_idx, 7)
            st_cell.font = status_font
            st_cell.alignment = self._styles["center"]
            f_cell.font = status_font
            f_cell.alignment = self._styles["center"]

        for chk in checks:
            _write_rec_row(chk, row)
            row += 1

        if adv_checks:
            row += 1
            ws.cell(
                row=row,
                column=1,
                value=self._t("AUDITORIA DE CALIBRAÇÃO & COERÊNCIA ECONÓMICA", "CALIBRATION & COHERENCE AUDIT", "AUDIT DE CALIBRAGE & COHÉRENCE ÉCONOMIQUE"),
            ).font = self._styles["section"]
            row += 1
            for chk in adv_checks:
                _write_rec_row(chk, row)
                row += 1

    def _append_expansion_to_viability(self, ws, row: int, exp: dict[str, Any]) -> int:
        """Bloco de Expansão Empresarial (Brownfield) dentro da folha Viabilidade (mantém 12 folhas SSoT)."""
        ws.cell(
            row=row,
            column=1,
            value=self._t(
                "AVALIAÇÃO INCREMENTAL DE EXPANSÃO EMPRESARIAL (BROWNFIELD)",
                "BROWNFIELD CORPORATE EXPANSION & INCREMENTAL VIABILITY",
                "ÉVALUATION INCRÉMENTALE D’EXTENSION D’ENTREPRISE (BROWNFIELD)",
            ),
        ).font = self._styles["section"]
        row += 1
        self._write_headers(
            ws,
            row,
            [
                self._t("Parâmetro Brownfield", "Brownfield Metric", "Indicateur Brownfield"),
                f"{self._t('Valor', 'Value', 'Valeur')} ({self.currency})",
                self._t("Unidade", "Unit", "Unité"),
                self._t("Critério UNIDO Módulo 6", "UNIDO Module 6 Note", "Critère ONUDI Module 6"),
            ],
        )
        row += 1
        for lbl, val, note in exp["summary_rows"]:
            ws.cell(row=row, column=1, value=lbl)
            c2 = ws.cell(row=row, column=2, value=float(val))
            c2.number_format = self._money_fmt()
            ws.cell(row=row, column=3, value=self.currency)
            ws.cell(row=row, column=4, value=note)
            self._style_body_row(ws, row, 4)
            row += 1
        if exp.get("incremental_npv") is not None:
            ws.cell(row=row, column=1, value=self._t("VAL / NPV Incremental (Standalone)", "Incremental NPV (Standalone)", "VAN Incrémentale (Standalone)"))
            c2 = ws.cell(row=row, column=2, value=float(exp["incremental_npv"]))
            c2.number_format = self._money_fmt()
            ws.cell(row=row, column=3, value=self.currency)
            ws.cell(row=row, column=4, value=self._t("Criação de valor acima do cenário base", "Net incremental value", "Création de valeur au-dessus du scénario de base"))
            self._style_body_row(ws, row, 4)
            row += 1
        if exp.get("incremental_irr") is not None:
            ws.cell(row=row, column=1, value=self._t("TIR / IRR Incremental", "Incremental IRR", "TRI Incrémental"))
            c2 = ws.cell(row=row, column=2, value=float(exp["incremental_irr"]) / 100.0)
            c2.number_format = self._pct_fmt()
            ws.cell(row=row, column=3, value="%")
            ws.cell(row=row, column=4, value=self._t("Rentabilidade sobre investimento adicional", "Return on expansion CAPEX", "Rentabilité sur l’investissement additionnel"))
            self._style_body_row(ws, row, 4)
            row += 1
        if exp.get("consolidated_min_dscr") is not None:
            ws.cell(row=row, column=1, value=self._t("DSCR Consolidado Mínimo (Dívida Antiga + Nova)", "Consolidated Min. DSCR (Existing + New)", "DSCR Consolidé Minimum (Dette Existante + Nouvelle)"))
            c2 = ws.cell(row=row, column=2, value=float(exp["consolidated_min_dscr"]))
            c2.number_format = "0.00"
            ws.cell(row=row, column=3, value="x")
            ws.cell(row=row, column=4, value=self._t("Cobertura conjunta", "Joint debt coverage", "Couverture conjointe de la dette"))
            self._style_body_row(ws, row, 4)
            row += 1

        hist = exp.get("historical_years") or []
        if hist:
            row += 1
            ws.cell(row=row, column=1, value=self._t("SÉRIE HISTÓRICA AUDITADA DA EMPRESA", "AUDITED HISTORICAL FINANCIAL SERIES", "SÉRIE HISTORIQUE AUDITÉE DE L’ENTREPRISE")).font = self._styles["section"]
            row += 1
            self._write_headers(
                ws,
                row,
                [
                    self._t("Exercício", "FY", "Exercice"),
                    self._t("Receitas", "Revenue", "Chiffre d’Affaires"),
                    "EBITDA",
                    self._t("Resultado Líquido", "Net Income", "Résultat Net"),
                    self._t("Activo Total", "Total Assets", "Total Actif"),
                    self._t("Dívida Total", "Total Debt", "Dette Totale"),
                ],
            )
            row += 1
            for hr in hist:
                ws.cell(row=row, column=1, value=str(hr.get("year") or "—"))
                for ci, fk in enumerate(("revenue", "ebitda", "net_income", "total_assets", "debt_total"), start=2):
                    cv = ws.cell(row=row, column=ci, value=float(hr.get(fk) or 0.0))
                    cv.number_format = self._money_fmt()
                self._style_body_row(ws, row, 6)
                row += 1
        return row + 1
