# FINANCIAL_FORMULA_REGISTRY.md — Catálogo Oficial de Fórmulas e Motores

| Campo | Valor |
|---|---|
| **Código** | `VFTA-REG-FIN-001` |
| **Versão** | `1.0.0` (Inventário Baseline `HEAD a42ae1b`) |
| **Data** | `2026-12-23` |
| **Nota** | Nenhum motor possui ainda estado `Approved` formal — todos os estados reflectem a evidência verificada até à data. |

---

## 1. Inventário Completo de Motores no Repositório

> **Ajuste VFTA:** inclui não só `infrastructure/financial/` (6 módulos), mas também `domain/financial/` (2), `domain/catalog/` (3) e `domain/services/` (6) — evitando deixar motores fora do catálogo.

| Ficheiro Real | Domínio VFTA | Responsabilidade |
|---|---|---|
| `backend/app/infrastructure/financial/financial_math.py` | Engenharia | `npv`, `irr`, `mirr`, `payback_period`, `discounted_payback` |
| `backend/app/infrastructure/financial/viability_calculator.py` | Engenharia | Fluxos, `DRE`, Balanço PGC, `FCFF`, `FCFE`, `DSCR`, `TV`, rácios |
| `backend/app/infrastructure/financial/reconciliation_engine.py` | Engenharia | 20 controlos de reconciliação contabilística/financeira |
| `backend/app/infrastructure/financial/sensitivity_engine.py` | Engenharia | Tornado / análise de sensibilidade |
| `backend/app/infrastructure/financial/monte_carlo_engine.py` | Engenharia | Simulação estocástica / Cholesky |
| `backend/app/infrastructure/financial/ipo_valuation_engine.py` | Mercados / Engenharia | `WACC` IPO, `DCF`, múltiplos, `NAV`, Football Field |
| `backend/app/domain/financial/market_analytics.py` | Mercados | Índices `iVAB`, `OHLC`, `FX`, `Nelson-Siegel`, métricas fundamentalistas |
| `backend/app/domain/financial/portfolio_optimizer.py` | Mercados | Optimização Markowitz, VaR/CVaR, backtest |
| `backend/app/domain/catalog/country_packs.py` | Transversal | Parâmetros macro, fiscalidade, `Rf_local`, `CRP`, `compute_capm_wacc` |
| `backend/app/domain/catalog/investcontrol_evm_engine.py` | Monitorização | `PV`, `EV`, `AC`, `SPI`, `CPI`, `EAC`, Change Orders |
| `backend/app/domain/catalog/pip_cpm_engine.py` | Monitorização | Caminho crítico (`CPM`), folgas, cronograma WBS |
| `backend/app/domain/services/vmico_forecast_engine.py` | Economia Real | Índices sectoriais `V-MICO`, backfill, Holt damped |
| `backend/app/domain/services/vmico_benchmark_engine.py` | Economia Real | Benchmarks ICP / Numbeo |
| `backend/app/domain/services/vmico_quality_engine.py` | Economia Real | Outliers (`MAD`/`std`), qualidade `V-MICO` |
| `backend/app/domain/services/vmico_budget_engine.py` | Economia Real | Orçamentação por templates |
| `backend/app/domain/services/validation_lab_engine.py` | Engenharia | Revalidação externa/exportação lab |
| `backend/app/domain/services/africa_geo_engine.py` | Economia Real | Distâncias Haversine / corredores económicos |
| `backend/app/domain/services/import_intelligence_engine.py` | Economia Real | Custo desembarcado / radar de importações |

---

## 2. Catálogo de Fórmulas Registadas

