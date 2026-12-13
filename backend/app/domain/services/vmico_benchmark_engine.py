"""V-MICO Price Benchmark Engine — Cruzamento ERP vs Numbeo vs World Bank ICP.

Agrega cotações reais válidas (ERP invoices, contribuições, observações de mercado)
e compara com referências internacionais ajustadas por país/cidade e paridade de poder de compra (ICP).
"""

from __future__ import annotations

from typing import Any

import numpy as np

from app.application.services import fx_service

# Índices de nível de preços ICP (World Bank International Comparison Program, base EUA=1.00, ajustado África/SADC)
# e factores Numbeo (custo local / logística urbana) por país e categoria.
_ICP_COUNTRY_FACTORS: dict[str, dict[str, float]] = {
    "AO": {"construction": 1.04, "energy": 0.88, "equipment": 1.18, "agriculture": 1.06, "labor": 0.42, "logistics": 0.92, "technology": 1.14},
    "ZA": {"construction": 0.91, "energy": 0.96, "equipment": 0.97, "agriculture": 0.86, "labor": 0.58, "logistics": 0.89, "technology": 0.98},
    "MZ": {"construction": 0.97, "energy": 0.92, "equipment": 1.12, "agriculture": 0.93, "labor": 0.34, "logistics": 0.98, "technology": 1.08},
    "NA": {"construction": 0.96, "energy": 0.98, "equipment": 1.05, "agriculture": 0.95, "labor": 0.52, "logistics": 0.94, "technology": 1.04},
    "BW": {"construction": 0.95, "energy": 0.97, "equipment": 1.04, "agriculture": 0.94, "labor": 0.50, "logistics": 0.93, "technology": 1.03},
    "ZM": {"construction": 1.01, "energy": 0.94, "equipment": 1.15, "agriculture": 0.96, "labor": 0.33, "logistics": 1.06, "technology": 1.10},
    "NG": {"construction": 0.92, "energy": 0.86, "equipment": 1.09, "agriculture": 0.90, "labor": 0.36, "logistics": 0.95, "technology": 1.05},
    "CV": {"construction": 1.09, "energy": 1.14, "equipment": 1.16, "agriculture": 1.08, "labor": 0.54, "logistics": 1.07, "technology": 1.09},
}

_NUMBEO_CITY_ADJUSTMENT: dict[str, float] = {
    "AO:Luanda": 1.05,
    "AO:Benguela": 1.02,
    "AO:Huambo": 1.07,
    "AO:Huíla": 1.08,
    "AO:Cabinda": 1.14,
    "ZA:Johannesburg": 0.94,
    "MZ:Maputo": 0.99,
    "NA:Windhoek": 0.98,
    "BW:Gaborone": 0.97,
    "ZM:Lusaka": 1.03,
    "NG:Lagos": 0.96,
    "CV:Praia": 1.06,
}

_ERP_SOURCE_TYPES = frozenset({"erp", "erp_invoice", "contabiliza", "public_procurement"})

# Elasticidade sectorial à paridade de poder de compra local (ICP):
# Bens transaccionáveis internacionais (equipamentos, IT) têm menor aderência ao PLR local;
# Mão-de-obra e construção têm forte aderência ao nível de preços interno (ICP).
_ICP_TRADABILITY_ELASTICITY: dict[str, float] = {
    "labor": 1.00,
    "construction": 0.55,
    "agriculture": 0.60,
    "logistics": 0.45,
    "energy": 0.30,
    "equipment": 0.22,
    "technology": 0.20,
}


