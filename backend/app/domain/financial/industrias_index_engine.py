"""Motor matemático puro do Índice Viabiliza+Indústrias (DST 001/2026 v1.0).

Especificação:
- Base: Janeiro 2027 = 100.0 (``BASE_LABEL = "2027-01"``).
- Pesos sectoriais fixos v1.0: Primário 0.45 | Secundário 0.30 | Terciário 0.25.
- Encadeamento diário (Young/Carli encadeado com reponderação de não-respondentes):
    Var_sector_t = SUM(peso_intra_i * var_validada_i_t) / SUM(peso_intra_respondentes)
    Var_geral_t  = 0.45*Var_primario + 0.30*Var_secundario + 0.25*Var_terciario
    Indice_t     = Indice_{t-1} * (1 + Var_t / 100)
- Regra automática de retoma após paragem total (``Q_{t-1} = 0``):
    Compara ``Q_t`` com a última produção positiva válida ``Q_{t-k} > 0`` e marca
    ``retoma_pos_paragem`` para visibilidade no Painel de Validação (20h00).
- Regras de qualidade & APD (Lei n.º 22/11):
    - Nunca imputar zero para não-resposta.
    - Outlier: ``ABS(var) > 20%`` → semáforo amarelo, exige confirmação manual.
    - Divergência cruzada: ``var > +5%`` E ``delta_capacidade < -5 p.p.``.
    - Supressão de célula: ``n < 5`` empresas respondentes.

Pure domain module — zero I/O, zero Flask/Supabase imports.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

METHODOLOGY_VERSION = "1.0.0"
BASE_LABEL = "2027-01"
BASE_LEVEL = 100.0

SECTOR_WEIGHTS: dict[str, float] = {
    "primario": 0.45,
    "secundario": 0.30,
    "terciario": 0.25,
}
VALID_SECTORS = tuple(SECTOR_WEIGHTS.keys())
VALID_STOPPAGE_REASONS = ("energia", "materia_prima", "transporte", "manutencao", "outro")

OUTLIER_THRESHOLD_PCT = 20.0
DIVERGENCE_PROD_PCT = 5.0
DIVERGENCE_CAP_PP = -5.0
MIN_CELL_COUNT = 5
WEIGHT_SUM_TOL = 1e-6


@dataclass(frozen=True)
class IndustryCompany:
    codigo_externo: str
    sector: str
    subsector_cae: str
    provincia: str
    peso_intra_sector: float
    data_entrada: date
    data_saida: date | None = None
    estado: str = "activa"

    def is_active_on(self, ref_date: date) -> bool:
        if self.estado != "activa":
            return False
        if ref_date < self.data_entrada:
            return False
        if self.data_saida is not None and ref_date > self.data_saida:
            return False
        return True


@dataclass(frozen=True)
class RawObservation:
    data_referencia: date
    codigo_externo: str
    producao_qtd: float | None = None
    unidade: str = "unit"
    var_diaria_pct: float | None = None
    vendas_valor: float | None = None
    capacidade_pct: float | None = None
    paragem_sim_nao: bool = False
    motivo_paragem: str | None = None
    tipo_registo: str = "original"


@dataclass
class ValidatedCompanyRow:
    data_referencia: date
    codigo_externo: str
    sector: str
    peso_intra_sector: float
    responded: bool
    var_validada_pct: float | None
    var_source: str  # submitted | derived | restart_auto | stopped_zero | missing
    capacidade_validada: float | None
    delta_capacidade_pp: float | None
    paragem_sim_nao: bool
    motivo_paragem: str | None
    incluida_indice: bool
    semaforo: str  # verde | amarelo | vermelho
    flags: list[str] = field(default_factory=list)
    motivo_exclusao: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "data_referencia": self.data_referencia.isoformat(),
            "codigo_externo": self.codigo_externo,
            "sector": self.sector,
            "peso_intra_sector": round(self.peso_intra_sector, 8),
            "responded": self.responded,
            "var_validada_pct": round(self.var_validada_pct, 6) if self.var_validada_pct is not None else None,
            "var_source": self.var_source,
            "capacidade_validada": round(self.capacidade_validada, 4) if self.capacidade_validada is not None else None,
            "delta_capacidade_pp": round(self.delta_capacidade_pp, 4) if self.delta_capacidade_pp is not None else None,
            "paragem_sim_nao": self.paragem_sim_nao,
            "motivo_paragem": self.motivo_paragem,
            "incluida_indice": self.incluida_indice,
            "semaforo": self.semaforo,
            "flags": list(self.flags),
            "motivo_exclusao": self.motivo_exclusao,
        }


def compute_snapshot_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_sector_weights(companies: list[IndustryCompany]) -> dict[str, Any]:
    """Verifica se a soma de ``peso_intra_sector`` por sector activo fecha em 1.0 ± 1e-6."""
    sums: dict[str, float] = {s: 0.0 for s in VALID_SECTORS}
    counts: dict[str, int] = {s: 0 for s in VALID_SECTORS}
    for c in companies:
        if c.estado != "activa":
            continue
        if c.sector in sums:
            sums[c.sector] += c.peso_intra_sector
            counts[c.sector] += 1
    issues: list[str] = []
    for s in VALID_SECTORS:
        if counts[s] > 0 and abs(sums[s] - 1.0) > WEIGHT_SUM_TOL:
            issues.append(f"Sector '{s}': soma dos pesos = {sums[s]:.8f} (esperado 1.00000000).")
    return {
        "valid": len(issues) == 0,
        "sums": {k: round(v, 8) for k, v in sums.items()},
        "active_counts": counts,
        "issues": issues,
    }


def _compute_company_variation(
    obs: RawObservation,
    prev_qty_history: list[float],
    *,
    auto_restart_rule: bool = True,
) -> tuple[float | None, str, list[str]]:
    """Calcula a variação diária (%) com regra automática de retoma após paragem total.

    Se ``Q_{t-1} == 0`` e ``auto_restart_rule`` estiver activo, compara ``Q_t`` com o
    último ``Q_{t-k} > 0`` válido e sinaliza ``retoma_pos_paragem``.
    """
    flags: list[str] = []
    q_t = obs.producao_qtd
    v_sub = obs.var_diaria_pct

    if obs.paragem_sim_nao and q_t == 0:
        if not prev_qty_history or prev_qty_history[-1] > 0:
            flags.append("paragem_total")
            return -100.0, "stopped_zero", flags
        # Dia consecutivo de paragem total: produção mantém-se em 0 (0% adicional vs dia parado)
        flags.append("paragem_continuada")
        return 0.0, "stopped_zero", flags

    derived_var: float | None = None
    var_source = "submitted"

    if q_t is not None and prev_qty_history:
        q_prev = prev_qty_history[-1]
        if q_prev > 0:
            derived_var = ((q_t / q_prev) - 1.0) * 100.0
            var_source = "derived"
        elif q_prev == 0 and q_t > 0:
            if auto_restart_rule:
                last_positive = next((q for q in reversed(prev_qty_history) if q > 0), None)
                if last_positive is not None:
                    derived_var = ((q_t / last_positive) - 1.0) * 100.0
                    var_source = "restart_auto"
                    flags.append("retoma_pos_paragem")
                else:
                    flags.append("sem_base_positiva")
            else:
                flags.append("retoma_requer_validacao")

    if derived_var is not None and v_sub is not None:
        if abs(derived_var - v_sub) > 1.0:
            flags.append("divergencia_var_vs_producao")
        return derived_var, var_source, flags

    if derived_var is not None:
        return derived_var, var_source, flags

    if v_sub is not None:
        return float(v_sub), "submitted", flags

    return None, "missing", flags


def validate_day_observations(
    ref_date: date,
    companies: list[IndustryCompany],
    day_observations: dict[str, RawObservation],
    qty_history: dict[str, list[float]],
    prev_capacity: dict[str, float],
    *,
    manual_overrides: dict[str, dict[str, Any]] | None = None,
    auto_restart_rule: bool = True,
) -> list[ValidatedCompanyRow]:
    """Constrói o painel de validação (20h00) com semáforo e alertas cruzados."""
    overrides = manual_overrides or {}
    rows: list[ValidatedCompanyRow] = []

    for comp in companies:
        if not comp.is_active_on(ref_date):
            continue

        obs = day_observations.get(comp.codigo_externo)
        ov = overrides.get(comp.codigo_externo)

        if obs is None:
            rows.append(
                ValidatedCompanyRow(
                    data_referencia=ref_date,
                    codigo_externo=comp.codigo_externo,
                    sector=comp.sector,
                    peso_intra_sector=comp.peso_intra_sector,
                    responded=False,
                    var_validada_pct=None,
                    var_source="missing",
                    capacidade_validada=None,
                    delta_capacidade_pp=None,
                    paragem_sim_nao=False,
                    motivo_paragem=None,
                    incluida_indice=False,
                    semaforo="vermelho",
                    flags=["nao_respondeu"],
                    motivo_exclusao="nao_resposta_excluida_reponderada",
                )
            )
            continue

        var_pct, var_source, flags = _compute_company_variation(
            obs,
            qty_history.get(comp.codigo_externo, []),
            auto_restart_rule=auto_restart_rule,
        )

        cap_t = obs.capacidade_pct
        cap_prev = prev_capacity.get(comp.codigo_externo)
        delta_cap_pp = (cap_t - cap_prev) if (cap_t is not None and cap_prev is not None) else None

        is_outlier = var_pct is not None and abs(var_pct) > OUTLIER_THRESHOLD_PCT
        if is_outlier:
            flags.append("outlier_20pct")

        is_divergence = (
            var_pct is not None
            and delta_cap_pp is not None
            and var_pct > DIVERGENCE_PROD_PCT
            and delta_cap_pp < DIVERGENCE_CAP_PP
        )
        if is_divergence:
            flags.append("divergencia_producao_capacidade")

        if var_pct is None:
            semaforo = "vermelho"
            included = False
            reason = "variacao_indisponivel_sem_base"
        elif is_outlier or is_divergence or "divergencia_var_vs_producao" in flags:
            semaforo = "amarelo"
            # DST 001/2026 §3: outlier >20% só entra com confirmação manual do Economista.
            included = not is_outlier
            reason = "aguarda_confirmacao_outlier_20pct" if is_outlier else None
        elif "retoma_pos_paragem" in flags:
            semaforo = "amarelo"
            included = True
            reason = None
        else:
            semaforo = "verde"
            included = True
            reason = None

        if ov is not None:
            if "incluida_indice" in ov:
                included = bool(ov["incluida_indice"])
            if ov.get("var_validada_pct") is not None:
                var_pct = float(ov["var_validada_pct"])
            if ov.get("motivo_exclusao"):
                reason = str(ov["motivo_exclusao"])
            elif included:
                reason = None
            flags.append("override_economista")

        rows.append(
            ValidatedCompanyRow(
                data_referencia=ref_date,
                codigo_externo=comp.codigo_externo,
                sector=comp.sector,
                peso_intra_sector=comp.peso_intra_sector,
                responded=True,
                var_validada_pct=var_pct,
                var_source=var_source,
                capacidade_validada=cap_t,
                delta_capacidade_pp=delta_cap_pp,
                paragem_sim_nao=obs.paragem_sim_nao,
                motivo_paragem=obs.motivo_paragem,
                incluida_indice=included,
                semaforo=semaforo,
                flags=flags,
                motivo_exclusao=reason,
            )
        )

    return rows


def compute_daily_step(
    validated_rows: list[ValidatedCompanyRow],
    prev_levels: dict[str, float],
    *,
    is_base_seed_day: bool = False,
) -> dict[str, Any]:
    """Calcula variações sectoriais, geral, níveis encadeados e supressão ``k < 5``."""
    by_sector_all: dict[str, list[ValidatedCompanyRow]] = defaultdict(list)
    by_sector_inc: dict[str, list[ValidatedCompanyRow]] = defaultdict(list)
    for r in validated_rows:
        by_sector_all[r.sector].append(r)
        if r.incluida_indice and r.var_validada_pct is not None:
            by_sector_inc[r.sector].append(r)

    sector_vars: dict[str, float | None] = {}
    sector_levels: dict[str, float | None] = {}
    sector_counts: dict[str, int] = {}
    sector_suppressed: dict[str, bool] = {}
    sector_contributions: dict[str, float | None] = {}

    for sector, weight in SECTOR_WEIGHTS.items():
        inc_rows = by_sector_inc.get(sector, [])
        n_resp = len(inc_rows)
        sector_counts[sector] = n_resp
        suppressed = n_resp < MIN_CELL_COUNT
        sector_suppressed[sector] = suppressed

        if n_resp == 0:
            sector_vars[sector] = None
            sector_levels[sector] = prev_levels.get(sector, BASE_LEVEL) if is_base_seed_day else prev_levels.get(sector)
            sector_contributions[sector] = None
            continue

        sum_w = sum(r.peso_intra_sector for r in inc_rows)
        var_s = sum(r.peso_intra_sector * float(r.var_validada_pct) for r in inc_rows) / sum_w
        sector_vars[sector] = var_s
        sector_contributions[sector] = var_s * weight

        if is_base_seed_day:
            sector_levels[sector] = BASE_LEVEL
        else:
            prev_l = prev_levels.get(sector, BASE_LEVEL)
            sector_levels[sector] = prev_l * (1.0 + var_s / 100.0)

    # Repondera apenas sectores com observações válidas (nunca imputa zero).
    active_sector_weights = sum(w for s, w in SECTOR_WEIGHTS.items() if sector_vars[s] is not None)
    if active_sector_weights > 0:
        var_geral = sum(
            SECTOR_WEIGHTS[s] * float(sector_vars[s])
            for s in VALID_SECTORS
            if sector_vars[s] is not None
        ) / active_sector_weights
    else:
        var_geral = None

    if is_base_seed_day:
        indice_geral = BASE_LEVEL
    elif var_geral is not None:
        indice_geral = prev_levels.get("geral", BASE_LEVEL) * (1.0 + var_geral / 100.0)
    else:
        indice_geral = prev_levels.get("geral", BASE_LEVEL)

    responded_all = [r for r in validated_rows if r.responded]
    n_total_active = len(validated_rows)
    n_total_resp = len(responded_all)
    n_total_included = sum(sector_counts.values())
    cap_vals = [r.capacidade_validada for r in responded_all if r.capacidade_validada is not None]
    cap_media = (sum(cap_vals) / len(cap_vals)) if cap_vals else None
    taxa_resposta = (n_total_resp / n_total_active * 100.0) if n_total_active > 0 else 0.0
    suprimido_k5 = n_total_included < MIN_CELL_COUNT

    stoppages: dict[str, int] = defaultdict(int)
    for r in responded_all:
        if r.paragem_sim_nao and r.motivo_paragem:
            stoppages[r.motivo_paragem] += 1

    return {
        "indice_geral": round(indice_geral, 6),
        "indice_primario": round(sector_levels["primario"], 6) if sector_levels["primario"] is not None else None,
        "indice_secundario": round(sector_levels["secundario"], 6) if sector_levels["secundario"] is not None else None,
        "indice_terciario": round(sector_levels["terciario"], 6) if sector_levels["terciario"] is not None else None,
        "var_diaria_pct": round(var_geral, 6) if var_geral is not None else None,
        "var_primario_pct": round(sector_vars["primario"], 6) if sector_vars["primario"] is not None else None,
        "var_secundario_pct": round(sector_vars["secundario"], 6) if sector_vars["secundario"] is not None else None,
        "var_terciario_pct": round(sector_vars["terciario"], 6) if sector_vars["terciario"] is not None else None,
        "contributos_pp": {
            s: round(sector_contributions[s], 6) if sector_contributions[s] is not None else None
            for s in VALID_SECTORS
        },
        "capacidade_media": round(cap_media, 4) if cap_media is not None else None,
        "n_empresas_activas": n_total_active,
        "n_empresas_respondentes": n_total_resp,
        "n_empresas_incluidas": n_total_included,
        "taxa_resposta": round(taxa_resposta, 4),
        "suprimido_k5": suprimido_k5,
        "sector_counts": sector_counts,
        "sector_suppressed_k5": sector_suppressed,
        "stoppage_reasons": dict(stoppages),
    }


def _pct_change_vs_prior(current: float, prior: float | None) -> float | None:
    if prior is None or prior == 0:
        return None
    return round(((current / prior) - 1.0) * 100.0, 6)


def compute_series_chain(
    companies: list[IndustryCompany],
    observations: list[RawObservation],
    *,
    vintage: str = "provisorio",
    dataset_env: str = "sandbox",
    quality_class: str = "D5",
    auto_restart_rule: bool = True,
    manual_overrides_by_date: dict[date, dict[str, dict[str, Any]]] | None = None,
    rebase_to_base_month_mean: bool = False,
) -> dict[str, Any]:
    """Executa toda a cadeia determinística (validação → encadeamento → agregações → drift).

    Quando uma observação é corrigida (``tipo_registo='correccao'``), a última entrada
    na lista para ``(data_referencia, codigo_externo)`` prevalece preservando ordem.
    """
    overrides_map = manual_overrides_by_date or {}
    by_date: dict[date, dict[str, RawObservation]] = defaultdict(dict)
    for obs in observations:
        by_date[obs.data_referencia][obs.codigo_externo] = obs

    sorted_dates = sorted(by_date.keys())
    if not sorted_dates:
        return {
            "methodology_version": METHODOLOGY_VERSION,
            "base_label": BASE_LABEL,
            "dataset_env": dataset_env,
            "quality_class": quality_class,
            "vintage": vintage,
            "series": [],
            "validation_panels": {},
            "aggregations": {"semanal": [], "mensal": [], "trimestral": [], "anual": []},
            "chain_drift_diagnostic": {"available": False},
            "weights_check": validate_sector_weights(companies),
        }

    qty_history: dict[str, list[float]] = defaultdict(list)
    prev_capacity: dict[str, float] = {}
    prev_levels: dict[str, float] = {"geral": BASE_LEVEL, "primario": BASE_LEVEL, "secundario": BASE_LEVEL, "terciario": BASE_LEVEL}

    series: list[dict[str, Any]] = []
    panels: dict[str, list[dict[str, Any]]] = {}
    level_by_date: dict[date, float] = {}

    for idx, ref_date in enumerate(sorted_dates):
        day_obs = by_date[ref_date]
        validated = validate_day_observations(
            ref_date,
            companies,
            day_obs,
            qty_history,
            prev_capacity,
            manual_overrides=overrides_map.get(ref_date),
            auto_restart_rule=auto_restart_rule,
        )
        step = compute_daily_step(validated, prev_levels, is_base_seed_day=(idx == 0))

        for k, lvl_key in (("geral", "indice_geral"), ("primario", "indice_primario"), ("secundario", "indice_secundario"), ("terciario", "indice_terciario")):
            if step[lvl_key] is not None:
                prev_levels[k] = float(step[lvl_key])

        # Actualiza histórico físico apenas com observações reportadas
        for code, obs in day_obs.items():
            if obs.producao_qtd is not None:
                qty_history[code].append(float(obs.producao_qtd))
            if obs.capacidade_pct is not None:
                prev_capacity[code] = float(obs.capacidade_pct)

        lvl_g = float(step["indice_geral"])
        level_by_date[ref_date] = lvl_g

        prior_week = level_by_date.get(sorted_dates[idx - 5]) if idx >= 5 else None
        prior_month = level_by_date.get(sorted_dates[idx - 21]) if idx >= 21 else None
        prior_year_date = date(ref_date.year - 1, ref_date.month, min(ref_date.day, 28))
        prior_year = next((level_by_date[d] for d in reversed(sorted_dates[:idx]) if d <= prior_year_date and (prior_year_date - d) <= timedelta(days=5)), None)

        row_payload = {
            "data": ref_date.isoformat(),
            "vintage": vintage,
            "base_label": BASE_LABEL,
            "methodology_version": METHODOLOGY_VERSION,
            "dataset_env": dataset_env,
            "quality_class": quality_class,
            **step,
            "var_semanal_pct": _pct_change_vs_prior(lvl_g, prior_week),
            "var_mensal_pct": _pct_change_vs_prior(lvl_g, prior_month),
            "var_homologa_pct": _pct_change_vs_prior(lvl_g, prior_year),
        }
        row_payload["hash_snapshot"] = compute_snapshot_hash(
            {
                "data": row_payload["data"],
                "vintage": vintage,
                "dataset_env": dataset_env,
                "indice_geral": row_payload["indice_geral"],
                "var_diaria_pct": row_payload["var_diaria_pct"],
                "n_empresas_incluidas": row_payload["n_empresas_incluidas"],
            }
        )
        series.append(row_payload)
        panels[ref_date.isoformat()] = [r.to_dict() for r in validated]

    if rebase_to_base_month_mean:
        base_rows = [r for r in series if r["data"].startswith(BASE_LABEL)]
        if base_rows:
            for key in ("indice_geral", "indice_primario", "indice_secundario", "indice_terciario"):
                vals = [float(r[key]) for r in base_rows if r[key] is not None]
                if vals:
                    mean_base = sum(vals) / len(vals)
                    if mean_base > 0:
                        factor = BASE_LEVEL / mean_base
                        for r in series:
                            if r[key] is not None:
                                r[key] = round(float(r[key]) * factor, 6)

    return {
        "methodology_version": METHODOLOGY_VERSION,
        "base_label": BASE_LABEL,
        "base_level": BASE_LEVEL,
        "dataset_env": dataset_env,
        "quality_class": quality_class,
        "vintage": vintage,
        "sector_weights": dict(SECTOR_WEIGHTS),
        "auto_restart_rule": auto_restart_rule,
        "weights_check": validate_sector_weights(companies),
        "series": series,
        "validation_panels": panels,
        "aggregations": aggregate_period_levels(series),
        "chain_drift_diagnostic": build_chain_vs_fixed_base_diagnostic(companies, by_date, series),
    }


def aggregate_period_levels(series: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Média aritmética dos níveis diários (semanal, mensal, trimestral, anual)."""
    buckets: dict[str, dict[str, list[float]]] = {
        "semanal": defaultdict(list),
        "mensal": defaultdict(list),
        "trimestral": defaultdict(list),
        "anual": defaultdict(list),
    }
    for row in series:
        d = date.fromisoformat(row["data"])
        iso_y, iso_w, _ = d.isocalendar()
        q = (d.month - 1) // 3 + 1
        lvl = float(row["indice_geral"])
        buckets["semanal"][f"{iso_y}-W{iso_w:02d}"].append(lvl)
        buckets["mensal"][f"{d.year}-{d.month:02d}"].append(lvl)
        buckets["trimestral"][f"{d.year}-Q{q}"].append(lvl)
        buckets["anual"][f"{d.year}"].append(lvl)

    out: dict[str, list[dict[str, Any]]] = {}
    for gran, mapping in buckets.items():
        out[gran] = [
            {
                "periodo": period,
                "n_dias": len(vals),
                "indice_geral_medio": round(sum(vals) / len(vals), 6),
                "min": round(min(vals), 6),
                "max": round(max(vals), 6),
            }
            for period, vals in sorted(mapping.items())
        ]
    return out


