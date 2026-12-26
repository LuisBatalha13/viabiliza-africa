"""Ciclo de Vida VCI (Fases 3: VCI-09 Verificação Real + Gemini OCR, VCI-10 Observatório, VCI-12 Viabilidade).

Regras de governação VFTA-DQ-001:
- VCI-09: compara estimativa vs. liquidação real por rubrica, guarda snapshot imutável em `customs_estimations`,
  `customs_actual_costs` e `customs_variances` (SQL 080). Extracção documental Gemini marca evidência como `E2`
  (exige confirmação humana antes de subir para `E3`).
- VCI-10: publica `actual_landed_cost` anónimo/agregado (zero PII do importador) em `price_observations_raw`
  e `price_canonical_aggregates` (SQL 079 + SQL 080) com `observation_hash` SHA-256 e câmbio USD do dia.
- VCI-12: injecta o custo posto no destino (CAPEX ou OPEX/CMV) num estudo de viabilidade do utilizador,
  guardando a versão imutável da simulação em `customs_estimations`.
"""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
import re
from typing import Any
from uuid import UUID

import requests

from app.application.services import fx_service
from app.application.services.price_observatory_service import persist_price_batch_to_observatory
from app.domain.customs.customs_engine import calculate_customs_estimate, compute_customs_variance

_VALID_EVIDENCE = {"E0", "E1", "E2", "E3", "E4"}
_VALID_MACRO_SECTORS = {"primary", "secondary", "tertiary", "quaternary"}


def _infer_macro_sector(hs_code: str | None, description: str) -> str:
    hs = re.sub(r"[^0-9]", "", str(hs_code or ""))
    if len(hs) >= 2:
        chap = int(hs[:2])
        if 1 <= chap <= 27:
            return "primary"
        if 28 <= chap <= 97:
            return "secondary"
    low = (description or "").lower()
    if any(k in low for k in ("software", "servidor", "server", "licença", "cloud", "consultoria")):
        return "quaternary"
    if any(k in low for k in ("serviço", "transporte", "frete", "logística", "hotel")):
        return "tertiary"
    if any(k in low for k in ("milho", "arroz", "café", "cacau", "petróleo", "minério", "gado", "peixe")):
        return "primary"
    return "secondary"


def _normalize_key(description: str, hs_code: str | None) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", (description or "mercadoria").lower()).strip("_")[:48]
    hs = re.sub(r"[^0-9]", "", str(hs_code or ""))[:6]
    return f"hs{hs}_{base}" if hs else (base or "customs_item")


def _convert_to_usd(amount: float, currency: str) -> float:
    ccy = (currency or "USD").strip().upper()
    if ccy == "USD" or amount <= 0:
        return round(amount, 6)
    snap = fx_service.get_fx_snapshot() or {}
    rates = snap.get("rates") or {}
    raw_rate = rates.get(ccy)
    try:
        r = float(raw_rate)
        if r > 0:
            return round(amount / r, 6)
    except (TypeError, ValueError):
        pass
    return round(amount, 6)


def _detect_primary_cause(line_variances: list[dict[str, Any]]) -> str:
    if not line_variances:
        return "within_tolerance"
    biggest = max(line_variances, key=lambda x: abs(float(x.get("abs_delta") or 0.0)))
    if abs(float(biggest.get("pct_delta") or 0.0)) < 1.5:
        return "within_tolerance"
    comp = str(biggest.get("component") or "").lower()
    if any(k in comp for k in ("duty", "iec", "vat", "iva", "fee", "tax")):
        return "duties_or_tax"
    if any(k in comp for k in ("logistic", "port", "freight", "other")):
        return "logistics_or_port"
    if "customs" in comp or "cif" in comp:
        return "customs_valuation"
    return "mixed_variance"


