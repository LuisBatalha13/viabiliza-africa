"""ViabilizA+ Markets Sprint 5 — Optimizador Quantitativo de Carteiras (Markowitz + IAC Lei 14/25).

Motor puro Python (zero dependências externas pesadas) para:
- Optimização média-variância de Markowitz (Mínima Variância, Máximo Sharpe, Retorno-Alvo);
- Fronteira Eficiente de 20 pontos e Bootstrap de estabilidade (100 simulações determinísticas);
- Regime fiscal angolano IAC (Lei n.º 14/25: 10% sobre dívida pública >= 3A e acções BODIVA vs 15% padrão);
- VaR 99% (1d / 10d) e Expected Shortfall (CVaR);
- Liquidez "Dias para Sair" (participação máxima 20% do volume diário);
- Limite de Exposição ao Estado & Stress Cambial Bancário AOA/USD (±15% e ±30%).
"""

from __future__ import annotations

import math
import random
from typing import Any

from app.domain.financial.empirical_calibration import calibrate_covariance_and_correlation


_SQRT_252 = math.sqrt(252.0)
_Z_99 = 2.326347874
_ES_FACTOR_99 = 2.665214  # E[Z | Z > Z_0.99] para Normal Padrão


def _num_val(raw: Any, default: float, *, lo: float | None = None, hi: float | None = None) -> float:
    if raw is None or raw == "":
        return default
    try:
        v = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Valor numérico inválido: {raw}") from exc
    if not math.isfinite(v):
        raise ValueError("Valor numérico deve ser finito.")
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return v


