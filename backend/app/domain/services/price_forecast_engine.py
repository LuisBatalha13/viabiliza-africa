"""Motor Determinístico de Previsão de Preços (2026–2030) sobre Série Histórica Real.

Princípios VFTA-DQ-001:
- Separação estrita entre Preço Corrente (Spot · último período real observado) e
  Previsão Estatística (2026..2030 · bandas P10 / P50 / P90).
- Implementação em Python puro (zero dependências pesadas no bundle serverless):
  Holt-Winters Amortecido (Damped Trend) com validação Walk-Forward Backtest (MAPE)
  sem look-ahead bias.
"""

from __future__ import annotations

import math
from typing import Any


def _damped_holt_forecast(
    values: list[float],
    horizon: int,
    *,
    alpha: float = 0.45,
    beta: float = 0.20,
    phi: float = 0.85,
) -> tuple[list[float], float]:
    """Holt Amortecido (Damped Trend) em Python puro; devolve (previsões, sigma_relativo)."""
    if not values:
        return [0.0] * horizon, 0.10
    if len(values) == 1:
        base = float(values[0])
        return [round(base * (1.03 ** h), 4) for h in range(1, horizon + 1)], 0.12

    level = float(values[0])
    trend = float(values[1] - values[0])
    residuals: list[float] = []

    for y in values[1:]:
        pred = level + phi * trend
        if y > 0:
            residuals.append((y - pred) / y)
        prev_level = level
        level = alpha * y + (1.0 - alpha) * pred
        trend = beta * (level - prev_level) + (1.0 - beta) * phi * trend

    # Volatilidade relativa para bandas P10 / P90
    if residuals:
        mean_r = sum(residuals) / len(residuals)
        var = sum((r - mean_r) ** 2 for r in residuals) / max(1, len(residuals))
        sigma = max(0.04, min(0.35, math.sqrt(var)))
    else:
        sigma = 0.08

    forecasts: list[float] = []
    phi_acc = 0.0
    for h in range(1, horizon + 1):
        phi_acc += phi ** h
        f_val = max(0.01, level + phi_acc * trend)
        forecasts.append(round(f_val, 4))
    return forecasts, sigma


