"""Serviço conversacional para Inventariação Analítica de CAPEX, OPEX e Produtos (EAC / WBS)."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.wbs_analytic_catalog import (
    list_wbs_archetypes,
    resolve_wbs_blueprint,
)


def _norm(txt: str | None) -> str:
    s = str(txt or "").strip().lower()
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def summarize_wbs(items: list[dict[str, Any]]) -> dict[str, Any]:
    active = [i for i in items if i.get("selected", True)]
    capex = [i for i in active if i.get("item_kind") == "capex"]
    opex = [i for i in active if i.get("item_kind") == "opex"]
    products = [i for i in active if i.get("item_kind") == "product"]

    capex_total = round(sum(float(i.get("total_price") or 0.0) for i in capex), 2)
    opex_total = round(sum(float(i.get("total_price") or 0.0) for i in opex), 2)
    revenue_total = round(sum(float(i.get("total_price") or 0.0) for i in products), 2)
    priced_count = sum(1 for i in active if i.get("unit_price") is not None)

    groups_seen: dict[str, dict[str, Any]] = {}
    for row in active:
        sec_key = f"{row.get('item_kind')}:{row.get('section_code')}"
        if sec_key not in groups_seen:
            groups_seen[sec_key] = {
                "item_kind": row.get("item_kind"),
                "section_code": row.get("section_code"),
                "section_title": row.get("section_title"),
                "count": 0,
                "subtotal": 0.0,
            }
        groups_seen[sec_key]["count"] += 1
        groups_seen[sec_key]["subtotal"] = round(
            groups_seen[sec_key]["subtotal"] + float(row.get("total_price") or 0.0), 2
        )

    return {
        "total_items": len(items),
        "selected_items": len(active),
        "capex_count": len(capex),
        "opex_count": len(opex),
        "product_count": len(products),
        "priced_count": priced_count,
        "capex_total": capex_total,
        "opex_total": opex_total,
        "revenue_total": revenue_total,
        "groups": list(groups_seen.values()),
    }


def _next_code(items: list[dict[str, Any]], kind: str) -> str:
    prefix = "CAP" if kind == "capex" else ("OPE" if kind == "opex" else "PRD")
    max_num = 12000 if kind == "capex" else (7000 if kind == "opex" else 1000)
    for row in items:
        code = str(row.get("code") or "")
        if code.startswith(f"{prefix}-"):
            suffix = code.split("-", 1)[1]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f"{prefix}-{max_num + 1}"


def _scale_quantity(row: dict[str, Any], factor: float) -> float:
    unit = _norm(row.get("unit"))
    raw_q = float(row.get("quantity") or 1.0)
    # Não multiplica unidades anuais fixas como certificação/auditoria/licença unitária
    if unit in ("ano", "licenca", "projeto") and row.get("item_kind") != "product":
        return raw_q
    scaled = max(1.0, round(raw_q * factor, 2))
    if abs(scaled - round(scaled)) < 0.05:
        return float(round(scaled))
    return scaled


class WbsInventoryChatService:
    """Orquestra a conversa analítica EAC/WBS dentro do módulo de ingestão."""

    def converse(
        self,
        *,
        project: Any,
        message: str = "",
        current_items: list[dict[str, Any]] | None = None,
        blueprint_key: str | None = None,
        language: str = "pt",
    ) -> dict[str, Any]:
        lang_norm = normalize_report_lang(language)
        msg = (message or "").strip()
        msg_norm = _norm(msg)
        sector = project.sector.value if hasattr(project.sector, "value") else str(project.sector or "other")
        country = project.country.value if hasattr(project.country, "value") else str(project.country or "AO")
        items = [dict(x) for x in (current_items or []) if isinstance(x, dict)]

        if blueprint_key:
            key, title, fresh = resolve_wbs_blueprint(
                prompt=blueprint_key.replace("_", " "),
                sector=sector,
                project_name=project.name,
                country=country,
            )
            items = fresh
            summary = summarize_wbs(items)
            reply = trilingue(
                lang_norm,
                (
                    f"Carreguei a Estrutura Analítica de Custos (EAC/WBS) **{title}** com "
                    f"**{summary['capex_count']} itens CAPEX (`CAP-*`)**, **{summary['opex_count']} custos OPEX (`OPE-*`)** e "
                    f"**{summary['product_count']} Produtos Comerciais (`PRD-*`)**.\n\n"
                    "Pode refinar no chat (ex.: *«escalar 2x»*, *«adicionar bomba reserva 2 un capex»*, *«remover CAP-9001»*) "
                    "ou avançar clicando em **1. Precificar via Scraping & APIs**."
                ),
                (
                    f"Blueprint **{title}** loaded with **{summary['capex_count']} CAPEX**, "
                    f"**{summary['opex_count']} OPEX**, and **{summary['product_count']} Commercial Products** (`CAP`/`OPE`/`PRD`).\n\n"
                    "You can refine quantities or lines here (e.g. *'scale 2x'*, *'add reserve pump 2 un capex'*, *'remove CAP-9001'*) "
                    "or click **1. Price via Scraping & APIs**."
                ),
                (
                    f"Modèle WBS **{title}** chargé avec **{summary['capex_count']} postes CAPEX (`CAP-*`)**, "
                    f"**{summary['opex_count']} coûts OPEX (`OPE-*`)** et **{summary['product_count']} Produits Commerciaux (`PRD-*`)**.\n\n"
                    "Vous pouvez ajuster ici (ex. : *« doubler »*, *« ajouter pompe 2 un capex »*, *« supprimer CAP-9001 »*) "
                    "ou cliquer sur **1. Tarifer via Scraping & APIs**."
                ),
            )
            return {
                "blueprint_key": key,
                "blueprint_title": title,
                "reply": reply,
                "actions_applied": [f"loaded:{key}"],
                "items": items,
                "summary": summary,
                "archetypes": list_wbs_archetypes(),
            }

        # Primeira geração ou pedido explícito de novo levantamento / gerar estrutura
        should_generate = (
            not items
            or any(
                k in msg_norm
                for k in (
                    "gerar", "criar", "inventari", "listagem", "estrutura analitica",
                    "wbs", "eac", "plano", "novo", "dessalin", "fintech", "farinha",
                    "solar", "agricult", "build", "generate", "reset", "generer", "creer", "nouveau",
                )
            )
            and not msg_norm.startswith(
                ("adicionar ", "incluir ", "remover ", "excluir ", "tirar ", "add ", "remove ", "ajouter ", "supprimer ", "retirer ")
            )
        )

        if should_generate:
            key, title, fresh = resolve_wbs_blueprint(
                prompt=msg or f"{project.name} {sector}",
                sector=sector,
                project_name=project.name,
                country=country,
            )
            items = fresh
            # Se o prompt já contiver um factor multiplicador explícito (ex. "2x")
            m_scale = re.search(r"\b(\d+(?:[.,]\d+)?)\s*x\b", msg_norm)
            if m_scale:
                factor = max(0.25, min(20.0, float(m_scale.group(1).replace(",", "."))))
                for row in items:
                    row["quantity"] = _scale_quantity(row, factor)
            summary = summarize_wbs(items)
            reply = trilingue(
                lang_norm,
                (
                    f"Inventariação analítica EAC/WBS **{title}** gerada para **{project.name}** (compatível com SAP, Odoo e Dynamics 365):\n"
                    f"• **CAPEX — Investimento Inicial (`CAP-*`)**: {summary['capex_count']} itens organizados por pacotes técnicos\n"
                    f"• **OPEX — Custos Operacionais (`OPE-*`)**: {summary['opex_count']} rubricas anuais (RH, Energia, Insumos/Químicos, Consumíveis, Manutenção, Serviços)\n"
                    f"• **Produtos Comerciais (`PRD-*`)**: {summary['product_count']} linhas de receita para o estudo de viabilidade.\n\n"
                    "Pode pedir ajustes aqui (ex.: *«adicionar ...»*, *«remover CAP-9001»*, *«escalar para 2x»*) ou clicar em **1. Precificar via Scraping & APIs**."
                ),
                (
                    f"Analytical WBS **{title}** generated for **{project.name}**:\n"
                    f"• **CAPEX (`CAP-1001..`)**: {summary['capex_count']} items across engineering & infrastructure packages\n"
                    f"• **OPEX (`OPE-1001..`)**: {summary['opex_count']} recurring cost lines (HR, Energy, Chemicals, Consumables, Maintenance, Services)\n"
                    f"• **Commercial Products (`PRD-1001..`)**: {summary['product_count']} revenue lines ready for viability modeling.\n\n"
                    "Next step: run **1. Price via Scraping & APIs** so each line receives a verifiable market quote."
                ),
                (
                    f"Inventaire analytique WBS **{title}** généré pour **{project.name}** (compatible SAP, Odoo, Dynamics 365) :\n"
                    f"• **CAPEX (`CAP-*`)**: {summary['capex_count']} postes structurés par lots techniques\n"
                    f"• **OPEX (`OPE-*`)**: {summary['opex_count']} lignes opérationnelles (RH, Énergie, Intrants, Maintenance, Services)\n"
                    f"• **Produits Commerciaux (`PRD-*`)**: {summary['product_count']} lignes de revenus.\n\n"
                    "Étape suivante : cliquez sur **1. Tarifer via Scraping & APIs** pour obtenir des prix de marché vérifiés."
                ),
            )
            return {
                "blueprint_key": key,
                "blueprint_title": title,
                "reply": reply,
                "actions_applied": [f"generated:{key}"],
                "items": items,
                "summary": summary,
                "archetypes": list_wbs_archetypes(),
            }

        # Refinamentos conversacionais sobre `current_items`
        actions_applied: list[str] = []

        # 1) Remover / desativar códigos ou palavras-chave
        if any(msg_norm.startswith(p) or f" {p}" in msg_norm for p in ("remover ", "tirar ", "excluir ", "desativar ", "remove ", "exclude ", "supprimer ", "retirer ")):
            codes = re.findall(r"\b(?:cap|ope|prd)-\d+\b", msg_norm)
            removed_labels: list[str] = []
            if codes:
                code_set = {c.upper() for c in codes}
                for row in items:
                    if str(row.get("code") or "").upper() in code_set and row.get("selected", True):
                        row["selected"] = False
                        removed_labels.append(f"{row['code']} ({row['description']})")
            else:
                term = re.sub(r"^(?:remover|tirar|excluir|desativar|remove|exclude|supprimer|retirer)\s+", "", msg_norm).strip()
                if len(term) >= 3:
                    for row in items:
                        hay = _norm(f"{row.get('section_title')} {row.get('description')} {row.get('category')}")
                        if term in hay and row.get("selected", True):
                            row["selected"] = False
                            removed_labels.append(f"{row['code']} ({row['description']})")
            if removed_labels:
                actions_applied.append(f"excluded:{len(removed_labels)}")
                summary = summarize_wbs(items)
                joined = ", ".join(removed_labels[:6]) + ("…" if len(removed_labels) > 6 else "")
                reply = trilingue(
                    lang_norm,
                    f"Foram excluídos **{len(removed_labels)}** itens da inventariação ativa: {joined}. Restam **{summary['selected_items']} itens** selecionados.",
                    f"Excluded **{len(removed_labels)}** items: {joined}. Remaining active: **{summary['selected_items']}**.",
                    f"**{len(removed_labels)}** postes exclus de l'inventaire : {joined}. Postes actifs restants : **{summary['selected_items']}**.",
                )
                return {
                    "blueprint_key": "custom",
                    "blueprint_title": trilingue(lang_norm, "EAC/WBS Refinada", "Refined WBS", "WBS Affiné"),
                    "reply": reply,
                    "actions_applied": actions_applied,
                    "items": items,
                    "summary": summary,
                    "archetypes": list_wbs_archetypes(),
                }

        # 2) Restaurar / incluir código desativado
        if any(msg_norm.startswith(p) for p in ("restaurar ", "reativar ", "restore ", "reinclude ", "restaurer ", "reactiver ")):
            codes = {c.upper() for c in re.findall(r"\b(?:cap|ope|prd)-\d+\b", msg_norm)}
            restored = 0
            for row in items:
                if (not codes or str(row.get("code") or "").upper() in codes) and row.get("selected") is False:
                    row["selected"] = True
                    restored += 1
            if restored:
                actions_applied.append(f"restored:{restored}")
                summary = summarize_wbs(items)
                return {
                    "blueprint_key": "custom",
                    "blueprint_title": trilingue(lang_norm, "EAC/WBS Refinada", "Refined WBS", "WBS Affiné"),
                    "reply": trilingue(
                        lang_norm,
                        f"Reativados **{restored}** itens na EAC/WBS ({summary['selected_items']} ativos).",
                        f"Restored **{restored}** items ({summary['selected_items']} active).",
                        f"**{restored}** postes réactivés ({summary['selected_items']} actifs).",
                    ),
                    "actions_applied": actions_applied,
                    "items": items,
                    "summary": summary,
                    "archetypes": list_wbs_archetypes(),
                }

        # 3) Escalar quantidades (ex: "escalar 2x", "aumentar 50%", "reduzir 25%")
        if any(w in msg_norm for w in ("escalar", "dobrar", "duplicar", "metade", "aumentar", "reduzir", "scale", "double", "doubler", "moitie")):
            factor = 1.0
            m_x = re.search(r"(\d+(?:[.,]\d+)?)\s*x\b", msg_norm)
            m_pct = re.search(r"(\d+(?:[.,]\d+)?)\s*%", msg_norm)
            if "dobrar" in msg_norm or "duplicar" in msg_norm or "double" in msg_norm or "doubler" in msg_norm:
                factor = 2.0
            elif "metade" in msg_norm or "half" in msg_norm or "moitie" in msg_norm:
                factor = 0.5
            elif m_x:
                factor = float(m_x.group(1).replace(",", "."))
            elif m_pct:
                pct = float(m_pct.group(1).replace(",", ".")) / 100.0
                factor = max(0.1, 1.0 - pct) if ("reduz" in msg_norm or "diminu" in msg_norm) else (1.0 + pct)
            factor = max(0.1, min(20.0, factor))
            if abs(factor - 1.0) > 1e-4:
                for row in items:
                    row["quantity"] = _scale_quantity(row, factor)
                    if row.get("unit_price") is not None:
                        row["total_price"] = round(float(row["quantity"]) * float(row["unit_price"]), 2)
                actions_applied.append(f"scaled:{factor:.2f}x")
                summary = summarize_wbs(items)
                return {
                    "blueprint_key": "custom",
                    "blueprint_title": trilingue(lang_norm, "EAC/WBS Escalada", "Scaled WBS", "WBS Ajusté"),
                    "reply": trilingue(
                        lang_norm,
                        f"Quantidades ajustadas pelo fator **{factor:.2f}×** mantendo integridade da estrutura analítica.",
                        f"Quantities scaled by **{factor:.2f}×**.",
                        f"Quantités ajustées par un facteur **{factor:.2f}×**.",
                    ),
                    "actions_applied": actions_applied,
                    "items": items,
                    "summary": summary,
                    "archetypes": list_wbs_archetypes(),
                }

        # 4) Adicionar novo item (ex: "adicionar gerador solar 2 un capex", "incluir seguro carga 1 ano opex")
        if any(msg_norm.startswith(p) or f" {p}" in msg_norm for p in ("adicionar ", "incluir ", "acrescentar ", "add ", "ajouter ")):
            kind = "capex"
            if any(k in msg_norm for k in ("opex", "custo operacional", "mensal", "manutencao", "salario", "servico", "exploitation")):
                kind = "opex"
            elif any(k in msg_norm for k in ("produto", "receita", "venda", "prd", "product", "produit")):
                kind = "product"

            cleaned = re.sub(r"^(?:adicionar|incluir|acrescentar|add|ajouter)\s+", "", msg, flags=re.IGNORECASE).strip()
            cleaned_no_kind = re.sub(r"\b(?:capex|opex|produto(?:s)?|receita|product|produit(?:s)?)\b", "", cleaned, flags=re.IGNORECASE).strip()

            qty = 1.0
            unit = "un"
            m_qu = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(un|m²|m2|m³|m3|m|kg|litro|l|kwh|kva|ha|lote|ano|mês|mes|hora|projeto|ensaio|ton)?\b", cleaned_no_kind, flags=re.IGNORECASE)
            if m_qu:
                qty = float(m_qu.group(1).replace(",", "."))
                if m_qu.group(2):
                    unit = m_qu.group(2)
                desc = (cleaned_no_kind[:m_qu.start()] + " " + cleaned_no_kind[m_qu.end():]).strip(" -–,;:")
            else:
                desc = cleaned_no_kind.strip(" -–,;:")
            if not desc:
                desc = cleaned
            desc = desc[:180].capitalize()

            code = _next_code(items, kind)
            sec_code = "12000" if kind == "capex" else ("OPE-7000" if kind == "opex" else "PRD-1000")
            sec_title = (
                trilingue(lang_norm, "Expansões & Equipamentos Adicionais", "Additional Equipment", "Équipements Additionnels")
                if kind == "capex"
                else (
                    trilingue(lang_norm, "Custos Operacionais Adicionais", "Additional OPEX", "Coûts Opérationnels Additionnels")
                    if kind == "opex"
                    else trilingue(lang_norm, "Produtos Comerciais", "Commercial Products", "Produits Commerciaux")
                )
            )
            new_row = {
                "code": code,
                "section_code": sec_code,
                "section_title": sec_title,
                "item_kind": kind,
                "category": "Personalizado" if kind != "product" else "Receita Comercial",
                "description": desc,
                "unit": unit,
                "quantity": qty,
                "search_query": _norm(desc)[:80],
                "pricing_mode": "hybrid",
                "reference_price_aoa": 500000.0 if kind == "capex" else (180000.0 if kind == "opex" else 25000.0),
                "cost_center": "CC-01" if kind != "product" else "CC-03",
                "asset_class": "equipment_general" if kind == "capex" else None,
                "reference_note": "Adicionado via chat analítico EAC/WBS",
                "selected": True,
                "unit_price": None,
                "total_price": None,
                "price_source": None,
                "price_source_label": None,
                "source_url": None,
                "confidence": None,
                "supplier_name": None,
            }
            items.append(new_row)
            actions_applied.append(f"added:{code}")
            summary = summarize_wbs(items)
            return {
                "blueprint_key": "custom",
                "blueprint_title": trilingue(lang_norm, "EAC/WBS Personalizada", "Custom WBS", "WBS Personnalisé"),
                "reply": trilingue(
                    lang_norm,
                    f"Adicionado o código **{code}** — *{desc}* ({qty:g} {unit}) em **{kind.upper()}**. Clique em **1. Precificar via Scraping & APIs** para cotar automaticamente.",
                    f"Added **{code}** — *{desc}* ({qty:g} {unit}) under **{kind.upper()}**.",
                    f"Poste **{code}** ajouté — *{desc}* ({qty:g} {unit}) sous **{kind.upper()}**. Cliquez sur **1. Tarifer via Scraping & APIs**.",
                ),
                "actions_applied": actions_applied,
                "items": items,
                "summary": summary,
                "archetypes": list_wbs_archetypes(),
            }

        # Resumo / orientação geral se nenhum comando específico for detectado
        summary = summarize_wbs(items)
        return {
            "blueprint_key": "custom",
            "blueprint_title": trilingue(lang_norm, "EAC/WBS Activa", "Active WBS", "WBS Actif"),
            "reply": trilingue(
                lang_norm,
                (
                    f"A sua EAC/WBS actual contém **{summary['capex_count']} itens CAPEX**, **{summary['opex_count']} itens OPEX** e **{summary['product_count']} Produtos Comerciais**.\n"
                    "Comandos rápidos suportados:\n"
                    "• *«adicionar transformador 500 kVA 1 un capex»*\n"
                    "• *«remover CAP-9001»* ou *«remover energia solar»*\n"
                    "• *«escalar 2x»* ou *«aumentar 30%»*\n"
                    "Quando a listagem estiver completa, clique em **1. Precificar via Scraping & APIs** e depois em **2. Transferir para Orçamento & Viabilidade**."
                ),
                f"Active WBS has **{summary['capex_count']} CAPEX**, **{summary['opex_count']} OPEX**, and **{summary['product_count']} Products**. You can run *'add ...'*, *'remove ...'*, *'scale 2x'*, or trigger **1. Price via Scraping & APIs**.",
                f"Votre WBS actif contient **{summary['capex_count']} postes CAPEX**, **{summary['opex_count']} OPEX** et **{summary['product_count']} Produits**. Utilisez *« ajouter ... »*, *« supprimer ... »*, *« doubler »*, ou lancez **1. Tarifer via Scraping & APIs**.",
            ),
            "actions_applied": [],
            "items": items,
            "summary": summary,
            "archetypes": list_wbs_archetypes(),
        }
