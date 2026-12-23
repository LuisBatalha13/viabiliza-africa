# VFTA-FIN-001 — Norma de Validação Matemática e Financeira

| Campo | Valor |
|---|---|
| **Código** | `VFTA-FIN-001` |
| **Versão** | `1.0.0` (Draft Operacional — Baseline `HEAD a42ae1b`) |
| **Data** | `2026-12-23` |
| **Estado** | `PROPOSTO — Aguarda Aprovação Formal` |
| **Complementa** | `FINANCIAL_FORMULA_REGISTRY.md` e `AUDIT_FINDINGS_VERIFIED.md` |

> **Restrição desta etapa:** nenhuma fórmula ou motor de produção foi alterado. Todos os valores de erro actual provêm de execuções independentes reproduzíveis em ambiente local *read-only*.

---

## 1. Princípio Geral e Os 5 Níveis de Validação (`F1`–`F5`)

Nenhum indicador financeiro crítico pode ser utilizado em decisões de investimento sem especificação formal, referência independente e testes automatizados reproduzíveis.

| Nível | Verificação | Exemplo de Falha Já Detectada no Repositório |
|---|---|---|
| **`F1`** | **Correcção matemática** | `irr([-100,40,40]) → None` (exacto: `-13.6675%`); `payback([100,50]) → 2.0`; `npv(-1.0) → 0.0`. |
| **`F2`** | **Coerência contabilística** | `NAV` a valor contabilístico devolve `600.00` em vez de `650.00` (dupla contagem caixa/passivo corr.); `sustaining_capex` não depreciado em `HEAD`. |
| **`F3`** | **Coerência económica** | `WACC AO/AOA` usa `Rf=4.25%` USD (`15.52%` vs `20.84%` local); `VGF` mistura base privada (`FCFF[0]`) com total (`ROIC`); `CPI = 1.2` inventado. |
| **`F4`** | **Coerência entre módulos** | `BNA 14.0%` vs `AEO 19.5%`; `build_company_ohlc_series` USD usa FX spot enquanto `iVAB-AO20-USD` usa FX histórico; `iVAB` muda `latest_value` consoante o horizonte. |
| **`F5`** | **Reprodutibilidade e rastreabilidade** | `V-MICO backfill` injecta `100.0 → 10.500.076,04`; `iVAB` injecta ruído SHA-256/sinusoidal em `5S`/`1M`/`60S`; falta `dataset_version` e `formula_version` em snapshots. |

> **Regra de ouro:** um balanço equilibrado (`Activo == Passivo + CP`) é **necessário, mas não suficiente** — dois erros opostos podem anular-se mutuamente (como ocorreu no `NAV` / `VGF`).

---

## 2. Regras Inegociáveis de Modelação

1. **Sem regras economicamente injustificadas:** **NÃO** impor `WACC > inflação` como regra cega (taxas reais soberanas negativas ocorrem legitimamente). A regra obrigatória é **consistência moeda / poder de compra** (nominal local ↔ `Rf_local` sem `CRP` duplo; nominal USD ↔ `Rf_USD + CRP`; real ↔ Fisher sem *clamp* arbitrário `-0.95`).
2. **Sem constantes arbitrárias para indicadores indefinidos:** quando um parâmetro ou denominador não existe ou é zero, devolver `None` / estado não aplicável (ex.: **não** inventar `dividend_payout_pct = 30.0%`, `CPI = 1.2`, `PV = 0.5 * BAC`, `DSCR = 999.0` nem `TIR = 0.0`).
3. **Sem silenciosamente anular `TIR` válida:** distinguir `None` (sem raiz real) de TIR negativa matematicamente válida e sinalizar explicitamente **múltiplas raízes**.
4. **Comparação pré-arredondamento:** asserções críticas comparam valores internos de precisão total (`Decimal` ou `float64`) antes de arredondar para apresentação na UI/PDF.

---

## 3. Matriz de Tolerâncias Harmonizada (`VFTA-FIN-001`)

> **Ajuste aplicado:** harmoniza e aperta as tolerâncias da validação anterior (`1e-4` absoluto em `VAL` / `1e-3%` em `TIR`/`WACC`) para o padrão `VFTA-FIN-001` (`<= 1e-6`).