def extract_actual_costs_from_document(
    file_bytes: bytes,
    filename: str,
    *,
    timeout: float = 20.0,
) -> dict[str, Any]:
    """VCI-09: extrai rubricas de liquidação aduaneira (DU / Nota AGT / Factura) via Gemini 2.5 Flash."""
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY") or "").strip()
    if not api_key:
        return {"ok": False, "error": "gemini_not_configured"}
    if not file_bytes or len(file_bytes) > 8 * 1024 * 1024:
        return {"ok": False, "error": "invalid_file_size"}

    ext = (filename.rsplit(".", 1)[-1] if "." in filename else "").lower()
    mime_map = {
        "pdf": "application/pdf",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "txt": "text/plain",
        "csv": "text/csv",
    }
    mime = mime_map.get(ext)
    if not mime:
        return {"ok": False, "error": "unsupported_file_type"}

    prompt = (
        "Extrai os valores financeiros reais deste documento aduaneiro/logístico (Declaração Única, Nota de Liquidação AGT, "
        "factura portuária ou de despachante). REGRA VFTA-DQ-001: NUNCA inventes valores; devolve null para campos ausentes. "
        "Devolve EXCLUSIVAMENTE um JSON válido com as chaves: "
        "currency (código ISO-3 ex. USD ou AOA), document_ref (string ou null), hs_code (string ou null), "
        "customs_value (number ou null), import_duty (number ou null), iec (number ou null), vat (number ou null), "
        "other_fees (number ou null), local_logistics (number ou null), other_expenses (number ou null), "
        "total_landed_cost (number ou null), notes (string curta)."
    )

    parts: list[dict[str, Any]] = [{"text": prompt}]
    if mime.startswith("text/"):
        parts.append({"text": file_bytes.decode("utf-8", errors="ignore")[:16000]})
    else:
        parts.append({"inlineData": {"mimeType": mime, "data": base64.b64encode(file_bytes).decode("ascii")}})

    model = (os.getenv("GEMINI_ANALYST_MODEL") or "gemini-2.5-flash").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        resp = requests.post(
            url,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            json={
                "contents": [{"parts": parts}],
                "generationConfig": {"temperature": 0.1, "maxOutputTokens": 900, "responseMimeType": "application/json"},
            },
            timeout=timeout,
        )
        if resp.status_code != 200:
            return {"ok": False, "error": f"gemini_http_{resp.status_code}"}
        data = resp.json() or {}
        cands = data.get("candidates") or []
        if not cands:
            return {"ok": False, "error": "empty_extraction"}
        raw_txt = "".join(
            str(p.get("text") or "")
            for p in ((cands[0].get("content") or {}).get("parts") or [])
            if isinstance(p, dict) and p.get("text")
        ).strip()
        if raw_txt.startswith("```"):
            raw_txt = raw_txt.strip("`").lstrip("json").strip()
        parsed = json.loads(raw_txt)
        if not isinstance(parsed, dict):
            return {"ok": False, "error": "invalid_json"}
        return {
            "ok": True,
            "evidence_level": "E2",
            "extracted": parsed,
            "disclaimer": "Valores extraídos automaticamente (E2). Confirme antes de classificar como E3.",
        }
    except Exception:
        return {"ok": False, "error": "extraction_failed"}


