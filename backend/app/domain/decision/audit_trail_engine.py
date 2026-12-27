"""Motor Determinístico de Auditoria por Clique (Click-to-Source Document Lineage).

Mapeia qualquer célula clicada nas Demonstrações Financeiras (Balanço PGC/IFRS,
DRE / Demonstração de Resultados, Fluxo de Caixa FCFF/FCFE, ou KPIs) para:
  1. Fórmula exacta + valor apurado na célula e período t
  2. Composição analítica (parcelas `cost_items`: CAPEX / OPEX, fornecedor, NIF, hash)
  3. Documentos de suporte anexados na nuvem (`project_source_documents`: pro-formas,
     orçamentos, facturas, guias aduaneiras VCI, contratos)
  4. Nível de evidência consolidado (`E0` a `E4`) e hash SHA-256 de auditoria
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


# Catálogo SSoT de rubricas clicáveis → fórmula + tipo de cost_items relacionados + keys de documentos
STATEMENT_LINE_CATALOG: dict[str, dict[str, Any]] = {
    # ── Balanço Patrimonial (PGC / IFRS) ──
    "balance_sheet.fixed_assets": {
        "statement": "balance_sheet",
        "label_pt": "Activo Fixo Tangível / Imobilizado Líquido",
        "label_en": "Net Fixed Assets (PP&E)",
        "formula": "Activo Fixo(t) = Σ CAPEX_Inicial + CAPEX_Substituição(1..t) − Depreciação_Acumulada(1..t)",
        "cost_types": ("capex",),
        "doc_keys": ("balance_sheet.fixed_assets", "cashflow.capex", "kpi.initial_investment"),
    },
    "balance_sheet.cash": {
        "statement": "balance_sheet",
        "label_pt": "Caixa e Equivalentes de Caixa",
        "label_en": "Cash & Cash Equivalents",
        "formula": "Caixa(t) = Caixa(t−1) + FCF_Operacional(t) + Desembolsos_Dívida(t) − Serviço_Dívida(t) − CAPEX(t)",
        "cost_types": ("capex", "opex"),
        "doc_keys": ("balance_sheet.cash", "cashflow.net_cash_flow", "general.supporting"),
    },
    "balance_sheet.working_capital": {
        "statement": "balance_sheet",
        "label_pt": "Fundo de Maneio / Activo Circulante Líquido",
        "label_en": "Net Working Capital",
        "formula": "WC(t) = Clientes(DSO) + Existências(DIO) − Fornecedores(DPO) + IVA_Recuperável(t)",
        "cost_types": ("opex",),
        "doc_keys": ("balance_sheet.working_capital", "dre.opex"),
    },
    "balance_sheet.total_assets": {
        "statement": "balance_sheet",
        "label_pt": "Total do Activo",
        "label_en": "Total Assets",
        "formula": "Total Activo(t) = Caixa(t) + Activo Circulante(t) + Activo Fixo Líquido(t) ≡ Passivo(t) + Capital Próprio(t)",
        "cost_types": ("capex", "opex"),
        "doc_keys": ("balance_sheet.total_assets", "balance_sheet.fixed_assets", "cashflow.capex"),
    },
    "balance_sheet.debt": {
        "statement": "balance_sheet",
        "label_pt": "Empréstimos e Financiamentos (Passivo Financeiro)",
        "label_en": "Financial Debt & Loans",
        "formula": "Dívida(t) = Dívida(t−1) − Amortização_Principal(t) · Dívida(0) = CAPEX × Rácio_Dívida%",
        "cost_types": ("capex",),
        "doc_keys": ("balance_sheet.debt", "cashflow.debt_service", "kpi.dscr_min"),
    },
    "balance_sheet.equity": {
        "statement": "balance_sheet",
        "label_pt": "Capital Próprio / Património Líquido",
        "label_en": "Shareholders' Equity",
        "formula": "Capital Próprio(t) = Capital_Social(0) + Resultados_Transitados(t−1) + Resultado_Líquido(t)",
        "cost_types": ("capex",),
        "doc_keys": ("balance_sheet.equity", "balance_sheet.total_assets"),
    },
    # ── DRE / Demonstração de Resultados ──
    "dre.revenue": {
        "statement": "dre",
        "label_pt": "Receita Operacional / Volume de Negócios",
        "label_en": "Operating Revenue",
        "formula": "Receita(t) = Receita_Ano1 × (1 + g_vendas)^(t−1) × Capacidade_Utilizada(t)",
        "cost_types": (),
        "doc_keys": ("dre.revenue", "kpi.revenue_y1", "general.supporting"),
    },
    "dre.opex": {
        "statement": "dre",
        "label_pt": "Custos Operacionais (OPEX / CMV + FSE + Pessoal)",
        "label_en": "Operating Expenses (OPEX)",
        "formula": "OPEX(t) = Σ Itens_OPEX_Orçamentados × (1 + g_opex)^(t−1)",
        "cost_types": ("opex",),
        "doc_keys": ("dre.opex", "cashflow.opex"),
    },
    "dre.ebitda": {
        "statement": "dre",
        "label_pt": "EBITDA (Resultado Antes de Juros, Impostos e Depreciações)",
        "label_en": "EBITDA",
        "formula": "EBITDA(t) = Receita(t) − OPEX(t)",
        "cost_types": ("opex",),
        "doc_keys": ("dre.ebitda", "dre.revenue", "dre.opex"),
    },
    "dre.depreciation": {
        "statement": "dre",
        "label_pt": "Depreciações e Amortizações",
        "label_en": "Depreciation & Amortization",
        "formula": "Depreciação(t) = Base_Imobilizado_Depreciável / Vida_Útil_Fiscal (PGC/IFRS)",
        "cost_types": ("capex",),
        "doc_keys": ("dre.depreciation", "balance_sheet.fixed_assets", "cashflow.capex"),
    },
    "dre.taxes": {
        "statement": "dre",
        "label_pt": "Imposto Industrial / IRC",
        "label_en": "Corporate Income Tax",
        "formula": "Imposto(t) = max(0, LAIR(t) − Prejuízos_Fiscais_FIFO(t)) × Taxa_Imposto%",
        "cost_types": (),
        "doc_keys": ("dre.taxes", "general.supporting"),
    },
    "dre.net_income": {
        "statement": "dre",
        "label_pt": "Resultado Líquido do Exercício",
        "label_en": "Net Income",
        "formula": "Resultado Líquido(t) = EBITDA(t) − Depreciação(t) − Juros(t) − Imposto(t)",
        "cost_types": ("opex",),
        "doc_keys": ("dre.net_income", "dre.revenue", "dre.opex"),
    },
    # ── Fluxo de Caixa (FCFF / FCFE) ──
    "cashflow.capex": {
        "statement": "cashflow",
        "label_pt": "Investimento em Capital Fixo (CAPEX)",
        "label_en": "Capital Expenditure (CAPEX)",
        "formula": "CAPEX(0) = Σ Itens_CAPEX (Equipamentos, Obras, Terreno, Importação VCI)",
        "cost_types": ("capex",),
        "doc_keys": ("cashflow.capex", "balance_sheet.fixed_assets", "kpi.initial_investment"),
    },
    "cashflow.fcf": {
        "statement": "cashflow",
        "label_pt": "Fluxo de Caixa Livre do Projecto (FCFF)",
        "label_en": "Free Cash Flow to Firm (FCFF)",
        "formula": "FCFF(t) = EBITDA(t) − Imposto_Operacional(t) − ΔWC(t) − CAPEX(t)",
        "cost_types": ("capex", "opex"),
        "doc_keys": ("cashflow.fcf", "cashflow.capex", "dre.opex"),
    },
    "cashflow.debt_service": {
        "statement": "cashflow",
        "label_pt": "Serviço da Dívida (Juros + Amortização)",
        "label_en": "Debt Service (Interest + Principal)",
        "formula": "Serviço_Dívida(t) = Juros(t) + Amortização_Principal(t) · DSCR(t) = CFADS(t) / Serviço_Dívida(t)",
        "cost_types": ("capex",),
        "doc_keys": ("cashflow.debt_service", "balance_sheet.debt", "kpi.dscr_min"),
    },
    # ── KPIs de Decisão ──
    "kpi.initial_investment": {
        "statement": "kpi",
        "label_pt": "Investimento Inicial Total (CAPEX)",
        "label_en": "Total Initial Investment (CAPEX)",
        "formula": "I_0 = Σ (Quantidade × Preço_Unitário) de todos os Itens CAPEX + Custos Aduaneiros VCI",
        "cost_types": ("capex",),
        "doc_keys": ("kpi.initial_investment", "cashflow.capex", "balance_sheet.fixed_assets"),
    },
    "kpi.vpl": {
        "statement": "kpi",
        "label_pt": "Valor Actualizado Líquido (VAL / VPL)",
        "label_en": "Net Present Value (NPV)",
        "formula": "VAL = −I_0 + Σ_{t=1}^{N} FCFF_t / (1 + WACC)^t + VT / (1 + WACC)^N",
        "cost_types": ("capex", "opex"),
        "doc_keys": ("kpi.vpl", "cashflow.capex", "dre.opex"),
    },
    "kpi.tir": {
        "statement": "kpi",
        "label_pt": "Taxa Interna de Rentabilidade (TIR / IRR)",
        "label_en": "Internal Rate of Return (IRR)",
        "formula": "TIR = r tal que Σ_{t=0}^{N} FCF_t / (1 + r)^t = 0",
        "cost_types": ("capex", "opex"),
        "doc_keys": ("kpi.tir", "cashflow.capex", "dre.opex"),
    },
    "kpi.dscr_min": {
        "statement": "kpi",
        "label_pt": "DSCR Mínimo (Cobertura do Serviço da Dívida)",
        "label_en": "Minimum DSCR",
        "formula": "DSCR_min = min_{t} [ CFADS_t / (Juros_t + Amortização_t) ]",
        "cost_types": ("capex", "opex"),
        "doc_keys": ("kpi.dscr_min", "cashflow.debt_service", "balance_sheet.debt"),
    },
}

_EVIDENCE_RANK = {"E0": 0, "E1": 1, "E2": 2, "E3": 3, "E4": 4}


def build_cell_audit_trail(
    *,
    project_id: str,
    project_name: str,
    currency: str,
    line_key: str,
    year: int | None,
    cell_value: float | None,
    cost_items: list[dict[str, Any]],
    source_documents: list[dict[str, Any]],
    assumptions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Constrói o dossiê de rastreabilidade por clique para uma célula específica."""
    key = (line_key or "general.supporting").strip().lower()
    meta = STATEMENT_LINE_CATALOG.get(
        key,
        {
            "statement": key.split(".")[0] if "." in key else "general",
            "label_pt": key,
            "label_en": key,
            "formula": "Valor derivado do motor determinístico Viabiliza+Africa.",
            "cost_types": ("capex", "opex"),
            "doc_keys": (key, "general.supporting"),
        },
    )

    target_types = set(meta.get("cost_types") or ())
    related_costs: list[dict[str, Any]] = []
    related_cost_ids: set[str] = set()
    for ci in cost_items or []:
        ctype = str(ci.get("item_type") or "").strip().lower()
        if not target_types or ctype in target_types:
            cid = str(ci.get("id") or "")
            related_cost_ids.add(cid)
            related_costs.append(
                {
                    "id": cid,
                    "description": str(ci.get("description") or ci.get("name") or "Item"),
                    "category": str(ci.get("category") or "general"),
                    "item_type": ctype or "capex",
                    "quantity": float(ci.get("quantity") or 1.0),
                    "unit": str(ci.get("unit") or "un"),
                    "unit_price": float(ci.get("unit_price") or 0.0),
                    "total_amount": float(ci.get("total_amount") or 0.0),
                    "currency": str(ci.get("currency") or currency),
                    "source": str(ci.get("source") or "manual"),
                    "supplier_name": ci.get("supplier_name"),
                    "supplier_nif": ci.get("supplier_nif"),
                    "data_hash": ci.get("data_hash"),
                }
            )

    doc_keys_set = set(meta.get("doc_keys") or (key,))
    doc_keys_set.add(key)

    matched_docs: list[dict[str, Any]] = []
    docs_by_cost_id: dict[str, list[dict[str, Any]]] = {}
    for doc in source_documents or []:
        d_line = str(doc.get("statement_line_key") or "").strip().lower()
        d_cid = str(doc.get("cost_item_id") or "")
        if d_cid:
            docs_by_cost_id.setdefault(d_cid, []).append(doc)
        if d_line in doc_keys_set or (d_cid and d_cid in related_cost_ids):
            matched_docs.append(doc)

    # Enriquecer cada cost_item com contagem de documentos de suporte anexados
    for rc in related_costs:
        attached = docs_by_cost_id.get(rc["id"], [])
        rc["documents_count"] = len(attached)
        rc["document_ids"] = [str(d.get("id") or "") for d in attached]
        if attached:
            best = max(attached, key=lambda d: _EVIDENCE_RANK.get(str(d.get("evidence_level") or "E1"), 1))
            rc["evidence_level"] = str(best.get("evidence_level") or "E1")
        else:
            rc["evidence_level"] = "E0"

    # Nível de evidência consolidado da célula
    if matched_docs:
        best_doc = max(matched_docs, key=lambda d: _EVIDENCE_RANK.get(str(d.get("evidence_level") or "E1"), 1))
        evidence_level = str(best_doc.get("evidence_level") or "E1")
    else:
        evidence_level = "E0"

    total_costs_sum = round(sum(c["total_amount"] for c in related_costs), 2)
    documented_costs_sum = round(sum(c["total_amount"] for c in related_costs if c["documents_count"] > 0), 2)
    coverage_pct = (
        round((documented_costs_sum / total_costs_sum) * 100.0, 1)
        if total_costs_sum > 0
        else (100.0 if matched_docs else 0.0)
    )

    canonical_payload = {
        "project_id": project_id,
        "line_key": key,
        "year": year,
        "cell_value": cell_value,
        "cost_hashes": sorted(str(c.get("data_hash") or c["id"]) for c in related_costs),
        "doc_hashes": sorted(str(d.get("file_sha256") or d.get("id")) for d in matched_docs),
    }
    audit_sha256 = hashlib.sha256(
        json.dumps(canonical_payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()

    return {
        "project_id": project_id,
        "project_name": project_name,
        "statement": meta["statement"],
        "line_key": key,
        "label_pt": meta["label_pt"],
        "label_en": meta["label_en"],
        "year": year,
        "cell_value": cell_value,
        "currency": currency,
        "formula": meta["formula"],
        "evidence_level": evidence_level,
        "document_coverage_pct": coverage_pct,
        "cost_items_count": len(related_costs),
        "cost_items_total": total_costs_sum,
        "cost_items": related_costs[:100],
        "source_documents_count": len(matched_docs),
        "source_documents": matched_docs,
        "assumptions_excerpt": {
            "discount_rate": (assumptions or {}).get("discount_rate"),
            "debt_ratio": (assumptions or {}).get("debt_ratio"),
            "revenue_growth_rate": (assumptions or {}).get("revenue_growth_rate"),
            "opex_growth_rate": (assumptions or {}).get("opex_growth_rate"),
            "tax_rate": (assumptions or {}).get("tax_rate"),
        },
        "audit_sha256": audit_sha256,
    }
