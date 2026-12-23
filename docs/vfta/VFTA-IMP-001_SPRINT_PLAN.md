# VFTA-IMP-001 — Plano de Implementação por Sprints (18 Sprints / 36 Semanas)

| Campo | Valor |
|---|---|
| **Código** | `VFTA-IMP-001` |
| **Versão** | `1.0.0` (Reconciliado com `AUDIT_FINDINGS_VERIFIED.md`) |
| **Cadência** | `18` sprints quinzenais (`36` semanas indicativas) |
| **Estado** | `PROPOSTO — Aguarda Autorização para Iniciar Sprint 01` |

> **Aviso de realismo:** horizonte indicativo dependente de dependências externas (acesso Vercel/Render/Supabase, validação de licenças e testes E2E). As correcções urgentes **não** esperam pelos 18 sprints: começam nos Sprints 01–03.

---

## 1. Ajustes Estratégicos Aplicados sobre o VFTA Original

1. **Correspondência `AUD-* ↔ V-*` explícita** (Secção 2) — evita retrabalho e cobre os `V-SEC-07..21` ainda abertos além da lista curta `AUD-SEC-01/02/03/10/11`.
2. **Gate 0 (20 ficheiros WIP locais) integrado no Sprint 01** — decide isolamento ou saneamento antes de congelar a tag de baseline `a42ae1b`.
3. **Antecipação de estabilidade:** `V-PERF-01` (SSE bloqueante 240s) e `V-SW-01..03` (3 crashes HTTP `500`) puxados para os **Sprints 02–03** (não aguardam pelo Sprint 17); `V-PERF-02` (N+1/scans 50k) antecipado para **Sprint 12/13**.

---

## 2. Mapeamento `AUD-SEC-*` ↔ `V-SEC-*` (Sprint 02)

| ID VFTA (`AUD-*`) | ID(s) Atómico(s) Verificados | Estado Actual | Ação no Sprint 02 |
|---|---|---|---|
| `AUD-SEC-01` | `V-SEC-01` (`proxy.ts` fail-open JWT) | `PATCHED_IN_WIP` | Confirmar `JWT_SECRET_KEY` Vercel + `node --test` |
| `AUD-SEC-02` | `V-SEC-02` (`"/admin"` delegado sem `admin_depts`) | `PATCHED_IN_WIP` | `node --test` + teste revogação/refresh |
| `AUD-SEC-03` | `V-SEC-03` (segredos default fora de `prod`) | `PATCHED_IN_WIP` | Teste `RENDER=true` + separar chaves |
| `AUD-SEC-10` | `V-SEC-04`, `V-SEC-05` (XSS proforma + raw HTML PDF) | `PATCHED_IN_WIP` | Testes XSS multi-campo + UI modal/wizard |
| `AUD-SEC-11` | `V-SEC-06` (TLS `verify=False` AGT NIF) | `PATCHED_IN_WIP` | Teste mock `SSLError` |
| *(Fora da lista curta — críticos abertos)* | `V-SEC-07..21` (cookies `HttpOnly`, enumeração, `ProxyFix`/RPC rate-limit, Summit, paywall Markets, Connect scopes/SSRF) | **`CONFIRMED_OPEN`** | **Incluídos obrigatoriamente no Sprint 02–03** |

---

## 3. Visão Geral dos 18 Sprints (Fases A–E)

### FASE A — Segurança e Estabilização (Marco A)

| Sprint | Objectivo | Âmbito Técnico (`V-*`) | Entregável / Condição de Aprovação | Esforço Est. |
|---|---|---|---|---:|
| **01** | **Baseline, Gate 0 (WIP), Ambientes & Backups** | Decidir destino dos 20 ficheiros WIP (`V-FIN-06/08/09/10` + 1 teste falhado `8585806.91 != 4000000.0`), tag `a42ae1b`, staging, backups/restore testado, `JWT_SECRET_KEY` Vercel/Render, branch protection, policy SQL `072+`. | Baseline recuperável + `28/28` testes verdes (se WIP saneado) + checklist staging/backup assinado. | `10d` |
| **02** | **Segurança P0 & Crashes HTTP 500** | Fechar regressão `V-SEC-01..06`; corrigir `V-SEC-07..16` (sessões `HttpOnly`, enumeração, `ProxyFix`, RPC rate limit, Summit, paywall Markets, AEO RBAC); **`V-SW-01..03`** (`400` em vez de `500`); **`V-PERF-01`** (SSE não bloqueante). | Zero `V-SEC` críticos/altos pendentes no âmbito; `/health` `<100ms` sob 5 conexões SSE; `0` crashes `500`. | `12d` |
| **03** | **Segurança Complementar & CI/CD** | `V-SEC-17..27` (Connect scopes/quota/quarentena, SSRF, PostgREST `.or_()`, CSV formula injection, telemetria, uploads streaming, `error_handlers`, pins `requirements.txt`); `V-SW-04..05` (RPCs ACID); pipeline CI com gates de segurança e testes. | CI verde obrigatório em PRs; zero fugas SQL/SSRF/formula injection nos testes. | `10d` |