def persist_vci_verification_and_publish_price(
    sb_client: Any,
    *,
    owner_id: str,
    estimate_input: dict[str, Any],
    actual_lines: dict[str, Any],
    evidence_level: str = "E1",
    document_ref: str | None = None,
    publish_to_observatory: bool = True,
    macro_sector: str | None = None,
) -> dict[str, Any]:
    """VCI-09 + VCI-10: persiste estimativa, liquidação real, desvio e publica `actual_landed_cost` no Observatório."""
    ev = str(evidence_level or "E1").strip().upper()
    if ev not in _VALID_EVIDENCE:
        ev = "E1"

    estimate = calculate_customs_estimate(estimate_input)
    vals = estimate["values"]
    est_lines = {
        "customs_value": vals["customs_value"],
        "import_duty": vals["import_duty"],
        "iec": vals["iec"],
        "vat": vals["vat"],
        "other_fees": vals["other_fees"],
        "local_logistics": vals["local_logistics"],
        "other_expenses": vals["other_expenses"],
    }
    # Se o utilizador forneceu apenas total_landed_cost, compara no total; caso contrário, rubrica a rubrica
    clean_actual: dict[str, float] = {}
    for k, v in (actual_lines or {}).items():
        try:
            fv = float(v)
            if fv >= 0:
                clean_actual[str(k)] = round(fv, 4)
        except (TypeError, ValueError):
            continue
    if not clean_actual:
        raise ValueError("Informe pelo menos uma rubrica ou o total real em actual_lines.")

    compare_est = (
        {"total_landed_cost": vals["cash_outlay_total"]}
        if list(clean_actual.keys()) == ["total_landed_cost"]
        else {k: est_lines.get(k, 0.0) for k in clean_actual.keys()}
    )

    country = str(estimate["destination_country"]).upper()[:2]
    currency = str(estimate["currency"]).upper()[:3]
    qty = max(0.01, float(estimate["quantity"]))
    hs_code = str(estimate_input.get("hs_code") or "").strip()[:16] or None
    product_desc = str(estimate_input.get("product_description") or "Mercadoria Geral").strip()[:240]

    variance = compute_customs_variance(
        estimated_lines=compare_est,
        actual_lines=clean_actual,
        evidence_level=ev,
        country=country,
        currency=currency,
        quantity=qty,
        hs_code=hs_code,
    )
    primary_cause = _detect_primary_cause(variance.get("line_variances") or [])

    estimation_id: str | None = None
    actual_cost_id: str | None = None
    variance_id: str | None = None
    now_iso = datetime.now(timezone.utc).isoformat()
    today_iso = datetime.now(timezone.utc).date().isoformat()

    if sb_client is not None:
        est_row = {
            "owner_id": owner_id,
            "project_id": estimate_input.get("project_id") or None,
            "destination_country": country,
            "export_country": str(estimate["export_country"]).upper()[:2],
            "origin_country": str(estimate["origin_country"]).upper()[:2],
            "destination_port": str(estimate_input.get("destination_port") or "")[:16] or None,
            "hs_code": hs_code,
            "product_description": product_desc,
            "condition": str(estimate_input.get("condition") or "new")[:16],
            "incoterm": str(estimate["incoterm"])[:8],
            "currency": currency,
            "quantity": qty,
            "import_date": str(estimate_input.get("import_date") or today_iso)[:10],
            "inputs_json": estimate_input,
            "breakdown_json": estimate,
            "cash_outlay_total": vals["cash_outlay_total"],
            "economic_cost_total": vals["economic_cost_total"],
            "rule_snapshot_version": str(estimate.get("rule_status") or "pending_official")[:32],
        }
        est_res = sb_client.table("customs_estimations").insert(est_row).execute()
        if est_res.data:
            estimation_id = str(est_res.data[0]["id"])

        if estimation_id:
            act_row = {
                "estimation_id": estimation_id,
                "owner_id": owner_id,
                "evidence_level": ev,
                "currency": currency,
                "actual_breakdown_json": clean_actual,
                "actual_total": variance["actual_total"],
                "document_ref": (document_ref or "").strip()[:120] or None,
                "verified_at": now_iso if ev in ("E3", "E4") else None,
            }
            act_res = sb_client.table("customs_actual_costs").insert(act_row).execute()
            if act_res.data:
                actual_cost_id = str(act_res.data[0]["id"])

        if estimation_id and actual_cost_id:
            var_row = {
                "estimation_id": estimation_id,
                "actual_cost_id": actual_cost_id,
                "country": country,
                "hs_code": hs_code,
                "estimated_total": variance["estimated_total"],
                "actual_total": variance["actual_total"],
                "abs_delta": variance["abs_delta"],
                "pct_delta": variance["pct_delta"],
                "line_variances_json": variance["line_variances"],
                "primary_cause": primary_cause,
            }
            var_res = sb_client.table("customs_variances").insert(var_row).execute()
            if var_res.data:
                variance_id = str(var_res.data[0]["id"])

    # VCI-10: Publicar observação anónima `actual_landed_cost` no Price Observatory (SQL 079 + 080)
    observatory_result = {"published": False, "inserted_raw": 0, "canonical_upserted": 0}
    unit_actual_local = round(float(variance["actual_total"]) / qty, 6)
    if publish_to_observatory and unit_actual_local > 0 and sb_client is not None:
        unit_actual_usd = _convert_to_usd(unit_actual_local, currency)
        norm_key = _normalize_key(product_desc, hs_code)
        m_sec = str(macro_sector or "").strip().lower()
        if m_sec not in _VALID_MACRO_SECTORS:
            m_sec = _infer_macro_sector(hs_code, product_desc)
        q_class = "D3" if ev in ("E3", "E4") else "D6"
        obs_hash = hashlib.sha256(
            f"vci|{country}|{norm_key}|{today_iso}|{currency}|{unit_actual_local}|{ev}|{actual_cost_id or ''}".encode("utf-8")
        ).hexdigest()
        obs_row = {
            "observation_hash": obs_hash,
            "source_id": "VCI_ACTUAL_SETTLEMENT",
            "source_url": None,
            "country": country,
            "category": f"customs_{m_sec}",
            "raw_name": product_desc,
            "normalized_key": norm_key,
            "observation_date": today_iso,
            "ingestion_timestamp": now_iso,
            "currency": currency,
            "raw_price": round(float(variance["actual_total"]), 4),
            "base_unit": "unit",
            "pack_qty_base": qty,
            "unit_price_local": unit_actual_local,
            "unit_price_usd": unit_actual_usd,
            "quality_class": q_class,
            "validation_status": "validated",
            "quarantine_reason": None,
            "price_type": "actual_landed_cost",
            "evidence_level": ev,
            "hs_code": hs_code,
            "macro_sector": m_sec,
        }
        try:
            persisted = persist_price_batch_to_observatory(sb_client, {"canonical": [obs_row], "quarantined": []})
            observatory_result = {"published": True, "normalized_key": norm_key, "macro_sector": m_sec, **persisted}
        except Exception as exc:
            observatory_result = {"published": False, "error": str(exc)[:180]}

    return {
        "estimation_id": estimation_id,
        "actual_cost_id": actual_cost_id,
        "variance_id": variance_id,
        "primary_cause": primary_cause,
        "variance": variance,
        "observatory": observatory_result,
    }


