"""Funções matemáticas financeiras puras."""


def npv(rate: float, cash_flows: list[float]) -> float:
    if rate <= -1.0:
        raise ValueError(f"Taxa de desconto inválida (r <= -100%): {rate}")
    return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cash_flows))


def _bisect_root(
    cash_flows: list[float],
    low: float,
    high: float,
    npv_low: float,
    scale: float,
) -> float | None:
    tol = max(1e-12, scale * 1e-12)
    f_low = npv_low
    for _ in range(120):
        mid = 0.5 * (low + high)
        val = npv(mid, cash_flows)
        if abs(val) <= tol or abs(high - low) <= 1e-12:
            return mid
        if val * f_low > 0:
            low = mid
            f_low = val
        else:
            high = mid
    mid = 0.5 * (low + high)
    return mid if abs(npv(mid, cash_flows)) <= max(1e-7, scale * 1e-7) else None


def irr_roots(cash_flows: list[float]) -> list[float]:
    """Encontra todas as raízes reais distintas da TIR (%) em (-99.9%, +10000%], sensível à escala."""
    if not cash_flows or all(cf >= 0 for cf in cash_flows) or all(cf <= 0 for cf in cash_flows):
        return []
    scale = max(abs(float(cf)) for cf in cash_flows)
    if scale == 0.0:
        return []

    # Grelha mista: densa em [-0.99, 2.0] + logarítmica até +100.0 (evita perder múltiplas raízes)
    grid: list[float] = []
    r = -0.99
    while r < 2.0:
        grid.append(round(r, 6))
        r += 0.01 if r < 1.0 else 0.05
    r = 2.0
    while r <= 100.0:
        grid.append(round(r, 6))
        r *= 1.15

    roots: list[float] = []
    tol = max(1e-12, scale * 1e-12)
    prev_r = grid[0]
    prev_v = npv(prev_r, cash_flows)
    if abs(prev_v) <= tol:
        roots.append(prev_r * 100.0)

    for cur_r in grid[1:]:
        cur_v = npv(cur_r, cash_flows)
        if abs(cur_v) <= tol:
            pct = cur_r * 100.0
            if not any(abs(pct - ex) < 1e-4 for ex in roots):
                roots.append(pct)
        elif prev_v * cur_v < 0:
            found = _bisect_root(cash_flows, prev_r, cur_r, prev_v, scale)
            if found is not None:
                pct = found * 100.0
                if not any(abs(pct - ex) < 1e-4 for ex in roots):
                    roots.append(pct)
        prev_r, prev_v = cur_r, cur_v

    roots.sort()
    return roots


def irr(cash_flows: list[float], guess: float = 0.1) -> float | None:
    """TIR (%) via varrimento de grelha + bissecção; aceita TIR negativa e selecciona raiz mais próxima de guess."""
    roots = irr_roots(cash_flows)
    if not roots:
        return None
    target_pct = float(guess) * 100.0
    return min(roots, key=lambda pct: abs(pct - target_pct))


def mirr(cash_flows: list[float], finance_rate: float, reinvest_rate: float) -> float | None:
    if len(cash_flows) < 2:
        return None
    n = len(cash_flows) - 1
    pos = [cf if cf > 0 else 0 for cf in cash_flows]
    neg = [abs(cf) if cf < 0 else 0 for cf in cash_flows]
    pv_neg = sum(neg[t] / ((1 + finance_rate) ** t) for t in range(len(cash_flows)))
    fv_pos = sum(pos[t] * ((1 + reinvest_rate) ** (n - t)) for t in range(len(cash_flows)))
    if pv_neg == 0 or fv_pos == 0:
        return None
    return ((fv_pos / pv_neg) ** (1 / n) - 1) * 100


def payback_period(cash_flows: list[float]) -> float | None:
    if not cash_flows:
        return None
    if cash_flows[0] >= 0:
        return 0.0
    cumulative = 0.0
    for t, cf in enumerate(cash_flows):
        prev = cumulative
        cumulative += cf
        if cumulative >= 0 and t > 0:
            if cf == 0:
                return float(t)
            fraction = abs(prev) / cf
            return t - 1 + fraction
    return None


