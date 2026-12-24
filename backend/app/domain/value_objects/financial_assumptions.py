from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class FinancialAssumptions:
    """Pressupostos financeiros para análise de viabilidade (Privado, Público & PPP)."""

    annual_revenue_year1: Decimal
    revenue_growth_rate: Decimal = Decimal("8")       # %
    opex_growth_rate: Decimal = Decimal("5")          # %
    tax_rate: Decimal = Decimal("25")                 # %
    inflation_rate: Decimal = Decimal("10")           # %
    discount_rate: Decimal = Decimal("12")            # %
    debt_ratio: Decimal = Decimal("40")               # % do investimento
    interest_rate: Decimal = Decimal("15")            # %
    equity_amount: Decimal | None = None
    depreciation_years: int = 5
    salvage_value_pct: Decimal = Decimal("10")        # % do CAPEX
    working_capital_pct: Decimal = Decimal("5")     # % da receita
    capex_total: Decimal | None = None
    opex_annual: Decimal | None = None
    amortization_system: str = "price"                # price | sac
    loan_term_years: int | None = None
    grace_period_years: int = 0
    balloon_pct: Decimal = Decimal("0")               # % bullet final (0..80)
    moratorium_type: str = "interest_only"            # interest_only | full_moratorium
    step_up_pct: Decimal = Decimal("0")               # % crescimento anual amort. SAC (0..25)
    nfm_stock_days: int = 30
    nfm_receivable_days: int = 15
    nfm_payable_days: int = 30
    treasury_reserve_months: float = 1.5
    operational_drivers: dict | None = None
    sector: str | None = None
    # P1 — Infraestrutura Plurianual, Governo & PPP
    construction_years: int = 0
    sustaining_capex_pct: Decimal = Decimal("0")      # % CAPEX/ano em operação
    is_public_ppp: bool = False
    vgf_grant_pct: Decimal = Decimal("0")             # % CAPEX financiada por subvenção pública VGF
    availability_payment_annual: Decimal = Decimal("0")
    economic_benefit_multiplier: Decimal = Decimal("1.35")
    # Tabela Legal de Reintegrações & Amortizações (DP 207/15 + SADC)
    use_legal_depreciation_table: bool = False
    legal_depreciation_series: list[float] | None = None
    # Valuation & Valor Terminal (Gordon Growth / Saída por Múltiplo / Residual)
    terminal_value_method: str = "salvage"            # salvage | gordon_growth | exit_multiple
    perpetuity_growth_rate: Decimal = Decimal("2.5")  # % g < WACC
    exit_ebitda_multiple: Decimal = Decimal("5.0")    # x EV/EBITDA
    # Sprint VIM-2: VIM-EXP (Brownfield IPPA Mód. 6), Dual-Currency (COMFAR III) & ECBA (IPPA Mód. 5)
    project_mode: str = "greenfield"                  # greenfield | expansion_modernization
    baseline_revenue_without_project: Decimal = Decimal("0")
    baseline_opex_without_project: Decimal = Decimal("0")
    baseline_revenue_growth_pct: Decimal = Decimal("0")
    existing_assets_value: Decimal = Decimal("0")
    existing_debt_balance: Decimal = Decimal("0")
    existing_debt_annual_service: Decimal = Decimal("0")
    existing_debt_remaining_years: int = 0
    existing_cash_balance: Decimal = Decimal("0")
    existing_working_capital: Decimal = Decimal("0")
    current_capacity_utilization_pct: Decimal = Decimal("0")
    expansion_downtime_months: int = 0
    asset_disposal_proceeds: Decimal = Decimal("0")
    retained_earnings_contribution: Decimal = Decimal("0")
    historical_financials: list[dict] = field(default_factory=list)
    fx_revenue_share_pct: Decimal = Decimal("0")      # % receita em moeda forte (USD/EUR)
    fx_capex_share_pct: Decimal = Decimal("50")       # % CAPEX importado em moeda forte
    fx_opex_share_pct: Decimal = Decimal("25")        # % OPEX importado em moeda forte
    fx_debt_share_pct: Decimal = Decimal("40")        # % dívida sénior em moeda forte
    exchange_rate_local_per_usd: Decimal = Decimal("915")
    country: str | None = None
    ecba_scf: Decimal | None = None                   # Standard Conversion Factor (SCF)
    ecba_swr: Decimal | None = None                   # Shadow Wage Rate (SWR)
    ecba_ser_premium_pct: Decimal | None = None       # Prémio cambial sombra (SER %)
    ecba_externalities_annual: Decimal = Decimal("0") # Externalidades líquidas anuais (+/-)
    # Taxonomia Multissetorial (Multi-Receita, OPEX Estruturado & Notas Regulatórias)
    revenue_streams: list[dict] = field(default_factory=list)
    opex_breakdown: list[dict] = field(default_factory=list)
    operational_notes: list[str] = field(default_factory=list)
    # P0 — Reporte de Prejuízos Fiscais, Ramp-Up Mensal Ano 1 & Cap Table
    tax_loss_carryforward_years: int = 5
    year1_ramp_months: int = 0
    year1_seasonality_weights: list[float] | None = None
    cap_table: list[dict] = field(default_factory=list)
    # VFTA Gate 0 — Opções explícitas sem constantes arbitrárias
    recover_working_capital_at_exit: bool = False
    dividend_payout_pct: Decimal | None = None

    def to_dict(self) -> dict:
        data = {
            "annual_revenue_year1": str(self.annual_revenue_year1),
            "revenue_growth_rate": str(self.revenue_growth_rate),
            "opex_growth_rate": str(self.opex_growth_rate),
            "tax_rate": str(self.tax_rate),
            "inflation_rate": str(self.inflation_rate),
            "discount_rate": str(self.discount_rate),
            "debt_ratio": str(self.debt_ratio),
            "interest_rate": str(self.interest_rate),
            "equity_amount": str(self.equity_amount) if self.equity_amount else None,
            "depreciation_years": self.depreciation_years,
            "salvage_value_pct": str(self.salvage_value_pct),
            "working_capital_pct": str(self.working_capital_pct),
            "capex_total": str(self.capex_total) if self.capex_total else None,
            "opex_annual": str(self.opex_annual) if self.opex_annual else None,
            "amortization_system": self.amortization_system,
            "loan_term_years": self.loan_term_years,
            "grace_period_years": self.grace_period_years,
            "nfm_stock_days": self.nfm_stock_days,
            "nfm_receivable_days": self.nfm_receivable_days,
            "nfm_payable_days": self.nfm_payable_days,
            "treasury_reserve_months": self.treasury_reserve_months,
            "construction_years": self.construction_years,
            "sustaining_capex_pct": str(self.sustaining_capex_pct),
            "is_public_ppp": self.is_public_ppp,
            "vgf_grant_pct": str(self.vgf_grant_pct),
            "availability_payment_annual": str(self.availability_payment_annual),
            "economic_benefit_multiplier": str(self.economic_benefit_multiplier),
            "use_legal_depreciation_table": self.use_legal_depreciation_table,
            "terminal_value_method": self.terminal_value_method,
            "recover_working_capital_at_exit": self.recover_working_capital_at_exit,
            "dividend_payout_pct": str(self.dividend_payout_pct) if self.dividend_payout_pct is not None else None,
            "perpetuity_growth_rate": str(self.perpetuity_growth_rate),
            "exit_ebitda_multiple": str(self.exit_ebitda_multiple),
            "project_mode": self.project_mode,
            "baseline_revenue_without_project": str(self.baseline_revenue_without_project),
            "baseline_opex_without_project": str(self.baseline_opex_without_project),
            "existing_assets_value": str(self.existing_assets_value),
            "existing_debt_balance": str(self.existing_debt_balance),
            "fx_revenue_share_pct": str(self.fx_revenue_share_pct),
            "fx_capex_share_pct": str(self.fx_capex_share_pct),
            "fx_opex_share_pct": str(self.fx_opex_share_pct),
            "fx_debt_share_pct": str(self.fx_debt_share_pct),
            "exchange_rate_local_per_usd": str(self.exchange_rate_local_per_usd),
            "ecba_externalities_annual": str(self.ecba_externalities_annual),
        }
        if self.country:
            data["country"] = self.country
        if self.ecba_scf is not None:
            data["ecba_scf"] = str(self.ecba_scf)
        if self.ecba_swr is not None:
            data["ecba_swr"] = str(self.ecba_swr)
        if self.ecba_ser_premium_pct is not None:
            data["ecba_ser_premium_pct"] = str(self.ecba_ser_premium_pct)
        if isinstance(self.legal_depreciation_series, list) and self.legal_depreciation_series:
            data["legal_depreciation_series"] = list(self.legal_depreciation_series)
        if isinstance(self.operational_drivers, dict) and self.operational_drivers:
            data["operational_drivers"] = dict(self.operational_drivers)
        if self.sector:
            data["sector"] = self.sector
        if isinstance(self.revenue_streams, list) and self.revenue_streams:
            data["revenue_streams"] = list(self.revenue_streams)
        if isinstance(self.opex_breakdown, list) and self.opex_breakdown:
            data["opex_breakdown"] = list(self.opex_breakdown)
        if isinstance(self.operational_notes, list) and self.operational_notes:
            data["operational_notes"] = list(self.operational_notes)
        if self.tax_loss_carryforward_years != 5:
            data["tax_loss_carryforward_years"] = int(self.tax_loss_carryforward_years)
        if self.year1_ramp_months > 0:
            data["year1_ramp_months"] = int(self.year1_ramp_months)
        if self.balloon_pct != Decimal("0"):
            data["balloon_pct"] = str(self.balloon_pct)
        if self.moratorium_type != "interest_only":
            data["moratorium_type"] = self.moratorium_type
        if self.step_up_pct != Decimal("0"):
            data["step_up_pct"] = str(self.step_up_pct)
        if isinstance(self.year1_seasonality_weights, list) and len(self.year1_seasonality_weights) == 12:
            data["year1_seasonality_weights"] = [float(x) for x in self.year1_seasonality_weights]
        if isinstance(self.cap_table, list) and self.cap_table:
            data["cap_table"] = list(self.cap_table)
        if self.baseline_revenue_growth_pct != Decimal("0"):
            data["baseline_revenue_growth_pct"] = str(self.baseline_revenue_growth_pct)
        if self.existing_debt_annual_service != Decimal("0"):
            data["existing_debt_annual_service"] = str(self.existing_debt_annual_service)
        if self.existing_debt_remaining_years > 0:
            data["existing_debt_remaining_years"] = int(self.existing_debt_remaining_years)
        if self.existing_cash_balance != Decimal("0"):
            data["existing_cash_balance"] = str(self.existing_cash_balance)
        if self.existing_working_capital != Decimal("0"):
            data["existing_working_capital"] = str(self.existing_working_capital)
        if self.current_capacity_utilization_pct != Decimal("0"):
            data["current_capacity_utilization_pct"] = str(self.current_capacity_utilization_pct)
        if self.expansion_downtime_months > 0:
            data["expansion_downtime_months"] = int(self.expansion_downtime_months)
        if self.asset_disposal_proceeds != Decimal("0"):
            data["asset_disposal_proceeds"] = str(self.asset_disposal_proceeds)
        if self.retained_earnings_contribution != Decimal("0"):
            data["retained_earnings_contribution"] = str(self.retained_earnings_contribution)
        if isinstance(self.historical_financials, list) and self.historical_financials:
            data["historical_financials"] = list(self.historical_financials)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "FinancialAssumptions":
        def dec(key: str, default: str = "0") -> Decimal:
            val = data.get(key)
            return Decimal(str(val)) if val is not None and val != "" else Decimal(default)

        def opt_int(key: str, default: int) -> int:
            raw = data.get(key)
            return int(raw) if raw not in (None, "") else default

        def opt_float(key: str, default: float) -> float:
            raw = data.get(key)
            return float(raw) if raw not in (None, "") else default

        def opt_bool(key: str, default: bool = False) -> bool:
            raw = data.get(key)
            if raw is None or raw == "":
                return default
            if isinstance(raw, bool):
                return raw
            return str(raw).strip().lower() in ("true", "1", "yes", "sim")

        eq = data.get("equity_amount")
        capex = data.get("capex_total")
        opex = data.get("opex_annual")
        lt = data.get("loan_term_years")
        raw_drivers = data.get("operational_drivers")
        op_drivers = dict(raw_drivers) if isinstance(raw_drivers, dict) and raw_drivers else None
        raw_sector = data.get("sector")
        raw_dep_series = data.get("legal_depreciation_series")
        dep_series = (
            [float(x) for x in raw_dep_series]
            if isinstance(raw_dep_series, list) and raw_dep_series
            else None
        )
        raw_seasonality = data.get("year1_seasonality_weights")
        seasonality_weights: list[float] | None = None
        if isinstance(raw_seasonality, list) and len(raw_seasonality) == 12:
            parsed_s = [max(0.0, float(x)) for x in raw_seasonality]
            if sum(parsed_s) > 0:
                seasonality_weights = parsed_s
        raw_mor = str(data.get("moratorium_type") or "interest_only").strip().lower()
        mor_type = "full_moratorium" if raw_mor == "full_moratorium" else "interest_only"
        raw_balloon = dec("balloon_pct", "0")
        raw_step_up = dec("step_up_pct", "0")
        return cls(
            annual_revenue_year1=dec("annual_revenue_year1"),
            revenue_growth_rate=dec("revenue_growth_rate", "8"),
            opex_growth_rate=dec("opex_growth_rate", "5"),
            tax_rate=dec("tax_rate", "25"),
            inflation_rate=dec("inflation_rate", "10"),
            discount_rate=dec("discount_rate", "12"),
            debt_ratio=dec("debt_ratio", "40"),
            interest_rate=dec("interest_rate", "15"),
            equity_amount=Decimal(str(eq)) if eq not in (None, "") else None,
            depreciation_years=opt_int("depreciation_years", 5),
            salvage_value_pct=dec("salvage_value_pct", "10"),
            working_capital_pct=dec("working_capital_pct", "5"),
            capex_total=Decimal(str(capex)) if capex not in (None, "") else None,
            opex_annual=Decimal(str(opex)) if opex not in (None, "") else None,
            amortization_system=str(data.get("amortization_system") or "price").lower(),
            loan_term_years=int(lt) if lt not in (None, "") else None,
            grace_period_years=opt_int("grace_period_years", 0),
            balloon_pct=max(Decimal("0"), min(Decimal("80"), raw_balloon)),
            moratorium_type=mor_type,
            step_up_pct=max(Decimal("0"), min(Decimal("25"), raw_step_up)),
            nfm_stock_days=opt_int("nfm_stock_days", 30),
            nfm_receivable_days=opt_int("nfm_receivable_days", 15),
            nfm_payable_days=opt_int("nfm_payable_days", 30),
            treasury_reserve_months=opt_float("treasury_reserve_months", 1.5),
            operational_drivers=op_drivers,
            sector=str(raw_sector) if raw_sector else None,
            construction_years=max(0, min(5, opt_int("construction_years", 0))),
            sustaining_capex_pct=dec("sustaining_capex_pct", "0"),
            is_public_ppp=opt_bool("is_public_ppp", False),
            vgf_grant_pct=dec("vgf_grant_pct", "0"),
            availability_payment_annual=dec("availability_payment_annual", "0"),
            economic_benefit_multiplier=dec("economic_benefit_multiplier", "1.35"),
            use_legal_depreciation_table=opt_bool("use_legal_depreciation_table", False),
            legal_depreciation_series=dep_series,
            terminal_value_method=str(data.get("terminal_value_method") or "salvage").strip().lower(),
            perpetuity_growth_rate=dec("perpetuity_growth_rate", "2.5"),
            exit_ebitda_multiple=dec("exit_ebitda_multiple", "5.0"),
            project_mode=str(data.get("project_mode") or "greenfield").strip().lower(),
            baseline_revenue_without_project=dec("baseline_revenue_without_project", "0"),
            baseline_opex_without_project=dec("baseline_opex_without_project", "0"),
            baseline_revenue_growth_pct=dec("baseline_revenue_growth_pct", "0"),
            existing_assets_value=dec("existing_assets_value", "0"),
            existing_debt_balance=dec("existing_debt_balance", "0"),
            existing_debt_annual_service=dec("existing_debt_annual_service", "0"),
            existing_debt_remaining_years=max(0, min(50, opt_int("existing_debt_remaining_years", 0))),
            existing_cash_balance=dec("existing_cash_balance", "0"),
            existing_working_capital=dec("existing_working_capital", "0"),
            current_capacity_utilization_pct=dec("current_capacity_utilization_pct", "0"),
            expansion_downtime_months=max(0, min(12, opt_int("expansion_downtime_months", 0))),
            asset_disposal_proceeds=dec("asset_disposal_proceeds", "0"),
            retained_earnings_contribution=dec("retained_earnings_contribution", "0"),
            historical_financials=list(data["historical_financials"]) if isinstance(data.get("historical_financials"), list) else [],
            fx_revenue_share_pct=dec("fx_revenue_share_pct", "0"),
            fx_capex_share_pct=dec("fx_capex_share_pct", "50"),
            fx_opex_share_pct=dec("fx_opex_share_pct", "25"),
            fx_debt_share_pct=dec("fx_debt_share_pct", "40"),
            exchange_rate_local_per_usd=dec("exchange_rate_local_per_usd", "915"),
            country=str(data.get("country")).upper() if data.get("country") else None,
            ecba_scf=Decimal(str(data["ecba_scf"])) if data.get("ecba_scf") not in (None, "") else None,
            ecba_swr=Decimal(str(data["ecba_swr"])) if data.get("ecba_swr") not in (None, "") else None,
            ecba_ser_premium_pct=(
                Decimal(str(data["ecba_ser_premium_pct"]))
                if data.get("ecba_ser_premium_pct") not in (None, "")
                else None
            ),
            ecba_externalities_annual=dec("ecba_externalities_annual", "0"),
            revenue_streams=list(data["revenue_streams"]) if isinstance(data.get("revenue_streams"), list) else [],
            opex_breakdown=list(data["opex_breakdown"]) if isinstance(data.get("opex_breakdown"), list) else [],
            operational_notes=[str(x) for x in data["operational_notes"]] if isinstance(data.get("operational_notes"), list) else [],
            tax_loss_carryforward_years=max(0, min(20, opt_int("tax_loss_carryforward_years", 5))),
            year1_ramp_months=max(0, min(12, opt_int("year1_ramp_months", 0))),
            year1_seasonality_weights=seasonality_weights,
            cap_table=list(data["cap_table"]) if isinstance(data.get("cap_table"), list) else [],
            recover_working_capital_at_exit=opt_bool("recover_working_capital_at_exit", False),
            dividend_payout_pct=(
                Decimal(str(data["dividend_payout_pct"]))
                if data.get("dividend_payout_pct") not in (None, "")
                else None
            ),
        )