def build_chain_vs_fixed_base_diagnostic(
    companies: list[IndustryCompany],
    by_date: dict[date, dict[str, RawObservation]],
    series: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compara o índice encadeado com um Laspeyres base fixa no painel equilibrado.

    Permite ao Economista monitorizar eventual *chain drift* ao longo do tempo.
    """
    if len(series) < 2:
        return {"available": False, "reason": "min_2_days_required"}

    first_d = date.fromisoformat(series[0]["data"])
    last_d = date.fromisoformat(series[-1]["data"])
    first_obs = by_date.get(first_d, {})
    last_obs = by_date.get(last_d, {})

    balanced_items: list[tuple[IndustryCompany, float, float]] = []
    for c in companies:
        o0 = first_obs.get(c.codigo_externo)
        o1 = last_obs.get(c.codigo_externo)
        if o0 and o1 and (o0.producao_qtd or 0) > 0 and o1.producao_qtd is not None:
            balanced_items.append((c, float(o0.producao_qtd), float(o1.producao_qtd)))

    if len(balanced_items) < MIN_CELL_COUNT:
        return {
            "available": False,
            "reason": "balanced_panel_below_k5",
            "balanced_count": len(balanced_items),
        }

    # Agrega por sector e depois por pesos sectoriais fixos
    sec_num: dict[str, float] = defaultdict(float)
    sec_den: dict[str, float] = defaultdict(float)
    for c, q0, q1 in balanced_items:
        sec_num[c.sector] += c.peso_intra_sector * (q1 / q0)
        sec_den[c.sector] += c.peso_intra_sector

    w_sum = sum(SECTOR_WEIGHTS[s] for s in VALID_SECTORS if sec_den[s] > 0)
    fixed_base_level = 100.0 * sum(
        SECTOR_WEIGHTS[s] * (sec_num[s] / sec_den[s])
        for s in VALID_SECTORS
        if sec_den[s] > 0
    ) / w_sum

    chained_level = float(series[-1]["indice_geral"])
    drift_pts = chained_level - fixed_base_level
    return {
        "available": True,
        "base_date": first_d.isoformat(),
        "end_date": last_d.isoformat(),
        "balanced_count": len(balanced_items),
        "chained_index": round(chained_level, 6),
        "fixed_base_laspeyres": round(fixed_base_level, 6),
        "chain_drift_points": round(drift_pts, 6),
        "chain_drift_pct": round((drift_pts / fixed_base_level) * 100.0, 6) if fixed_base_level > 0 else None,
        "alert": abs(drift_pts) >= 2.0,
    }
