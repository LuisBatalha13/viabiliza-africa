"""Motor de Validação de Pressupostos do Viabiliza+ Decision Intelligence (VDI).

Classifica cada pressuposto em 4 categorias auditáveis:
- VERIFIED: sustentado por evidência documental/mercado registada e dentro dos limites técnicos.
- PLAUSIBLE: coerente com referências sectoriais/macro disponíveis, mas sem comprovação documental fechada.
- UNVERIFIED: informação insuficiente ou fora da banda conservadora sem evidência.
- INCONSISTENT: contradiz limites técnicos, macroeconómicos ou outras informações do modelo.
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class AssumptionStatus(str, Enum):
    VERIFIED = "VERIFIED"
    PLAUSIBLE = "PLAUSIBLE"
    UNVERIFIED = "UNVERIFIED"
    INCONSISTENT = "INCONSISTENT"


# Bandas sectoriais conservadoras de referência (crescimento anual %, margem operacional %)
_SECTOR_BANDS: dict[str, tuple[float, float, float, float]] = {
    # sector: (plausible_growth_max, inconsistent_growth_max, plausible_margin_max, inconsistent_margin_max)
    "agriculture": (18.0, 35.0, 38.0, 60.0),
    "agroindustry": (18.0, 35.0, 35.0, 55.0),
    "industry": (16.0, 32.0, 32.0, 52.0),
    "manufacturing": (16.0, 32.0, 32.0, 52.0),
    "construction": (18.0, 35.0, 28.0, 48.0),
    "commerce": (16.0, 32.0, 25.0, 45.0),
    "logistics": (18.0, 35.0, 32.0, 52.0),
    "energy": (15.0, 30.0, 48.0, 72.0),
    "mining": (16.0, 32.0, 45.0, 70.0),
    "tourism": (18.0, 35.0, 38.0, 60.0),
    "health": (18.0, 35.0, 36.0, 58.0),
    "education": (16.0, 30.0, 36.0, 58.0),
    "technology": (30.0, 65.0, 55.0, 80.0),
    "services": (20.0, 40.0, 42.0, 65.0),
}
_DEFAULT_BAND = (18.0, 35.0, 40.0, 62.0)

_STATUS_SCORE: dict[AssumptionStatus, float] = {
    AssumptionStatus.VERIFIED: 100.0,
    AssumptionStatus.PLAUSIBLE: 72.0,
    AssumptionStatus.UNVERIFIED: 35.0,
    AssumptionStatus.INCONSISTENT: 0.0,
}


def _to_float(val: Any, default: float | None = None) -> float | None:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _normalize_evidence_map(evidences: list[dict[str, Any]] | None) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for ev in evidences or []:
        key = str(ev.get("assumption_key") or "").strip().lower()
        if key:
            out[key] = ev
    return out


def _apply_evidence_override(
    key: str,
    base_status: AssumptionStatus,
    evidence_map: dict[str, dict[str, Any]],
    *,
    allow_verify_on_inconsistent: bool = False,
) -> tuple[AssumptionStatus, dict[str, Any] | None]:
    ev = evidence_map.get(key)
    if not ev:
        return base_status, None
    ev_status = str(ev.get("status") or "").strip().upper()
    has_source = bool(str(ev.get("source") or "").strip())
    if ev_status == AssumptionStatus.INCONSISTENT.value:
        return AssumptionStatus.INCONSISTENT, ev
    if ev_status == AssumptionStatus.VERIFIED.value and has_source:
        if base_status != AssumptionStatus.INCONSISTENT or allow_verify_on_inconsistent:
            return AssumptionStatus.VERIFIED, ev
    if ev_status == AssumptionStatus.PLAUSIBLE.value and base_status == AssumptionStatus.UNVERIFIED:
        return AssumptionStatus.PLAUSIBLE, ev
    return base_status, ev


def validate_project_assumptions(
    assumptions: dict[str, Any],
    *,
    sector: str | None = None,
    country: str | None = None,
    evidences: list[dict[str, Any]] | None = None,
    market_fx_reference: float | None = None,
) -> dict[str, Any]:
    """Avalia criticamente os pressupostos financeiros do projecto e devolve matriz auditável."""
    sec_key = (sector or assumptions.get("sector") or "general").strip().lower()
    g_plaus, g_incons, m_plaus, m_incons = _SECTOR_BANDS.get(sec_key, _DEFAULT_BAND)
    ev_map = _normalize_evidence_map(evidences)

    rows: list[dict[str, Any]] = []

    def _add_row(
        key: str,
        label: str,
        reported_value: Any,
        unit: str,
        base_status: AssumptionStatus,
        check_summary: str,
        recommendation: str | None = None,
        *,
        allow_verify_on_inconsistent: bool = False,
    ) -> None:
        final_status, ev = _apply_evidence_override(
            key,
            base_status,
            ev_map,
            allow_verify_on_inconsistent=allow_verify_on_inconsistent,
        )
        rows.append(
            {
                "assumption_key": key,
                "label": label,
                "reported_value": reported_value,
                "unit": unit,
                "status": final_status.value,
                "check_summary": check_summary,
                "recommendation": recommendation if final_status != AssumptionStatus.VERIFIED else None,
                "evidence": {
                    "source": ev.get("source") if ev else None,
                    "validated_at": ev.get("validated_at") if ev else None,
                    "validated_by": ev.get("validated_by") if ev else None,
                    "notes": ev.get("notes") if ev else None,
                }
                if ev
                else None,
            }
        )

    # 1. Crescimento anual das vendas
    rev_growth = _to_float(assumptions.get("revenue_growth_rate"))
    if rev_growth is None:
        _add_row(
            "revenue_growth_rate",
            "Crescimento Anual das Vendas",
            None,
            "%",
            AssumptionStatus.UNVERIFIED,
            "Taxa de crescimento de vendas não informada.",
            "Informar e fundamentar o crescimento anual com estudo de procura ou contratos.",
        )
    elif rev_growth > g_incons or rev_growth < -50.0:
        _add_row(
            "revenue_growth_rate",
            "Crescimento Anual das Vendas",
            round(rev_growth, 2),
            "%",
            AssumptionStatus.INCONSISTENT,
            f"Crescimento de {rev_growth:.1f}% excede o limite técnico sectorial ({g_incons:.0f}%/ano).",
            "Apresentar contratos firmes/offtake ou reduzir projecção de crescimento para banda realista.",
            allow_verify_on_inconsistent=True,
        )
    elif rev_growth > g_plaus:
        _add_row(
            "revenue_growth_rate",
            "Crescimento Anual das Vendas",
            round(rev_growth, 2),
            "%",
            AssumptionStatus.UNVERIFIED,
            f"Crescimento de {rev_growth:.1f}% acima da mediana sectorial conservadora ({g_plaus:.0f}%/ano).",
            "Validar com capacidade instalada, quotas de mercado e procura comprovada.",
        )
    else:
        _add_row(
            "revenue_growth_rate",
            "Crescimento Anual das Vendas",
            round(rev_growth, 2),
            "%",
            AssumptionStatus.PLAUSIBLE,
            f"Coerente com a banda conservadora do sector ({sec_key}, até {g_plaus:.0f}%/ano).",
        )

    # 2. Margem operacional implícita (Ano 1)
    rev_y1 = _to_float(assumptions.get("annual_revenue_year1"), 0.0) or 0.0
    opex_y1 = _to_float(assumptions.get("opex_annual"))
    if rev_y1 <= 0 or opex_y1 is None:
        _add_row(
            "operating_margin_year1",
            "Margem Operacional Implícita (Ano 1)",
            None,
            "%",
            AssumptionStatus.UNVERIFIED,
            "Receita ou OPEX anual do Ano 1 insuficientes para verificar margem operacional.",
            "Detalhar estrutura de custos operacionais (OPEX) e receitas unitárias.",
        )
    else:
        margin_pct = ((rev_y1 - opex_y1) / rev_y1) * 100.0
        if margin_pct > m_incons or margin_pct < -100.0:
            _add_row(
                "operating_margin_year1",
                "Margem Operacional Implícita (Ano 1)",
                round(margin_pct, 2),
                "%",
                AssumptionStatus.INCONSISTENT,
                f"Margem operacional de {margin_pct:.1f}% fora do intervalo técnico sectorial (máx. {m_incons:.0f}%).",
                "Rever omissões de custos (energia, manutenção, logística, pessoal ou insumos importados).",
                allow_verify_on_inconsistent=True,
            )
        elif margin_pct > m_plaus:
            _add_row(
                "operating_margin_year1",
                "Margem Operacional Implícita (Ano 1)",
                round(margin_pct, 2),
                "%",
                AssumptionStatus.UNVERIFIED,
                f"Margem de {margin_pct:.1f}% acima da referência sectorial ({m_plaus:.0f}%).",
                "Comprovar com cotações de fornecedores ou benchmarks do Viabiliza Price Observatory.",
            )
        elif margin_pct <= 0:
            _add_row(
                "operating_margin_year1",
                "Margem Operacional Implícita (Ano 1)",
                round(margin_pct, 2),
                "%",
                AssumptionStatus.INCONSISTENT,
                f"Margem operacional negativa no Ano 1 ({margin_pct:.1f}%): custos operacionais superam receitas.",
                "Reestruturar preço de venda, escala produtiva ou custos fixos.",
            )
        else:
            _add_row(
                "operating_margin_year1",
                "Margem Operacional Implícita (Ano 1)",
                round(margin_pct, 2),
                "%",
                AssumptionStatus.PLAUSIBLE,
                f"Margem de {margin_pct:.1f}% alinhada com estrutura de custos típica do sector.",
            )

    # 3. Taxa de desconto (WACC/TMA) vs Inflação
    discount_rate = _to_float(assumptions.get("discount_rate"))
    inflation_rate = _to_float(assumptions.get("inflation_rate"), 0.0) or 0.0
    if discount_rate is None or discount_rate <= 0:
        _add_row(
            "discount_rate",
            "Taxa Mínima de Atractividade / WACC",
            discount_rate,
            "%",
            AssumptionStatus.INCONSISTENT,
            "Taxa de desconto ausente ou não positiva.",
            "Definir TMA/WACC compatível com o custo de capital soberano e prémio de risco.",
        )
    elif discount_rate <= inflation_rate:
        _add_row(
            "discount_rate",
            "Taxa Mínima de Atractividade / WACC",
            round(discount_rate, 2),
            "%",
            AssumptionStatus.INCONSISTENT,
            f"TMA ({discount_rate:.1f}%) inferior ou igual à inflação projectada ({inflation_rate:.1f}%), implicando taxa real negativa.",
            "Ajustar TMA/WACC para reflectir taxa livre de risco + prémio de risco de país e sector.",
        )
    else:
        _add_row(
            "discount_rate",
            "Taxa Mínima de Atractividade / WACC",
            round(discount_rate, 2),
            "%",
            AssumptionStatus.PLAUSIBLE,
            f"TMA ({discount_rate:.1f}%) superior à inflação ({inflation_rate:.1f}%), com prémio real positivo.",
        )

    # 4. Utilização inicial / Ramp-up no Ano 1
    project_mode = str(assumptions.get("project_mode") or "greenfield").strip().lower()
    ramp_months = int(_to_float(assumptions.get("year1_ramp_months"), 0) or 0)
    cap_util = _to_float(assumptions.get("current_capacity_utilization_pct"))
    if project_mode == "greenfield" and ramp_months == 0 and (cap_util is None or cap_util >= 90.0):
        _add_row(
            "initial_capacity_utilization",
            "Utilização Inicial / Plano de Entrada em Operação",
            "100% imediato (0 meses ramp-up)" if cap_util is None else f"{cap_util:.0f}%",
            "%",
            AssumptionStatus.UNVERIFIED,
            "Projecto greenfield assume 100% de capacidade comercial desde o Mês 1 sem rampa de arranque.",
            "Definir meses de ramp-up (year1_ramp_months) ou comprovar contratos de arranque imediato.",
        )
    else:
        _add_row(
            "initial_capacity_utilization",
            "Utilização Inicial / Plano de Entrada em Operação",
            f"{ramp_months} meses ramp-up" if ramp_months > 0 else f"{cap_util:.0f}%",
            "meses/%",
            AssumptionStatus.PLAUSIBLE,
            "Plano de entrada em operação contempla faseamento ou base operacional existente.",
        )

    # 5. Alavancagem / Estrutura de Financiamento
    debt_ratio = _to_float(assumptions.get("debt_ratio"), 0.0) or 0.0
    if debt_ratio > 80.0:
        _add_row(
            "debt_ratio",
            "Rácio de Endividamento (Dívida / CAPEX)",
            round(debt_ratio, 2),
            "%",
            AssumptionStatus.UNVERIFIED,
            f"Alavancagem de {debt_ratio:.1f}% excede o limite prudencial bancário usual (<= 80%).",
            "Reforçar capital próprio ou apresentar carta de conforto/garantia soberana.",
        )
    else:
        _add_row(
            "debt_ratio",
            "Rácio de Endividamento (Dívida / CAPEX)",
            round(debt_ratio, 2),
            "%",
            AssumptionStatus.PLAUSIBLE,
            f"Estrutura de capital com {debt_ratio:.1f}% de dívida dentro dos parâmetros bancários habituais.",
        )

    # 6. Taxa de Câmbio e Exposição Cambial
    fx_rate = _to_float(assumptions.get("exchange_rate_local_per_usd"))
    fx_capex = _to_float(assumptions.get("fx_capex_share_pct"), 0.0) or 0.0
    fx_debt = _to_float(assumptions.get("fx_debt_share_pct"), 0.0) or 0.0
    fx_rev = _to_float(assumptions.get("fx_revenue_share_pct"), 0.0) or 0.0
    if fx_rate is None or fx_rate <= 0:
        _add_row(
            "exchange_rate",
            "Taxa de Câmbio de Referência",
            fx_rate,
            "LCU/USD",
            AssumptionStatus.UNVERIFIED,
            "Taxa de câmbio de referência não informada.",
            "Registar taxa oficial do Banco Central (ex.: BNA) e data de referência.",
        )
    elif market_fx_reference and market_fx_reference > 0 and abs(fx_rate - market_fx_reference) / market_fx_reference > 0.25:
        _add_row(
            "exchange_rate",
            "Taxa de Câmbio de Referência",
            round(fx_rate, 2),
            "LCU/USD",
            AssumptionStatus.INCONSISTENT,
            f"Câmbio informado ({fx_rate:.2f}) desvia mais de 25% da referência oficial ({market_fx_reference:.2f}).",
            "Actualizar câmbio para a cotação oficial vigente ou documentar cobertura cambial (hedge).",
        )
    elif (fx_debt >= 30.0 or fx_capex >= 50.0) and fx_rev < 15.0:
        _add_row(
            "exchange_rate",
            "Taxa de Câmbio & Descasamento Cambial",
            round(fx_rate, 2),
            "LCU/USD",
            AssumptionStatus.UNVERIFIED,
            f"Exposição cambial elevada (CAPEX FX {fx_capex:.0f}%, Dívida FX {fx_debt:.0f}%) com receita em moeda forte reduzida ({fx_rev:.0f}%).",
            "Validar mecanismo de indexação de preços ou cobertura cambial para serviço da dívida.",
        )
    else:
        _add_row(
            "exchange_rate",
            "Taxa de Câmbio de Referência",
            round(fx_rate, 2),
            "LCU/USD",
            AssumptionStatus.PLAUSIBLE,
            f"Câmbio ({fx_rate:.2f} LCU/USD) e exposição cambial consistentes com o perfil do projecto ({country or 'AO'}).",
        )

    counts = {s.value: 0 for s in AssumptionStatus}
    total_score = 0.0
    for r in rows:
        st = AssumptionStatus(r["status"])
        counts[st.value] += 1
        total_score += _STATUS_SCORE[st]

    quality_score = round(total_score / max(1, len(rows)), 2)
    return {
        "sector_reference": sec_key,
        "matrix": rows,
        "counts": counts,
        "total_checked": len(rows),
        "quality_score_0_100": quality_score,
    }
