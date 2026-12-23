"""V-MICO Price Index & Forecast Engine (NumPy Holt's Damped Trend + SADC Seasonality).

Implementa:
1. Índices Sectoriais Compostos (Base 100): ConstructionIndex, IndustrialIndex, AgricultureIndex.
2. PriceForecast: Holt-Winters / Damped Linear Trend Exponential Smoothing com banda 85%.
3. SalesForecast: Projecção mensal de volume e receita combinando rampa operacional,
   sazonalidade africana/SADC e elasticidade macroeconómica do AEO.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any

import numpy as np

from app.application.services import fx_service

# Cestas ponderadas dos 3 Índices Compostos V-MICO
SECTOR_INDEX_BASKETS: dict[str, dict[str, Any]] = {
    "construction": {
        "label_pt": "Índice de Construção Civil",
        "label_en": "Construction Cost Index",
        "weights": {
            "cimento_50kg": 0.30,
            "aco_varao_ton": 0.25,
            "bloco_betao": 0.20,
            "estrutura_metalica_m2": 0.15,
            "salario_operario_mes": 0.10,
        },
    },
    "industrial": {
        "label_pt": "Índice de Custos Industriais",
        "label_en": "Industrial Input Index",
        "weights": {
            "linha_industrial_base": 0.25,
            "painel_solar_550w": 0.20,
            "gerador_60kva": 0.20,
            "gasoleo_litro": 0.20,
            "salario_engenheiro_mes": 0.15,
        },
    },
    "agriculture": {
        "label_pt": "Índice Agro-Pecuário & Insumos",
        "label_en": "Agriculture Cost Index",
        "weights": {
            "fertilizante_npk_50kg": 0.35,
            "tractor_4x4": 0.25,
            "camara_fria_mod": 0.20,
            "frete_ton_km": 0.10,
            "gasoleo_litro": 0.10,
        },
    },
}

# Perfil sazonal mensal padrão SADC (sementeira/colheita, obras época seca, pico comercial Q4)
_SEASONAL_INDEX_BY_MONTH: dict[int, float] = {
    1: 0.92,
    2: 0.94,
    3: 0.98,
    4: 1.00,
    5: 1.02,
    6: 1.04,
    7: 1.03,
    8: 1.01,
    9: 1.03,
    10: 1.06,
    11: 1.08,
    12: 1.12,
}


def _next_ym(ym: str, offset: int) -> str:
    try:
        year, month = [int(x) for x in ym.split("-")[:2]]
    except Exception:
        now = datetime.now(timezone.utc)
        year, month = now.year, now.month
    total = year * 12 + (month - 1) + offset
    ny, nm = divmod(total, 12)
    return f"{ny:04d}-{nm + 1:02d}"


def compute_composite_sector_indices(
    *,
    history_by_product: dict[str, list[dict[str, Any]]],
    country_code: str,
    display_currency: str,
    annual_inflation_pct: float = 14.0,
) -> dict[str, Any]:
    """Calcula ConstructionIndex, IndustrialIndex e AgricultureIndex (Base 100) a partir do histórico."""
    cc = (country_code or "AO").upper().strip()
    ccy = fx_service.normalize_currency(display_currency, default="AOA")

    # Descobrir eixo mensal comum (ou usar últimos 6 meses de referência)
    all_yms: set[str] = set()
    for rows in history_by_product.values():
        for r in rows:
            if r.get("period_ym"):
                all_yms.add(str(r["period_ym"]))
    if not all_yms:
        base_ym = datetime.now(timezone.utc).strftime("%Y-%m")
        months = [_next_ym(base_ym, -i) for i in range(5, -1, -1)]
    else:
        months = sorted(all_yms)[-12:]

    monthly_macro_drift = math.pow(1.0 + max(0.0, annual_inflation_pct) / 100.0, 1.0 / 12.0) - 1.0

    # Agregar preço médio mensal por product_code convertido para moeda de saída
    series_by_prod: dict[str, dict[str, float]] = {}
    for code, rows in history_by_product.items():
        by_ym: dict[str, list[float]] = {}
        for r in rows:
            ym = str(r.get("period_ym") or "")
            px = float(r.get("average_price") or 0.0)
            if ym and px > 0:
                src_ccy = str(r.get("currency") or "AOA").upper()
                by_ym.setdefault(ym, []).append(fx_service.convert_amount(px, src_ccy, ccy))
        series_by_prod[code] = {ym: float(np.mean(vals)) for ym, vals in by_ym.items() if vals}

    indices_out: dict[str, Any] = {}
    for idx_type, meta in SECTOR_INDEX_BASKETS.items():
        weights: dict[str, float] = meta["weights"]
        # Para cada item da cesta, obter série relativa (Base 100 no primeiro mês disponível)
        prod_relatives: dict[str, list[float]] = {}
        for code in weights:
            m_map = series_by_prod.get(code) or {}
            first_obs: tuple[int, float] | None = next(
                ((idx, float(m_map[ym])) for idx, ym in enumerate(months) if m_map.get(ym) is not None and float(m_map[ym]) > 0),
                None,
            )
            if first_obs is None:
                continue
            first_idx, first_val = first_obs
            vals_seq: list[float] = []
            last_known: float | None = None
            for i, ym in enumerate(months):
                v = m_map.get(ym)
                if v is not None and v > 0:
                    last_known = float(v)
                    vals_seq.append(last_known)
                elif last_known is not None:
                    last_known = last_known * (1.0 + monthly_macro_drift)
                    vals_seq.append(last_known)
                else:
                    # V-FIN-25: backfill retrospectivo a partir do 1.º preço real (nunca injectar 100.0 em moeda real!)
                    vals_seq.append(first_val / math.pow(1.0 + monthly_macro_drift, first_idx - i))
            if vals_seq and vals_seq[0] > 0:
                base_val = vals_seq[0]
                prod_relatives[code] = [(v / base_val) * 100.0 for v in vals_seq]

        points: list[dict[str, Any]] = []
        prev_val: float | None = None
        for i, ym in enumerate(months):
            w_sum = 0.0
            acc = 0.0
            for code, w in weights.items():
                rel_seq = prod_relatives.get(code)
                if rel_seq:
                    acc += w * rel_seq[i]
                    w_sum += w
            val = round(acc / w_sum, 2) if w_sum > 0 else round(100.0 * math.pow(1.0 + monthly_macro_drift, i), 2)
            mom = round(((val - prev_val) / prev_val) * 100.0, 2) if prev_val and prev_val > 0 else 0.0
            prev_val = val
            points.append(
                {
                    "index_type": idx_type,
                    "country_code": cc,
                    "month_ym": ym,
                    "index_value": val,
                    "mom_change_pct": mom,
                    "basket_items_count": len(weights),
                    "currency": ccy,
                }
            )

        first_idx = points[0]["index_value"] if points else 100.0
        last_idx = points[-1]["index_value"] if points else 100.0
        cum_pct = round(((last_idx - first_idx) / first_idx) * 100.0, 2) if first_idx > 0 else 0.0
        indices_out[idx_type] = {
            "index_type": idx_type,
            "label_pt": meta["label_pt"],
            "label_en": meta["label_en"],
            "country": cc,
            "currency": ccy,
            "current_index": last_idx,
            "cumulative_change_pct": cum_pct,
            "basket_weights": weights,
            "series": points,
        }

    return {
        "country": cc,
        "currency": ccy,
        "base_month": months[0] if months else None,
        "latest_month": months[-1] if months else None,
        "indices": indices_out,
    }


def forecast_product_prices(
    *,
    history_points: list[dict[str, Any]],
    horizon_months: int = 6,
    fallback_price: float = 0.0,
    annual_inflation_pct: float = 14.0,
    alpha: float = 0.45,
    beta: float = 0.25,
    phi: float = 0.88,
) -> dict[str, Any]:
    """Previsão mensal de preços via Holt's Damped Trend Exponential Smoothing (NumPy)."""
    horizon = max(1, min(24, int(horizon_months)))
    clean = [p for p in history_points if float(p.get("price") or 0) > 0]
    clean.sort(key=lambda x: str(x.get("date") or ""))

    if not clean:
        base_ym = datetime.now(timezone.utc).strftime("%Y-%m")
        anchor = max(1.0, float(fallback_price))
        monthly_drift = math.pow(1.0 + max(0.0, annual_inflation_pct) / 100.0, 1.0 / 12.0) - 1.0
        fc = []
        for h in range(1, horizon + 1):
            pred = anchor * math.pow(1.0 + monthly_drift, h)
            spread = pred * 0.06 * math.sqrt(h)
            fc.append(
                {
                    "date": _next_ym(base_ym, h),
                    "predicted_price": round(pred, 2),
                    "lower_bound": round(max(0.0, pred - 1.44 * spread), 2),
                    "upper_bound": round(pred + 1.44 * spread, 2),
                    "confidence": round(max(0.55, 0.84 - 0.02 * h), 2),
                }
            )
        return {
            "model_name": "macro_drift_anchor",
            "expected_change_pct": round(((fc[-1]["predicted_price"] - anchor) / anchor) * 100.0, 2) if anchor > 0 else 0.0,
            "residual_volatility_pct": 6.0,
            "forecast": fc,
        }

    vals = np.array([float(p["price"]) for p in clean], dtype=float)
    last_ym = str(clean[-1]["date"])
    n = len(vals)

    if n == 1:
        level = float(vals[0])
        monthly_drift = math.pow(1.0 + max(0.0, annual_inflation_pct) / 100.0, 1.0 / 12.0) - 1.0
        trend = level * monthly_drift
        sigma = max(level * 0.04, 1e-6)
    else:
        level = float(vals[0])
        trend = float(vals[1] - vals[0])
        # Limitar tendência inicial a ±6% ao mês para evitar explosão por ruído inicial
        max_init_trend = level * 0.06
        trend = max(-max_init_trend, min(max_init_trend, trend))
        residuals: list[float] = []
        for t in range(1, n):
            one_step = level + phi * trend
            err = float(vals[t]) - one_step
            residuals.append(err)
            prev_level = level
            level = alpha * float(vals[t]) + (1.0 - alpha) * one_step
            trend = beta * (level - prev_level) + (1.0 - beta) * phi * trend
        arr_res = np.array(residuals, dtype=float)
        raw_sigma = float(np.std(arr_res, ddof=1)) if len(arr_res) >= 2 else float(np.mean(np.abs(arr_res)))
        sigma = max(raw_sigma, float(vals[-1]) * 0.035)

    # Suavizar tendência extrema misturando levemente com deriva inflacionária AEO
    aeo_monthly_step = level * (math.pow(1.0 + max(0.0, annual_inflation_pct) / 100.0, 1.0 / 12.0) - 1.0)
    blended_trend = 0.70 * trend + 0.30 * aeo_monthly_step

    forecast_pts: list[dict[str, Any]] = []
    phi_cum = 0.0
    for h in range(1, horizon + 1):
        phi_cum += math.pow(phi, h)
        pred = max(0.01, level + phi_cum * blended_trend)
        # Banda de confiança 85% (z = 1.44) escalada por sqrt(h)
        half_band = 1.44 * sigma * math.sqrt(h)
        conf = round(max(0.55, min(0.95, 0.90 - 0.018 * h - (0.04 if n < 4 else 0.0))), 2)
        forecast_pts.append(
            {
                "date": _next_ym(last_ym, h),
                "predicted_price": round(pred, 2),
                "lower_bound": round(max(0.01, pred - half_band), 2),
                "upper_bound": round(pred + half_band, 2),
                "confidence": conf,
            }
        )

    last_actual = float(vals[-1])
    horizon_end = float(forecast_pts[-1]["predicted_price"])
    expected_chg = round(((horizon_end - last_actual) / last_actual) * 100.0, 2) if last_actual > 0 else 0.0
    vol_pct = round((sigma / last_actual) * 100.0, 2) if last_actual > 0 else 0.0

    return {
        "model_name": "holt_damped_numpy",
        "last_actual_price": round(last_actual, 2),
        "expected_change_pct": expected_chg,
        "residual_volatility_pct": vol_pct,
        "forecast": forecast_pts,
    }