| Tipo de Verificação | Tolerância Inicial Proposta | Nota de Implementação (Evitar Falsos Positivos) |
|---|---|---|
| **Identidade contabilística (valores exactos)** | Igualdade dentro da precisão monetária (`<= 0.01` na moeda) | `total_assets == total_equity_and_liabilities`, `FCFF == FCFE` (sem dívida/VGF). |
| **Soma de pesos de carteira / índice** | `|sum(w) - 1.0| <= 1e-6` (`0,000001`) | Tolerância em fracção decimal (`0.0001%`). |
| **`VAL / VPL` determinístico** | Erro relativo `<= 1e-6`, com fallback absoluto `<= 1e-4` quando `|VAL| < 100` | Evita divisão por zero em casos de break-even (`VAL ≈ 0`). |
| **`TIR / MIRR` determinística** | `|got - expected| <= 1e-6` **em taxa decimal** (`0,0001%`) | Ex.: `-0.136675` ± `1e-6`. |
| **`WACC` determinístico** | `|got - expected| <= 1e-6` **em taxa decimal** (`0,0001%`) | Ex.: `0.2084` ± `1e-6`. |
| **Índices financeiros (`iVAB` / `V-MICO`)** | Precisão interna `float64` / `Decimal(18,8)` (apresentação 2 casas) | Divisor contínuo sem saltos em rebalanceamento (`|idx_pos / idx_pre - 1| <= 1e-9`). |
| **Simulações Monte Carlo** | Intervalos estatísticos explícitos (`95%` IC / `100` seeds fixas) | Não exigir igualdade bit-a-bit entre seeds diferentes; exigir reprodutibilidade com a mesma seed. |
| **Dados externos** | Tolerância definida por fonte e unidade em `DATA_SOURCE_REGISTRY.md` | Ex.: cotações BODIVA exactas; câmbio conforme casas oficiais BNA. |

---

## 4. Casos de Referência Independentes por Família Financeira

### 4.1 `VAL / VPL` (`financial_math.py`)

$$VAL = \sum_{t=0}^{N} \frac{FC_t}{(1+r)^t}$$

| ID Teste | Entrada | Esperado Analítico | Actual (`HEAD a42ae1b`) | Estado |
|---|---|---|---|---|
| `VFTA-NPV-001` | `CF = [-1000, 600, 600]`, `r = 10%` | **`41.322314`** (`41.3223`) | A incluir no suite (`VFTA`) | **Referência VFTA** |
| `VFTA-NPV-002` | `CF = [-100, 50, 60, 40]`, `r = 10%` | **`25.093914`** | `25.0939` | OK |
| `VFTA-NPV-003` | `CF = [-100, 120]`, `r = -1.0` | **`ValueError`** (indefinido) | `0.0` (`V-FIN-04`) | **`CONFIRMED_OPEN`** |

### 4.2 `TIR / MIRR / Payback` (`financial_math.py`)

| ID Teste | Entrada | Esperado Analítico | Actual (`HEAD a42ae1b`) | Estado |
|---|---|---|---|---|
| `VFTA-IRR-001` | `CF = [-100, 40, 40]` | **`-0.136675`** (`-13.67%` / corrige `-13.94%` da auditoria anterior!) | `None` (`V-FIN-01`) | **`CONFIRMED_OPEN`** |
| `VFTA-IRR-002` | `CF = [-100, 240, -142]` | Duas raízes: **`0.058579`** e **`0.341421`** (`NPV@15% = 1.3233`); sinalizar ambiguidade | `None` (`V-FIN-02`) | **`CONFIRMED_OPEN`** |
| `VFTA-IRR-003` | `CF = [-1e-7, 2e-7]` (escala micro) | **`1.000000`** (`100.00%`) | `4.5050` (`450.5%`, `V-FIN-02`) | **`CONFIRMED_OPEN`** |
| `VFTA-IRR-004` | `CF = [-100, 200, -120]` ($\Delta < 0$) | **`None`** (sem raiz real) | `None` | OK |
| `VFTA-MIRR-001` | `CF = [-100, 50, 80]`, `rf=10%`, `rr=12%` | **`0.166190`** (`16.62%`) | Exacto | OK |
| `VFTA-PB-001` | `CF = [100, 50]` (`CF[0] >= 0`) | **`0.0`** anos | `2.0` (`V-FIN-03`) | **`CONFIRMED_OPEN`** |
| `VFTA-DPB-001` | `CF = [100, 50]`, `r = 10%` | **`0.0`** anos | `2.2` (`V-FIN-03`) | **`CONFIRMED_OPEN`** |
| `VFTA-PB-002` | `CF = [-100, 40, 40, 40]` | **`2.500000`** anos | `2.5` | OK |