### FASE B — Exactidão dos Motores Financeiros (Marco B — Parte 1)

| Sprint | Objectivo | Âmbito Técnico (`V-*`) | Entregável / Condição de Aprovação | Esforço Est. |
|---|---|---|---|---:|
| **04** | **Financial Formula Registry (Código & Testes)** | Estruturar `formula_registry` versionado em código + harness de referência independente (`F1`–`F5`, tolerâncias `<= 1e-6`). | Registo executável + testes de contrato para `VFTA-FIN-*`. | `8d` |
| **05** | **`VAL`, `TIR`, `MIRR`, `Payback`, `WACC`** | `V-FIN-01..04`, `V-FIN-15`, `V-FIN-19` (`financial_math.py`, `country_packs.py`, delegação `WACC` no `ipo_valuation_engine.py`, `EUR` `Rf`). | `VFTA-NPV-001..003`, `VFTA-IRR-001..004`, `VFTA-PB/DPB`, `VFTA-WACC-001..004` verdes (`<= 1e-6`). | `10d` |
| **06** | **`FCFF`, `FCFE`, `CAPEX`, `NFM`, `DSCR`** | Fechar definitivamente `V-FIN-05..16` (se ainda pendentes pós-Gate 0), separar *Project* vs *Private* (`VGF`), `wc_recovery_terminal` com sinal, `payout=None → None`, Fisher sem clamp, `DSCR`/`CFADS` partilhado. | Invariantes PGC/FCFF/FCFE/DSCR `<= 0.01`; `test_phase2` verde. | `10d` |
| **07** | **`DCF`, `NAV`, `IPO`** | `V-FIN-18` (`NAV` sem dupla contagem), alinhamento `Football Field`, verificação `LLCR`/`PLCR`/`Debt Capacity` (`VFTA-FIN-PF-001`). | `VFTA-NAV-001 == 650.00`, `VFTA-NAV-002 == 795.00`; `DCF` reconciliado c/ `country_packs`. | `9d` |
| **08** | **Monte Carlo, Carteiras, `EVM`, `V-MICO`** | `V-FIN-17` (pacote médio por PRs), `V-FIN-20` (backtest `b=sqrt(1-a^2)`), `V-FIN-21..24` (`EVM`), `V-FIN-25..26` (`V-MICO` backfill, Holt, ICP AO `=1.0x`), `CPM`. | `BT-VOL-01` em `[19.5%,20.5%]`; `EVM-01..04`; `VMICO-BF-01` contínuo (`MoM < 20%`). | `12d` |

### FASE C — Integridade dos Dados & `iVAB v2` (Marco B — Parte 2)

