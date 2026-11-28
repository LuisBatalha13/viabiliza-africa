from dataclasses import dataclass, field

from app.application.dto.report_data import ReportDataBundle


@dataclass
class IntegrityValidationResult:
    """Resultado da validação matemática e estrutural (Gatekeeper V2.0 Fase 6)."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class StudyIntegrityValidator:
    """Validador automático de consistência antes da emissão do relatório e selo QR."""

    def validate_study_integrity(self, bundle: ReportDataBundle) -> IntegrityValidationResult:
        errors: list[str] = []
        warnings: list[str] = []

        cf = bundle.cash_flows or {}
        summary = bundle.indicators_summary or {}

        # 1. Alinhamento do Horizonte Temporal (Fase 1.2)
        years = cf.get("years") or []
        horizon = int(bundle.project.horizon_years or 5)
        if years:
            # years contém [0, 1, ..., N]
            projected_years = max(0, len(years) - 1)
            if projected_years != horizon:
                errors.append(
                    f"Horizonte temporal inconsistente: projecto define {horizon} anos, "
                    f"mas fluxo de caixa projecta {projected_years} anos."
                )

        # 2. Unificação do Investimento Global I0 = CAPEX + NFM0 (Fase 1.1)
        capex_cf = cf.get("capex_initial")
        nfm_cf = cf.get("nfm_initial")
        i0_cf = cf.get("global_investment_i0")
        if capex_cf is not None and nfm_cf is not None and i0_cf is not None:
            expected_i0 = round(float(capex_cf) + float(nfm_cf), 2)
            if abs(expected_i0 - float(i0_cf)) > 1.0:
                errors.append(
                    f"Inconsistência em I0: CAPEX ({capex_cf:,.2f}) + NFM0 ({nfm_cf:,.2f}) "
                    f"!= I0 ({i0_cf:,.2f})."
                )
            if bundle.capex_total and float(bundle.capex_total) > 0:
                diff_capex = abs(float(bundle.capex_total) - float(capex_cf))
                if diff_capex > 1.0:
                    warnings.append(
                        f"CAPEX nos custos ({float(bundle.capex_total):,.2f}) difere do "
                        f"CAPEX da última análise ({float(capex_cf):,.2f}); recalcule os indicadores."
                    )

        # 3. Coerência Matemática VPL <-> TIR <-> IL (Fase 2.2)
        vpl = summary.get("vpl")
        tir = summary.get("tir")
        pi = summary.get("pi")
        wacc = summary.get("discount_rate")
        if vpl is not None:
            vpl_val = float(vpl)
            if pi is not None:
                pi_val = float(pi)
                if vpl_val > 1.0 and pi_val < 1.0:
                    errors.append(
                        f"Contradição matemática: VPL positivo ({vpl_val:,.2f}) com IL < 1 ({pi_val:.2f})."
                    )
                elif vpl_val < -1.0 and pi_val > 1.0:
                    errors.append(
                        f"Contradição matemática: VPL negativo ({vpl_val:,.2f}) com IL > 1 ({pi_val:.2f})."
                    )
            if tir is not None and wacc is not None:
                tir_val = float(tir)
                wacc_val = float(wacc)
                if vpl_val > 1.0 and tir_val < wacc_val - 0.05:
                    errors.append(
                        f"Contradição matemática: VPL positivo ({vpl_val:,.2f}) mas TIR ({tir_val:.2f}%) < WACC ({wacc_val:.2f}%)."
                    )
                elif vpl_val < -1.0 and tir_val > wacc_val + 0.05:
                    errors.append(
                        f"Contradição matemática: VPL negativo ({vpl_val:,.2f}) mas TIR ({tir_val:.2f}%) > WACC ({wacc_val:.2f}%)."
                    )

        # 4. Equilíbrio Patrimonial do Balanço Previsional PGC (Fase 4.1 — recálculo directo)
        balance_sheet = cf.get("balance_sheet") or []
        for bs in balance_sheet:
            assets_v = float(bs.get("total_assets", 0.0))
            eq_liab_v = float(bs.get("total_equity_and_liabilities", 0.0))
            calc_diff = abs(assets_v - eq_liab_v)
            stored_diff = abs(float(bs.get("balance_diff", 0.0)))
            if calc_diff > 1.0 or stored_diff > 1.0:
                errors.append(
                    f"Balanço PGC desequilibrado no Ano {bs.get('year')}: diferença de {max(calc_diff, stored_diff):,.2f}."
                )
        if years and not balance_sheet:
            warnings.append(
                "Análise anterior à V2.0 sem Balanço Previsional PGC completo — recomenda-se recalcular os indicadores."
            )

        # 4b. Reconciliação de Caixa e Continuidade da Dívida
        closing_cash = cf.get("closing_cash") or []
        if closing_cash and balance_sheet and len(closing_cash) == len(balance_sheet):
            for idx, bs in enumerate(balance_sheet):
                net_bs_cash = float(bs.get("cash", 0.0)) - float(bs.get("bank_overdraft", 0.0))
                if abs(float(closing_cash[idx]) - net_bs_cash) > 1.0:
                    errors.append(
                        f"Caixa de fecho do Fluxo de Caixa diverge do Balanço no Ano {bs.get('year')}."
                    )

        debt_bal = cf.get("debt_balance") or []
        debt_prin = cf.get("debt_principal") or []
        if debt_bal and debt_prin:
            for t in range(1, min(len(debt_bal), len(debt_prin))):
                if abs((float(debt_bal[t - 1]) - float(debt_prin[t])) - float(debt_bal[t])) > 1.0:
                    errors.append(
                        f"Saldo da dívida inconsistente com amortização no Ano {t}."
                    )

        # 5. Ligação CFADS e DSCR (Fase 1.3)
        cfads = cf.get("cfads") or []
        debt_service = cf.get("debt_service") or []
        dscr_annual = cf.get("dscr_annual") or []
        if cfads and debt_service and dscr_annual:
            for t in range(1, min(len(cfads), len(debt_service), len(dscr_annual))):
                ds = float(debt_service[t] or 0.0)
                dscr_val = dscr_annual[t]
                if ds > 0 and dscr_val is not None:
                    expected_dscr = float(cfads[t]) / ds
                    if abs(expected_dscr - float(dscr_val)) > 0.05:
                        errors.append(
                            f"DSCR do Ano {t} inconsistente com CFADS/Serviço da Dívida."
                        )

        return IntegrityValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
