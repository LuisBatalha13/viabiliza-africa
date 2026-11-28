import numpy as np

from app.application.interfaces.financial_calculator import IFinancialCalculator
from app.application.interfaces.monte_carlo_engine import IMonteCarloEngine, MonteCarloResult
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial import financial_math as fm


class NumpyMonteCarloEngine(IMonteCarloEngine):
    """Simulação Monte Carlo com distribuição normal (UC20)."""

    DEFAULT_STDS = {
        "revenue_growth_rate": 3.0,
        "opex_growth_rate": 2.0,
        "discount_rate": 1.5,
        "annual_revenue_year1": 10.0,
    }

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
    ) -> MonteCarloResult:
        if iterations < self.MIN_ITERATIONS or iterations > self.MAX_ITERATIONS:
            raise ValueError(
                f"Iterações devem estar entre {self.MIN_ITERATIONS} e {self.MAX_ITERATIONS}"
            )

        stds = {**self.DEFAULT_STDS, **(variable_std_devs or {})}
        resolved_seed = int(seed) if seed is not None else int(np.random.SeedSequence().entropy % (2**31 - 1))
        rng = np.random.default_rng(resolved_seed)

        npv_values: list[float] = []
        base_capex = float(assumptions.capex_total) if assumptions.capex_total is not None else float(initial_investment)
        vary_capex = "capex_total" in stds and stds["capex_total"] > 0

        for _ in range(iterations):
            sim = self._sample_assumptions(assumptions, stds, rng, fallback_capex=base_capex)
            sim_rate = float(sim.discount_rate) / 100
            sim_inv = float(sim.capex_total) if (vary_capex and sim.capex_total is not None) else initial_investment
            cf = self._calculator.build_cash_flows(sim, horizon_years, sim_inv)
            npv_values.append(fm.npv(sim_rate, cf.free_cash_flow))

        arr = np.array(npv_values)
        positive = float(np.sum(arr > 0) / len(arr) * 100)

        percentiles = {
            "p5": float(np.percentile(arr, 5)),
            "p25": float(np.percentile(arr, 25)),
            "p50": float(np.percentile(arr, 50)),
            "p75": float(np.percentile(arr, 75)),
            "p95": float(np.percentile(arr, 95)),
        }

        statistics = {
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "min": float(np.min(arr)),
            "max": float(np.max(arr)),
            "median": float(np.median(arr)),
        }

        dist_specs = {
            k: {"distribution": "normal", "std_dev": float(v), "unit": "%" if "rate" in k else "pct_rel"}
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
    ) -> FinancialAssumptions:
        data = base.to_dict()
        if data.get("capex_total") is None and fallback_capex > 0:
            data["capex_total"] = str(fallback_capex)

        def sample_pct(key: str, min_val: float = -50.0, max_val: float = 100.0) -> None:
            if key not in stds or data.get(key) is None:
                return
            val = float(data[key]) + rng.normal(0, stds[key])
            data[key] = str(min(max_val, max(min_val, val)))

        def sample_amount(key: str) -> None:
            if key not in stds or data.get(key) is None:
                return
            val = float(data[key]) * (1 + rng.normal(0, stds[key] / 100))
            data[key] = str(max(0.0, val))

        sample_pct("revenue_growth_rate", min_val=-20.0)
        sample_pct("opex_growth_rate", min_val=-10.0)
        sample_pct("discount_rate", min_val=1.0)
        sample_pct("tax_rate", min_val=0.0, max_val=60.0)
        sample_amount("annual_revenue_year1")
        sample_amount("opex_annual")
        sample_amount("capex_total")

        return FinancialAssumptions.from_dict(data)