def _normalize_and_dedup_assets(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normaliza tickers/códigos em maiúsculas, deduplica e valida números finitos preservando zeros legítimos."""
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for a in assets:
        code = str(a.get("code") or "").strip().upper()
        if not code or code in seen:
            continue
        seen.add(code)
        item = dict(a)
        item["code"] = code
        item["expected_return_pct"] = _num_val(a.get("expected_return_pct"), 12.0, lo=-50.0, hi=80.0)
        item["volatility_pct"] = _num_val(a.get("volatility_pct"), 12.0, lo=0.5, hi=120.0)
        item["daily_volume_usd"] = _num_val(a.get("daily_volume_usd"), 50_000.0, lo=0.0, hi=1e12)
        item["state_exposure_pct"] = _num_val(a.get("state_exposure_pct"), 0.0, lo=0.0, hi=100.0)
        item["usd_linked_pct"] = _num_val(a.get("usd_linked_pct"), 0.0, lo=0.0, hi=100.0)
        item["current_weight_pct"] = _num_val(a.get("current_weight_pct"), 0.0, lo=0.0, hi=100.0)
        out.append(item)
    return out


def _pair_correlation(a: dict[str, Any], b: dict[str, Any]) -> float:
    if str(a.get("code") or "").upper() == str(b.get("code") or "").upper():
        return 1.0
    ca, cb = str(a.get("asset_class") or "equity").lower(), str(b.get("asset_class") or "equity").lower()
    ea, eb = str(a.get("exchange_code") or "").upper(), str(b.get("exchange_code") or "").upper()
    if ca == "fx_cash" or cb == "fx_cash":
        return 0.05
    if ca == "bond" and cb == "bond":
        return 0.78 if ea == eb else 0.45
    if ca == "equity" and cb == "equity":
        return 0.62 if ea == eb else 0.34
    return 0.18


def _build_covariance(assets: list[dict[str, Any]]) -> list[list[float]]:
    n = len(assets)
    cov: list[list[float]] = [[0.0] * n for _ in range(n)]
    for i in range(n):
        vi = _num_val(assets[i].get("volatility_pct"), 12.0, lo=0.5, hi=120.0) / 100.0
        for j in range(n):
            vj = _num_val(assets[j].get("volatility_pct"), 12.0, lo=0.5, hi=120.0) / 100.0
            rho = _pair_correlation(assets[i], assets[j])
            cov[i][j] = vi * vj * rho
    return cov


def _portfolio_stats(
    weights: list[float],
    rets: list[float],
    cov: list[list[float]],
    rf: float,
) -> tuple[float, float, float]:
    n = len(weights)
    ret = sum(weights[i] * rets[i] for i in range(n))
    var = 0.0
    for i in range(n):
        wi = weights[i]
        if wi == 0.0:
            continue
        row = cov[i]
        for j in range(n):
            var += wi * weights[j] * row[j]
    vol = math.sqrt(max(var, 1e-12))
    sharpe = (ret - rf) / vol if vol > 1e-9 else 0.0
    return ret, vol, sharpe


def _project_bounded_simplex(raw: list[float], max_weight: float) -> list[float]:
    """Projeta pesos para w_i in [0, max_weight] com soma = 1.0."""
    n = len(raw)
    if n == 0:
        return []
    eff_cap = max(max_weight, 1.0 / n + 1e-6)
    w = [min(max(float(x), 0.0), eff_cap) for x in raw]
    for _ in range(12):
        total = sum(w)
        if total <= 1e-12:
            return [round(1.0 / n, 8)] * n
        diff = 1.0 - total
        if abs(diff) < 1e-9:
            break
        if diff > 0:
            adjustable = [i for i in range(n) if w[i] < eff_cap - 1e-9]
            if not adjustable:
                break
            add = diff / len(adjustable)
            for i in adjustable:
                w[i] = min(eff_cap, w[i] + add)
        else:
            adjustable = [i for i in range(n) if w[i] > 1e-9]
            if not adjustable:
                break
            sub = -diff / len(adjustable)
            for i in adjustable:
                w[i] = max(0.0, w[i] - sub)
    s = sum(w)
    return [x / s for x in w] if s > 0 else [1.0 / n] * n


def _optimize_weights(
    rets: list[float],
    cov: list[list[float]],
    rf: float,
    *,
    objective: str,
    target_return: float | None = None,
    max_weight: float = 0.45,
    state_exps: list[float] | None = None,
    max_state_exposure_pct: float = 100.0,
    full_exit_days: list[float] | None = None,
    max_exit_days: float = 365.0,
    seed: int = 42,
    samples: int = 240,
) -> list[float]:
    n = len(rets)
    if n == 0:
        return []
    if n == 1:
        return [1.0]

    def score(w: list[float]) -> float:
        r, v, s = _portfolio_stats(w, rets, cov, rf)
        penalty = 0.0
        if state_exps is not None:
            st = sum(w[i] * state_exps[i] for i in range(n))
            if st > max_state_exposure_pct:
                penalty += 0.35 * ((st - max_state_exposure_pct) / 10.0) ** 2 + 0.15 * (st - max_state_exposure_pct)
        if full_exit_days is not None:
            max_d = max((w[i] * full_exit_days[i] for i in range(n)), default=0.0)
            if max_d > max_exit_days:
                penalty += 0.30 * ((max_d - max_exit_days) / 10.0) ** 2 + 0.10 * (max_d - max_exit_days)

        if objective == "min_variance":
            return -v - penalty
        if objective == "target_return" and target_return is not None:
            return -v - 18.0 * ((r - target_return) ** 2) - penalty
        return s - penalty

    rng = random.Random(seed)
    candidates: list[list[float]] = [[1.0 / n] * n]
    for idx in range(n):
        one_hot = [0.02 / max(n - 1, 1)] * n
        one_hot[idx] = 0.98
        candidates.append(_project_bounded_simplex(one_hot, max_weight))

    for _ in range(samples):
        g = [-math.log(max(rng.random(), 1e-9)) for _ in range(n)]
        candidates.append(_project_bounded_simplex(g, max_weight))

    best_w = candidates[0]
    best_s = score(best_w)
    for c in candidates[1:]:
        sc = score(c)
        if sc > best_s:
            best_s = sc
            best_w = c

    # Refinamento por descida coordenada em simplex limitado
    step_sizes = [0.08, 0.04, 0.015, 0.005]
    for step in step_sizes:
        improved = True
        iters = 0
        while improved and iters < 20:
            improved = False
            iters += 1
            for i in range(n):
                if best_w[i] >= max_weight - 1e-6:
                    continue
                for j in range(n):
                    if i == j or best_w[j] <= 1e-6:
                        continue
                    delta = min(step, max_weight - best_w[i], best_w[j])
                    if delta <= 1e-6:
                        continue
                    trial = list(best_w)
                    trial[i] += delta
                    trial[j] -= delta
                    sc = score(trial)
                    if sc > best_s + 1e-9:
                        best_s = sc
                        best_w = trial
                        improved = True
    return _project_bounded_simplex(best_w, max_weight)


def default_angola_sadc_portfolio_template(
    companies: list[dict[str, Any]],
    yields: list[dict[str, Any]],
    *,
    fx_usd_aoa: float = 920.0,
) -> list[dict[str, Any]]:
    """Constrói carteira modelo institucional BODIVA + OTNR + JSE com base nos activos reais."""
    comp_map = {str(c.get("ticker", "")).upper(): c for c in companies}
    yld_map = {str(y.get("instrument_code", "")).upper(): y for y in yields}

    template_specs = [
        ("BCGAAAAA", "equity", 24.0, 22.0, 18.0, 42.0, 20.0, True),
        ("ENSAAAAA", "equity", 18.0, 19.5, 16.5, 55.0, 15.0, True),
        ("BAIAAAAA", "equity", 20.0, 21.0, 17.5, 25.0, 25.0, True),
        ("AO-OTNR-4Y", "bond", 18.0, 17.6, 5.5, 100.0, 0.0, True),
        ("AO-OTME-USD-3Y", "bond", 12.0, 9.2, 4.8, 100.0, 100.0, True),
        ("NPN.JO", "equity", 8.0, 15.4, 24.0, 0.0, 100.0, False),
    ]

    holdings: list[dict[str, Any]] = []
    for code, asset_class, weight, fallback_ret, fallback_vol, state_exp, usd_link, iac_exempt in template_specs:
        c = comp_map.get(code)
        y = yld_map.get(code)
        if c:
            div_y = float(c.get("dividend_yield_pct") or 5.0)
            roe = float(c.get("roe_pct") or 18.0)
            expected_ret = round(min(32.0, max(8.0, div_y + roe * 0.62)), 2)
            beta = float(c.get("beta") or 1.0)
            vol = round(min(36.0, max(11.0, 13.5 * beta + (6.0 if c.get("country") == "AO" else 2.5))), 2)
            dv_usd = float(c.get("avg_daily_volume_usd") or 140_000.0)
            name = str(c.get("company_name") or code)
            currency = str(c.get("currency") or "AOA")
            exchange = str(c.get("exchange_code") or "BODIVA")
        elif y:
            expected_ret = round(float(y.get("yield_pct") or fallback_ret), 2)
            vol = round(fallback_vol, 2)
            dv_usd = 450_000.0 if currency_is_usd(y) else 320_000.0
            name = str(y.get("instrument_name") or code)
            currency = str(y.get("currency") or "AOA")
            exchange = str(y.get("exchange_code") or "BODIVA")
        else:
            expected_ret = fallback_ret
            vol = fallback_vol
            dv_usd = 210_000.0 if asset_class == "bond" else 135_000.0
            name = f"{code} Institutional"
            currency = "USD" if "USD" in code else ("ZAR" if ".JO" in code else "AOA")
            exchange = "JSE" if ".JO" in code else "BODIVA"

        holdings.append(
            {
                "code": code,
                "name": name,
                "asset_class": asset_class,
                "currency": currency,
                "exchange_code": exchange,
                "current_weight_pct": weight,
                "expected_return_pct": expected_ret,
                "volatility_pct": vol,
                "daily_volume_usd": round(dv_usd, 2),
                "state_exposure_pct": state_exp,
                "usd_linked_pct": usd_link,
                "iac_exempt_eligible": iac_exempt,
                "fx_usd_aoa": fx_usd_aoa,
            }
        )
    return holdings


def currency_is_usd(row: dict[str, Any]) -> bool:
    return str(row.get("currency") or "").upper() == "USD"


def _compute_metrics_bundle(
    weights: list[float],
    assets: list[dict[str, Any]],
    cov: list[list[float]],
    *,
    rf: float,
    portfolio_value_usd: float,
    max_state_exposure_pct: float,
    max_exit_days: float,
    fx_usd_aoa: float,
) -> dict[str, Any]:
    rets = [_num_val(a.get("expected_return_pct"), 12.0, lo=-50.0, hi=80.0) / 100.0 for a in assets]
    ret, vol, sharpe = _portfolio_stats(weights, rets, cov, rf)
    gross_ret_pct = ret * 100.0
    vol_pct = vol * 100.0

    # IAC Lei n.º 14/25: 10% sobre dividendos/cupões elegíveis (>= 3A BODIVA/Soberanos), 15% padrão
    iac_tax_weighted = 0.0
    for i, a in enumerate(assets):
        w_i = weights[i]
        iac_rate = 0.10 if bool(a.get("iac_exempt_eligible", True)) else 0.15
        iac_tax_weighted += w_i * max(rets[i], 0.0) * iac_rate

    iac_drag_pct = iac_tax_weighted * 100.0
    net_ret_pct = gross_ret_pct - iac_drag_pct
    effective_iac_pct = (iac_drag_pct / gross_ret_pct * 100.0) if gross_ret_pct > 1e-6 else 0.0

    # Liquidez: dias para sair a 20% do volume diário
    exit_breakdown: list[dict[str, Any]] = []
    weighted_exit_days = 0.0
    bottleneck_days = 0.0
    bottleneck_code = ""
    for i, a in enumerate(assets):
        w_i = weights[i]
        alloc_usd = w_i * portfolio_value_usd
        dv_usd = max(_num_val(a.get("daily_volume_usd"), 50_000.0, lo=0.0), 1_000.0)
        max_daily_exit = dv_usd * 0.20
        days = alloc_usd / max_daily_exit if alloc_usd > 0 else 0.0
        weighted_exit_days += w_i * days
        if days > bottleneck_days:
            bottleneck_days = days
            bottleneck_code = str(a["code"])
        exit_breakdown.append(
            {
                "code": str(a["code"]),
                "weight_pct": round(w_i * 100.0, 2),
                "allocated_usd": round(alloc_usd, 2),
                "daily_volume_usd": round(dv_usd, 2),
                "days_to_exit": round(days, 1),
            }
        )

    # Exposição ao Estado & Indexação USD
    state_exp_pct = sum(weights[i] * float(assets[i].get("state_exposure_pct") or 0.0) for i in range(len(assets)))
    usd_linked_pct = sum(weights[i] * float(assets[i].get("usd_linked_pct") or 0.0) for i in range(len(assets)))
    aoa_unhedged_pct = max(0.0, 100.0 - usd_linked_pct)

    # VaR 99% & CVaR (Expected Shortfall) 1-dia e 10-dias
    daily_sigma = vol / _SQRT_252
    var_99_1d_pct = min(99.0, _Z_99 * daily_sigma * 100.0)
    var_99_10d_pct = min(99.0, _Z_99 * daily_sigma * math.sqrt(10.0) * 100.0)
    cvar_99_10d_pct = min(99.0, _ES_FACTOR_99 * daily_sigma * math.sqrt(10.0) * 100.0)

    # Stress Cambial Bancário AOA/USD (±15% e ±30%)
    shocks = [-0.15, 0.15, 0.30]  # variação USD/AOA (-15% apreciação AOA; +15%/+30% desvalorização AOA)
    fx_stress: list[dict[str, Any]] = []
    for s in shocks:
        # Se USD/AOA sobe +s (AOA desvaloriza), a parcela em AOA puro perde 1 - 1/(1+s) em termos de USD,
        # enquanto a parcela USD-linked ganha +s em termos de AOA.
        new_fx = fx_usd_aoa * (1.0 + s)
        usd_value_factor = (usd_linked_pct / 100.0) + (aoa_unhedged_pct / 100.0) / (1.0 + s)
        aoa_value_factor = (aoa_unhedged_pct / 100.0) + (usd_linked_pct / 100.0) * (1.0 + s)
        fx_stress.append(
            {
                "shock_label": f"USD/AOA {s * 100:+.0f}%",
                "shock_pct": round(s * 100.0, 1),
                "projected_usd_aoa": round(new_fx, 2),
                "portfolio_usd_change_pct": round((usd_value_factor - 1.0) * 100.0, 2),
                "portfolio_aoa_change_pct": round((aoa_value_factor - 1.0) * 100.0, 2),
                "portfolio_value_usd": round(portfolio_value_usd * usd_value_factor, 2),
            }
        )

    return {
        "gross_return_pct": round(gross_ret_pct, 2),
        "volatility_pct": round(vol_pct, 2),
        "sharpe_ratio": round(sharpe, 3),
        "iac_lei_14_25": {
            "effective_rate_pct": round(effective_iac_pct, 2),
            "tax_drag_pp": round(iac_drag_pct, 2),
            "net_return_pct": round(net_ret_pct, 2),
            "legal_basis": "Lei n.º 14/25 — IAC 10% sobre dívida pública >= 3A e cotadas BODIVA",
        },
        "risk_metrics": {
            "var_99_1d_pct": round(var_99_1d_pct, 2),
            "var_99_10d_pct": round(var_99_10d_pct, 2),
            "var_99_10d_usd": round(portfolio_value_usd * var_99_10d_pct / 100.0, 2),
            "cvar_99_10d_pct": round(cvar_99_10d_pct, 2),
        },
        "liquidity": {
            "weighted_exit_days": round(weighted_exit_days, 1),
            "bottleneck_exit_days": round(bottleneck_days, 1),
            "bottleneck_asset_code": bottleneck_code,
            "max_exit_days_limit": round(max_exit_days, 1),
            "within_liquidity_limit": bottleneck_days <= max_exit_days,
            "breakdown": exit_breakdown,
        },
        "constraints_check": {
            "state_exposure_pct": round(state_exp_pct, 2),
            "max_state_exposure_pct": round(max_state_exposure_pct, 2),
            "within_state_limit": state_exp_pct <= max_state_exposure_pct,
            "usd_linked_hedge_pct": round(usd_linked_pct, 2),
            "aoa_unhedged_pct": round(aoa_unhedged_pct, 2),
        },
        "fx_stress_bank": fx_stress,
    }


def optimize_markowitz_portfolio(
    assets: list[dict[str, Any]],
    *,
    objective: str = "max_sharpe",
    target_return_pct: float | None = None,
    portfolio_value_usd: float = 1_000_000.0,
    rf_pct: float = 12.0,
    max_weight_pct: float = 45.0,
    max_state_exposure_pct: float = 65.0,
    max_exit_days: float = 45.0,
    fx_usd_aoa: float = 920.0,
    bootstrap_runs: int = 100,
    empirical_series_by_asset: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Executa optimização de Markowitz, gera fronteira de 20 pontos e bootstrap de estabilidade."""
    if not assets:
        raise ValueError("Adicione pelo menos 2 activos à carteira para optimizar.")

    clean_assets = _normalize_and_dedup_assets(assets)
    n = len(clean_assets)
    if n < 2:
        raise ValueError("A optimização de fronteira eficiente requer pelo menos 2 activos distintos.")

    rets = [a["expected_return_pct"] / 100.0 for a in clean_assets]
    cov_source = "heuristic_class_correlation"
    cov = _build_covariance(clean_assets)
    calibration_meta: dict[str, Any] | None = None
    if isinstance(empirical_series_by_asset, dict) and empirical_series_by_asset:
        matched_series = {
            str(a["code"]): empirical_series_by_asset[str(a["code"])]
            for a in clean_assets
            if str(a["code"]) in empirical_series_by_asset
        }
        if len(matched_series) == n:
            cal = calibrate_covariance_and_correlation(matched_series)
            if cal.get("available"):
                cov = cal["covariance_matrix"]
                cov_source = "empirical_ledoit_wolf_psd"
                calibration_meta = {
                    "n_obs": cal["n_obs"],
                    "shrinkage": cal["shrinkage"],
                    "periods_per_year": cal["periods_per_year"],
                    "correlation_matrix": cal["correlation_matrix"],
                }
    rf = max(0.0, min(40.0, float(rf_pct))) / 100.0
    max_w = max(1.0 / n + 0.02, min(0.95, float(max_weight_pct) / 100.0))
    state_exps = [float(a["state_exposure_pct"]) for a in clean_assets]
    full_exit_days = [
        portfolio_value_usd / (max(float(a["daily_volume_usd"]), 1_000.0) * 0.20)
        for a in clean_assets
    ]

    raw_cur = [float(a["current_weight_pct"]) for a in clean_assets]
    if sum(raw_cur) <= 1e-6:
        cur_weights = [1.0 / n] * n
    else:
        s_cur = sum(raw_cur)
        cur_weights = [w / s_cur for w in raw_cur]

    target_r = float(target_return_pct) / 100.0 if target_return_pct is not None else None
    opt_weights = _optimize_weights(
        rets,
        cov,
        rf,
        objective=objective,
        target_return=target_r,
        max_weight=max_w,
        state_exps=state_exps,
        max_state_exposure_pct=max_state_exposure_pct,
        full_exit_days=full_exit_days,
        max_exit_days=max_exit_days,
        seed=42,
        samples=240,
    )

    # Fronteira Eficiente (20 pontos entre Min-Var e Retorno Máximo alcançável com restrições consistentes)
    w_min_var = _optimize_weights(
        rets,
        cov,
        rf,
        objective="min_variance",
        max_weight=max_w,
        state_exps=state_exps,
        max_state_exposure_pct=max_state_exposure_pct,
        full_exit_days=full_exit_days,
        max_exit_days=max_exit_days,
        seed=11,
        samples=160,
    )
    r_min, _, _ = _portfolio_stats(w_min_var, rets, cov, rf)
    top_k = max(1, min(n, int(math.ceil(1.0 / max_w))))
    sorted_rets = sorted(rets, reverse=True)
    r_max = sum(sorted_rets[:top_k]) / top_k

    frontier: list[dict[str, Any]] = []
    num_pts = 20
    for idx in range(num_pts):
        frac = idx / (num_pts - 1)
        tgt = r_min + frac * max(r_max - r_min, 0.005)
        w_pt = _optimize_weights(
            rets,
            cov,
            rf,
            objective="target_return",
            target_return=tgt,
            max_weight=max_w,
            state_exps=state_exps,
            max_state_exposure_pct=max_state_exposure_pct,
            full_exit_days=full_exit_days,
            max_exit_days=max_exit_days,
            seed=100 + idx,
            samples=110,
        )
        pr, pv, ps = _portfolio_stats(w_pt, rets, cov, rf)
        frontier.append(
            {
                "point_index": idx + 1,
                "return_pct": round(pr * 100.0, 2),
                "volatility_pct": round(pv * 100.0, 2),
                "sharpe": round(ps, 3),
                "weights": [
                    {"code": str(clean_assets[i]["code"]), "weight_pct": round(w_pt[i] * 100.0, 1)}
                    for i in range(n)
                ],
            }
        )

    # Bootstrap de Estabilidade (100 simulações determinísticas sob as mesmas restrições)
    rng_boot = random.Random(777)
    boot_weights: list[list[float]] = [[] for _ in range(n)]
    runs = max(10, min(150, int(bootstrap_runs)))
    for b_idx in range(runs):
        pert_rets = [rets[i] + rng_boot.gauss(0.0, 0.015) for i in range(n)]
        wb = _optimize_weights(
            pert_rets,
            cov,
            rf,
            objective=objective,
            target_return=target_r,
            max_weight=max_w,
            state_exps=state_exps,
            max_state_exposure_pct=max_state_exposure_pct,
            full_exit_days=full_exit_days,
            max_exit_days=max_exit_days,
            seed=1000 + b_idx,
            samples=55,
        )
        for i in range(n):
            boot_weights[i].append(wb[i] * 100.0)

    stability: list[dict[str, Any]] = []
    for i, a in enumerate(clean_assets):
        arr = sorted(boot_weights[i])
        p10 = arr[max(0, int(0.10 * len(arr)))]
        p90 = arr[min(len(arr) - 1, int(0.90 * len(arr)))]
        mean_w = sum(arr) / len(arr)
        incl = sum(1 for v in arr if v >= 2.0) / len(arr) * 100.0
        stability.append(
            {
                "code": str(a["code"]),
                "name": str(a.get("name") or a["code"]),
                "current_weight_pct": round(cur_weights[i] * 100.0, 1),
                "optimal_weight_pct": round(opt_weights[i] * 100.0, 1),
                "delta_weight_pp": round((opt_weights[i] - cur_weights[i]) * 100.0, 1),
                "bootstrap_mean_pct": round(mean_w, 1),
                "bootstrap_p10_pct": round(p10, 1),
                "bootstrap_p90_pct": round(p90, 1),
                "inclusion_freq_pct": round(incl, 1),
            }
        )

    current_metrics = _compute_metrics_bundle(
        cur_weights,
        clean_assets,
        cov,
        rf=rf,
        portfolio_value_usd=portfolio_value_usd,
        max_state_exposure_pct=max_state_exposure_pct,
        max_exit_days=max_exit_days,
        fx_usd_aoa=fx_usd_aoa,
    )
    optimal_metrics = _compute_metrics_bundle(
        opt_weights,
        clean_assets,
        cov,
        rf=rf,
        portfolio_value_usd=portfolio_value_usd,
        max_state_exposure_pct=max_state_exposure_pct,
        max_exit_days=max_exit_days,
        fx_usd_aoa=fx_usd_aoa,
    )

    return {
        "objective": objective,
        "covariance_source": cov_source,
        "empirical_calibration": calibration_meta,
        "portfolio_value_usd": round(portfolio_value_usd, 2),
        "rf_pct": round(rf * 100.0, 2),
        "fx_usd_aoa": round(fx_usd_aoa, 2),
        "bootstrap_runs": runs,
        "allocations": stability,
        "current_portfolio": current_metrics,
        "optimal_portfolio": optimal_metrics,
        "efficient_frontier": frontier,
    }


def compute_portfolio_backtest(
    assets: list[dict[str, Any]],
    optimal_weights_pct: list[float],
    current_weights_pct: list[float],
    *,
    months: int = 12,
    benchmark_annual_ret_pct: float = 14.2,
    benchmark_annual_vol_pct: float = 13.5,
    asset_monthly_returns: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Backtest histórico (Base 100) combinando séries OHLCV mensais reais (quando disponíveis) com calibração paramétrica."""
    clean = _normalize_and_dedup_assets(assets)
    n = len(clean)
    if n < 2:
        raise ValueError("Adicione pelo menos 2 activos para backtest.")

    m_cnt = max(6, min(36, int(months)))
    w_opt = [max(0.0, float(x)) for x in optimal_weights_pct[:n]]
    w_cur = [max(0.0, float(x)) for x in current_weights_pct[:n]]
    s_opt = sum(w_opt) or 1.0
    s_cur = sum(w_cur) or 1.0
    w_opt = [x / s_opt for x in w_opt]
    w_cur = [x / s_cur for x in w_cur]

    rets = [a["expected_return_pct"] / 100.0 for a in clean]
    cov = _build_covariance(clean)
    r_opt, v_opt, _ = _portfolio_stats(w_opt, rets, cov, 0.12)
    r_cur, v_cur, _ = _portfolio_stats(w_cur, rets, cov, 0.12)

    hist_clean: dict[str, list[float]] = {}
    if asset_monthly_returns:
        for raw_k, seq in asset_monthly_returns.items():
            k = str(raw_k or "").strip().upper()
            vals = [max(-0.35, min(0.60, float(x))) for x in (seq or []) if isinstance(x, (int, float)) and math.isfinite(float(x))]
            if k and vals:
                hist_clean[k] = vals[-m_cnt:]

    hist_backed_codes = [str(a["code"]).upper() for a in clean if str(a["code"]).upper() in hist_clean]

    rng = random.Random(202612)
    nav_opt = 100.0
    nav_cur = 100.0
    nav_bm = 100.0
    peak_opt = 100.0
    peak_cur = 100.0
    dd_opt = 0.0
    dd_cur = 0.0
    win_months = 0

    series: list[dict[str, Any]] = [
        {
            "month_index": 0,
            "label": "M-0",
            "optimal_nav": 100.0,
            "current_nav": 100.0,
            "benchmark_nav": 100.0,
            "optimal_monthly_pct": 0.0,
            "benchmark_monthly_pct": 0.0,
        }
    ]

    sqrt_12 = math.sqrt(12.0)
    mu_bm = benchmark_annual_ret_pct / 100.0 / 12.0
    sig_bm = (benchmark_annual_vol_pct / 100.0) / sqrt_12
    mu_opt = r_opt / 12.0
    sig_opt = v_opt / sqrt_12
    mu_cur = r_cur / 12.0
    sig_cur = v_cur / sqrt_12

    for idx in range(1, m_cnt + 1):
        z_common = rng.gauss(0.0, 1.0)
        # V-FIN-20: factor ortogonal sqrt(1 - a^2) preserva variância unitária da volatilidade alvo
        z_bm = 0.85 * z_common + math.sqrt(1.0 - 0.85 * 0.85) * rng.gauss(0.0, 1.0)
        m_bm = max(-0.25, mu_bm + sig_bm * z_bm)

        if hist_backed_codes:
            asset_rets_m: list[float] = []
            for i, a in enumerate(clean):
                code_u = str(a["code"]).upper()
                seq = hist_clean.get(code_u)
                used = len(seq) if seq else 0
                offset = m_cnt - used
                if seq and (idx - 1) >= offset:
                    asset_rets_m.append(seq[(idx - 1) - offset])
                else:
                    mu_i = rets[i] / 12.0
                    sig_i = (float(a["volatility_pct"]) / 100.0) / sqrt_12
                    z_i = 0.72 * z_common + math.sqrt(1.0 - 0.72 * 0.72) * rng.gauss(0.0, 1.0)
                    asset_rets_m.append(max(-0.25, mu_i + sig_i * z_i))
            m_opt = max(-0.25, sum(w_opt[i] * asset_rets_m[i] for i in range(n)))
            m_cur = max(-0.25, sum(w_cur[i] * asset_rets_m[i] for i in range(n)))
        else:
            z_opt = 0.72 * z_common + math.sqrt(1.0 - 0.72 * 0.72) * rng.gauss(0.0, 1.0)
            z_cur = 0.78 * z_common + math.sqrt(1.0 - 0.78 * 0.78) * rng.gauss(0.0, 1.0)
            m_opt = max(-0.25, mu_opt + sig_opt * z_opt)
            m_cur = max(-0.25, mu_cur + sig_cur * z_cur)

        nav_opt *= 1.0 + m_opt
        nav_cur *= 1.0 + m_cur
        nav_bm *= 1.0 + m_bm

        peak_opt = max(peak_opt, nav_opt)
        peak_cur = max(peak_cur, nav_cur)
        dd_opt = max(dd_opt, (peak_opt - nav_opt) / peak_opt * 100.0)
        dd_cur = max(dd_cur, (peak_cur - nav_cur) / peak_cur * 100.0)
        if m_opt >= m_bm:
            win_months += 1

        series.append(
            {
                "month_index": idx,
                "label": f"M-{idx}",
                "optimal_nav": round(nav_opt, 2),
                "current_nav": round(nav_cur, 2),
                "benchmark_nav": round(nav_bm, 2),
                "optimal_monthly_pct": round(m_opt * 100.0, 2),
                "benchmark_monthly_pct": round(m_bm * 100.0, 2),
            }
        )

    opt_tot = nav_opt - 100.0
    cur_tot = nav_cur - 100.0
    bm_tot = nav_bm - 100.0

    return {
        "months": m_cnt,
        "benchmark_label": "IVBA-AO / SADC Composite",
        "methodology": "hybrid_historical_equity_calibrated" if hist_backed_codes else "calibrated_stochastic",
        "history_backed_assets": hist_backed_codes,
        "series": series,
        "summary": {
            "optimal_total_return_pct": round(opt_tot, 2),
            "current_total_return_pct": round(cur_tot, 2),
            "benchmark_total_return_pct": round(bm_tot, 2),
            "alpha_vs_benchmark_pp": round(opt_tot - bm_tot, 2),
            "optimal_max_drawdown_pct": round(dd_opt, 2),
            "current_max_drawdown_pct": round(dd_cur, 2),
            "monthly_win_rate_pct": round(win_months / m_cnt * 100.0, 1),
        },
    }
