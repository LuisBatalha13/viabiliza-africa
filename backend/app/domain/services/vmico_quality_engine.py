"""V-MICO Statistical Quality & Outlier Engine (Z-Score, IQR & MAD em NumPy).

Classifica observações de preço como VALID, SUSPECT ou OUTLIER antes de alimentarem
os índices médios de mercado e modelos paramétricos de orçamentação.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class QualityAssessment:
    quality_status: str  # VALID | SUSPECT | OUTLIER
    z_score: float
    iqr_lower: float | None
    iqr_upper: float | None
    median_usd: float
    mean_usd: float
    std_usd: float
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "quality_status": self.quality_status,
            "z_score": self.z_score,
            "iqr_lower": self.iqr_lower,
            "iqr_upper": self.iqr_upper,
            "median_usd": self.median_usd,
            "mean_usd": self.mean_usd,
            "std_usd": self.std_usd,
            "reason": self.reason,
        }


def classify_price_observation(
    *,
    candidate_price_usd: float,
    peer_prices_usd: list[float],
    reference_price_usd: float | None = None,
) -> QualityAssessment:
    """Classifica um preço unitário (em USD) face aos pares do mesmo produto/mercado."""
    cand = float(candidate_price_usd)
    if cand <= 0:
        return QualityAssessment(
            quality_status="OUTLIER",
            z_score=0.0,
            iqr_lower=None,
            iqr_upper=None,
            median_usd=0.0,
            mean_usd=0.0,
            std_usd=0.0,
            reason="Preço não positivo rejeitado.",
        )

    clean_peers = [float(p) for p in peer_prices_usd if p is not None and float(p) > 0]
    if not clean_peers and reference_price_usd and reference_price_usd > 0:
        clean_peers = [float(reference_price_usd)]

    if not clean_peers:
        return QualityAssessment(
            quality_status="VALID",
            z_score=0.0,
            iqr_lower=None,
            iqr_upper=None,
            median_usd=round(cand, 4),
            mean_usd=round(cand, 4),
            std_usd=0.0,
            reason="Primeira observação registada neste mercado.",
        )

    arr = np.array(clean_peers, dtype=float)
    median_val = float(np.median(arr))
    mean_val = float(np.mean(arr))
    std_val = float(np.std(arr, ddof=1)) if len(arr) >= 2 else 0.0

    # Se série tiver menos de 3 pontos ou desvio padrão quase nulo, proteger por razão de referência
    if len(arr) < 3 or std_val <= max(1e-9, mean_val * 0.01):
        anchor = median_val if median_val > 0 else mean_val
        ratio = cand / anchor if anchor > 0 else 1.0
        # Z-score sintético sobre banda conservadora de ±25% quando amostras são homogéneas
        synthetic_std = max(1e-6, anchor * 0.25)
        z = round((cand - anchor) / synthetic_std, 4)
        if ratio >= 3.0 or ratio <= 0.30:
            return QualityAssessment(
                quality_status="OUTLIER",
                z_score=z,
                iqr_lower=round(anchor * 0.55, 4),
                iqr_upper=round(anchor * 1.45, 4),
                median_usd=round(median_val, 4),
                mean_usd=round(mean_val, 4),
                std_usd=round(std_val, 4),
                reason=f"Desvio extremo face à âncora de mercado ({ratio:.2f}x).",
            )
        if ratio >= 1.85 or ratio <= 0.52:
            return QualityAssessment(
                quality_status="SUSPECT",
                z_score=z,
                iqr_lower=round(anchor * 0.55, 4),
                iqr_upper=round(anchor * 1.45, 4),
                median_usd=round(median_val, 4),
                mean_usd=round(mean_val, 4),
                std_usd=round(std_val, 4),
                reason=f"Discrepância moderada ({ratio:.2f}x da mediana); requer verificação.",
            )
        return QualityAssessment(
            quality_status="VALID",
            z_score=z,
            iqr_lower=round(anchor * 0.55, 4),
            iqr_upper=round(anchor * 1.45, 4),
            median_usd=round(median_val, 4),
            mean_usd=round(mean_val, 4),
            std_usd=round(std_val, 4),
            reason="Consistente com referência de mercado.",
        )

    # Estatística completa: Z-Score + Tukey IQR Fences
    q1 = float(np.percentile(arr, 25))
    q3 = float(np.percentile(arr, 75))
    iqr = max(q3 - q1, median_val * 0.18)  # piso realista de dispersão africana para evitar falsos positivos
    iqr_low_mild = max(0.0, q1 - 1.5 * iqr)
    iqr_high_mild = q3 + 1.5 * iqr
    iqr_low_extreme = max(0.0, q1 - 3.0 * iqr)
    iqr_high_extreme = q3 + 3.0 * iqr

    mad = float(np.median(np.abs(arr - median_val)))
    robust_sigma = max(std_val, 1.4826 * mad, median_val * 0.15)
    z = round((cand - mean_val) / robust_sigma, 4)

    if abs(z) > 3.0 or cand < iqr_low_extreme or cand > iqr_high_extreme:
        status = "OUTLIER"
        reason = f"Outlier estatístico detectado (Z={z:+.2f}, fora das cercas 3×IQR)."
    elif abs(z) > 2.0 or cand < iqr_low_mild or cand > iqr_high_mild:
        status = "SUSPECT"
        reason = f"Observação suspeita (Z={z:+.2f}, fora da cerca 1.5×IQR)."
    else:
        status = "VALID"
        reason = f"Observação válida dentro da distribuição (Z={z:+.2f})."

    return QualityAssessment(
        quality_status=status,
        z_score=z,
        iqr_lower=round(iqr_low_mild, 4),
        iqr_upper=round(iqr_high_mild, 4),
        median_usd=round(median_val, 4),
        mean_usd=round(mean_val, 4),
        std_usd=round(std_val, 4),
        reason=reason,
    )
