"""Motor Sandbox (D5 · SIMULATED) para teste e análise automática DST 001/2026.

Isolamento rigoroso (VFTA-DQ-001):
- Toda execução sai marcada ``dataset_env = "sandbox"`` e ``quality_class = "D5"``.
- Nunca escreve em tabelas/vintages de produção.
- Inclui cenários realistas de stress-test: não-resposta, outlier ``> 20%``,
  divergência produção vs capacidade (``+5% / -5 p.p.``), paragem total por energia
  e retoma automática no dia seguinte (``retoma_pos_paragem``).
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any

from app.domain.financial.industrias_index_engine import (
    IndustryCompany,
    RawObservation,
    compute_series_chain,
)


def _business_days(start: date, count: int) -> list[date]:
    days: list[date] = []
    cur = start
    while len(days) < count:
        if cur.weekday() < 5:
            days.append(cur)
        cur += timedelta(days=1)
    return days


def build_sandbox_demo_dataset(*, n_days: int = 12, start_date: date | None = None) -> tuple[list[IndustryCompany], list[RawObservation]]:
    """Gera painel sintético determinístico (18 empresas, 6 por sector, Base Jan 2027)."""
    start = start_date or date(2027, 1, 4)
    days = _business_days(start, max(3, min(n_days, 60)))

    companies: list[IndustryCompany] = []
    weight_each = round(1.0 / 6.0, 8)
    sector_specs = [
        ("primario", "SIM-P", "0610", ["Luanda", "Zaire", "Cabinda", "Huambo", "Benguela", "Malanje"]),
        ("secundario", "SIM-S", "1061", ["Luanda", "Benguela", "Huíla", "Cuanza Sul", "Cabinda", "Huambo"]),
        ("terciario", "SIM-T", "4923", ["Luanda", "Benguela", "Huíla", "Lobito", "Cabinda", "Huambo"]),
    ]
    for sector, prefix, cae, provs in sector_specs:
        for i in range(6):
            # Última empresa ajusta arredondamento para soma exacta = 1.0
            w = round(1.0 - weight_each * 5, 8) if i == 5 else weight_each
            companies.append(
                IndustryCompany(
                    codigo_externo=f"{prefix}{i + 1:02d}",
                    sector=sector,
                    subsector_cae=cae,
                    provincia=provs[i],
                    peso_intra_sector=w,
                    data_entrada=start,
                    estado="activa",
                )
            )

    base_qty = {c.codigo_externo: 1000.0 + idx * 120.0 for idx, c in enumerate(companies)}
    last_qty = dict(base_qty)
    last_cap = {c.codigo_externo: 78.0 for c in companies}
    observations: list[RawObservation] = []

    for d_idx, ref_d in enumerate(days):
        for c_idx, comp in enumerate(companies):
            code = comp.codigo_externo

            # Cenário 1: não-resposta de SIM-T06 no dia 3 (exclui e repondera)
            if d_idx == 2 and code == "SIM-T06":
                continue

            # Cenário 2: paragem total por energia em SIM-S02 no dia 4 + retoma automática no dia 5
            if d_idx == 3 and code == "SIM-S02":
                observations.append(
                    RawObservation(
                        data_referencia=ref_d,
                        codigo_externo=code,
                        producao_qtd=0.0,
                        unidade="ton",
                        var_diaria_pct=-100.0,
                        vendas_valor=0.0,
                        capacidade_pct=0.0,
                        paragem_sim_nao=True,
                        motivo_paragem="energia",
                    )
                )
                last_qty[code] = 0.0
                continue

            if d_idx == 4 and code == "SIM-S02":
                resumed = base_qty[code] * 0.96
                observations.append(
                    RawObservation(
                        data_referencia=ref_d,
                        codigo_externo=code,
                        producao_qtd=round(resumed, 2),
                        unidade="ton",
                        vendas_valor=round(resumed * 5000.0, 2),
                        capacidade_pct=74.0,
                        paragem_sim_nao=False,
                    )
                )
                last_qty[code] = resumed
                continue

            # Cenário 3: outlier > 20% em SIM-P03 no dia 6 (semáforo amarelo, aguarda confirmação)
            if d_idx == 5 and code == "SIM-P03":
                spiked = max(last_qty[code], 1.0) * 1.28
                observations.append(
                    RawObservation(
                        data_referencia=ref_d,
                        codigo_externo=code,
                        producao_qtd=round(spiked, 2),
                        unidade="bbl",
                        var_diaria_pct=28.0,
                        vendas_valor=round(spiked * 75000.0, 2),
                        capacidade_pct=88.0,
                        paragem_sim_nao=False,
                    )
                )
                last_qty[code] = spiked
                continue

            # Cenário 4: divergência produção (+7%) vs capacidade (-8.5 p.p.) em SIM-S04 no dia 7
            if d_idx == 6 and code == "SIM-S04":
                q_new = max(last_qty[code], 1.0) * 1.07
                cap_new = max(0.0, last_cap[code] - 8.5)
                observations.append(
                    RawObservation(
                        data_referencia=ref_d,
                        codigo_externo=code,
                        producao_qtd=round(q_new, 2),
                        unidade="ton",
                        var_diaria_pct=7.0,
                        vendas_valor=round(q_new * 6000.0, 2),
                        capacidade_pct=round(cap_new, 2),
                        paragem_sim_nao=False,
                    )
                )
                last_qty[code] = q_new
                last_cap[code] = cap_new
                continue

            wave = math.sin((d_idx + 1) * 0.55 + c_idx * 0.4) * 0.018 + 0.0025
            prev = last_qty[code] if last_qty[code] > 0 else base_qty[code]
            q_val = prev * (1.0 + wave) if d_idx > 0 else base_qty[code]
            cap_val = 78.0 + math.cos(d_idx * 0.35 + c_idx * 0.5) * 4.5
            observations.append(
                RawObservation(
                    data_referencia=ref_d,
                    codigo_externo=code,
                    producao_qtd=round(q_val, 2),
                    unidade="unit",
                    var_diaria_pct=round(wave * 100.0, 4) if d_idx > 0 else 0.0,
                    vendas_valor=round(q_val * 4500.0, 2),
                    capacidade_pct=round(cap_val, 2),
                    paragem_sim_nao=False,
                )
            )
            last_qty[code] = q_val
            last_cap[code] = cap_val

    return companies, observations


def run_sandbox_analysis(
    companies: list[IndustryCompany] | None = None,
    observations: list[RawObservation] | None = None,
    *,
    n_days: int = 12,
    auto_restart_rule: bool = True,
    rebase_to_base_month_mean: bool = False,
) -> dict[str, Any]:
    """Executa análise completa DST 001/2026 em modo Sandbox isolado (D5)."""
    using_demo = companies is None or observations is None
    if using_demo:
        companies, observations = build_sandbox_demo_dataset(n_days=n_days)

    result = compute_series_chain(
        companies,
        observations,
        vintage="provisorio",
        dataset_env="sandbox",
        quality_class="D5",
        auto_restart_rule=auto_restart_rule,
        rebase_to_base_month_mean=rebase_to_base_month_mean,
    )

    alert_summary = {"verde": 0, "amarelo": 0, "vermelho": 0, "outliers": 0, "divergencias": 0, "retomas_pos_paragem": 0}
    for panel_rows in result["validation_panels"].values():
        for r in panel_rows:
            alert_summary[r["semaforo"]] = alert_summary.get(r["semaforo"], 0) + 1
            if "outlier_20pct" in r["flags"]:
                alert_summary["outliers"] += 1
            if "divergencia_producao_capacidade" in r["flags"]:
                alert_summary["divergencias"] += 1
            if "retoma_pos_paragem" in r["flags"]:
                alert_summary["retomas_pos_paragem"] += 1

    return {
        "sandbox_mode": True,
        "simulated_data": using_demo,
        "warning_banner": "SANDBOX · D5 SIMULATED — Não alimenta índices oficiais nem séries publicadas (VFTA-DQ-001).",
        "alert_summary": alert_summary,
        **result,
    }