def discounted_payback(rate: float, cash_flows: list[float]) -> float | None:
    if not cash_flows:
        return None
    if rate <= -1.0:
        raise ValueError(f"Taxa de desconto inválida (r <= -100%): {rate}")
    if cash_flows[0] >= 0:
        return 0.0
    cumulative = 0.0
    for t, cf in enumerate(cash_flows):
        dcf = cf / ((1 + rate) ** t)
        prev = cumulative
        cumulative += dcf
        if cumulative >= 0 and t > 0:
            if dcf == 0:
                return float(t)
            return t - 1 + abs(prev) / dcf
    return None


def profitability_index(rate: float, cash_flows: list[float]) -> float | None:
    """Índice de Lucratividade matematicamente coerente: IL = 1 + VPL / I0 = PV(FCFF_1..N) / I0."""
    initial = abs(cash_flows[0]) if cash_flows and cash_flows[0] < 0 else 0.0
    if initial == 0:
        return None
    vpl_val = npv(rate, cash_flows)
    return 1.0 + (vpl_val / initial)


def build_amortization_schedule(
    principal: float,
    annual_rate: float,
    term_years: int,
    *,
    system: str = "price",
    grace_years: int = 0,
) -> list[dict[str, float]]:
    """Gera tabela bancária de amortização (Sistema Price ou SAC) para t=1..term_years."""
    if principal <= 0 or term_years <= 0:
        return [
            {
                "year": t,
                "opening_balance": 0.0,
                "interest": 0.0,
                "principal": 0.0,
                "payment": 0.0,
                "closing_balance": 0.0,
            }
            for t in range(1, max(term_years, 0) + 1)
        ]

    schedule: list[dict[str, float]] = []
    balance = float(principal)
    grace = max(0, min(grace_years, max(0, term_years - 1)))
    repay_years = max(1, term_years - grace)
    sys_mode = (system or "price").lower().strip()

    pmt_price = 0.0
    if sys_mode != "sac":
        if annual_rate > 0:
            pmt_price = balance * (annual_rate * ((1 + annual_rate) ** repay_years)) / (((1 + annual_rate) ** repay_years) - 1)
        else:
            pmt_price = balance / repay_years

    sac_principal = balance / repay_years

    for t in range(1, term_years + 1):
        opening = round(balance, 2)
        interest_r = round(opening * max(0.0, annual_rate), 2)
        if t <= grace:
            amort_r = 0.0
        elif sys_mode == "sac":
            if t == term_years:
                amort_r = opening
            else:
                amort_r = min(opening, round(sac_principal, 2))
        else:
            if t == term_years:
                amort_r = opening
            else:
                amort_r = min(opening, max(0.0, round(pmt_price - interest_r, 2)))

        payment_r = round(amort_r + interest_r, 2)
        closing_r = max(0.0, round(opening - amort_r, 2))
        schedule.append(
            {
                "year": t,
                "opening_balance": opening,
                "interest": interest_r,
                "principal": amort_r,
                "payment": payment_r,
                "closing_balance": closing_r,
            }
        )
        balance = closing_r
    return schedule


def safe_div(a: float, b: float, default: float = 0.0) -> float:
    return a / b if b != 0 else default


def cagr(initial_value: float, final_value: float, periods: float) -> float | None:
    """Taxa Composta de Crescimento Anual (%): ((Valor Final / Valor Inicial)^(1/n) - 1) * 100."""
    if initial_value <= 0 or final_value <= 0 or periods <= 0:
        return None
    return (((final_value / initial_value) ** (1.0 / periods)) - 1.0) * 100.0


def break_even_units(fixed_costs: float, unit_price: float, variable_unit_cost: float) -> float | None:
    """Ponto de Equilíbrio em Unidades: Custos Fixos / (Preço - Custo Variável)."""
    margin = unit_price - variable_unit_cost
    if fixed_costs < 0 or margin <= 0:
        return None
    return fixed_costs / margin


