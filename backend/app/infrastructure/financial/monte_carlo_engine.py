import numpy as np

from app.application.interfaces.financial_calculator import IFinancialCalculator
from app.application.interfaces.monte_carlo_engine import IMonteCarloEngine, MonteCarloResult
from app.domain.financial.empirical_calibration import ensure_positive_semidefinite
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial import financial_math as fm


class NumpyMonteCarloEngine(IMonteCarloEngine):
    """Simulação Monte Carlo (Normal, Triangular ou Normal Correlacionada via Cholesky + VaR/CVaR)."""

    DEFAULT_STDS = {
        "revenue_growth_rate": 3.0,
        "opex_growth_rate": 2.0,
        "discount_rate": 1.5,
        "annual_revenue_year1": 10.0,
    }

    # Matriz de correlação macro entre (revenue_growth_rate, opex_growth_rate, discount_rate)
    _CORR_CHOLESKY = np.linalg.cholesky(
        np.array(
            [
                [1.00, 0.45, -0.35],
                [0.45, 1.00, 0.40],
                [-0.35, 0.40, 1.00],
            ],
            dtype=float,
        )
    )

    def __init__(self, calculator: IFinancialCalculator) -> None:
        self._calculator = calculator

    def simulate(
        self,
        assumptions: FinancialAssumptions,
        horizon_years: int,
        initial_investment: float,
        iterations: int,
        variable_std_devs: dict[str, float] | None = None,
        seed: int | None = None,
        distribution: str = "normal",
        correlation_matrix: list[list[float]] | None = None,
    ) -> MonteCarloResult:
        if iterations < self.MIN_ITERATIONS or iterations > self.MAX_ITERATIONS:
            raise ValueError(
                f"Iterações devem estar entre {self.MIN_ITERATIONS} e {self.MAX_ITERATIONS}"
            )

        dist_mode = (distribution or "normal").strip().lower()
        if dist_mode not in ("normal", "triangular", "correlated_normal"):
            dist_mode = "normal"

        cholesky_factor = self._CORR_CHOLESKY
        if correlation_matrix is not None:
            cand = np.asarray(correlation_matrix, dtype=float)
            if cand.shape == (3, 3) and np.all(np.isfinite(cand)):
                psd = ensure_positive_semidefinite(cand)
                stds_d = np.sqrt(np.clip(np.diag(psd), 1e-12, None))
                norm_corr = psd / np.outer(stds_d, stds_d)
                np.fill_diagonal(norm_corr, 1.0)
                cholesky_factor = np.linalg.cholesky(ensure_positive_semidefinite(norm_corr))

        stds = {**self.DEFAULT_STDS, **(variable_std_devs or {})}
        resolved_seed = int(seed) if seed is not None else int(np.random.SeedSequence().entropy % (2**31 - 1))
        rng = np.random.default_rng(resolved_seed)

        npv_values: list[float] = []
        dscr_min_values: list[float] = []
        has_debt = float(assumptions.debt_ratio) > 0.0
        base_capex = float(assumptions.capex_total) if assumptions.capex_total is not None else float(initial_investment)
        vary_capex = "capex_total" in stds and stds["capex_total"] > 0

        for _ in range(iterations):
            sim = self._sample_assumptions(
                assumptions,
                stds,
                rng,
                fallback_capex=base_capex,
                distribution=dist_mode,
                cholesky_factor=cholesky_factor,
            )
            sim_rate = float(sim.discount_rate) / 100
            sim_inv = float(sim.capex_total) if (vary_capex and sim.capex_total is not None) else initial_investment
            cf = self._calculator.build_cash_flows(sim, horizon_years, sim_inv)
            npv_values.append(fm.npv(sim_rate, cf.free_cash_flow))
            if has_debt:
                dscr_series = [float(x) for x in (getattr(cf, "dscr_annual", None) or []) if x is not None and float(x) > 0]
                if not dscr_series:
                    cfads_seq = getattr(cf, "cfads", None) or []
                    ds_seq = getattr(cf, "debt_service", None) or []
                    dscr_series = [
                        float(c_val) / float(ds_val)
                        for c_val, ds_val in zip(cfads_seq[1:], ds_seq[1:])
                        if float(ds_val) > 1e-6
                    ]
                if dscr_series:
                    dscr_min_values.append(min(dscr_series))

        arr = np.array(npv_values)
        positive = float(np.sum(arr > 0) / len(arr) * 100)
        negative_pct = round(100.0 - positive, 2)
        dscr_breach_pct: float | None = None
        dscr_p10: float | None = None
        if dscr_min_values:
            dscr_arr = np.array(dscr_min_values)
            dscr_breach_pct = round(float(np.sum(dscr_arr < 1.0) / len(dscr_arr) * 100), 2)
            dscr_p10 = round(float(np.percentile(dscr_arr, 10)), 3)
        risk_metrics = fm.compute_var_cvar(arr)

        percentiles = {
            "p5": float(np.percentile(arr, 5)),
            "p10": float(np.percentile(arr, 10)),
            "p25": float(np.percentile(arr, 25)),
            "p50": float(np.percentile(arr, 50)),
            "p75": float(np.percentile(arr, 75)),
            "p90": float(np.percentile(arr, 90)),
            "p95": float(np.percentile(arr, 95)),
        }

        statistics = {
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "min": float(np.min(arr)),
            "max": float(np.max(arr)),
            "median": float(np.median(arr)),
            "var_95": risk_metrics["var_95"],
            "cvar_95": risk_metrics["cvar_95"],
            "var_99": risk_metrics["var_99"],
            "probability_npv_negative_pct": negative_pct,
            "probability_dscr_breach_pct": dscr_breach_pct,
            "dscr_min_p10": dscr_p10,
            "distribution_mode": dist_mode,
        }

        dist_specs = {
            k: {"distribution": dist_mode, "std_dev": float(v), "unit": "%" if "rate" in k else "pct_rel"}
            for k, v in stds.items()
        }

        return MonteCarloResult(
            iterations=iterations,
            npv_distribution=[round(v, 2) for v in npv_values[:500]],
            statistics=statistics,
            probability_npv_positive=round(positive, 2),
            percentiles=percentiles,
            seed=resolved_seed,
            distribution_specs=dist_specs,
        )

    def _sample_assumptions(
        self,
        base: FinancialAssumptions,
        stds: dict[str, float],
        rng: np.random.Generator,
        *,
        fallback_capex: float = 0.0,
        distribution: str = "normal",
        cholesky_factor: np.ndarray | None = None,
    ) -> FinancialAssumptions:
        data = base.to_dict()
        if data.get("capex_total") is None and fallback_capex > 0:
            data["capex_total"] = str(fallback_capex)
        base_rev = float(data.get("annual_revenue_year1") or 0.0)
        if data.get("opex_annual") in (None, ""):
            data["opex_annual"] = str(round(base_rev * 0.4, 4))

        corr_draws: dict[str, float] = {}
        if distribution == "correlated_normal":
            z = rng.normal(0.0, 1.0, size=3)
            chol = cholesky_factor if cholesky_factor is not None else self._CORR_CHOLESKY
            corr = chol @ z
            corr_draws = {
                "revenue_growth_rate": float(corr[0]),
                "opex_growth_rate": float(corr[1]),
                "discount_rate": float(corr[2]),
            }

        def _draw_unit(key: str, std_val: float) -> float:
            if distribution == "triangular":
                half = max(1e-6, std_val * 2.44948974278)  # Var(Triangular(-h,0,h)) = h^2 / 6 = std^2
                return float(rng.triangular(-half, 0.0, half))
            if key in corr_draws:
                return corr_draws[key] * std_val
            return float(rng.normal(0.0, std_val))

        def sample_pct(key: str, min_val: float = -50.0, max_val: float = 100.0) -> None:
            if key not in stds or data.get(key) is None:
                return
            val = float(data[key]) + _draw_unit(key, float(stds[key]))
            data[key] = str(min(max_val, max(min_val, val)))

        def sample_amount(key: str) -> None:
            if key not in stds or data.get(key) is None:
                return
            val = float(data[key]) * (1 + _draw_unit(key, float(stds[key]) / 100.0))
            data[key] = str(max(0.0, val))

        sample_pct("revenue_growth_rate", min_val=-20.0)
        sample_pct("opex_growth_rate", min_val=-10.0)
        sample_pct("discount_rate", min_val=1.0)
        sample_pct("tax_rate", min_val=0.0, max_val=60.0)
        sample_amount("annual_revenue_year1")
        sample_amount("opex_annual")
        sample_amount("capex_total")

        sampled = FinancialAssumptions.from_dict(data)
        if base_rev > 0:
            object.__setattr__(sampled, "_reference_revenue_year1", base_rev)
        return sampled