| `formula_id` | Nome | Módulo Principal | Periodicidade / Tipo Taxa | Tolerância | Testes de Referência | Achados | `validation_status` | `approval_date` |
|---|---|---|---|---|---|---|---|---|
| `VFTA-FIN-NPV-001` | Net Present Value (`VAL`/`VPL`) | `financial_math.py` | Anual / Nominal ou Real (consistente) | Rel `<= 1e-6` (abs `<= 1e-4` se `|VPL|<100`) | `VFTA-NPV-001..003` | `V-FIN-04` | `Under Review` | `null` |
| `VFTA-FIN-IRR-001` | Internal Rate of Return (`TIR`) | `financial_math.py` | Anual / Decimal | Abs `<= 1e-6` | `VFTA-IRR-001..004` | `V-FIN-01`, `V-FIN-02`, `V-FIN-15` | `Suspended` *(rejeita negativas e falha micro/multi-raíz)* | `null` |
| `VFTA-FIN-MIRR-001` | Modified IRR (`MTIR`) | `financial_math.py` | Anual / Decimal | Abs `<= 1e-6` | `VFTA-MIRR-001` | — | `Validated` *(aguarda formalização `Approved`)* | `null` |
| `VFTA-FIN-PB-001` | Simple & Discounted Payback | `financial_math.py` | Anos | Abs `<= 1e-4` (`0.0` exacto p/ `CF0>=0`) | `VFTA-PB-001..002`, `VFTA-DPB-001` | `V-FIN-03` | `Under Review` | `null` |
| `VFTA-FIN-WACC-001` | WACC / CAPM (`country_packs`) | `country_packs.py` | Anual / Decimal | Abs `<= 1e-6` | `VFTA-WACC-001..004` | `V-FIN-17` (`EUR`) | `Under Review` | `null` |
| `VFTA-FIN-WACC-002` | WACC / CAPM (IPO Engine) | `ipo_valuation_engine.py` | Anual / Decimal | Abs `<= 1e-6` | `VFTA-WACC-001..002` | `V-FIN-19` | `Suspended` *(usa `Rf=4.25%` USD p/ AOA)* | `null` |
| `VFTA-FIN-NAV-001` | Net Asset Value (`NAV`) | `ipo_valuation_engine.py` | Stock / Moeda projecto | Abs `<= 0.01` | `VFTA-NAV-001..002` | `V-FIN-18` | `Suspended` *(erro `-50.0` dupla contagem)* | `null` |
| `VFTA-FIN-CF-001` | `FCFF` / `FCFE` / PGC 3-Statements | `viability_calculator.py` | Anual / Nominal | Abs `<= 0.01` | `test_phase2` + Invariantes §4.5 | `V-FIN-05..13, 16` | `Under Review` *(WIP c/ 4 ressalvas)* | `null` |
| `VFTA-FIN-DSCR-001` | `DSCR` / `CFADS` | `viability_calculator.py`, `investcontrol_evm_engine.py` | Anual / Rácio | Abs `<= 1e-4` (`None` se `DS=0`) | `VFTA-EVM-004` | `V-FIN-24` | `Under Review` | `null` |
| `VFTA-FIN-PF-001` | `LLCR`, `PLCR`, `Debt Capacity` | *A localizar / especificar* | Anual / Rácio | A definir | *Em falta* | — | **`Draft` (Não Auditado)** | `null` |
| `VFTA-FIN-TV-001` | Terminal Value (`Gordon` & `Multiple`) | `viability_calculator.py`, `ipo_valuation_engine.py` | Perpétuo / Nominal | Rel `<= 1e-6` | WIP Gordon test | `V-FIN-07` | `Under Review` *(WIP corrigido)* | `null` |
| `VFTA-FIN-SGR-001` | Sustainable Growth (`ROE × (1 - payout)`) | `viability_calculator.py` | Anual / Decimal | Abs `<= 1e-6` | A criar (`payout=None` -> `None`) | `V-FIN-10` | `Suspended` *(WIP hardcoda `30%`)* | `null` |
| `VFTA-FIN-FISHER-001` | Real vs Nominal (`Fisher`) | `viability_calculator.py` | Anual / Decimal | Rel `<= 1e-6` | A criar (hiperinflação) | `V-FIN-09` | `Under Review` *(WIP tem clamp `-0.95`)* | `null` |
| `VFTA-FIN-MC-001` | Monte Carlo Simulation (`Cholesky`) | `monte_carlo_engine.py` | Distribucional | IC `95%` / seed fixa | `VFTA-MC-001` | `V-FIN-14`, `V-FIN-17` | `Under Review` | `null` |
| `VFTA-FIN-SENS-001` | Tornado Sensitivity | `sensitivity_engine.py` | Delta VPL | Abs `<= 0.01` | WIP Tornado test | `V-FIN-13`, `V-FIN-14` | `Under Review` | `null` |
| `VFTA-FIN-BT-001` | Portfolio Backtest / VaR | `portfolio_optimizer.py` | Mensal / Anualizado | `vol` em `[19.5%, 20.5%]` | `VFTA-BT-001` | `V-FIN-20` | `Suspended` *(vol `16.06%` vs `20%`)* | `null` |
| `VFTA-FIN-EVM-001` | Earned Value (`PV`/`EV`/`AC`/`SPI`/`CPI`/`EAC`) | `investcontrol_evm_engine.py` | Mensal / Cumulativo | Exacto / `None` se `AC=0` | `VFTA-EVM-001..004` | `V-FIN-21..24` | `Suspended` *(EV duplo, PV=0.5, CPI=1.2)* | `null` |
| `VFTA-FIN-CPM-001` | Critical Path Method (`CPM`) | `pip_cpm_engine.py` | Dias | Exacto (0 dias) | A criar | — | **`Draft` (Não Auditado)** | `null` |
| `VFTA-FIN-VMICO-001` | Índice `V-MICO` Backfill & Holt Damped | `vmico_forecast_engine.py` | Mensal / Base 100 | `MoM` contínuo | `VFTA-VMICO-001` | `V-FIN-25`, `V-FIN-26` | `Suspended` *(pico `10.5M`)* | `null` |
| `VFTA-FIN-ICP-001` | Factores ICP / Numbeo | `vmico_benchmark_engine.py` | Factor relativo | AO base `= 1.0x` | A criar | `V-FIN-26` | `Under Review` | `null` |
| `VFTA-FIN-NS-001` | Curva Soberana `Nelson-Siegel` | `market_analytics.py` | Anual / Yield | A definir | A criar | `V-FIN-17` | `Under Review` | `null` |
| `VFTA-FIN-IVAB-EQ-001` | `iVAB-AO`, `iVAB-AO20`, `iVAB-AO20-USD`, `iVAB-SADC` | `market_analytics.py` | Diário / Laspeyres Divisor | Divisor `<= 1e-9`; invariante horizonte | `VFTA-IVAB-001` | `V-MKT-01..14` | `Suspended` *(2 fórmulas + `UNTLAAAA` + ruído)* | `null` |
| `VFTA-FIN-IVAB-OT-001` | `iVAB-OT` (Soberano) | `market_analytics.py` | Diário / Total Return MtM | Divisor `<= 1e-9` | A criar | `V-MKT` (`BT`/`MCOP` misturados) | `Suspended` *(contaminado + jitter)* | `null` |

---

## 3. Registo-Exemplo JSON (Schema do `Financial Formula Registry`)

```json
{
  "formula_id": "VFTA-FIN-NPV-001",
  "name": "Net Present Value",
  "module": "backend/app/infrastructure/financial/financial_math.py",
  "version": "1.0.0",
  "currency": "multi-currency (ISO-4217, consistent with discount rate)",
  "cashflow_frequency": "annual",
  "rate_type": "nominal_or_real_consistent",
  "tolerance": { "relative": 1e-6, "absolute_near_zero": 1e-4 },
  "validation_level_max_passed": "F1 (partial — r<=-1 fails)",
  "validation_status": "Under Review",
  "reference_tests": ["VFTA-NPV-001", "VFTA-NPV-002", "VFTA-NPV-003"],
  "owner": null,
  "approval_date": null
}
```