def compute_external_references(
    *,
    product: dict[str, Any],
    country_code: str,
    city: str | None,
    display_currency: str,
    icp_cache_by_country: dict[str, dict[str, Any]] | None = None,
    numbeo_cache_by_code: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcula referências ICP (World Bank PPP ao vivo ou fallback) e Numbeo (API/Cache ou fallback)."""
    cc = (country_code or "AO").upper().strip()
    p_code = str(product.get("product_code") or "").lower().strip()
    cat = str(product.get("category") or "construction").lower().strip()
    base_aoa = float(product.get("base_price_aoa") or 0.0)
    base_ccy = fx_service.convert_amount(base_aoa, "AOA", display_currency)

    # 1) ICP: usar dados vivos da API World Bank (PA.NUS.PPP / PA.NUS.PRVT.PP / PA.NUS.FCRF) quando disponíveis
    icp_source = "parametric_icp_model"
    icp_year: str | None = None
    icp_plr: float | None = None
    icp_factor = _ICP_COUNTRY_FACTORS.get(cc, _ICP_COUNTRY_FACTORS["AO"]).get(cat, 1.00)
    icp_ref = round(base_ccy * icp_factor * 0.96, 2)

    if icp_cache_by_country and cc in icp_cache_by_country:
        row_cc = icp_cache_by_country[cc]
        row_ao = icp_cache_by_country.get("AO")
        plr_col = "private_price_level_ratio" if cat in ("labor", "agriculture", "logistics") else "price_level_ratio"
        plr_cc = float(row_cc.get(plr_col) or row_cc.get("price_level_ratio") or 0.0)
        plr_ao = float((row_ao or {}).get(plr_col) or (row_ao or {}).get("price_level_ratio") or 0.36)
        if plr_cc > 0 and plr_ao > 0:
            elast = _ICP_TRADABILITY_ELASTICITY.get(cat, 0.50)
            ratio = (plr_cc / plr_ao)
            icp_multiplier = (1.0 - elast) + elast * ratio
            icp_ref = round(base_ccy * icp_multiplier, 2)
            icp_source = "wb_icp_live"
            icp_year = str(row_cc.get("data_year") or "") or None
            icp_plr = round(plr_cc, 4)

    # 2) Numbeo: usar cache sincronizado de API oficial se existir para este item + praça
    numbeo_source = "parametric_city_model"
    city_clean = (city or "").strip()
    city_key = f"{cc}:{city_clean}" if city_clean else ""
    numbeo_factor = _NUMBEO_CITY_ADJUSTMENT.get(city_key, icp_factor * 1.03)
    numbeo_ref = round(base_ccy * numbeo_factor, 2)

    if numbeo_cache_by_code and p_code in numbeo_cache_by_code:
        nc_row = numbeo_cache_by_code[p_code]
        raw_px = float(nc_row.get("price_local") or 0.0)
        if raw_px > 0:
            src_ccy = str(nc_row.get("currency") or display_currency).upper()
            numbeo_ref = round(fx_service.convert_amount(raw_px, src_ccy, display_currency), 2)
            numbeo_source = "numbeo_live_api"

    return {
        "icp_equivalent": icp_ref,
        "icp_source": icp_source,
        "icp_year": icp_year,
        "icp_price_level_ratio": icp_plr,
        "numbeo_avg": numbeo_ref,
        "numbeo_source": numbeo_source,
    }


def _pct_dev(actual: float | None, benchmark: float | None) -> float | None:
    if actual is None or benchmark is None or benchmark <= 0:
        return None
    return round(((actual - benchmark) / benchmark) * 100.0, 2)


def compute_price_benchmark(
    *,
    product: dict[str, Any],
    observations: list[dict[str, Any]],
    country_code: str,
    city: str | None,
    display_currency: str,
    icp_cache_by_country: dict[str, dict[str, Any]] | None = None,
    numbeo_cache_by_code: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Gera o objecto PriceBenchmark completo com métricas ERP, Mercado, Numbeo e ICP."""
    cc = (country_code or "AO").upper().strip()
    city_label = (city or "Todas").strip() or "Todas"
    tgt_ccy = fx_service.normalize_currency(display_currency, default="AOA")

    ext_refs = compute_external_references(
        product=product,
        country_code=cc,
        city=city if city_label != "Todas" else None,
        display_currency=tgt_ccy,
        icp_cache_by_country=icp_cache_by_country,
        numbeo_cache_by_code=numbeo_cache_by_code,
    )
    numbeo_avg = ext_refs["numbeo_avg"]
    icp_eq = ext_refs["icp_equivalent"]

    valid_vals: list[float] = []
    erp_vals: list[float] = []
    suspect_count = 0
    outlier_count = 0
    sources_seen: set[str] = set()

    for obs in observations:
        q_stat = str(obs.get("quality_status") or "VALID").upper()
        if q_stat == "OUTLIER":
            outlier_count += 1
            continue
        if q_stat == "SUSPECT":
            suspect_count += 1
        raw_px = float(obs.get("price") or 0.0)
        if raw_px <= 0:
            continue
        src_ccy = str(obs.get("currency") or "AOA").upper()
        conv_px = fx_service.convert_amount(raw_px, src_ccy, tgt_ccy)
        # Apenas VALID entram na média principal; se não houver VALID suficientes, usa não-outliers
        if q_stat == "VALID":
            valid_vals.append(conv_px)
            if str(obs.get("source_type") or "").lower() in _ERP_SOURCE_TYPES:
                erp_vals.append(conv_px)
            sources_seen.add(str(obs.get("supplier_name") or obs.get("source_type") or "mercado"))

    if not valid_vals:
        base_fallback = fx_service.convert_amount(float(product.get("base_price_aoa") or 0.0), "AOA", tgt_ccy)
        if base_fallback > 0:
            valid_vals = [base_fallback]

    arr = np.array(valid_vals, dtype=float)
    market_avg = round(float(np.mean(arr)), 2) if len(arr) else 0.0
    market_median = round(float(np.median(arr)), 2) if len(arr) else 0.0
    market_std = round(float(np.std(arr, ddof=1)), 2) if len(arr) >= 2 else 0.0

    erp_avg = round(float(np.mean(erp_vals)), 2) if erp_vals else None
    erp_min = round(float(min(erp_vals)), 2) if erp_vals else None
    erp_max = round(float(max(erp_vals)), 2) if erp_vals else None

    primary_ref = erp_avg if erp_avg is not None else market_avg
    dev_numbeo = _pct_dev(primary_ref, numbeo_avg)
    dev_icp = _pct_dev(primary_ref, icp_eq)

    # Confidence score [0.25 .. 0.99] ponderado por amostra, diversidade, dados ERP e baixa taxa de outliers
    sample_factor = min(1.0, len(valid_vals) / 6.0)
    diversity_factor = min(1.0, len(sources_seen) / 4.0)
    erp_bonus = 0.12 if erp_vals else 0.0
    total_obs = max(1, len(valid_vals) + suspect_count + outlier_count)
    clean_ratio = (len(valid_vals) / total_obs)
    confidence_score = round(min(0.99, max(0.30, 0.35 + 0.30 * sample_factor + 0.15 * diversity_factor + 0.10 * clean_ratio + erp_bonus)), 2)

    return {
        "product_code": str(product["product_code"]),
        "product_name": str(product.get("name_pt") or product.get("name_en") or product["product_code"]),
        "category": str(product.get("category") or "other"),
        "unit": str(product.get("unit") or "un"),
        "country": cc,
        "city": city_label,
        "currency": tgt_ccy,
        "erp_average": erp_avg,
        "erp_min": erp_min,
        "erp_max": erp_max,
        "numbeo": numbeo_avg,
        "numbeo_source": ext_refs["numbeo_source"],
        "icp": icp_eq,
        "icp_source": ext_refs["icp_source"],
        "icp_year": ext_refs["icp_year"],
        "icp_price_level_ratio": ext_refs["icp_price_level_ratio"],
        "market_average": market_avg,
        "market_median": market_median,
        "market_std_dev": market_std,
        "deviation_numbeo": dev_numbeo,
        "deviation_icp": dev_icp,
        "valid_count": len(valid_vals),
        "suspect_count": suspect_count,
        "outlier_count": outlier_count,
        "confidence_score": confidence_score,
    }