def _norm_cdf(x: float) -> float:
    import math

    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black_scholes_real_option(
    spot_pv: float,
    strike_cost: float,
    time_years: float,
    risk_free_or_wacc: float,
    sigma: float,
    option_type: str = "call",
) -> float:
    """Avaliação Black-Scholes em forma fechada para Opções Reais (Expansão, Diferimento, Abandono)."""
    import math

    s = float(spot_pv or 0.0)
    k = float(strike_cost or 0.0)
    t = float(time_years or 0.0)
    r = max(0.0, float(risk_free_or_wacc or 0.0))
    vol = max(0.01, float(sigma or 0.20))

    if s <= 0 or k <= 0:
        if option_type == "put" and k > 0:
            return round(k * math.exp(-r * max(0.0, t)), 2)
        return round(max(0.0, s - k), 2) if option_type == "call" else 0.0
    if t <= 0:
        return round(max(0.0, s - k) if option_type == "call" else max(0.0, k - s), 2)

    sqrt_t = math.sqrt(t)
    d1 = (math.log(s / k) + (r + 0.5 * vol * vol) * t) / (vol * sqrt_t)
    d2 = d1 - vol * sqrt_t
    if option_type == "put":
        val = k * math.exp(-r * t) * _norm_cdf(-d2) - s * _norm_cdf(-d1)
    else:
        val = s * _norm_cdf(d1) - k * math.exp(-r * t) * _norm_cdf(d2)
    return round(max(0.0, val), 2)


def gordon_terminal_value(final_fcff: float, wacc_rate: float, growth_rate: float) -> float:
    """Valor Terminal por perpetuidade crescente de Gordon: FCFF_N * (1 + g) / (WACC - g)."""
    fcff = max(0.0, float(final_fcff or 0.0))
    wacc = float(wacc_rate or 0.0)
    g = float(growth_rate or 0.0)
    spread = wacc - g
    if spread <= 0.005:
        spread = 0.005
    return round((fcff * (1.0 + g)) / spread, 2)


def compute_var_cvar(samples: list[float] | object) -> dict[str, float]:
    """Calcula VaR 95%, VaR 99% e CVaR (Expected Shortfall 95%) da distribuição simulada de VPL."""
    import numpy as np

    arr = np.asarray(samples, dtype=float)
    if arr.size == 0:
        return {"var_95": 0.0, "cvar_95": 0.0, "var_99": 0.0}
    p5 = float(np.percentile(arr, 5))
    p1 = float(np.percentile(arr, 1))
    tail = arr[arr <= p5]
    cvar = float(np.mean(tail)) if tail.size > 0 else p5
    return {
        "var_95": round(p5, 2),
        "cvar_95": round(cvar, 2),
        "var_99": round(p1, 2),
    }


def apply_tax_loss_carryforward(
    taxable_income_series: list[float],
    tax_rate: float,
    carryforward_years: int = 5,
    *,
    includes_year_zero: bool = True,
) -> tuple[list[float], list[float], list[float]]:
    """Calcula imposto anual com reporte FIFO de prejuízos fiscais (ex.: 5 anos AGT Lei 26/20).

    Retorna ``(tax_series, offset_used_series, closing_nol_pool_series)``.
    Se ``includes_year_zero=True``, o índice 0 representa o Ano 0 (0.0 em todas as séries).
    """
    rate = max(0.0, float(tax_rate or 0.0))
    window = max(0, int(carryforward_years if carryforward_years is not None else 5))
    buckets: list[list[float | int]] = []  # [remaining_loss, expiry_period]
    taxes: list[float] = []
    offsets: list[float] = []
    pools: list[float] = []

    for idx, raw_base in enumerate(taxable_income_series):
        if includes_year_zero and idx == 0:
            taxes.append(0.0)
            offsets.append(0.0)
            pools.append(0.0)
            continue

        base = float(raw_base or 0.0)
        # Expira prejuízos cujo prazo venceu antes do período idx
        buckets = [b for b in buckets if int(b[1]) >= idx and float(b[0]) > 1e-6]

        if base < 0.0:
            if window > 0:
                buckets.append([abs(base), idx + window])
            taxes.append(0.0)
            offsets.append(0.0)
        elif base > 0.0:
            remaining_profit = base
            used_total = 0.0
            for bucket in buckets:
                if remaining_profit <= 1e-9:
                    break
                avail = float(bucket[0])
                if avail <= 0.0:
                    continue
                used = min(remaining_profit, avail)
                bucket[0] = round(avail - used, 6)
                remaining_profit -= used
                used_total += used
            buckets = [b for b in buckets if float(b[0]) > 1e-6]
            tax_amt = round(max(0.0, remaining_profit) * rate, 2)
            taxes.append(tax_amt)
            offsets.append(round(used_total, 2))
        else:
            taxes.append(0.0)
            offsets.append(0.0)

        # Prejuízo ainda elegível para o período seguinte (idx + 1)
        pool_next = sum(float(b[0]) for b in buckets if int(b[1]) >= idx + 1)
        pools.append(round(pool_next, 2))

    return taxes, offsets, pools
