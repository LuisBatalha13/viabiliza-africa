"""Motor Determinístico Multi-País — Viabiliza Customs Intelligence (VCI-03 / VCI-09 / VCI-10 / VCI-11).

Regras de governação (VFTA-DQ-001):
- Zero taxas aduaneiras não verificadas apresentadas como ``active`` ou ``confirmed``.
- Distingue **país de destino**, **país de exportação** e **país de origem** (preferências SACU / SADC / AfCFTA).
- Evita dupla contagem de frete e seguro conforme Incoterm (``EXW``, ``FOB``, ``CFR``, ``CIF``, ``DDP``).
- Distingue **desembolso total de caixa** (incl. IVA recuperável) de **custo económico contabilístico** (excl. IVA recuperável).
- Suporta todos os **29 países** actuais do ecossistema Viabiliza+Africa + extensível para toda a África.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

# Perfis estruturais multi-país (autoridade aduaneira, união aduaneira, moeda e base-modelo de IVA).
# Taxas concretas por HS Code vêm SEMPRE de `hs_tariff_rules` (SQL 080) validadas por legislação oficial.
COUNTRY_CUSTOMS_PROFILES: dict[str, dict[str, Any]] = {
    # Angola & Lusófonos
    "AO": {"name": "Angola", "customs_union": "SADC", "authority": "AGT (Administração Geral Tributária)", "currency": "AOA", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["LAD", "LOB", "MSZ", "SZA", "CAB"]},
    "MZ": {"name": "Moçambique", "customs_union": "SADC", "authority": "AT / Autoridade Tributária de Moçambique", "currency": "MZN", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["MPM", "BEW", "MNC"]},
    "CV": {"name": "Cabo Verde", "customs_union": "ECOWAS", "authority": "DNRE / Alfândegas", "currency": "CVE", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["RAI", "VXE"]},
    # SACU (União Aduaneira da África Austral — tarifa externa comum + impostos/procedimentos nacionais)
    "ZA": {"name": "África do Sul", "customs_union": "SACU", "authority": "SARS (South African Revenue Service)", "currency": "ZAR", "vat_base_default": ["customs_value", "import_duty"], "ports": ["DUR", "CPT", "PLZ"]},
    "BW": {"name": "Botswana", "customs_union": "SACU", "authority": "BURS (Botswana Unified Revenue Service)", "currency": "BWP", "vat_base_default": ["customs_value", "import_duty"], "ports": ["GBE"]},
    "NA": {"name": "Namíbia", "customs_union": "SACU", "authority": "NamRA (Namibia Revenue Agency)", "currency": "NAD", "vat_base_default": ["customs_value", "import_duty"], "ports": ["WVB", "LUD"]},
    "SZ": {"name": "Eswatini", "customs_union": "SACU", "authority": "ERS (Eswatini Revenue Service)", "currency": "SZL", "vat_base_default": ["customs_value", "import_duty"], "ports": ["MTS"]},
    "LS": {"name": "Lesotho", "customs_union": "SACU", "authority": "RSL (Revenue Services Lesotho)", "currency": "LSL", "vat_base_default": ["customs_value", "import_duty"], "ports": ["MSU"]},
    # Restantes membros SADC
    "ZM": {"name": "Zâmbia", "customs_union": "SADC", "authority": "ZRA (Zambia Revenue Authority)", "currency": "ZMW", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["LUN"]},
    "ZW": {"name": "Zimbabwe", "customs_union": "SADC", "authority": "ZIMRA", "currency": "USD", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["HRE"]},
    "TZ": {"name": "Tanzânia", "customs_union": "EAC", "authority": "TRA (Tanzania Revenue Authority)", "currency": "TZS", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["DAR", "ZNZ"]},
    "MW": {"name": "Malawi", "customs_union": "SADC", "authority": "MRA (Malawi Revenue Authority)", "currency": "MWK", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["BLZ"]},
    "MG": {"name": "Madagáscar", "customs_union": "SADC", "authority": "DGD Madagascar", "currency": "MGA", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["TMM"]},
    "MU": {"name": "Maurícias", "customs_union": "SADC", "authority": "MRA (Mauritius Revenue Authority)", "currency": "MUR", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["PLU"]},
    "CD": {"name": "RD Congo", "customs_union": "SADC", "authority": "DGDA", "currency": "CDF", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["MAT", "FIH"]},
    "SC": {"name": "Seychelles", "customs_union": "SADC", "authority": "SRC", "currency": "SCR", "vat_base_default": ["customs_value", "import_duty"], "ports": ["SEZ"]},
    "KM": {"name": "Comores", "customs_union": "SADC", "authority": "AGID / Douanes Comores", "currency": "KMF", "vat_base_default": ["customs_value", "import_duty"], "ports": ["HAH"]},
    # Hubs pan-africanos prioritários (Oeste, Leste, Centro, Norte)
    "NG": {"name": "Nigéria", "customs_union": "ECOWAS", "authority": "NCS (Nigeria Customs Service)", "currency": "NGN", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["LOS", "PHC"]},
    "GH": {"name": "Gana", "customs_union": "ECOWAS", "authority": "GRA Customs Division", "currency": "GHS", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["TEM", "TKD"]},
    "SN": {"name": "Senegal", "customs_union": "ECOWAS", "authority": "Douanes Sénégal", "currency": "XOF", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["DKR"]},
    "CI": {"name": "Costa do Marfim", "customs_union": "ECOWAS", "authority": "Douanes Ivoiriennes", "currency": "XOF", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["ABJ"]},
    "KE": {"name": "Quénia", "customs_union": "EAC", "authority": "KRA (Kenya Revenue Authority)", "currency": "KES", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["MBA", "NBO"]},
    "UG": {"name": "Uganda", "customs_union": "EAC", "authority": "URA (Uganda Revenue Authority)", "currency": "UGX", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["EBB"]},
    "RW": {"name": "Ruanda", "customs_union": "EAC", "authority": "RRA", "currency": "RWF", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["KGL"]},
    "ET": {"name": "Etiópia", "customs_union": "COMESA", "authority": "ECC (Ethiopian Customs Commission)", "currency": "ETB", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["ADD"]},
    "CM": {"name": "Camarões", "customs_union": "CEMAC", "authority": "Douanes Cameroun", "currency": "XAF", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["DLA", "KBI"]},
    "GA": {"name": "Gabão", "customs_union": "CEMAC", "authority": "DGDDI Gabon", "currency": "XAF", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["LBV", "POG"]},
    "EG": {"name": "Egipto", "customs_union": "COMESA", "authority": "ECA (Egyptian Customs Authority)", "currency": "EGP", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["ALY", "PSD"]},
    "MA": {"name": "Marrocos", "customs_union": "NONE", "authority": "ADII (Douanes Maroc)", "currency": "MAD", "vat_base_default": ["customs_value", "import_duty", "iec"], "ports": ["CAS", "TNG"]},
}

SACU_MEMBERS = frozenset({"ZA", "BW", "NA", "SZ", "LS"})
VALID_INCOTERMS = frozenset({"EXW", "FOB", "CFR", "CIF", "DDP"})
VALID_EVIDENCE_LEVELS = frozenset({"E0", "E1", "E2", "E3", "E4"})


def get_country_customs_profile(country_code: str) -> dict[str, Any]:
    cc = (country_code or "AO").strip().upper()
    prof = COUNTRY_CUSTOMS_PROFILES.get(cc)
    if prof:
        return {"country": cc, **prof, "is_known_profile": True}
    return {
        "country": cc,
        "name": cc,
        "customs_union": "NONE",
        "authority": f"National Customs Authority ({cc})",
        "currency": "USD",
        "vat_base_default": ["customs_value", "import_duty", "iec"],
        "ports": [],
        "is_known_profile": False,
    }


def list_country_customs_profiles() -> list[dict[str, Any]]:
    return [{"country": code, **meta} for code, meta in sorted(COUNTRY_CUSTOMS_PROFILES.items())]


def calculate_customs_estimate(payload: dict[str, Any]) -> dict[str, Any]:
    """Motor determinístico VCI-03: FOB → CIF → Valor Aduaneiro → Impostos → Landed Cost."""
    dest = str(payload.get("destination_country") or "AO").strip().upper()
    export_cc = str(payload.get("export_country") or dest).strip().upper()
    origin_cc = str(payload.get("origin_country") or export_cc).strip().upper()
    profile = get_country_customs_profile(dest)

    incoterm = str(payload.get("incoterm") or "FOB").strip().upper()
    if incoterm not in VALID_INCOTERMS:
        raise ValueError(f"Incoterm inválido: {incoterm}. Use: {', '.join(sorted(VALID_INCOTERMS))}.")

    qty = float(payload.get("quantity") or 1.0)
    if qty <= 0:
        raise ValueError("quantity deve ser > 0.")

    unit_px = float(payload.get("purchase_price_per_unit") if payload.get("purchase_price_per_unit") is not None else (payload.get("purchase_price") or 0.0))
    if unit_px < 0:
        raise ValueError("purchase_price não pode ser negativo.")

    purchase_total = round(unit_px * qty if payload.get("purchase_price_per_unit") is not None else unit_px, 4)
    freight_in = max(0.0, float(payload.get("freight") or 0.0))
    insurance_in = max(0.0, float(payload.get("insurance") or 0.0))
    adjustments = float(payload.get("customs_adjustments") or 0.0)
    local_logistics = max(0.0, float(payload.get("local_logistics") or 0.0))
    other_expenses = max(0.0, float(payload.get("other_expenses") or 0.0))
    vat_recoverable = bool(payload.get("vat_recoverable", True))
    currency = str(payload.get("currency") or "USD").strip().upper()

    # Evita dupla contagem de frete e seguro conforme Incoterm
    if incoterm in ("CIF", "DDP"):
        eff_freight = 0.0
        eff_insurance = 0.0
        fob_value = max(0.0, round(purchase_total - freight_in - insurance_in, 4))
    elif incoterm == "CFR":
        eff_freight = 0.0
        eff_insurance = insurance_in
        fob_value = max(0.0, round(purchase_total - freight_in, 4))
    else:  # EXW, FOB
        eff_freight = freight_in
        eff_insurance = insurance_in
        fob_value = purchase_total

    cif_value = round(purchase_total + eff_freight + eff_insurance, 4)
    customs_value = round(max(0.0, cif_value + adjustments), 4)

    # Regras tributárias — VFTA-DQ-001: se não for passada regra validada/active, marca explicitamente como pendente!
    tariff_rule = payload.get("tariff_rule") or {}
    rule_status = str(tariff_rule.get("validation_status") or "pending_official_validation").strip().lower()
    is_rule_confirmed = rule_status in ("active", "approved")

    duty_pct = max(0.0, float(tariff_rule.get("import_duty_pct") or 0.0))
    iec_pct = max(0.0, float(tariff_rule.get("iec_excise_pct") or 0.0))
    vat_pct = max(0.0, float(tariff_rule.get("vat_pct") or 0.0))
    other_fees_pct = max(0.0, float(tariff_rule.get("other_fees_pct") or 0.0))
    vat_components = list(tariff_rule.get("vat_base_components") or profile["vat_base_default"])

    # Benefícios fiscais (VCI-05): só aplicados no cálculo principal quando elegibilidade estiver confirmada!
    benefits_applied = 0.0
    potential_benefit_savings = 0.0
    taxable_base = customs_value
    duty_rate_eff = duty_pct
    iec_rate_eff = iec_pct
    vat_rate_eff = vat_pct

    for b in payload.get("benefits") or []:
        if not isinstance(b, dict):
            continue
        red_pct = max(0.0, min(100.0, float(b.get("reduction_pct") or 0.0)))
        target = str(b.get("effect_target") or "import_duty").lower()
        confirmed = bool(b.get("eligible_confirmed", False))
        if confirmed:
            if target == "taxable_base":
                cut = round(taxable_base * (red_pct / 100.0), 4)
                taxable_base = max(0.0, round(taxable_base - cut, 4))
                benefits_applied += cut
            elif target == "import_duty":
                duty_rate_eff = max(0.0, duty_rate_eff * (1.0 - red_pct / 100.0))
            elif target == "iec":
                iec_rate_eff = max(0.0, iec_rate_eff * (1.0 - red_pct / 100.0))
            elif target == "vat":
                vat_rate_eff = max(0.0, vat_rate_eff * (1.0 - red_pct / 100.0))
        else:
            if target == "import_duty":
                potential_benefit_savings += round(customs_value * (duty_pct / 100.0) * (red_pct / 100.0), 4)
            elif target == "iec":
                potential_benefit_savings += round(customs_value * (iec_pct / 100.0) * (red_pct / 100.0), 4)
            elif target == "vat":
                potential_benefit_savings += round(customs_value * (vat_pct / 100.0) * (red_pct / 100.0), 4)
            elif target == "taxable_base":
                eff_combined = (duty_pct + iec_pct + vat_pct) / 100.0
                potential_benefit_savings += round(customs_value * (red_pct / 100.0) * eff_combined, 4)

    # DDP (Delivered Duty Paid): direitos e impostos de importação já estão incluídos no preço de compra
    if incoterm == "DDP":
        import_duty = 0.0
        iec_tax = 0.0
        other_fees = 0.0
        vat_base = 0.0
        vat_amount = 0.0
    else:
        import_duty = round(taxable_base * (duty_rate_eff / 100.0), 4)
        iec_tax = round(taxable_base * (iec_rate_eff / 100.0), 4)
        other_fees = round(taxable_base * (other_fees_pct / 100.0), 4)

        # Base de IVA configurável por país (nunca assume fórmula idêntica em todos os países!)
        comp_values = {
            "customs_value": taxable_base,
            "import_duty": import_duty,
            "iec": iec_tax,
            "other_fees": other_fees,
        }
        vat_base = round(sum(comp_values.get(c, 0.0) for c in vat_components), 4)
        vat_amount = round(vat_base * (vat_rate_eff / 100.0), 4)

    # Diferencia desembolso de caixa (incl. IVA) de custo económico (excl. IVA recuperável)
    cash_outlay_total = round(
        customs_value + import_duty + iec_tax + vat_amount + other_fees + local_logistics + other_expenses,
        4,
    )
    economic_cost_total = round(
        cash_outlay_total - (vat_amount if vat_recoverable else 0.0),
        4,
    )

    # Aviso de união aduaneira & origem preferencial (ex.: SACU intra-bloco)
    same_sacu = dest in SACU_MEMBERS and origin_cc in SACU_MEMBERS
    warnings: list[str] = []
    if not is_rule_confirmed:
        warnings.append(
            "Regras pautais pendentes de validação oficial (VFTA-DQ-001). Estimativa técnica — não substitui liquidação aduaneira."
        )
    if same_sacu:
        warnings.append(
            "Origem e destino dentro da SACU — verificar regras de livre circulação e impostos internos/procedimentos nacionais."
        )
    if origin_cc != export_cc:
        warnings.append(
            f"País de origem ({origin_cc}) difere do país de exportação ({export_cc}) — confirmar certificado de origem para preferências pautais."
        )

    return {
        "disclaimer": "Documento de estimativa técnica. Não substitui classificação vinculativa, declaração aduaneira nem liquidação emitida pela autoridade competente.",
        "destination_country": dest,
        "export_country": export_cc,
        "origin_country": origin_cc,
        "customs_union": profile["customs_union"],
        "authority": profile["authority"],
        "incoterm": incoterm,
        "currency": currency,
        "quantity": qty,
        "rule_status": rule_status,
        "is_rule_confirmed": is_rule_confirmed,
        "origin_matches_export": origin_cc == export_cc,
        "intra_sacu_movement": same_sacu,
        "values": {
            "fob_value": fob_value,
            "freight_added": eff_freight,
            "insurance_added": eff_insurance,
            "cif_value": cif_value,
            "customs_adjustments": adjustments,
            "customs_value": customs_value,
            "taxable_base": taxable_base,
            "import_duty": import_duty,
            "iec": iec_tax,
            "vat_base": vat_base,
            "vat": vat_amount,
            "vat_recoverable": vat_recoverable,
            "other_fees": other_fees,
            "local_logistics": local_logistics,
            "other_expenses": other_expenses,
            "benefits_base_reduction": round(benefits_applied, 4),
            "potential_unconfirmed_benefit_savings": round(potential_benefit_savings, 4),
            "cash_outlay_total": cash_outlay_total,
            "cash_outlay_per_unit": round(cash_outlay_total / qty, 4),
            "economic_cost_total": economic_cost_total,
            "economic_cost_per_unit": round(economic_cost_total / qty, 4),
        },
        "traceability": [
            {"line": "import_duty", "base": taxable_base, "rate_pct": round(duty_rate_eff, 4), "amount": import_duty, "status": rule_status, "source": tariff_rule.get("legal_reference")},
            {"line": "iec", "base": taxable_base, "rate_pct": round(iec_rate_eff, 4), "amount": iec_tax, "status": rule_status, "source": tariff_rule.get("legal_reference")},
            {"line": "vat", "base": vat_base, "rate_pct": round(vat_rate_eff, 4), "amount": vat_amount, "components": vat_components, "status": rule_status, "source": tariff_rule.get("legal_reference")},
            {"line": "other_fees", "base": taxable_base, "rate_pct": round(other_fees_pct, 4), "amount": other_fees, "status": rule_status, "source": tariff_rule.get("legal_reference")},
        ],
        "warnings": warnings,
    }


def compute_customs_variance(
    *,
    estimated_lines: dict[str, float],
    actual_lines: dict[str, float],
    evidence_level: str = "E0",
    country: str = "AO",
    currency: str = "USD",
    quantity: float = 1.0,
    hs_code: str | None = None,
) -> dict[str, Any]:
    """VCI-09 — Compara estimativa vs. liquidação real e gera registo `actual_landed_cost` para SQL 079/080."""
    ev = (evidence_level or "E0").strip().upper()
    if ev not in VALID_EVIDENCE_LEVELS:
        ev = "E0"

    keys = sorted(set(estimated_lines.keys()) | set(actual_lines.keys()))
    line_variances: list[dict[str, Any]] = []
    est_total = 0.0
    act_total = 0.0
    for k in keys:
        e_val = float(estimated_lines.get(k) or 0.0)
        a_val = float(actual_lines.get(k) or 0.0)
        est_total += e_val
        act_total += a_val
        delta = round(a_val - e_val, 4)
        pct = round((delta / e_val) * 100.0, 2) if abs(e_val) > 1e-9 else None
        line_variances.append(
            {
                "component": k,
                "estimated": round(e_val, 4),
                "actual": round(a_val, 4),
                "abs_delta": delta,
                "pct_delta": pct,
            }
        )

    tot_delta = round(act_total - est_total, 4)
    tot_pct = round((tot_delta / est_total) * 100.0, 2) if abs(est_total) > 1e-9 else None
    mape = round((abs(tot_delta) / act_total) * 100.0, 2) if act_total > 1e-9 else None
    qty = max(1e-9, float(quantity or 1.0))

    return {
        "country": (country or "AO").strip().upper(),
        "currency": (currency or "USD").strip().upper(),
        "hs_code": hs_code,
        "evidence_level": ev,
        "estimated_total": round(est_total, 4),
        "actual_total": round(act_total, 4),
        "abs_delta": tot_delta,
        "pct_delta": tot_pct,
        "mape_pct": mape,
        "line_variances": line_variances,
        "price_observatory_record": {
            "country": (country or "AO").strip().upper(),
            "hs_code": hs_code,
            "source_module": "VCI",
            "price_type": "actual_landed_cost",
            "evidence_level": ev,
            "amount_total": round(act_total, 4),
            "unit_amount": round(act_total / qty, 4),
            "currency": (currency or "USD").strip().upper(),
            "quantity": qty,
            "observation_date": datetime.now(timezone.utc).date().isoformat(),
        },
    }
