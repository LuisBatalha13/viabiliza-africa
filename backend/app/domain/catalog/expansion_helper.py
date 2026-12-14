"""Shared SSoT helper for Brownfield Expansion & Modernization appraisal across all export formats."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue


def _fnum(val: Any, default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def build_expansion_report_context(
    *,
    cash_flows: dict[str, Any] | None,
    indicators_summary: dict[str, Any] | None,
    assumptions: dict[str, Any] | None,
    exchange_rate: float = 1.0,
    language: str = "pt",
) -> dict[str, Any] | None:
    """Normalizes Brownfield expansion summary & historical records for PDF/DOCX/PPTX/Excel."""
    cf = cash_flows if isinstance(cash_flows, dict) else {}
    summary = indicators_summary if isinstance(indicators_summary, dict) else {}
    assump = assumptions if isinstance(assumptions, dict) else {}

    exp_cf = cf.get("expansion_summary") if isinstance(cf.get("expansion_summary"), dict) else None
    hist_raw = assump.get("historical_years")
    historical_years = [r for r in hist_raw if isinstance(r, dict)] if isinstance(hist_raw, list) else []
    project_mode = str(assump.get("project_mode") or "").strip().lower()
    is_exp = bool(
        (exp_cf and exp_cf.get("is_expansion") is True)
        or project_mode in ("expansion", "expansion_modernization")
        or _fnum(assump.get("existing_assets_value"), 0.0) > 0.0
        or _fnum(assump.get("historical_revenue"), 0.0) > 0.0
    )
    if not is_exp:
        return None

    fx = float(exchange_rate or 1.0)
    lang = normalize_report_lang(language)
    sb = (exp_cf.get("starting_balance_sheet") or {}) if exp_cf else {}

    rev_arr = cf.get("revenue") or []
    years_arr = cf.get("years") or []
    op_idx = [i for i, y in enumerate(years_arr) if int(y) > 0]
    with_rev_y1 = _fnum(rev_arr[op_idx[0]], 0.0) if op_idx and len(rev_arr) > op_idx[0] else _fnum(summary.get("total_revenue_y1"), 0.0)

    existing_assets = _fnum(sb.get("existing_assets_value"), _fnum(assump.get("existing_assets_value"), 0.0)) * fx
    existing_debt = _fnum(sb.get("existing_debt_balance"), _fnum(assump.get("existing_debt_balance"), 0.0)) * fx
    existing_cash = _fnum(sb.get("existing_cash"), _fnum(assump.get("existing_cash"), 0.0)) * fx
    existing_equity = _fnum(sb.get("existing_equity"), max(0.0, existing_assets - existing_debt)) * fx

    without_rev = _fnum((exp_cf or {}).get("baseline_revenue_without_project"), _fnum(assump.get("historical_revenue"), 0.0)) * fx
    with_rev_scaled = with_rev_y1 * fx
    inc_rev = round(with_rev_scaled - without_rev, 2)
    hist_ebitda = _fnum(assump.get("historical_ebitda"), 0.0) * fx

    inc_npv_raw = (exp_cf or {}).get("incremental_npv")
    inc_npv = (_fnum(inc_npv_raw) * fx) if inc_npv_raw is not None else None
    inc_irr = _fnum((exp_cf or {}).get("incremental_irr")) if (exp_cf or {}).get("incremental_irr") is not None else None
    inc_payback = _fnum((exp_cf or {}).get("incremental_payback")) if (exp_cf or {}).get("incremental_payback") is not None else None
    cons_min_dscr = _fnum((exp_cf or {}).get("consolidated_min_dscr")) if (exp_cf or {}).get("consolidated_min_dscr") is not None else None

    scaled_years: list[dict[str, Any]] = []
    for rec in historical_years:
        scaled_years.append(
            {
                "year": rec.get("year"),
                "revenue": round(_fnum(rec.get("revenue")) * fx, 2),
                "opex": round(_fnum(rec.get("opex")) * fx, 2),
                "ebitda": round(_fnum(rec.get("ebitda")) * fx, 2),
                "net_income": round(_fnum(rec.get("net_income")) * fx, 2),
                "total_assets": round(_fnum(rec.get("total_assets")) * fx, 2),
                "debt_total": round(_fnum(rec.get("debt_total")) * fx, 2),
                "equity": round(_fnum(rec.get("equity")) * fx, 2),
            }
        )

    def _t(pt: str, en: str, fr: str | None = None) -> str:
        return trilingue(lang, pt, en, fr)

    summary_rows = [
        (
            _t("Activos Existentes (Balanço Inicial)", "Existing Assets (Opening Balance)", "Actifs Existants (Bilan d'Ouverture)"),
            existing_assets,
            _t("Base patrimonial pré-existente", "Pre-existing asset base", "Base patrimoniale préexistante"),
        ),
        (
            _t("Dívida Financeira Pré-Existente", "Pre-Existing Financial Debt", "Dette Financière Préexistante"),
            existing_debt,
            _t("Responsabilidades em curso", "Existing debt obligations", "Engagements financiers en cours"),
        ),
        (
            _t("Receita Histórica / Sem Projecto", "Historical / Without-Project Revenue", "Chiffre d'Affaires Historique / Sans Projet"),
            without_rev,
            _t("Linha de base inercial anual", "Inertial annual baseline", "Ligne de base inertielle annuelle"),
        ),
        (
            _t("EBITDA Histórico de Referência", "Reference Historical EBITDA", "EBITDA Historique de Référence"),
            hist_ebitda,
            _t("Desempenho operacional pré-expansão", "Pre-expansion operating performance", "Performance opérationnelle pré-expansion"),
        ),
        (
            _t("Receita Projectada Ano 1 (Com Projecto)", "Projected Year 1 Revenue (With Project)", "Chiffre d'Affaires Projeté Année 1 (Avec Projet)"),
            with_rev_scaled,
            _t("Capacidade expandida instalada", "Expanded installed capacity", "Capacité installée étendue"),
        ),
        (
            _t("Incremento Anual de Receita (Com - Sem)", "Annual Revenue Uplift (With - Without)", "Gain Annuel de Revenus (Avec - Sans)"),
            inc_rev,
            _t("Ganho líquido de expansão no Ano 1", "Net Year 1 expansion uplift", "Gain net d'expansion à l'Année 1"),
        ),
    ]
    return {
        "is_expansion": True,
        "existing_assets": round(existing_assets, 2),
        "existing_debt": round(existing_debt, 2),
        "existing_cash": round(existing_cash, 2),
        "existing_equity": round(existing_equity, 2),
        "without_rev": round(without_rev, 2),
        "with_rev_y1": round(with_rev_scaled, 2),
        "incremental_rev_y1": round(inc_rev, 2),
        "historical_ebitda": round(hist_ebitda, 2),
        "incremental_npv": round(inc_npv, 2) if inc_npv is not None else None,
        "incremental_irr": round(inc_irr, 2) if inc_irr is not None else None,
        "incremental_payback": round(inc_payback, 2) if inc_payback is not None else None,
        "consolidated_min_dscr": round(cons_min_dscr, 2) if cons_min_dscr is not None else None,
        "historical_years": scaled_years,
        "summary_rows": summary_rows,
    }