| Sprint | Objectivo | Âmbito Técnico (`V-*`) | Entregável / Condição de Aprovação | Esforço Est. |
|---|---|---|---|---:|
| **09** | **Source Registry & Licenças** | Tabela `data_sources` + metadados formais (`VFTA-DQ-001 §5`), revisão de termos de uso de scrapers/feeds, unificação `BNA_FX_POLICY` (`19.5%` vs `14.0%`). | `100%` fontes inventariadas com `licence_status` e procedimento de reconciliação. | `8d` |
| **10** | **`RAW`, `STAGING`, `QUALITY` & Data Quality Engine** | Migração `072` (5 camadas, 16 metadados, `D1..D6` × `validation_status`, `listing_status`, `free_float_pct`, `fx_rates_history`, `corporate_actions`, `exchange_calendars`), detecção de anomalias e quarentena. | Dados inválidos bloqueados antes de `CANONICAL`; quarentena não contamina motores; correcção versionada (`superseded`). | `12d` |
| **11** | **`CANONICAL` Store & Proveniência API/UI** | `dataset_version`, propagação `vfta_meta` nas APIs, correcção `provenance_audit` (`"bulletin_official"`), `V-SEC-19` integrado (`POST /prices/contribute` -> `D6/pending`), `fx_rates_history` p/ `NAD`/`SZL`/`CVE`. | `100%` dados publicados com rastreabilidade completa e selo `D1..D6`. | `10d` |
| **12** | **Governação & Reconstrução `iVAB v2`** | `V-MKT-01..14`: excluir `UNTLAAAA` (`pre_ipo_reference`), motor único Laspeyres divisor trimestral (`n<5` -> `1/n`), remover ondas sintéticas/`ripple`/`jitter`, separar `iVAB-OT` (só OT-NR MtM) e `iVAB-SADC` vs `iVAB-AFRICA`; preservar `iVAB-v1-legacy`. | `latest_value` **idêntico** em `60S`/`1A`/`MAX_IPO`; zero *look-ahead bias*; metodologia pública actualizada. | `12d` |

### FASE D — Integração dos 5 Domínios (Marco C — Parte 1)

| Sprint | Objectivo | Âmbito | Entregável | Esforço Est. |
|---|---|---|---|---:|
| **13** | **Mercados + Economia Real + Performance Dados** | **`V-PERF-02`** (eliminar `N+1` e scans de 50k em memória antes da escala), unificação `fx_rates_history` e `country_packs` entre Markets e V-MICO/Connect. | `<= 3` queries nas listagens principais; benchmarks comparáveis na mesma moeda. | `10d` |
| **14** | **Engenharia de Investimentos Integrada** | Consolidação `D1 + D2 → D3` nos modelos e relatórios (`PDF`/`DOCX`/`Excel` c/ `formula_version`, `dataset_version` e selo `D1..D6`). | Zero divergência entre ecrã, API, BD e relatório exportado. | `10d` |
| **15** | **Financiamento + InvestControl** | Fluxo `D3 → D4 → D5` (submissão, Data Room, aprovação, execução `EVM`/`CPM`, realimentação de custos reais `D3`/`D6` p/ `QUALITY`). | Ciclo completo de vida de projecto testado com consentimento e RLS multi-tenant. | `10d` |

### FASE E — Excelência Operacional (Marco C — Parte 2)

| Sprint | Objectivo | Âmbito | Entregável | Esforço Est. |
|---|---|---|---|---:|
| **16** | **Auditoria Funcional & Testes E2E** | `V-SW-06..10` (`UTC aware`, early-return AGT, `__main__`), suite E2E dos 5 domínios + isolamento multi-tenant (2+ orgs) + `i18n` crítico. | Suite E2E verde em staging cobrindo fluxos bancáveis, Markets, Connect e InvestControl. | `10d` |
| **17** | **Performance, Escala & `VFTA Control Center`** | `V-PERF-03..04` (cache multi-worker/Redis opcional, cold starts), colectores automáticos JSON dos 8 pilares (UI mínima só após colecta). | Colecta automática operacional; p95 `< 500ms`; estado consistente multi-worker. | `10d` |
| **18** | **Auditoria Final de Prontidão Institucional** | Revisão independente, testes de DR/restore, documentação de SLAs, limitações e incidentes, dossier final Marco A/B/C. | Dossier assinado para aprovação formal de prontidão institucional. | `10d` |

---

## 4. Proposta de Execução Imediata do Sprint 01 (Aguarda Tua Aprovação)

1. Decidir e executar o destino dos **20 ficheiros WIP** (`wip/p0-pre-vfta` ou correcção imediata das 4 ressalvas em `viability_calculator.py` para `28/28` verde).
2. Marcar `HEAD a42ae1b` com tag de referência auditada (`v-audit-a42ae1b`).
3. Validar presença (sem expor valores) de `JWT_SECRET_KEY`, `SECRET_KEY` e `INTEGRATION_ENCRYPTION_KEY` na Vercel e Render.
4. Confirmar ambiente de staging, teste de restauração de backup Supabase e protecção do branch `main`.
5. Registar formalmente o inventário de serviços e aprovar o arranque do **Sprint 02**.
