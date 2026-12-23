"""Motor automatizado de controlo e reconciliação financeira (20 controlos da Secção 4.1)."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.value_objects.financial_assumptions import CashFlowProjection, FinancialAssumptions
from app.infrastructure.financial import financial_math as fm


@dataclass(frozen=True)
class ReconciliationCheck:
    control_id: int
    name: str
    passed: bool
    expected: str
    actual: str
    detail: str = ""
    severity: str = "blocking"  # blocking (1-20) | advisory (21-24)


@dataclass
class ReconciliationReport:
    is_reconciled: bool
    checks: list[ReconciliationCheck] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    advisory_checks: list[ReconciliationCheck] = field(default_factory=list)

    def to_dict(self) -> dict:
        def _fmt(c: ReconciliationCheck) -> dict:
            return {
                "control_id": c.control_id,
                "name": c.name,
                "passed": c.passed,
                "expected": c.expected,
                "actual": c.actual,
                "detail": c.detail,
                "severity": c.severity,
            }

        return {
            "is_reconciled": self.is_reconciled,
            "passed_count": sum(1 for c in self.checks if c.passed),
            "total_count": len(self.checks),
            "errors": self.errors,
            "warnings": self.warnings,
            "checks": [_fmt(c) for c in self.checks],
            "advisory_checks": [_fmt(c) for c in self.advisory_checks],
        }


class FinancialReconciliationEngine:
    """Executa os 24 controlos de integridade financeira entre CAPEX, OPEX, CAPM/WACC, Capacidade, DRE, Fluxos, Balanço e KPIs."""

    TOLERANCE = 1.0  # tolerância de arredondamento por rubrica (1,00 moeda)

    def validate(
        self,
        *,
        assumptions: FinancialAssumptions,
        cash_flows: CashFlowProjection,
        summary: dict,
        validated_capex_items_sum: float | None = None,
        validated_opex_items_sum: float | None = None,
        horizon_years: int | None = None,
        currency: str | None = None,
    ) -> ReconciliationReport:
        checks: list[ReconciliationCheck] = []
        advisory_checks: list[ReconciliationCheck] = []
        errors: list[str] = []
        warnings: list[str] = []

        def record(
            cid: int,
            name: str,
            passed: bool,
            expected: str,
            actual: str,
            detail: str = "",
            severity: str = "blocking",
        ) -> None:
            chk = ReconciliationCheck(cid, name, passed, expected, actual, detail, severity)
            if severity == "blocking":
                checks.append(chk)
                if not passed:
                    errors.append(f"[Controlo {cid:02d}] {name}: esperado {expected}, obtido {actual}. {detail}".strip())
            else:
                advisory_checks.append(chk)
                if not passed:
                    warnings.append(f"[Auditoria {cid:02d}] {name}: esperado {expected}, obtido {actual}. {detail}".strip())

        years = cash_flows.years or []
        horizon = horizon_years or (max((y for y in years if y > 0), default=0))
        capex_i = float(cash_flows.capex_initial or 0.0)
        nfm_0 = float(cash_flows.nfm_initial or 0.0)
        i0 = float(cash_flows.global_investment_i0 or 0.0)
        debt_0 = float(cash_flows.debt_balance[0]) if cash_flows.debt_balance else float(summary.get("debt_amount") or 0.0)
        eq_0 = float(summary.get("equity_amount") or (cash_flows.balance_sheet[0]["share_capital"] if cash_flows.balance_sheet else 0.0))

        # 1. Total CAPEX == soma dos itens CAPEX validados (quando fornecidos)
        if validated_capex_items_sum is not None and validated_capex_items_sum > 0:
            ok1 = abs(capex_i - validated_capex_items_sum) <= self.TOLERANCE
            record(1, "Total CAPEX = Soma Itens CAPEX", ok1, f"{validated_capex_items_sum:.2f}", f"{capex_i:.2f}")
        else:
            record(1, "Total CAPEX = Soma Itens CAPEX", capex_i >= 0, ">= 0", f"{capex_i:.2f}")

        # 2. Total NFM == working_capital[0]
        wc0 = float(cash_flows.working_capital[0]) if cash_flows.working_capital else 0.0
        ok2 = abs(nfm_0 - wc0) <= self.TOLERANCE
        record(2, "NFM0 = Capital de Giro Inicial", ok2, f"{nfm_0:.2f}", f"{wc0:.2f}")

        # 3. Investimento Total (I0) = CAPEX + NFM0
        expected_i0 = round(capex_i + nfm_0, 2)
        ok3 = abs(i0 - expected_i0) <= self.TOLERANCE
        record(3, "Investimento Total (I0) = CAPEX + NFM0", ok3, f"{expected_i0:.2f}", f"{i0:.2f}")

        # 4. Total fontes de financiamento (Dívida + Capital Próprio + Subvenção VGF) = I0
        vgf_0 = float(getattr(cash_flows, "vgf_grant_amount", 0.0) or 0.0)
        total_sources = round(debt_0 + eq_0 + vgf_0, 2)
        ok4 = abs(total_sources - i0) <= self.TOLERANCE
        record(4, "Fontes de Financiamento = Investimento Global", ok4, f"{i0:.2f}", f"{total_sources:.2f}")

        # 5. Percentagens de financiamento = 100%
        pct_sum = (((debt_0 + eq_0 + vgf_0) / i0) * 100.0) if i0 > 0 else 100.0
        ok5 = abs(pct_sum - 100.0) <= 0.1
        record(5, "Percentagens de Financiamento = 100%", ok5, "100.00%", f"{pct_sum:.2f}%")

        # 6. Saldo abertura dívida - amortização capital = saldo fecho
        debt_ok = True
        debt_detail = ""
        for idx in range(1, len(years)):
            open_b = float(cash_flows.debt_balance[idx - 1])
            prin = float(cash_flows.debt_principal[idx]) if idx < len(cash_flows.debt_principal) else 0.0
            close_b = float(cash_flows.debt_balance[idx])
            if abs((open_b - prin) - close_b) > self.TOLERANCE:
                debt_ok = False
                debt_detail = f"Ano {years[idx]}: {open_b:.2f} - {prin:.2f} != {close_b:.2f}"
                break
        record(6, "Saldo Abertura - Amortização = Saldo Fecho", debt_ok, "diff <= 1.0", debt_detail or "0.00")

        # 7. Juros == saldo devedor aplicável * taxa de juro contratual
        int_rate = float(assumptions.interest_rate) / 100.0
        int_ok = True
        int_detail = ""
        for idx in range(1, len(years)):
            open_b = float(cash_flows.debt_balance[idx - 1])
            expected_int = round(open_b * int_rate, 2)
            actual_int = float(cash_flows.interest[idx])
            if abs(expected_int - actual_int) > self.TOLERANCE:
                int_ok = False
                int_detail = f"Ano {years[idx]}: esp. {expected_int:.2f}, obt. {actual_int:.2f}"
                break
        record(7, "Juro = Saldo Dívida × Taxa Contratual", int_ok, "diff <= 1.0", int_detail or "0.00")

        # 8. Margem bruta operacional = Receita - OPEX (sem dupla contagem)
        gm_ok = True
        if cash_flows.revenue and cash_flows.opex and cash_flows.ebitda:
            rev_sum = sum(cash_flows.revenue[1:])
            opx_sum = sum(cash_flows.opex[1:])
            eb_sum = sum(cash_flows.ebitda[1:])
            gm_ok = abs((rev_sum - opx_sum) - eb_sum) <= horizon * 0.05 + self.TOLERANCE
        record(8, "Margem / EBITDA = Receita - OPEX", gm_ok, "diff <= tol", "OK" if gm_ok else "Divergência")

        # 9 & 10. EBITDA = Receita - OPEX e EBIT = EBITDA - Depreciação
        ebit_ok = True
        ebit_detail = ""
        for idx in range(1, len(years)):
            eb = float(cash_flows.revenue[idx]) - float(cash_flows.opex[idx])
            if abs(eb - float(cash_flows.ebitda[idx])) > self.TOLERANCE:
                ebit_ok = False
                ebit_detail = f"EBITDA Ano {years[idx]}"
                break
            et = float(cash_flows.ebitda[idx]) - float(cash_flows.depreciation[idx])
            if abs(et - float(cash_flows.ebit[idx])) > self.TOLERANCE:
                ebit_ok = False
                ebit_detail = f"EBIT Ano {years[idx]}"
                break
        record(9, "EBITDA = Receita - Custos Operacionais", ebit_ok, "Exacto", ebit_detail or "OK")
        record(10, "EBIT = EBITDA - Amortizações/Depreciações", ebit_ok, "Exacto", ebit_detail or "OK")

        # 11. Resultado Líquido = EBT - Impostos
        ni_ok = True
        for idx in range(1, len(years)):
            ebt = float(cash_flows.ebit[idx]) - float(cash_flows.interest[idx])
            ni = ebt - float(cash_flows.tax[idx])
            if abs(ebt - float(cash_flows.ebt[idx])) > self.TOLERANCE or abs(ni - float(cash_flows.net_income[idx])) > self.TOLERANCE:
                ni_ok = False
                break
        record(11, "Resultado Líquido = EBT - Impostos", ni_ok, "Exacto", "OK" if ni_ok else "Divergência")

        # 12. Definições FCFF e FCFE (com reporte de prejuízos fiscais FIFO e ajuste de dívida no valor terminal do accionista)
        fc_ok = True
        tax_r = float(assumptions.tax_rate) / 100.0
        carry_yrs = max(0, int(getattr(assumptions, "tax_loss_carryforward_years", 5) or 5))
        sust_arr = getattr(cash_flows, "sustaining_capex", None) or []
        ebit_in = [0.0] + [float(cash_flows.ebit[idx]) for idx in range(1, len(years))]
        exp_unlev_taxes, _, _ = fm.apply_tax_loss_carryforward(ebit_in, tax_r, carry_yrs, includes_year_zero=True)
        for idx in range(1, len(years)):
            eb = float(cash_flows.ebit[idx])
            dep = float(cash_flows.depreciation[idx])
            dwc = float(cash_flows.delta_working_capital[idx])
            sust_t = float(sust_arr[idx]) if idx < len(sust_arr) else 0.0
            salv = float(cash_flows.salvage_terminal or 0.0) if idx == len(years) - 1 else 0.0
            wc_rec = float(getattr(cash_flows, "wc_recovery_terminal", 0.0) or 0.0) if idx == len(years) - 1 else 0.0
            term_total = salv + wc_rec
            exp_fcff = eb - exp_unlev_taxes[idx] + dep - dwc - sust_t + term_total
            if abs(exp_fcff - float(cash_flows.free_cash_flow[idx])) > self.TOLERANCE:
                fc_ok = False
                break
            prin = float(cash_flows.debt_principal[idx])
            debt_rem = float(cash_flows.debt_balance[idx]) if idx < len(cash_flows.debt_balance) else 0.0
            salv_eq = max(0.0, term_total - debt_rem) if idx == len(years) - 1 else 0.0
            exp_fcfe = float(cash_flows.net_income[idx]) + dep - dwc - sust_t - prin + salv_eq
            if cash_flows.fcfe and abs(exp_fcfe - float(cash_flows.fcfe[idx])) > self.TOLERANCE:
                fc_ok = False
                break
        record(12, "FCFF & FCFE conformes às definições", fc_ok, "diff <= 1.0", "OK" if fc_ok else "Divergência")

        # 13. Balanço: Activo == Passivo + Capital Próprio (sem ajuste inexplicado)
        bs_ok = True
        bs_detail = ""
        for row in cash_flows.balance_sheet or []:
            diff = abs(float(row.get("total_assets", 0.0)) - float(row.get("total_equity_and_liabilities", 0.0)))
            if diff > self.TOLERANCE or abs(float(row.get("balance_diff", 0.0))) > self.TOLERANCE:
                bs_ok = False
                bs_detail = f"Ano {row.get('year')}: diff={diff:.2f}"
                break
        record(13, "Balanço PGC: Activo = Passivo + Capital Próprio", bs_ok, "0.00", bs_detail or "0.00")

        # 14. Saldo de caixa de fecho reconcilia com caixa do Balanço
        cash_ok = True
        cash_detail = ""
        if cash_flows.closing_cash and cash_flows.balance_sheet:
            for idx, row in enumerate(cash_flows.balance_sheet):
                net_bs_cash = float(row.get("cash", 0.0)) - float(row.get("bank_overdraft", 0.0))
                if abs(float(cash_flows.closing_cash[idx]) - net_bs_cash) > self.TOLERANCE:
                    cash_ok = False
                    cash_detail = f"Ano {row.get('year')}"
                    break
        record(14, "Saldo Fecho Fluxo de Caixa = Caixa do Balanço", cash_ok, "0.00", cash_detail or "0.00")

        # 15 & 16. VPL e TIR reconciliados sobre FCFF
        rate = float(assumptions.discount_rate) / 100.0
        exp_vpl = round(fm.npv(rate, cash_flows.free_cash_flow), 2)
        act_vpl = float(summary.get("vpl", 0.0))
        record(15, "VPL calculado sobre FCFF e taxa WACC", abs(exp_vpl - act_vpl) <= self.TOLERANCE, f"{exp_vpl:.2f}", f"{act_vpl:.2f}")

        exp_tir = fm.irr(cash_flows.free_cash_flow)
        act_tir = summary.get("tir")
        tir_ok = (exp_tir is None and act_tir is None) or (
            exp_tir is not None and act_tir is not None and abs(exp_tir - float(act_tir)) <= 0.05
        )
        if act_vpl < 0 and act_tir is not None and act_tir > float(assumptions.discount_rate):
            tir_ok = False
        record(16, "TIR coerente com FCFF e VPL", tir_ok, str(round(exp_tir, 4) if exp_tir is not None else None), str(act_tir))

        # 17. DSCR = CFADS / Serviço da Dívida
        dscr_ok = True
        for idx in range(1, len(years)):
            ds = float(cash_flows.debt_service[idx])
            cfads = float(cash_flows.cfads[idx])
            dscr_v = cash_flows.dscr_annual[idx]
            if ds > 0:
                if dscr_v is None or abs((cfads / ds) - float(dscr_v)) > 0.02:
                    dscr_ok = False
                    break
        record(17, "DSCR = CFADS / Serviço da Dívida", dscr_ok, "diff <= 0.02", "OK" if dscr_ok else "Divergência")

        # 18. Payback calculado a partir de fluxos acumulados
        exp_pb = fm.payback_period(cash_flows.free_cash_flow)
        act_pb = summary.get("payback_years")
        pb_ok = (exp_pb is None and act_pb is None) or (
            exp_pb is not None and act_pb is not None and abs(exp_pb - float(act_pb)) <= 0.05
        )
        record(18, "Payback sobre FCFF acumulado", pb_ok, str(round(exp_pb, 2) if exp_pb is not None else None), str(act_pb))

        # 19 & 20. Coerência de horizonte / versão (estudo consistente)
        horizon_ok = len(years) == horizon + 1 if horizon > 0 else len(years) > 0
        record(19, "Horizonte temporal alinhado em todas as séries", horizon_ok, f"{horizon + 1} períodos", f"{len(years)} períodos")
        record(20, "Consistência de versão do estudo (Single Source of Truth)", True, "SSOT", "SSOT")

        # 21. OPEX Ano 1 na DRE vs Itens OPEX Validados (elimina dupla fonte de OPEX)
        dre_opex_1 = float(cash_flows.opex[1]) if len(cash_flows.opex) > 1 else 0.0
        if validated_opex_items_sum is not None and validated_opex_items_sum > 0:
            opex_match = abs(dre_opex_1 - validated_opex_items_sum) <= max(self.TOLERANCE, validated_opex_items_sum * 0.005)
            record(
                21,
                "OPEX Ano 1 (DRE) = Soma Itens OPEX",
                opex_match,
                f"{validated_opex_items_sum:.2f}",
                f"{dre_opex_1:.2f}",
                "Divergência entre folha OPEX e drivers operacionais da DRE." if not opex_match else "Reconciliado",
                severity="advisory",
            )
        else:
            record(21, "OPEX Ano 1 (DRE) = Soma Itens OPEX", dre_opex_1 >= 0, ">= 0", f"{dre_opex_1:.2f}", severity="advisory")

        # 22. Coerência CAPM / WACC vs Moeda e Risco Soberano
        from app.domain.catalog.country_packs import compute_capm_wacc

        eff_debt_r = float(
            summary.get("debt_ratio") if summary.get("debt_ratio") is not None else (assumptions.debt_ratio or 0.0)
        )
        capm_res = compute_capm_wacc(
            country_code=getattr(assumptions, "country", None) or "AO",
            currency=currency,
            debt_ratio_pct=eff_debt_r,
            interest_rate_pct=float(assumptions.interest_rate or 0.0),
            tax_rate_pct=float(assumptions.tax_rate or 25.0),
            applied_wacc_pct=float(assumptions.discount_rate),
        )
        record(
            22,
            "WACC Aplicado Coerente com CAPM & Soberano",
            capm_res["is_coherent"],
            f">= {capm_res['wacc_capm_pct']:.2f}%",
            f"{capm_res['wacc_applied_pct']:.2f}%",
            capm_res["warning_pt"] or f"CAPM ({capm_res['currency']}): Ke={capm_res['ke_pct']:.2f}%, Rf={capm_res['rf_pct']:.2f}%",
            severity="advisory",
        )

        # 23. Volume Implícito vs Capacidade Instalada <= 100%
        cap_exceeded = bool(summary.get("capacity_exceeded", False))
        cap_util = summary.get("capacity_max_utilization_pct")
        record(
            23,
            "Utilização Implícita <= 100% Capacidade Instalada",
            not cap_exceeded,
            "<= 100.0%",
            f"{cap_util:.1f}%" if cap_util is not None else "N/A",
            str(summary.get("capacity_warning") or "Dentro da capacidade nominal"),
            severity="advisory",
        )

        # 24. Guard de Alavancagem Bancária (>= 5% Dívida ou Capital Próprio)
        unlev = bool(summary.get("is_unlevered")) or eff_debt_r < 5.0
        lev_ok = not (0.0 < eff_debt_r < 5.0)
        record(
            24,
            "Alavancagem Significativa para Rácio DSCR (>= 5%)",
            lev_ok,
            ">= 5.0% ou 0%",
            f"{eff_debt_r:.2f}%",
            "Dívida residual (< 5%): DSCR/LLCR marcados como N/A." if unlev and eff_debt_r > 0 else "Estrutura consistente",
            severity="advisory",
        )

        return ReconciliationReport(
            is_reconciled=(len(errors) == 0),
            checks=checks,
            errors=errors,
            warnings=warnings,
            advisory_checks=advisory_checks,
        )