### 4.3 `WACC / CAPM` (`country_packs.py` & `ipo_valuation_engine.py`)

$$WACC = \frac{E}{D+E}K_e + \frac{D}{D+E}K_d(1-T)$$

| ID Teste | Cenário | Referência `country_packs` | Actual `ipo_valuation_engine` | Critério de Aceitação |
|---|---|---|---|---|
| `VFTA-WACC-001` | `AO` / `AOA`, `D/V=13.3%`, `Kd=19.5%`, `T=25%` | **`0.2084`** (`Rf_local=16.5%`, `CRP=0%`) | `0.1552` (`Rf=4.25%` USD — `V-FIN-19`) | Delegar a `country_packs` por moeda (`<= 1e-6`), **sem** regra `WACC > inflação`. |
| `VFTA-WACC-002` | `AO` / `USD`, `D/V=13.3%`, `Kd=9.5%`, `T=25%` | `Rf_USD=4.25% + Beta_L*5% + CRP=6.8%` | `0.1552` | Sem dupla contagem de `CRP`. |
| `VFTA-WACC-003` | `D/V = 0%` | `WACC == Ke` exacto | Verificar `d_over_e=0` | `|WACC - Ke| <= 1e-6`; contínuo em `D/V -> 100%`. |
| `VFTA-WACC-004` | Fluxos em `EUR` | `Rf_EUR` (curva Euro, não `Rf_USD`) | A verificar | Não misturar `Rf_USD` com fluxos `EUR`. |

### 4.4 `DCF` e `NAV` (`ipo_valuation_engine.py`)

Balanço sintético `NAV-REF-01`: `fixed=500`, `intangibles=50`, `cash=150`, `AR+Inv=250` (`CA=400`, `TA=950`); `CL=200`, `LT_debt=100` (`TL=300`, `Equity=650`).

| ID Teste | Fair Values | Esperado Analítico | Actual | Erro |
|---|---|---|---|---|
| `VFTA-NAV-001` | Valor contabilístico (`500`, `50`) | **`650.00`** (`== Equity`) | **`600.00`** (`V-FIN-18`) | `-50.00` (caixa `+150` e `CL -200` duplicados) |
| `VFTA-NAV-002` | Ajustado (`575`, `120`) | **`795.00`** | **`745.00`** (`V-FIN-18`) | `-50.00` |

### 4.5 Demonstrações (`DRE`, `Balanço PGC`, `DFC`, `FCFF`/`FCFE`)

Invariantes obrigatórias para todos os anos `t = 0..N`:
1. `total_assets[t] == total_equity_and_liabilities[t]` (`<= 0.01`).
2. `closing_cash[t] == cash[t] - bank_overdraft[t]` (`<= 0.01`).
3. `EBITDA = Revenue - OPEX`; `EBIT = EBITDA - Dep`; `EBT = EBIT - Interest`; `NI = EBT - Tax`.
4. `debt_balance[t] == debt_balance[t-1] - principal[t]`; `debt_balance[maturity] == 0.0`.
5. Sem dívida e sem subvenção: `FCFF[t] == FCFE[t]` (`<= 0.01`).
6. **WIP local (`viability_calculator.py`) — 4 ressalvas obrigatórias no Gate 0/Sprint 01:**
   - `V-FIN-06`: separar `wc_recovery_terminal` (**com sinal**, sem `max(0.0, ...)`) de `salvage_terminal` (imobilizado; hoje quebra `test_phase2_financial_integrity.py:65` — `8585806.91 != 4000000.0`).
   - `V-FIN-08`: separar visão *Project* (`global_i0`) e *Private Sponsor* (`global_i0 - vgf`).
   - `V-FIN-09`: remover *clamp* `-0.95` da identidade de Fisher.
   - `V-FIN-10`: remover `dividend_payout_pct = 30.0` hardcoded; se `None`, devolver `None`.