def forecast_product_sales(
    *,
    product_code: str,
    product_name: str,
    country_code: str,
    province: str,
    currency: str,
    base_monthly_volume: float,
    price_forecast: list[dict[str, Any]],
    gdp_growth_pct: float = 3.5,
    start_ym: str | None = None,
) -> dict[str, Any]:
    """SalesForecast: combina previsão unitária de preço, rampa de capacidade, sazonalidade SADC e PIB AEO."""
    base_vol = max(1.0, float(base_monthly_volume))
    monthly_demand_growth = math.pow(1.0 + max(-2.0, min(15.0, gdp_growth_pct * 1.15)) / 100.0, 1.0 / 12.0) - 1.0
    base_ym = start_ym or datetime.now(timezone.utc).strftime("%Y-%m")

    items: list[dict[str, Any]] = []
    total_vol = 0.0
    total_rev = 0.0
    for idx, p_pt in enumerate(price_forecast, start=1):
        f_ym = str(p_pt.get("date") or _next_ym(base_ym, idx))
        try:
            cal_month = int(f_ym.split("-")[1])
        except Exception:
            cal_month = ((idx - 1) % 12) + 1

        seasonal = _SEASONAL_INDEX_BY_MONTH.get(cal_month, 1.0)
        # Curva logística suave de maturação comercial (78% M1 -> ~100% M6+)
        ramp = 0.78 + 0.22 * (1.0 - math.exp(-0.45 * idx))
        macro_mult = math.pow(1.0 + monthly_demand_growth, idx)
        pred_vol = round(base_vol * seasonal * ramp * macro_mult, 2)

        u_px = float(p_pt.get("predicted_price") or 0.0)
        lo_px = float(p_pt.get("lower_bound") or u_px * 0.88)
        hi_px = float(p_pt.get("upper_bound") or u_px * 1.12)

        pred_rev = round(pred_vol * u_px, 2)
        lo_rev = round((pred_vol * 0.90) * lo_px, 2)
        hi_rev = round((pred_vol * 1.10) * hi_px, 2)
        total_vol += pred_vol
        total_rev += pred_rev

        items.append(
            {
                "forecast_ym": f_ym,
                "predicted_volume": pred_vol,
                "unit_price": round(u_px, 2),
                "predicted_revenue": pred_rev,
                "lower_revenue": lo_rev,
                "upper_revenue": hi_rev,
                "seasonal_factor": seasonal,
                "confidence": round(max(0.55, float(p_pt.get("confidence") or 0.82) - 0.03), 2),
            }
        )

    return {
        "product_code": product_code,
        "product_name": product_name,
        "country": (country_code or "AO").upper(),
        "province": province or "Todas",
        "currency": currency,
        "model_name": "macro_seasonal_ramp",
        "gdp_growth_driver_pct": round(gdp_growth_pct, 2),
        "total_predicted_volume": round(total_vol, 2),
        "total_predicted_revenue": round(total_rev, 2),
        "forecast": items,
    }