@dataclass
class CashFlowProjection:
    """Projeção anual de fluxos de caixa, serviço da dívida e balanço PGC."""

    years: list[int] = field(default_factory=list)
    revenue: list[float] = field(default_factory=list)
    opex: list[float] = field(default_factory=list)
    ebitda: list[float] = field(default_factory=list)
    depreciation: list[float] = field(default_factory=list)
    ebit: list[float] = field(default_factory=list)
    interest: list[float] = field(default_factory=list)
    ebt: list[float] = field(default_factory=list)
    tax: list[float] = field(default_factory=list)
    net_income: list[float] = field(default_factory=list)
    free_cash_flow: list[float] = field(default_factory=list)       # FCFF (Unlevered Projeto)
    cumulative_fcf: list[float] = field(default_factory=list)       # FCFF Acumulado
    fcfe: list[float] = field(default_factory=list)                 # Fluxo do Acionista
    cfads: list[float] = field(default_factory=list)                # Cash Flow Available for Debt Service
    debt_principal: list[float] = field(default_factory=list)       # Amortização anual de capital
    debt_service: list[float] = field(default_factory=list)         # Capital + Juros
    debt_balance: list[float] = field(default_factory=list)         # Saldo devedor final do período
    dscr_annual: list[float | None] = field(default_factory=list)   # Rácio CFADS / Serviço da Dívida
    working_capital: list[float] = field(default_factory=list)      # NFM anual
    delta_working_capital: list[float] = field(default_factory=list)
    closing_cash: list[float] = field(default_factory=list)         # Saldo acumulado de tesouraria (líquido de descoberto)
    balance_sheet: list[dict] = field(default_factory=list)         # Balanço Previsional PGC (Ano 0..N)
    sustaining_capex: list[float] = field(default_factory=list)     # CAPEX de manutenção/substituição anual
    capex_initial: float = 0.0
    nfm_initial: float = 0.0
    global_investment_i0: float = 0.0
    salvage_terminal: float = 0.0
    wc_recovery_terminal: float = 0.0
    salvage_terminal_equity: float = 0.0
    vgf_grant_amount: float = 0.0
    construction_years: int = 0
    unlevered_tax: list[float] = field(default_factory=list)
    tax_loss_carryforward: list[float] = field(default_factory=list)
    revenue_by_stream: list[dict] = field(default_factory=list)
    opex_by_group: list[dict] = field(default_factory=list)
    monthly_year1: list[dict] = field(default_factory=list)
    expansion_summary: dict | None = None
    dual_currency_summary: dict | None = None
    ecba_summary: dict | None = None

    def to_dict(self) -> dict:
        out = {
            "years": self.years,
            "revenue": self.revenue,
            "opex": self.opex,
            "ebitda": self.ebitda,
            "depreciation": self.depreciation,
            "ebit": self.ebit,
            "interest": self.interest,
            "ebt": self.ebt,
            "tax": self.tax,
            "net_income": self.net_income,
            "free_cash_flow": self.free_cash_flow,
            "cumulative_fcf": self.cumulative_fcf,
            "fcfe": self.fcfe,
            "cfads": self.cfads,
            "debt_principal": self.debt_principal,
            "debt_service": self.debt_service,
            "debt_balance": self.debt_balance,
            "dscr_annual": self.dscr_annual,
            "working_capital": self.working_capital,
            "delta_working_capital": self.delta_working_capital,
            "closing_cash": self.closing_cash,
            "balance_sheet": self.balance_sheet,
            "sustaining_capex": self.sustaining_capex,
            "capex_initial": self.capex_initial,
            "nfm_initial": self.nfm_initial,
            "global_investment_i0": self.global_investment_i0,
            "salvage_terminal": self.salvage_terminal,
            "wc_recovery_terminal": self.wc_recovery_terminal,
            "salvage_terminal_equity": self.salvage_terminal_equity,
            "vgf_grant_amount": self.vgf_grant_amount,
            "construction_years": self.construction_years,
        }
        if self.unlevered_tax:
            out["unlevered_tax"] = self.unlevered_tax
        if self.tax_loss_carryforward:
            out["tax_loss_carryforward"] = self.tax_loss_carryforward
        if self.revenue_by_stream:
            out["revenue_by_stream"] = self.revenue_by_stream
        if self.opex_by_group:
            out["opex_by_group"] = self.opex_by_group
        if self.monthly_year1:
            out["monthly_year1"] = self.monthly_year1
        if self.expansion_summary is not None:
            out["expansion_summary"] = self.expansion_summary
        if self.dual_currency_summary is not None:
            out["dual_currency_summary"] = self.dual_currency_summary
        if self.ecba_summary is not None:
            out["ecba_summary"] = self.ecba_summary
        return out
