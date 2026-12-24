"""Motor de Calibração Empírica (Covariância PSD, Correlação, Volatilidade e Beta).

Rec #2 da Auditoria Quantitativa (VFTA-FIN-001):
- Calcula retornos logarítmicos, covariância amostral com *shrinkage* diagonal
  (tipo Ledoit-Wolf simplificado) e projecção PSD (semidefinida positiva) para
  uso em **Markowitz** e **Monte Carlo correlacionado**.
- Pure NumPy domain module — zero I/O, determinístico.
"""

from __future__ import annotations

from typing import Any

import numpy as np


def compute_log_returns(price_series: list[float]) -> np.ndarray:
    arr = np.asarray([float(p) for p in price_series], dtype=float)
    if arr.size < 2 or np.any(arr <= 0):
        return np.array([], dtype=float)
    return np.diff(np.log(arr))


def ensure_positive_semidefinite(matrix: np.ndarray, *, min_eig: float = 1e-8) -> np.ndarray:
    sym = 0.5 * (matrix + matrix.T)
    eigvals, eigvecs = np.linalg.eigh(sym)
    eigvals_clipped = np.clip(eigvals, min_eig, None)
    return (eigvecs @ np.diag(eigvals_clipped) @ eigvecs.T)


def calibrate_covariance_and_correlation(
    series_by_asset: dict[str, list[float]],
    *,
    periods_per_year: int = 252,
    shrinkage: float = 0.15,
) -> dict[str, Any]:
    """Estima matrizes empíricas anuais de covariância e correlação a partir de séries reais."""
    assets = list(series_by_asset.keys())
    if len(assets) < 2:
        return {"available": False, "reason": "min_2_assets_required"}

    rets_list = [compute_log_returns(series_by_asset[a]) for a in assets]
    min_len = min(len(r) for r in rets_list)
    if min_len < 5:
        return {"available": False, "reason": "min_5_return_observations_required", "n_obs": min_len}

    mat = np.vstack([r[-min_len:] for r in rets_list])  # (n_assets, n_obs)
    sample_cov = np.cov(mat, ddof=1)
    # Shrinkage diagonal para estabilidade em mercados pouco líquidos (SADC/BODIVA)
    alpha = max(0.0, min(1.0, float(shrinkage)))
    diag_target = np.diag(np.diag(sample_cov))
    shrunk_cov = (1.0 - alpha) * sample_cov + alpha * diag_target
    ann_cov = ensure_positive_semidefinite(shrunk_cov * float(periods_per_year))

    vols = np.sqrt(np.clip(np.diag(ann_cov), 1e-12, None))
    corr = ann_cov / np.outer(vols, vols)
    np.fill_diagonal(corr, 1.0)
    corr = np.clip(corr, -1.0, 1.0)

    return {
        "available": True,
        "assets": assets,
        "n_obs": int(min_len),
        "periods_per_year": int(periods_per_year),
        "shrinkage": alpha,
        "annualized_volatility": {a: round(float(vols[i]), 6) for i, a in enumerate(assets)},
        "covariance_matrix": [[round(float(x), 8) for x in row] for row in ann_cov],
        "correlation_matrix": [[round(float(x), 6) for x in row] for row in corr],
    }


def estimate_empirical_beta(
    asset_prices: list[float],
    benchmark_prices: list[float],
) -> float | None:
    """Estima beta empírico ``Cov(r_a, r_b) / Var(r_b)`` a partir de séries alinhadas."""
    ra = compute_log_returns(asset_prices)
    rb = compute_log_returns(benchmark_prices)
    n = min(len(ra), len(rb))
    if n < 5:
        return None
    ra_s = ra[-n:]
    rb_s = rb[-n:]
    var_b = float(np.var(rb_s, ddof=1))
    if var_b <= 1e-12:
        return None
    cov_ab = float(np.cov(ra_s, rb_s, ddof=1)[0, 1])
    return round(cov_ab / var_b, 4)