### 4.6 Project Finance (`DSCR`, `CFADS`, `LLCR`, `PLCR`, `Debt Capacity`)

$$DSCR_t = \frac{CFADS_t}{\text{Interest}_t + \text{Principal}_t}$$

- `CFADS` calculado explicitamente (nunca substituído por `EBITDA` bruto).
- Quando `DebtService[t] == 0`, devolver **`None` / `"N/A"`** (nunca `0.0` nem `999.0`).
- **Nota de lacuna VFTA:** `LLCR`, `PLCR` e `Debt Capacity` (mencionados no §16.6 do `VFTA-FIN-001`) ainda **não foram auditados** no repositório e constam em `FINANCIAL_FORMULA_REGISTRY.md` como `Draft / Não Auditado`.

### 4.7 `EVM` (`investcontrol_evm_engine.py`)

| ID Teste | Cenário | Esperado | Actual | Defeito |
|---|---|---|---|---|
| `VFTA-EVM-001` | Tarefa futura (`planned_start > hoje`), `BAC=100`, sem logs | `PV=0`, `EV=0`, `AC=0`, `SPI=None`, `CPI=None` | `PV=50` (`0.5*BAC`) | `V-FIN-22` |
| `VFTA-EVM-002` | `BAC=1000`, `EV=200`, `AC=0` | `CPI=None`, `EAC=None` | `CPI=1.2`, `EAC=833.33` | `V-FIN-23` |
| `VFTA-EVM-003` | 2 logs cumulativos (`30%`, `50%` de `BAC=100`) | `EV=50` | `max/sum = 80` | `V-FIN-21` |
| `VFTA-EVM-004` | Change Order `delta_opex=+100`, `tax=25%` | `delta_FCFF=-75` (c/ escudo fiscal) | `-100` (pré-imposto) | `V-FIN-24` |

### 4.8 Monte Carlo, Backtest, `V-MICO` e `iVAB`

- **`VFTA-BT-001` (`portfolio_optimizer.py`):** alvo `20.0%` volatilidade anual — actual `16.06%` (`V-FIN-20`). Exige $b = \sqrt{1-a^2}$ e média de `100` seeds em `19.5%..20.5%`.
- **`VFTA-MC-001` (`monte_carlo_engine.py`):** verificar distribuições, matriz de correlação PSD (Cholesky incluindo `rev_y1` — `V-FIN-17`), seeds fixas, convergência e extremos.
- **`VFTA-VMICO-001` (`vmico_forecast_engine.py`):** backfill `tractor_4x4` actual salta `100.0 → 10.500.076,04` (`V-FIN-25`). Exige backfill retrospectivo contínuo (`MoM < 20%`).
- **`VFTA-IVAB-001` (`market_analytics.py`):** mesmo índice, mesma data e mesma versão metodológica ⇒ **exactamente o mesmo nível** em `60S`, `1A` e `MAX_IPO`, sem *look-ahead bias*, sem `UNTLAAAA` (`pre_ipo_reference`) e sem ondas sintéticas (`iVAB-AO`: `5853.22`, `iVAB-AO20`: `9660.74`, `iVAB-AO20-USD`: `4555.56` no protótipo canónico de `2026-12-18`).

---

## 5. Ciclo de Vida e Critérios de Aprovação

**5 condições obrigatórias:** (1) Especificação registada em `FINANCIAL_FORMULA_REGISTRY.md`; (2) Referência independente verificável; (3) Testes determinísticos/estatísticos aprovados; (4) Coerência API ↔ BD ↔ UI ↔ Relatórios (PDF/DOCX/Excel); (5) Rastreabilidade (`formula_version`, `dataset_version`, pressupostos).

**Estados oficiais:** `Draft` → `Under Review` → `Validated` (testes técnicos verdes) → `Approved` (aprovação formal documentada) → `Deprecated` / `Suspended`.

> **Aprovação administrativa nunca substitui evidência de testes.**