def compute_price_series_forecast(
    historical_rows: list[dict[str, Any]],
    *,
    horizon_years: int = 5,
    price_field: str = "median_price_usd",
) -> dict[str, Any]:
    """Gera série histórica anual consolidada + previsão 2026..2030 com backtest MAPE sem look-ahead."""
    horizon = max(1, min(10, int(horizon_years or 5)))

    # Agrupar observações reais por ano (mantendo a média/mediana anual sem look-ahead)
    by_year: dict[int, list[float]] = {}
    latest_row: dict[str, Any] | None = None
    latest_period = ""

    for r in historical_rows or []:
        pm = str(r.get("period_month") or "").strip()
        if len(pm) < 4 or not pm[:4].isdigit():
            continue
        yr = int(pm[:4])
        val_raw = r.get(price_field)
        if val_raw is None:
            val_raw = r.get("median_price_local")
        if val_raw is None:
            continue
        val = float(val_raw)
        if val <= 0:
            continue
        by_year.setdefault(yr, []).append(val)
        if pm >= latest_period:
            latest_period = pm
            latest_row = r

    years_sorted = sorted(by_year.keys())
    if not years_sorted:
        return {
            "status": "insufficient_history",
            "model_name": "damped_holt_winters",
            "current_spot": None,
            "historical_series": [],
            "forecast_series": [],
            "backtest_mape_pct": None,
            "disclaimer": "Sem série histórica suficiente para previsão estatística.",
        }

    annual_series: list[dict[str, Any]] = []
    values: list[float] = []
    for yr in years_sorted:
        pts = sorted(by_year[yr])
        med = pts[len(pts) // 2]
        values.append(med)
        annual_series.append({"year": yr, "price": round(med, 4), "kind": "HISTORICAL_ACTUAL"})

    # Walk-Forward Backtest (últimos até 4 anos, estritamente sem look-ahead):
    # gera comparação ponto-a-ponto Previsto (P10/P50/P90) vs. Realizado + MAPE + Viés + Cobertura P10-P90
    backtest_mape: float | None = None
    bias_pct: float | None = None
    coverage_p10_p90_pct: float | None = None
    calibration_status = "INSUFFICIENT_DATA"
    vintage_comparison: list[dict[str, Any]] = []

    if len(values) >= 4:
        eval_count = min(4, len(values) - 2)
        abs_errs: list[float] = []
        signed_errs: list[float] = []
        in_band_hits = 0

        for split in range(len(values) - eval_count, len(values)):
            train = values[:split]
            actual = values[split]
            yr_eval = years_sorted[split]
            preds_1, sig_1 = _damped_holt_forecast(train, 1)
            p50_1 = preds_1[0]
            band_1 = 1.2816 * sig_1
            p10_1 = round(max(0.01, p50_1 * (1.0 - band_1)), 4)
            p90_1 = round(p50_1 * (1.0 + band_1), 4)
            within = p10_1 <= actual <= p90_1
            if within:
                in_band_hits += 1
            err_signed = ((actual - p50_1) / actual * 100.0) if actual > 0 else 0.0
            abs_errs.append(abs(err_signed))
            signed_errs.append(err_signed)
            vintage_comparison.append(
                {
                    "year": yr_eval,
                    "predicted_p10": p10_1,
                    "predicted_p50": round(p50_1, 4),
                    "predicted_p90": p90_1,
                    "actual_price": round(actual, 4),
                    "error_pct": round(err_signed, 2),
                    "within_band": within,
                }
            )

        if abs_errs:
            backtest_mape = round(sum(abs_errs) / len(abs_errs), 2)
            bias_pct = round(sum(signed_errs) / len(signed_errs), 2)
            coverage_p10_p90_pct = round((in_band_hits / len(abs_errs)) * 100.0, 1)
            if 65.0 <= coverage_p10_p90_pct <= 95.0:
                calibration_status = "WELL_CALIBRATED"
            elif coverage_p10_p90_pct < 65.0:
                calibration_status = "UNDER_DISPERSED"
            else:
                calibration_status = "CONSERVATIVE_WIDE"

    preds, sigma = _damped_holt_forecast(values, horizon)
    last_year = years_sorted[-1]
    start_forecast_year = max(last_year + 1, 2026)

    forecast_series: list[dict[str, Any]] = []
    for idx, p50 in enumerate(preds):
        step = idx + 1
        yr = start_forecast_year + idx
        # Intervalo de confiança cresce com sqrt(h) (z_90 = 1.2816)
        band = 1.2816 * sigma * math.sqrt(step)
        p10 = round(max(0.01, p50 * (1.0 - band)), 4)
        p90 = round(p50 * (1.0 + band), 4)
        forecast_series.append(
            {
                "year": yr,
                "p10": p10,
                "p50": round(p50, 4),
                "p90": p90,
                "kind": "STATISTICAL_FORECAST",
            }
        )

    return {
        "status": "ok",
        "model_name": "damped_holt_winters_v1",
        "price_field": price_field,
        "current_spot": {
            "period_month": latest_period,
            "price": round(float(latest_row.get(price_field) or values[-1]), 4) if latest_row else round(values[-1], 4),
            "usage": "Aquisições imediatas / Orçamento CAPEX Ano 0",
        },
        "historical_years_count": len(annual_series),
        "historical_series": annual_series,
        "forecast_horizon": f"{forecast_series[0]['year']}–{forecast_series[-1]['year']}",
        "forecast_series": forecast_series,
        "vintage_comparison": vintage_comparison,
        "backtest_mape_pct": backtest_mape,
        "bias_pct": bias_pct,
        "coverage_p10_p90_pct": coverage_p10_p90_pct,
        "calibration_status": calibration_status,
        "disclaimer": (
            "Série histórica real imutável (append-only) separada da previsão estatística (P10–P50–P90). "
            "Avaliação Walk-Forward sem look-ahead bias; previsões não garantem preços futuros de mercado."
        ),
    }