def list_user_vci_history(sb_client: Any, *, owner_id: str, limit: int = 20) -> list[dict[str, Any]]:
    """Lista simulações VCI recentes do utilizador (SQL 080)."""
    if sb_client is None:
        return []
    lim = max(1, min(int(limit or 20), 50))
    res = (
        sb_client.table("customs_estimations")
        .select(
            "id,project_id,destination_country,export_country,origin_country,hs_code,"
            "product_description,incoterm,currency,quantity,cash_outlay_total,"
            "economic_cost_total,rule_snapshot_version,created_at"
        )
        .eq("owner_id", owner_id)
        .order("created_at", desc=True)
        .limit(lim)
        .execute()
    )
    return list(res.data or [])


def inject_vci_into_project_cost_items(
    container: Any,
    *,
    owner_id: UUID,
    project_id: UUID,
    estimate_input: dict[str, Any],
    item_type: str = "capex",
    cost_basis: str = "economic",
    category: str | None = None,
) -> dict[str, Any]:
    """VCI-12: guarda snapshot imutável em `customs_estimations` e injecta o custo posto no destino no estudo."""
    estimate = calculate_customs_estimate(estimate_input)
    vals = estimate["values"]
    qty = max(0.01, float(estimate["quantity"]))
    use_cash = str(cost_basis or "economic").strip().lower() == "cash"
    unit_cost = float(vals["cash_outlay_per_unit"] if use_cash else vals["economic_cost_per_unit"])
    currency = str(estimate["currency"]).upper()[:3]
    country = str(estimate["destination_country"]).upper()[:2]
    hs_code = str(estimate_input.get("hs_code") or "").strip()[:16] or None
    product_desc = str(estimate_input.get("product_description") or "Equipamento / Mercadoria Importada").strip()[:200]

    # 1. Guardar snapshot imutável da simulação VCI ligado ao project_id
    estimation_id: str | None = None
    sb_client = getattr(container, "supabase_client", None)
    if sb_client is not None:
        today_iso = datetime.now(timezone.utc).date().isoformat()
        est_row = {
            "owner_id": str(owner_id),
            "project_id": str(project_id),
            "destination_country": country,
            "export_country": str(estimate["export_country"]).upper()[:2],
            "origin_country": str(estimate["origin_country"]).upper()[:2],
            "destination_port": str(estimate_input.get("destination_port") or "")[:16] or None,
            "hs_code": hs_code,
            "product_description": product_desc,
            "condition": str(estimate_input.get("condition") or "new")[:16],
            "incoterm": str(estimate["incoterm"])[:8],
            "currency": currency,
            "quantity": qty,
            "import_date": str(estimate_input.get("import_date") or today_iso)[:10],
            "inputs_json": estimate_input,
            "breakdown_json": estimate,
            "cash_outlay_total": vals["cash_outlay_total"],
            "economic_cost_total": vals["economic_cost_total"],
            "rule_snapshot_version": str(estimate.get("rule_status") or "pending_official")[:32],
        }
        try:
            est_res = sb_client.table("customs_estimations").insert(est_row).execute()
            if est_res.data:
                estimation_id = str(est_res.data[0]["id"])
        except Exception:
            estimation_id = None

    # 2. Injectar rubrica no estudo via AddCostItemUseCase (converte moeda, gera hash, invalida orçamento antigo)
    norm_type = "opex" if str(item_type or "capex").strip().lower() == "opex" else "capex"
    item_cat = (category or "").strip() or ("Importação Equipamentos (VCI)" if norm_type == "capex" else "Importação Mercadorias / CMV (VCI)")
    hs_tag = f" [HS {hs_code}]" if hs_code else ""
    basis_tag = "Desembolso Caixa" if use_cash else "Custo Económico"
    desc_full = f"{product_desc}{hs_tag} — VCI {country} ({basis_tag})"

    create_uc = getattr(container, "create_cost_item_use_case", None) or getattr(container, "add_cost_item_uc", None)
    if create_uc is None:
        raise ValueError("Serviço de criação de itens de custo indisponível.")
    cost_out = create_uc.execute(
        actor_id=owner_id,
        project_id=project_id,
        item_type=norm_type,
        category=item_cat,
        description=desc_full,
        quantity=Decimal(str(round(qty, 4))),
        unit="un",
        unit_price=Decimal(str(round(unit_cost, 2))),
        currency=currency,
        supplier_name=f"Importação {estimate['origin_country']}->{country} ({estimate['incoterm']})",
    )

    return {
        "injected": True,
        "estimation_id": estimation_id,
        "project_id": str(project_id),
        "item_type": norm_type,
        "cost_basis": "cash" if use_cash else "economic",
        "cost_item": {
            "id": str(cost_out.id),
            "description": cost_out.description,
            "quantity": float(cost_out.quantity),
            "unit_price": float(cost_out.unit_price),
            "total_amount": float(cost_out.total_amount),
            "currency": cost_out.currency,
        },
        "estimate_summary": {
            "cash_outlay_total": vals["cash_outlay_total"],
            "economic_cost_total": vals["economic_cost_total"],
            "currency": currency,
        },
    }
