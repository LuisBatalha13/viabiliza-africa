"""Bankability Readiness Score (0–100) & Data Room Checklist (DealRoom + World Bank PSAT).

Avalia a preparação documental, contabilística e técnica de um projecto para ser
apresentado a bancos comerciais, DFIs e fundos de investimento.

Regra de Governação (VFTA-DQ-001):
- Mede a PRONTIDÃO DOCUMENTAL E TÉCNICA, NUNCA aprovação bancária.
- Devolve checklist accionável de documentos em falta e bloqueios críticos.
"""

from __future__ import annotations

from typing import Any

REQUIRED_DATA_ROOM_DOCS: tuple[dict[str, Any], ...] = (
    {
        "doc_key": "legal_nif_incorporation",
        "label": "NIF, Certidão Comercial & Estatutos da Promotora",
        "category": "LEGAL",
        "mandatory": True,
        "weight": 15,
    },
    {
        "doc_key": "feasibility_model_ssot",
        "label": "Estudo de Viabilidade & Demonstrações Financeiras (3 Mapas SSoT)",
        "category": "FINANCEIRO",
        "mandatory": True,
        "weight": 20,
    },
    {
        "doc_key": "capex_proformas_quotes",
        "label": "Proformas, Cotações CAPEX / Orçamento de Engenharia",
        "category": "TÉCNICO",
        "mandatory": True,
        "weight": 20,
    },
    {
        "doc_key": "environmental_sectoral_license",
        "label": "Licença Ambiental / Enquadramento Sectorial Obrigatório",
        "category": "REGULATÓRIO",
        "mandatory": True,
        "weight": 20,
    },
    {
        "doc_key": "market_offtake_evidences",
        "label": "Evidências de Procura, Contratos Offtake ou Preços de Mercado",
        "category": "COMERCIAL",
        "mandatory": True,
        "weight": 15,
    },
    {
        "doc_key": "guarantees_audited_financials",
        "label": "Contas Auditadas / Garantias / Estrutura Societária",
        "category": "CRÉDITO",
        "mandatory": False,
        "weight": 10,
    },
)


def compute_bankability_readiness(
    *,
    project_name: str,
    country: str,
    has_tax_id: bool,
    has_analysis: bool,
    reconciliation_ok: bool,
    cost_items_count: int,
    evidences_count: int,
    assumption_quality_score: float,
    stress_resilience_score: float,
    dscr_min: float | None,
    has_debt: bool,
    verified_doc_keys: set[str] | None = None,
    observatory_benchmarks_matched: int = 0,
) -> dict[str, Any]:
    """Calcula o Bankability Readiness Score (0–100) em 4 pilares auditáveis."""
    verified_set = {k.strip().lower() for k in (verified_doc_keys or set()) if k}

    # Auto-detectar documentos já comprovados no próprio sistema
    auto_verified: set[str] = set(verified_set)
    if has_tax_id:
        auto_verified.add("legal_nif_incorporation")
    if has_analysis and reconciliation_ok:
        auto_verified.add("feasibility_model_ssot")
    if cost_items_count >= 3:
        auto_verified.add("capex_proformas_quotes")
    if evidences_count >= 2:
        auto_verified.add("market_offtake_evidences")

    checklist: list[dict[str, Any]] = []
    doc_weight_total = sum(d["weight"] for d in REQUIRED_DATA_ROOM_DOCS)
    doc_weight_done = 0
    missing_mandatory: list[str] = []

    for doc in REQUIRED_DATA_ROOM_DOCS:
        key = doc["doc_key"]
        is_ready = key in auto_verified
        if is_ready:
            doc_weight_done += doc["weight"]
        elif doc["mandatory"]:
            missing_mandatory.append(doc["label"])
        checklist.append(
            {
                "doc_key": key,
                "label": doc["label"],
                "category": doc["category"],
                "mandatory": doc["mandatory"],
                "status": "VERIFIED" if is_ready else "MISSING",
            }
        )

    # Pilar 1: Data Room Documental (35%)
    p1_docs = round((doc_weight_done / max(1, doc_weight_total)) * 100.0, 2)

    # Pilar 2: Integridade Contabilística SSoT (25%)
    p2_acct = 0.0
    if has_analysis:
        p2_acct += 45.0
    if reconciliation_ok and has_analysis:
        p2_acct += 35.0
    if cost_items_count >= 3:
        p2_acct += 20.0
    elif cost_items_count > 0:
        p2_acct += 10.0

    # Pilar 3: Qualidade das Evidências & Benchmarks (25%)
    p3_evid = round(min(100.0, float(assumption_quality_score) + (5.0 if observatory_benchmarks_matched > 0 else 0.0)), 2)

    # Pilar 4: Robustez Financeira & Stress (15%)
    dscr_pts = 100.0 if (not has_debt or (dscr_min is not None and dscr_min >= 1.2)) else (65.0 if (dscr_min is not None and dscr_min >= 1.0) else 20.0)
    p4_fin = round(0.55 * float(stress_resilience_score) + 0.45 * dscr_pts, 2)

    total_score = round(0.35 * p1_docs + 0.25 * p2_acct + 0.25 * p3_evid + 0.15 * p4_fin, 2)

    if total_score >= 80.0 and len(missing_mandatory) == 0:
        tier = "PRONTO_COMITE"
        tier_label = "Pronto para Apresentação a Comité Bancário / DFI"
    elif total_score >= 55.0:
        tier = "EM_PREPARACAO"
        tier_label = "Em Preparação — Completar Documentação e Evidências Pendentes"
    else:
        tier = "INCOMPLETO"
        tier_label = "Incompleto — Requer Consolidação Financeira e Documental"

    return {
        "project_name": project_name,
        "country": country,
        "bankability_readiness_score": total_score,
        "readiness_tier": tier,
        "readiness_tier_label": tier_label,
        "pillars": {
            "data_room_documentation_35": p1_docs,
            "accounting_integrity_ssot_25": round(p2_acct, 2),
            "evidence_and_benchmarks_25": p3_evid,
            "financial_stress_robustness_15": p4_fin,
        },
        "observatory_benchmarks_matched": observatory_benchmarks_matched,
        "document_checklist": checklist,
        "missing_mandatory_docs": missing_mandatory,
        "disclaimer": (
            "O Bankability Readiness Score mede exclusivamente o grau de preparação documental, "
            "contabilística e técnica do dossiê; NÃO representa aprovação bancária nem garantia de financiamento."
        ),
    }
