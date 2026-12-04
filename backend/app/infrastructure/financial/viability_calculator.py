from dataclasses import replace
from decimal import Decimal

from app.application.interfaces.financial_calculator import (
    FinancialAnalysisResult,
    IFinancialCalculator,
    IndicatorResult,
)
from app.domain.value_objects.financial_assumptions import CashFlowProjection, FinancialAssumptions
from app.infrastructure.financial import financial_math as fm


class ViabilityCalculator(IFinancialCalculator):
    """Motor de cálculo financeiro V2.0 (Single Source of Truth, FCFF/FCFE, Price/SAC, Balanço PGC)."""

    def build_cash_flows(
        self, assumptions: FinancialAssumptions, horizon_years: int, initial_investment: float
    ) -> CashFlowProjection:
        rev_g = float(assumptions.revenue_growth_rate) / 100
        opex_g = float(assumptions.opex_growth_rate) / 100
        tax = float(assumptions.tax_rate) / 100
        int_rate = float(assumptions.interest_rate) / 100
        debt_pct = float(assumptions.debt_ratio) / 100
        dep_years = max(assumptions.depreciation_years, 1)
        salvage_pct = max(0.0, float(assumptions.salvage_value_pct)) / 100.0
        wc_pct = float(assumptions.working_capital_pct) / 100

        base_revenue = float(assumptions.annual_revenue_year1)
        base_opex = float(assumptions.opex_annual) if assumptions.opex_annual is not None else base_revenue * 0.4

        stock_days = max(0, int(getattr(assumptions, "nfm_stock_days", 30)))
        rec_days = max(0, int(getattr(assumptions, "nfm_receivable_days", 15)))
        pay_days = max(0, int(getattr(assumptions, "nfm_payable_days", 30)))
        reserve_months = max(0.0, float(getattr(assumptions, "treasury_reserve_months", 1.5)))

        inv_1 = base_opex * (stock_days / 365.0)
        rec_1 = base_revenue * (rec_days / 365.0)
        pay_1 = base_opex * (pay_days / 365.0)
        nfm_days_base = max(0.0, inv_1 + rec_1 - pay_1) + base_opex * (reserve_months / 12.0)
        nfm_pct_base = base_revenue * wc_pct
        nfm_initial = round(max(nfm_pct_base, nfm_days_base), 2)

        capex_total = round(float(initial_investment), 2)
        global_i0 = round(capex_total + nfm_initial, 2)

        explicit_eq = getattr(assumptions, "equity_amount", None)
        if explicit_eq is not None and float(explicit_eq) > 0:
            equity_capital = round(min(float(explicit_eq), global_i0), 2)
            debt = round(max(0.0, global_i0 - equity_capital), 2)
        else:
            debt = round(global_i0 * debt_pct, 2)
            equity_capital = round(global_i0 - debt, 2)

        loan_term = max(1, int(getattr(assumptions, "loan_term_years", None) or horizon_years))
        amort_system = getattr(assumptions, "amortization_system", "price") or "price"
        constr_yrs = max(0, min(5, min(max(0, horizon_years - 1), int(getattr(assumptions, "construction_years", 0) or 0))))
        grace_years = max(int(getattr(assumptions, "grace_period_years", 0) or 0), constr_yrs)
        sust_pct = max(0.0, min(25.0, float(getattr(assumptions, "sustaining_capex_pct", 0) or 0))) / 100.0
        vgf_pct = max(0.0, min(100.0, float(getattr(assumptions, "vgf_grant_pct", 0) or 0))) / 100.0
        avail_pay = max(0.0, float(getattr(assumptions, "availability_payment_annual", 0) or 0))

        amort_schedule = fm.build_amortization_schedule(
            debt,
            int_rate,
            loan_term,
            system=amort_system,
            grace_years=grace_years,
        )

        salvage_target = round(capex_total * salvage_pct, 2)
        depreciable_base = max(0.0, round(capex_total - salvage_target, 2))
        annual_dep = round(depreciable_base / dep_years, 2)

        cf = CashFlowProjection()
        cf.years = list(range(horizon_years + 1))
        cf.capex_initial = capex_total
        cf.nfm_initial = nfm_initial
        cf.global_investment_i0 = global_i0
        cf.vgf_grant_amount = round(capex_total * vgf_pct, 2)
        cf.construction_years = constr_yrs

        # Ano 0 (Investimento Global I0 = CAPEX + NFM0)
        inv_0 = min(nfm_initial, round(inv_1, 2))
        cash_0 = round(nfm_initial - inv_0, 2)
        net_trade_wc_prev = inv_0

        cf.revenue.append(0.0)
        cf.opex.append(0.0)
        cf.ebitda.append(0.0)
        cf.depreciation.append(0.0)
        cf.ebit.append(0.0)
        cf.interest.append(0.0)
        cf.ebt.append(0.0)
        cf.tax.append(0.0)
        cf.net_income.append(0.0)
        cf.working_capital.append(nfm_initial)
        cf.delta_working_capital.append(nfm_initial)
        cf.closing_cash.append(cash_0)
        cf.free_cash_flow.append(-global_i0)  # FCFF Ano 0 = -I0
        cf.fcfe.append(-equity_capital)
        cf.cfads.append(0.0)
        cf.debt_principal.append(0.0)
        cf.debt_service.append(0.0)
        cf.debt_balance.append(debt)
        cf.dscr_annual.append(None)
        cf.sustaining_capex.append(0.0)

        cumulative = -global_i0
        cf.cumulative_fcf.append(cumulative)

        # Balanço Ano 0
        assets_0 = round(capex_total + inv_0 + cash_0, 2)
        eq_liab_0 = round(equity_capital + debt, 2)
        cf.balance_sheet.append(
            {
                "year": 0,
                "non_current_gross": capex_total,
                "accumulated_depreciation": 0.0,
                "non_current_net": capex_total,
                "inventory": inv_0,
                "receivables": 0.0,
                "cash": cash_0,
                "current_assets": round(inv_0 + cash_0, 2),
                "total_assets": assets_0,
                "share_capital": equity_capital,
                "retained_earnings": 0.0,
                "net_income_yr": 0.0,
                "total_equity": equity_capital,
                "debt_long_term": debt,
                "payables": 0.0,
                "bank_overdraft": 0.0,
                "current_liabilities": 0.0,
                "total_equity_and_liabilities": eq_liab_0,
                "balance_diff": round(assets_0 - eq_liab_0, 2),
            }
        )

        cum_dep = 0.0
        gross_fixed_t = capex_total
        cash_ledger = cash_0
        retained_prior = 0.0
        prev_debt = debt

        for year in range(1, horizon_years + 1):
            if year <= constr_yrs:
                revenue = 0.0
                opex = 0.0
                depreciation = 0.0
                sust_capex_t = 0.0
            else:
                op_yr = year - constr_yrs
                revenue = round(base_revenue * ((1 + rev_g) ** (op_yr - 1)) + avail_pay, 2)
                opex = round(base_opex * ((1 + opex_g) ** (op_yr - 1)), 2)
                legal_series = getattr(assumptions, "legal_depreciation_series", None)
                if getattr(assumptions, "use_legal_depreciation_table", False) and isinstance(legal_series, list) and year < len(legal_series):
                    depreciation = round(min(max(0.0, float(legal_series[year])), max(0.0, gross_fixed_t - cum_dep)), 2)
                elif op_yr < dep_years:
                    depreciation = round(min(annual_dep, max(0.0, depreciable_base - cum_dep)), 2)
                elif op_yr == dep_years:
                    depreciation = round(max(0.0, depreciable_base - cum_dep), 2)
                else:
                    depreciation = 0.0
                sust_capex_t = round(capex_total * sust_pct, 2)

            ebitda = round(revenue - opex, 2)
            ebit = round(ebitda - depreciation, 2)

            if year <= len(amort_schedule):
                sched = amort_schedule[year - 1]
                interest = sched["interest"]
                principal_pay = sched["principal"]
                closing_debt = sched["closing_balance"]
            else:
                interest = 0.0
                principal_pay = 0.0
                closing_debt = prev_debt

            prev_debt = closing_debt

            ebt = round(ebit - interest, 2)
            tax_amt = round(max(0.0, ebt * tax), 2)
            net_income = round(ebt - tax_amt, 2)

            # Taxa efectiva unlevered para FCFF
            unlevered_tax = round(max(0.0, ebit * tax), 2)

            inv_t = round(opex * (stock_days / 365.0), 2)
            rec_t = round(revenue * (rec_days / 365.0), 2)
            pay_t = round(opex * (pay_days / 365.0), 2)
            net_trade_wc_t = round(inv_t + rec_t - pay_t, 2)
            delta_wc = round(net_trade_wc_t - net_trade_wc_prev, 2)
            net_trade_wc_prev = net_trade_wc_t

            # Acumulação contabilística de CAPEX de manutenção, depreciação e valor terminal no Ano N
            gross_fixed_t = round(gross_fixed_t + sust_capex_t, 2)
            cum_dep = round(cum_dep + depreciation, 2)
            non_current_net_t = round(max(0.0, gross_fixed_t - cum_dep), 2)
            if year == horizon_years:
                tv_method = str(getattr(assumptions, "terminal_value_method", "salvage") or "salvage").lower()
                if tv_method == "gordon_growth":
                    pre_tv_fcff = ebit - unlevered_tax + depreciation - delta_wc - sust_capex_t
                    g_rate = float(getattr(assumptions, "perpetuity_growth_rate", 2.5) or 2.5) / 100.0
                    w_rate = float(assumptions.discount_rate) / 100.0
                    tv_gordon = fm.gordon_terminal_value(pre_tv_fcff, w_rate, g_rate)
                    terminal_salvage = round(max(non_current_net_t, tv_gordon), 2)
                elif tv_method == "exit_multiple":
                    exit_mult = max(0.5, float(getattr(assumptions, "exit_ebitda_multiple", 5.0) or 5.0))
                    terminal_salvage = round(max(non_current_net_t, ebitda * exit_mult), 2)
                else:
                    terminal_salvage = non_current_net_t
                cf.salvage_terminal = terminal_salvage
            else:
                terminal_salvage = 0.0

            # FCFF (Fluxo Livre do Projecto, antes do serviço da dívida)
            fcff_t = round(ebit - unlevered_tax + depreciation - delta_wc - sust_capex_t + terminal_salvage, 2)

            # FCFE operacional (tesouraria) e FCFE de avaliação (inclui residual no Ano N)
            fcfe_op_t = round(net_income + depreciation - delta_wc - sust_capex_t - principal_pay, 2)
            fcfe_t = round(fcfe_op_t + terminal_salvage, 2)

            # CFADS (Fase 1.3): EBITDA - Imposto_Industrial - ΔNFM - CAPEX manutenção
            cfads_t = round(ebitda - tax_amt - delta_wc - sust_capex_t, 2)
            debt_service_t = round(principal_pay + interest, 2)
            dscr_t = round(cfads_t / debt_service_t, 4) if debt_service_t > 0 else None

            cash_ledger = round(cash_ledger + fcfe_op_t, 2)
            cash_asset_t = round(max(0.0, cash_ledger), 2)
            overdraft_t = round(max(0.0, -cash_ledger), 2)

            cf.revenue.append(revenue)
            cf.opex.append(opex)
            cf.ebitda.append(ebitda)
            cf.depreciation.append(depreciation)
            cf.ebit.append(ebit)
            cf.interest.append(interest)
            cf.ebt.append(ebt)
            cf.tax.append(tax_amt)
            cf.net_income.append(net_income)
            cf.working_capital.append(net_trade_wc_t)
            cf.delta_working_capital.append(delta_wc)
            cf.closing_cash.append(cash_ledger)
            cf.free_cash_flow.append(fcff_t)
            cf.fcfe.append(fcfe_t)
            cf.cfads.append(cfads_t)
            cf.debt_principal.append(principal_pay)
            cf.debt_service.append(debt_service_t)
            cf.debt_balance.append(closing_debt)
            cf.dscr_annual.append(dscr_t)
            cf.sustaining_capex.append(sust_capex_t)

            cumulative = round(cumulative + fcff_t, 2)
            cf.cumulative_fcf.append(cumulative)

            # Balanço Previsional PGC (equação patrimonial exacta)
            current_assets_t = round(inv_t + rec_t + cash_asset_t, 2)
            total_assets_t = round(non_current_net_t + current_assets_t, 2)

            total_equity_t = round(equity_capital + retained_prior + net_income, 2)
            current_liab_t = round(pay_t + overdraft_t, 2)
            total_eq_liab_t = round(total_equity_t + closing_debt + current_liab_t, 2)

            cf.balance_sheet.append(
                {
                    "year": year,
                    "non_current_gross": gross_fixed_t,
                    "accumulated_depreciation": cum_dep,
                    "non_current_net": non_current_net_t,
                    "inventory": inv_t,
                    "receivables": rec_t,
                    "cash": cash_asset_t,
                    "current_assets": current_assets_t,
                    "total_assets": total_assets_t,
                    "share_capital": equity_capital,
                    "retained_earnings": round(retained_prior, 2),
                    "net_income_yr": net_income,
                    "total_equity": total_equity_t,
                    "debt_long_term": closing_debt,
                    "payables": pay_t,
                    "bank_overdraft": overdraft_t,
                    "current_liabilities": current_liab_t,
                    "total_equity_and_liabilities": total_eq_liab_t,
                    "balance_diff": round(total_assets_t - total_eq_liab_t, 2),
                }
            )
            retained_prior = round(retained_prior + net_income, 2)

        return cf

    def calculate_indicators(
        self,
        assumptions: FinancialAssumptions,
        cash_flows: CashFlowProjection,
        initial_investment: float,
        horizon_years: int,
        currency: str = "AOA",
    ) -> FinancialAnalysisResult:
        ccy = (currency or "AOA").strip().upper() or "AOA"
        rate = float(assumptions.discount_rate) / 100
        tax_rate_f = float(assumptions.tax_rate) / 100
        fcff = cash_flows.free_cash_flow
        fcfe = cash_flows.fcfe or []
        i0 = cash_flows.global_investment_i0 or (abs(fcff[0]) if fcff else initial_investment)
        total_revenue = sum(cash_flows.revenue[1:])
        total_opex = sum(cash_flows.opex[1:])
        total_ebitda = sum(cash_flows.ebitda[1:])
        total_net_income = sum(cash_flows.net_income[1:])
        total_dep = sum(cash_flows.depreciation[1:])
        total_interest = sum(cash_flows.interest[1:])
        total_nopat = sum(eb - max(0.0, eb * tax_rate_f) for eb in cash_flows.ebit[1:])

        bs0 = cash_flows.balance_sheet[0] if cash_flows.balance_sheet else {}
        if bs0 and ("share_capital" in bs0 or "debt_long_term" in bs0):
            equity = float(bs0.get("share_capital", 0.0))
            debt = float(bs0.get("debt_long_term", 0.0))
        else:
            explicit_eq = getattr(assumptions, "equity_amount", None)
            if explicit_eq is not None and float(explicit_eq) > 0:
                equity = round(min(float(explicit_eq), i0), 2)
                debt = round(max(0.0, i0 - equity), 2)
            else:
                debt = round(i0 * float(assumptions.debt_ratio) / 100, 2)
                equity = round(i0 - debt, 2)
        eff_debt_ratio = fm.safe_div(debt, i0) * 100.0 if i0 > 0 else float(assumptions.debt_ratio)

        last_revenue = cash_flows.revenue[-1] if len(cash_flows.revenue) > 1 else 0.0
        last_ebitda = cash_flows.ebitda[-1] if len(cash_flows.ebitda) > 1 else 0.0

        vpl = fm.npv(rate, fcff)
        tir = fm.irr(fcff)
        mirr_val = fm.mirr(fcff, rate, rate)
        payback = fm.payback_period(fcff)
        dpayback = fm.discounted_payback(rate, fcff)
        pi = fm.profitability_index(rate, fcff)

        vpl_equity = fm.npv(rate, fcfe) if fcfe else None
        tir_equity = fm.irr(fcfe) if fcfe else None

        # Coerência matemática absoluta Fase 2.2
        if vpl < 0 and tir is not None and tir > float(assumptions.discount_rate):
            tir = None

        roi = fm.safe_div(total_net_income, i0) * 100
        roe = fm.safe_div(total_net_income, equity) * 100
        avg_assets = (
            sum(float(b.get("total_assets", 0.0)) for b in cash_flows.balance_sheet) / len(cash_flows.balance_sheet)
            if cash_flows.balance_sheet
            else i0
        )
        avg_annual_net_income = (total_net_income / horizon_years) if horizon_years else 0.0
        roa = fm.safe_div(avg_annual_net_income, avg_assets) * 100
        roic = fm.safe_div(total_nopat, i0) * 100
        ebitda_margin = fm.safe_div(total_ebitda, total_revenue) * 100
        net_margin = fm.safe_div(total_net_income, total_revenue) * 100
        gross_margin = fm.safe_div(total_revenue - total_opex, total_revenue) * 100
        opex_ratio = fm.safe_div(total_opex, total_revenue) * 100

        # DSCR real por ano (em projectos com fase EPC de construção, avalia-se a solvabilidade operacional)
        op_start = 1 + int(getattr(cash_flows, "construction_years", 0) or 0)
        dscr_values = [d for d in cash_flows.dscr_annual[op_start:] if d is not None]
        if not dscr_values:
            dscr_values = [d for d in cash_flows.dscr_annual[1:] if d is not None]
        dscr_min = min(dscr_values) if dscr_values else None
        dscr_avg = (sum(dscr_values) / len(dscr_values)) if dscr_values else None

        # Liquidez real do Balanço Previsional (sem constantes falsas se passivo corrente == 0)
        bs_last = cash_flows.balance_sheet[-1] if len(cash_flows.balance_sheet) > 1 else {}
        curr_assets = float(bs_last.get("current_assets", 0.0))
        curr_liab = float(bs_last.get("current_liabilities", 0.0))
        inv_last = float(bs_last.get("inventory", 0.0))
        cash_last = float(bs_last.get("cash", 0.0))
        current_ratio = round(curr_assets / curr_liab, 4) if curr_liab > 0 else None
        quick_ratio = round((curr_assets - inv_last) / curr_liab, 4) if curr_liab > 0 else None
        cash_ratio = round(cash_last / curr_liab, 4) if curr_liab > 0 else None

        # Break-even real em % da receita média
        avg_rev = total_revenue / horizon_years if horizon_years else 0.0
        break_even_rev = (total_opex + total_dep) / horizon_years if horizon_years else 0.0
        breakeven_pct = min(200.0, fm.safe_div(break_even_rev, avg_rev, default=100.0) * 100.0) if avg_rev > 0 else 100.0

        # Sensibilidade real (-10% Receita)
        shocked = replace(
            assumptions,
            annual_revenue_year1=assumptions.annual_revenue_year1 * Decimal("0.9")
            if hasattr(assumptions.annual_revenue_year1, "__mul__")
            else float(assumptions.annual_revenue_year1) * 0.9,
        )
        shocked_cf = self.build_cash_flows(shocked, horizon_years, initial_investment)
        sens_rev_minus_10 = fm.npv(rate, shocked_cf.free_cash_flow) - vpl

        indicators: list[IndicatorResult] = []

        def add(key, label, value, unit, category):
            indicators.append(
                IndicatorResult(
                    key,
                    label,
                    round(value, 4) if value is not None else None,
                    unit,
                    category,
                )
            )

        # Viabilidade (10)
        add("vpl", "VPL (Valor Presente Líquido)", vpl, ccy, "viabilidade")
        add("tir", "TIR (Taxa Interna de Retorno)", tir, "%", "viabilidade")
        add("mirr", "TIR Modificada (MIRR)", mirr_val, "%", "viabilidade")
        add("pi", "Índice de Rentabilidade (IL/PI)", pi, "x", "viabilidade")
        add("payback_simple", "Payback Simples", payback, "anos", "viabilidade")
        add("payback_discounted", "Payback Descontado", dpayback, "anos", "viabilidade")
        add("npv_investment_ratio", "VPL / Investimento (I0)", fm.safe_div(vpl, i0) * 100, "%", "viabilidade")
        add("break_even_revenue", "Receita Break-Even Anual", break_even_rev, ccy, "viabilidade")
        add("margin_of_safety", "Margem de Segurança", fm.safe_div(last_revenue - break_even_rev, last_revenue) * 100 if last_revenue else 0, "%", "viabilidade")
        add("viability_score", "Score de Viabilidade", min(100.0, max(0.0, (tir or 0.0) * 2.0 + (15.0 if vpl > 0 else 0.0))), "pontos", "viabilidade")

        # Rentabilidade (12)
        add("roi", "ROI (Retorno sobre Investimento)", roi, "%", "rentabilidade")
        add("roe", "ROE (Retorno sobre Capital Próprio)", roe, "%", "rentabilidade")
        add("roa", "ROA (Retorno sobre Activos)", roa, "%", "rentabilidade")
        add("roic", "ROIC (Retorno sobre Capital Investido)", roic, "%", "rentabilidade")
        add("ebitda", "EBITDA Total", total_ebitda, ccy, "rentabilidade")
        add("ebitda_margin", "Margem EBITDA", ebitda_margin, "%", "rentabilidade")
        add("ebitda_margin_year_n", "Margem EBITDA (Ano N)", fm.safe_div(last_ebitda, last_revenue) * 100 if last_revenue else 0, "%", "rentabilidade")
        add("net_margin", "Margem Líquida", net_margin, "%", "rentabilidade")
        add("gross_margin", "Margem Bruta", gross_margin, "%", "rentabilidade")
        add("operating_margin", "Margem Operacional", fm.safe_div(total_ebitda - total_dep, total_revenue) * 100, "%", "rentabilidade")
        add("net_income_total", "Lucro Líquido Total", total_net_income, ccy, "rentabilidade")
        add("avg_annual_profit", "Lucro Médio Anual", total_net_income / horizon_years if horizon_years else 0, ccy, "rentabilidade")

        # Liquidez e estrutura (8) — Derivados do Balanço Previsional PGC
        add("current_ratio", "Rácio de Liquidez Corrente", current_ratio, "x", "liquidez")
        add("quick_ratio", "Rácio de Liquidez Seca", quick_ratio, "x", "liquidez")
        add("cash_ratio", "Rácio de Caixa", cash_ratio, "x", "liquidez")
        add("working_capital", "NFM Final", cash_flows.working_capital[-1] if cash_flows.working_capital else 0.0, ccy, "liquidez")
        add("debt_ratio", "Rácio de Endividamento", eff_debt_ratio, "%", "liquidez")
        add("equity_ratio", "Rácio de Capital Próprio", 100.0 - eff_debt_ratio, "%", "liquidez")
        add("debt_to_equity", "Dívida / Capital Próprio", fm.safe_div(debt, equity), "x", "liquidez")
        add("interest_coverage", "Cobertura de Juros", fm.safe_div(total_ebitda, total_interest) if total_interest else None, "x", "liquidez")

        # Eficiência (8)
        add("asset_turnover", "Rotação de Activos", fm.safe_div(total_revenue, i0), "x", "eficiencia")
        add("revenue_per_investment", "Receita por Unidade de Investimento", fm.safe_div(total_revenue, i0), "x", "eficiencia")
        add("opex_efficiency", "Eficiência OPEX", fm.safe_div(total_revenue, total_opex), "x", "eficiencia")
        add("capex_intensity", "Intensidade de CAPEX", fm.safe_div(initial_investment, total_revenue) * 100, "%", "eficiencia")
        add("revenue_growth_cagr", "CAGR Receita", float(assumptions.revenue_growth_rate), "%", "eficiencia")
        add("opex_ratio", "Rácio OPEX/Receita", opex_ratio, "%", "eficiencia")
        add("depreciation_ratio", "Rácio Depreciação/Receita", fm.safe_div(total_dep, total_revenue) * 100, "%", "eficiencia")
        add("tax_burden", "Carga Fiscal Efectiva", fm.safe_div(sum(cash_flows.tax[1:]), sum(cash_flows.ebt[1:])) * 100 if sum(cash_flows.ebt[1:]) > 0 else 0, "%", "eficiencia")

        # Fluxo de caixa (10)
        add("fcf_total", "Fluxo de Caixa Livre Total (FCFF)", sum(fcff[1:]), ccy, "fluxo_caixa")
        add("fcf_avg", "FCFF Médio Anual", sum(fcff[1:]) / horizon_years if horizon_years else 0, ccy, "fluxo_caixa")
        add("fcf_year_n", "FCFF Ano N", fcff[-1] if fcff else 0, ccy, "fluxo_caixa")
        add("operating_cash_flow", "Fluxo Operacional (CFADS Total)", sum(cash_flows.cfads[1:]), ccy, "fluxo_caixa")
        add("capex_total", "CAPEX Total", initial_investment, ccy, "fluxo_caixa")
        add("opex_annual_avg", "OPEX Médio Anual", total_opex / horizon_years if horizon_years else 0, ccy, "fluxo_caixa")
        add("revenue_annual_avg", "Receita Média Anual", avg_rev, ccy, "fluxo_caixa")
        add("fcf_margin", "Margem FCFF", fm.safe_div(sum(fcff[1:]), total_revenue) * 100, "%", "fluxo_caixa")
        add("cumulative_fcf_final", "FCFF Acumulado Final", cash_flows.cumulative_fcf[-1] if cash_flows.cumulative_fcf else 0, ccy, "fluxo_caixa")
        add("discounted_fcf_total", "FCFF Descontado Total", vpl + i0, ccy, "fluxo_caixa")

        # Risco e cenário (8)
        add("debt_service_coverage", "DSCR Médio", dscr_avg, "x", "risco")
        add("debt_service_coverage_min", "DSCR Mínimo", dscr_min, "x", "risco")
        add("financial_leverage", "Alavancagem Financeira", fm.safe_div(i0, equity), "x", "risco")
        add("operating_leverage", "Alavancagem Operacional", fm.safe_div(total_ebitda, total_net_income) if total_net_income else 0, "x", "risco")
        add("breakeven_units_pct", "Break-Even (% receita)", breakeven_pct, "%", "risco")
        add("sensitivity_discount_1pct", "Sensibilidade Taxa (+1%)", fm.npv(rate + 0.01, fcff) - vpl, ccy, "risco")
        add("sensitivity_revenue_minus_10", "Sensibilidade Receita (-10%)", sens_rev_minus_10, ccy, "risco")
        add("inflation_adjusted_npv", "VPL Ajustado Inflação", vpl / ((1 + float(assumptions.inflation_rate) / 100) ** horizon_years) if horizon_years else vpl, ccy, "risco")

        # Indicadores anuais por ano (até 10 anos)
        for i in range(1, min(horizon_years + 1, 11)):
            if i < len(cash_flows.revenue):
                add(f"revenue_year_{i}", f"Receita Ano {i}", cash_flows.revenue[i], ccy, "anual")
                add(f"ebitda_year_{i}", f"EBITDA Ano {i}", cash_flows.ebitda[i], ccy, "anual")
                add(f"fcf_year_{i}", f"FCFF Ano {i}", cash_flows.free_cash_flow[i], ccy, "anual")

        # Indicadores complementares
        add("eva", "EVA (Valor Económico Acrescentado)", vpl, ccy, "valor")
        add("economic_profit", "Lucro Económico", total_net_income - i0 * rate, ccy, "valor")
        add("residual_income", "Rendimento Residual", total_net_income - equity * rate, ccy, "valor")
        add("capital_recovery_factor", "Factor de Recuperação", fm.safe_div(i0, sum(fcff[1:])) if sum(fcff[1:]) else 0, "x", "valor")
        add("annuity_equivalent", "Anuidade Equivalente", fm.safe_div(vpl * rate * (1 + rate) ** horizon_years, ((1 + rate) ** horizon_years - 1)) if horizon_years and rate else 0, ccy, "valor")
        add("investment_turnover", "Giro do Investimento", fm.safe_div(total_revenue, i0), "x", "valor")
        add("profitability_index_adj", "Índice Lucratividade (IL)", pi, "x", "valor")
        add("sustainable_growth", "Crescimento Sustentável", roe * (1 - float(assumptions.tax_rate) / 100) if roe else 0, "%", "valor")

        sec_code = (getattr(assumptions, "sector", None) or "other").lower()
        is_ppp = bool(getattr(assumptions, "is_public_ppp", False)) or sec_code in (
            "roads_bridges", "ports_maritime", "airports", "water_sanitation"
        )
        econ_mult = max(1.0, float(getattr(assumptions, "economic_benefit_multiplier", 1.35) or 1.35))
        social_rate = 0.10
        econ_cf = [-i0] + [
            round(
                fcff[idx]
                + (cash_flows.tax[idx] if idx < len(cash_flows.tax) else 0.0)
                + (cash_flows.revenue[idx] if idx < len(cash_flows.revenue) else 0.0) * (econ_mult - 1.0),
                2,
            )
            for idx in range(1, len(fcff))
        ]
        enpv = fm.npv(social_rate, econ_cf)
        eirr = fm.irr(econ_cf)
        pv_benefits = sum(max(0.0, econ_cf[idx]) / ((1.0 + social_rate) ** idx) for idx in range(1, len(econ_cf)))
        pv_costs = i0 + sum(
            max(0.0, -econ_cf[idx]) / ((1.0 + social_rate) ** idx) for idx in range(1, len(econ_cf))
        )
        bcr = round(pv_benefits / pv_costs, 4) if pv_costs > 0 else 0.0
        # Value for Money (VfM): compara custo presente líquido ajustado do PSC público vs entrega PPP
        vfm_pct = round(max(-25.0, min(35.0, (enpv - vpl) / i0 * 12.0)) if (is_ppp and i0 > 0) else 0.0, 2)

        add("enpv", "ENPV (VAL Económico-Social CBA 10%)", enpv, ccy, "valor")
        add("eirr", "EIRR (TIR Económica Social CBA)", eirr, "%", "valor")
        add("bcr", "Rácio Benefício-Custo (BCR)", bcr, "x", "valor")
        if is_ppp:
            add("vfm_savings_pct", "Value for Money (VfM vs PSC)", vfm_pct, "%", "valor")

        from app.domain.catalog.bankable_manual import DSCR_BANKABLE_TARGET
        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
        from app.domain.catalog.vuiff_framework import (
            _vuiff_rating_and_decision,
            compute_institutional_banking_and_investment_metrics,
        )

        adv_vuiff = compute_institutional_banking_and_investment_metrics(
            free_cash_flow=fcff,
            revenue=cash_flows.revenue,
            opex=cash_flows.opex,
            ebitda=cash_flows.ebitda,
            ebit=cash_flows.ebit,
            tax=cash_flows.tax,
            interest=cash_flows.interest,
            cfads=cash_flows.cfads,
            debt_balance=cash_flows.debt_balance,
            discount_rate_pct=float(assumptions.discount_rate),
            debt_interest_rate_pct=float(assumptions.interest_rate or 10.0),
            tax_rate_pct=float(assumptions.tax_rate or 25.0),
            debt_term_years=int(assumptions.loan_term_years or horizon_years),
            initial_investment=i0,
            capex_total=cash_flows.capex_initial,
            debt_amount=debt,
        )
        add("llcr", "LLCR (Loan Life Coverage Ratio)", adv_vuiff["llcr"], "x", "risco")
        add("icr_min", "ICR Mínimo (Cobertura de Juros EBIT)", adv_vuiff["icr_min"], "x", "liquidez")
        add("debt_capacity", "Capacidade Máx. Dívida (1.25x)", adv_vuiff["debt_capacity"], ccy, "liquidez")
        add("collateral_coverage", "Cobertura de Garantias (Activos)", adv_vuiff["collateral_coverage"], "x", "risco")
        add("eva_avg", "EVA Médio Anual", adv_vuiff["eva_avg"], ccy, "valor")

        by_category: dict[str, list[dict]] = {}
        for ind in indicators:
            by_category.setdefault(ind.category, []).append(
                {"key": ind.key, "label": ind.label, "value": ind.value, "unit": ind.unit}
            )

        dscr_ok = (dscr_min is None) or (dscr_min >= 1.20)
        dscr_bankable_ok = (dscr_min is None) or (dscr_min > DSCR_BANKABLE_TARGET)
        has_neg_initial = bool(fcff and fcff[0] < 0)
        tir_ok = (tir is not None and tir > float(assumptions.discount_rate)) if has_neg_initial else True
        is_viable = bool((vpl > 0 and tir_ok and dscr_ok) or (is_ppp and enpv > 0 and dscr_ok))

        # Índice Universal VUIFF v1.0 resumido (SSoT para UI & API)
        fin_p = 50.0 + (18.0 if vpl > 0 else 0.0) + (min(16.0, max(4.0, (float(tir) - float(assumptions.discount_rate)) * 0.8)) if tir and float(tir) > float(assumptions.discount_rate) else 0.0) + (10.0 if (dscr_min is None or dscr_min >= 1.25) else 4.0) + (6.0 if (adv_vuiff["llcr"] is None or adv_vuiff["llcr"] >= 1.25) else 0.0)
        eco_p = 68.0 + (14.0 if enpv > 0 else 0.0) + min(12.0, max(0.0, (bcr - 1.0) * 15.0))
        base_vuiff = round(
            min(100.0, max(0.0, 0.10 * 78.0 + 0.15 * 79.0 + 0.20 * min(100.0, fin_p) + 0.10 * min(100.0, eco_p) + 0.10 * 78.0 + 0.10 * 76.0 + 0.15 * (82.0 if is_viable else 52.0) + 0.10 * 79.0)),
            1,
        )
        vuiff_rating, vuiff_decision = _vuiff_rating_and_decision(base_vuiff)
        from app.domain.catalog.vim_methodology import classify_viri_score

        viri_meta = classify_viri_score(
            base_vuiff,
            dscr_min=round(dscr_min, 2) if dscr_min is not None else None,
            vpl=round(vpl, 2),
        )

        cf_dict = {
            "revenue": cash_flows.revenue,
            "opex": cash_flows.opex,
            "global_investment_i0": cash_flows.global_investment_i0,
        }
        sec_kpis = compute_sector_specific_kpis(
            getattr(assumptions, "sector", None) or "other",
            getattr(assumptions, "operational_drivers", None),
            cash_flows=cf_dict,
            indicators_summary={"vpl": round(vpl, 2), "ebitda_margin": round(ebitda_margin, 4), "dscr_min": round(dscr_min, 2) if dscr_min is not None else None, "initial_investment": i0},
        )

        vgf_amt = float(getattr(cash_flows, "vgf_grant_amount", 0.0) or 0.0)
        constr_yrs = int(getattr(cash_flows, "construction_years", 0) or 0)
        tv_method = str(getattr(assumptions, "terminal_value_method", "salvage") or "salvage").lower()
        tv_amt = round(float(getattr(cash_flows, "salvage_terminal", 0.0) or 0.0), 2)
        dcf_ev = round(max(0.0, vpl + i0), 2)
        dcf_eq = round(max(0.0, dcf_ev - debt), 2)
        ro_sigma = 0.22
        ro_r = max(0.01, float(assumptions.discount_rate) / 100.0)
        ro_expand = fm.black_scholes_real_option(dcf_ev * 0.30, cash_flows.capex_initial * 0.30, 2.0, ro_r, ro_sigma, "call")
        ro_defer = round(max(0.0, fm.black_scholes_real_option(dcf_ev, i0, 1.0, ro_r, ro_sigma, "call") - max(0.0, dcf_ev - i0)), 2)
        ro_abandon = fm.black_scholes_real_option(dcf_ev * 0.55, cash_flows.capex_initial * 0.55, 2.0, ro_r, ro_sigma, "put")
        summary = {
            "vpl": round(vpl, 2),
            "tir": round(tir, 4) if tir is not None else None,
            "mirr": adv_vuiff["mirr"],
            "vpl_equity": round(vpl_equity, 2) if vpl_equity is not None else None,
            "tir_equity": round(tir_equity, 4) if tir_equity is not None else None,
            "dcf_enterprise_value": dcf_ev,
            "equity_value_dcf": dcf_eq,
            "terminal_value": tv_amt,
            "terminal_value_method": tv_method,
            "real_options_expand": ro_expand,
            "real_options_defer": ro_defer,
            "real_options_abandon": ro_abandon,
            "expanded_npv": round(vpl + ro_expand, 2),
            "pi": round(pi, 4) if pi is not None else None,
            "roi": round(roi, 4),
            "roe": round(roe, 4),
            "ebitda_margin": round(ebitda_margin, 4),
            "payback_years": round(payback, 2) if payback is not None else None,
            "payback_discounted_years": round(dpayback, 2) if dpayback is not None else None,
            "dscr_avg": round(dscr_avg, 2) if dscr_avg is not None else None,
            "dscr_min": round(dscr_min, 2) if dscr_min is not None else None,
            "llcr": adv_vuiff["llcr"],
            "icr_avg": adv_vuiff["icr_avg"],
            "icr_min": adv_vuiff["icr_min"],
            "debt_capacity": adv_vuiff["debt_capacity"],
            "collateral_coverage": adv_vuiff["collateral_coverage"],
            "eva_avg": adv_vuiff["eva_avg"],
            "dscr_bankable_target": DSCR_BANKABLE_TARGET,
            "dscr_bankable_compliant": dscr_bankable_ok,
            "is_viable": is_viable,
            "vuiff_score": base_vuiff,
            "vuiff_rating": vuiff_rating,
            "vuiff_recommendation": vuiff_decision,
            "viri_score": viri_meta["viri_score"],
            "viri_class": viri_meta["viri_class"],
            "viri_gate": viri_meta["viri_gate"],
            "indicators_count": len(indicators),
            "horizon_years": horizon_years,
            "capex_total": cash_flows.capex_initial,
            "nfm_initial": cash_flows.nfm_initial,
            "initial_investment": i0,
            "debt_amount": debt,
            "equity_amount": equity,
            "debt_ratio": round(eff_debt_ratio, 4),
            "discount_rate": float(assumptions.discount_rate),
            "amortization_system": getattr(assumptions, "amortization_system", "price"),
            "break_even_revenue": round(break_even_rev, 2),
            "sector_kpis": sec_kpis,
            "enpv": round(enpv, 2),
            "eirr": round(eirr, 4) if eirr is not None else None,
            "bcr": bcr,
            "vfm_savings_pct": vfm_pct if is_ppp else None,
            "is_public_ppp": is_ppp,
            "vgf_grant_amount": round(vgf_amt, 2),
            "net_private_investment": round(max(0.0, i0 - vgf_amt), 2),
            "construction_years": constr_yrs,
        }

        return FinancialAnalysisResult(
            indicators=indicators,
            indicators_by_category=by_category,
            cash_flows=cash_flows,
            summary=summary,
        )
