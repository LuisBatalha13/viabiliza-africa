# VFTA-DQ-001 — Política de Qualidade e Integridade dos Dados

| Campo | Valor |
|---|---|
| **Código** | `VFTA-DQ-001` |
| **Versão** | `1.0.0` (Draft Operacional — Baseline `HEAD a42ae1b`) |
| **Data** | `2026-12-23` |
| **Estado** | `PROPOSTO — Aguarda Aprovação Formal` |
| **Âmbito** | Todo o ecossistema Viabiliza+Africa (5 domínios integrados) |

> **Nota de Integridade:** Este documento estabelece normas e metas propostas. **Não declara conformidade nem certificação já alcançada.** Todos os adaptadores, séries e fontes existentes só atingem classes `D1`/`D2` após evidência verificável de autenticidade e licença.

---

## 1. Objectivo e Princípio Fundamental

Estabelecer regras obrigatórias para recolha, classificação, verificação, transformação, armazenamento, publicação, utilização e revisão de dados no ecossistema Viabiliza+Africa.

**Princípio fundamental:**
- Nenhum dado será apresentado como informação financeira, económica ou estatística **observada** sem evidência verificável da sua origem, unidade, data e integridade.
- A ausência de informação **nunca** deve ser disfarçada através da geração de valores fictícios (ex.: ondas sinusoidais `60S`, `ripple`/`drift` cambial artificial, `CPI = 1.2`, `PV = 0.5 * BAC`, ou `dividend_payout_pct = 30%`).
- Valores ausentes (`NULL`/`None`) **nunca** devem ser confundidos com zero (`0.0`).

---

## 2. Âmbito de Aplicação (5 Domínios + Módulos Actuais)

| Domínio VFTA | Módulos Reais (`viabiliza-africa`) | Dados Abrangidos | Risco de Utilização |
|---|---|---|---|
| **1. Mercados Financeiros** | `market_routes.py`, `market_analytics.py`, `portfolio_optimizer.py`, `ipo_valuation_engine.py`, `047..048, 067..071` | Preços OHLCV, volumes, índices `iVAB`, obrigações (`BT`/`OT-NR`/`MCOP`), dividendos, câmbios, múltiplos | **Crítico** |
| **2. Economia Real** | `vmico_*_engine.py`, `connect_routes.py`, `ingestion_routes.py`, `import_intelligence_engine.py`, `africa_geo_engine.py`, `003, 011..016, 039, 049, 058..062` | Preços de bens/serviços/equipamentos, ICP/Numbeo, macroeconomia (`country_packs`), fretes, câmbios, importações | **Alto** |
| **3. Engenharia de Investimentos** | `viability_calculator.py`, `financial_math.py`, `monte_carlo_engine.py`, `sensitivity_engine.py`, `reconciliation_engine.py`, `validation_lab_engine.py`, `002, 004, 007, 017..018, 045..046, 053` | CAPEX, OPEX, receitas, taxas, impostos, demonstrações PGC, `VAL`/`TIR`/`WACC`/`NAV` | **Crítico** |
| **4. Financiamento** | `financier_routes.py`, `office_routes.py`, `summit_routes.py`, `026..029, 043..044, 063..066` | Projectos submetidos, condições financeiras, rácios de bancabilidade, Data Rooms, parcerias | **Alto** |
| **5. Monitorização de Projectos** | `investcontrol_routes.py`, `investcontrol_evm_engine.py`, `pip_cpm_engine.py`, `055..057` | Execução física (`EV`/`PV`), custos (`AC`), receitas reais, cronogramas CPM, Change Orders, covenants | **Crítico** |
| **Transversal / APIs** | `admin_routes.py`, `command_center_routes.py`, `telemetry_routes.py`, `verify_routes.py`, `connect_routes.py` | APIs externas, QR Codes, auditoria, logs e métricas | **Crítico** |

---

## 3. Classificação Oficial em Dois Eixos (Ajuste VFTA vs Auditoria Anterior)

> **Ajuste aplicado:** A auditoria anterior (`IVAB_METHODOLOGY_GAP_ANALYSIS.md`) utilizava apenas 4 rótulos (`OBSERVED`, `CALCULATED`, `ESTIMATED`, `SIMULATED`). O `VFTA-DQ-001` separa obrigatoriamente **proveniência (`quality_class`)** de **estado de validação (`validation_status`)**.

### 3.1 Eixo 1 — Classe de Proveniência (`quality_class`: `D1` a `D6`)

| Classe | Designação | Mapeamento Legado | Utilização Permitida |
|---|---|---|---|
| **`D1`** | **Official Verified** | `OBSERVED` (fonte oficial verificada) | Publicação oficial, benchmarks, avaliação de carteiras e estudos bancáveis. Exige verificação de autenticidade, data, unidade e correspondência exacta com o documento oficial (ex.: boletim BODIVA, publicação BNA). |
| **`D2`** | **Licensed Verified** | `OBSERVED` (feed licenciado) | Utilização conforme termos contratuais do fornecedor (`licence_id` válido e `redistribution_allowed` respeitado). |
| **`D3`** | **Independently Verified** | `OBSERVED` (reconciliado) | Dado submetido por empresa/parceiro/scraper e **reconciliado independentemente** com documentação de suporte (factura, NIF, PDF, screenshot/hash). |
| **`D4`** | **Estimated** | `ESTIMATED` / `REFERENCE` / `CALCULATED` (com pressupostos) | Estimativas estatísticas, econométricas, interpolações ou âncoras esparsas (ex.: `IPO_HISTORICAL_CATALOG`). Obrigatório exibir metodologia, pressupostos e limitações. |
| **`D5`** | **Simulated** | `SIMULATED` | Ensino, demonstrações, testes e simulações (Monte Carlo, stress tests). **Proibido alimentar índices ou cotações apresentados como observados.** |
| **`D6`** | **Unverified** | Sem equivalência segura | Dados recolhidos ainda sem validação ou licença suficiente (ex.: contribuições `USER` em `POST /prices/contribute`, scrapers sem reconciliação). **Não podem receber selo oficial verificado.** |

### 3.2 Eixo 2 — Estado de Validação (`validation_status`)

| Estado | Significado | Elegível para `CANONICAL` / Motores Críticos? |
|---|---|---|
| `pending` | Recebido/ingerido, aguarda verificação ou reconciliação | Não |
| `validated` | Passou em todas as regras de esquema, unidade, data, anomalia e licença | Sim (conforme `quality_class`) |
| `quarantined` | Anomalia detectada (ex.: salto anómalo, divergência cambial, falta de licença) | Não — bloqueado até revisão |
| `rejected` | Confirmado inválido, duplicado não autorizado ou corrompido | Não |
| `superseded` | Substituído por nova versão corrigida (`dataset_version` superior) | Apenas para reconstrução histórica/auditoria |

*Exemplo:* Uma cotação proveniente de boletim oficial (`D1`) pode entrar em `quarantined` se detectar variação anómala de `10×` até confirmação de desdobramento (*stock split*) ou erro de importação.

---

## 4. Dimensões de Qualidade e Metas Propostas

> Estas são **metas de aceitação propostas**, **não** métricas já atingidas hoje.

| Dimensão | Indicador | Meta Proposta | Lacuna Actual Conhecida (Baseline `a42ae1b`) |
|---|---|---|---|
| **Exactidão** | Correspondência com fonte validada | `100%` campos críticos | `parse_bodiva_bulletin_file` descarta `prev_close`; `market_repository` sobrescreve variações `> 30%`. |
| **Completude** | Campos obrigatórios preenchidos | `100%` | Falta `shares_outstanding`, `free_float_pct`, `listing_status` em `market_companies`; `NAD` sem FX histórico. |
| **Consistência** | Regras críticas satisfeitas | `100%` regras críticas | `UNTLAAAA` viola `CHECK` SQL `047`; BNA `14.0%` vs AEO `19.5%`; `iVAB-OT` mistura `BT`/`OT-NR`/`MCOP`. |
| **Actualidade** | Respeito pelo SLA da fonte | `>= 99%` | 8 acções regionais congeladas no seed; âncoras IPO param em `2026-06`/`2026-09`. |
| **Unicidade** | Duplicados não justificados | `0` | Falta chave canónica unificada entre séries e versões; prefixos SQL duplicados (`011`/`012`/`013`). |
| **Rastreabilidade** | Registos com proveniência completa | `100%` publicados | `provenance_audit` rotula `"bulletin_official"` como `"Referência Baseline"`. |
| **Integridade** | Transformações reproduzíveis | `100%` críticas | `iVAB` usa duas fórmulas incompatíveis + ruído SHA-256/sinusoidal em `5S`/`1M`/`60S`. |
| **Conformidade** | Uso dentro das permissões/licença | `100%` | Scrapers e feeds externos ainda com `licence_status: "pending_verification"`. |

---

## 5. Arquitectura em 5 Camadas e Modelo de Dados Alvo (`072`+)

Última migração existente no repositório: **`071_market_ohlcv_history.sql`**. A implementação física (prevista apenas para os **Sprints 09–11**, **não executada nesta etapa**) adoptará 5 camadas lógicas:

```text
RAW (imutável) → STAGING (normalização) → QUALITY (validação & quarentena) → CANONICAL (aprovado & versionado) → SERVING (APIs, motores & UI)
```

| Estágio | Função | Regra de Preservação |
|---|---|---|
| **1. `RAW`** | Preservar o payload/documento original (CSV, PDF, HTML, JSON) com SHA-256 | Imutável (append-only), sujeito a retenção, privacidade e licenciamento. |
| **2. `STAGING`** | Normalizar formatos numéricos, moedas, unidades, fusos horários (UTC) e datas | Rastreável ao `raw_observation_id`. |
| **3. `QUALITY`** | Executar regras de esquema, duplicados, unidades, anomalias, eventos societários e licença | Regista `quality_class` (`D1..D6`) + `validation_status` (`pending/validated/quarantined/rejected`). |
| **4. `CANONICAL`** | Expor séries/observações aprovadas e versionadas (`dataset_version`) | Nunca apaga versões antigas; correcções marcam anterior como `superseded`. |
| **5. `SERVING`** | Views materializadas, APIs REST e inputs dos motores financeiros/UI | Propaga `quality_class`, `validation_status` e `dataset_version` até à resposta. |

### 5.1 Os 16 Metadados Obrigatórios (Registos Críticos)

| # | Campo | Tipo Proposto | Notas |
|---:|---|---|---|
| 1 | `observation_id` | `UUID` | PK estável |
| 2 | `source_id` | `TEXT` (FK) | Referência em `data_sources` (`DATA_SOURCE_REGISTRY.md`) |
| 3 | `source_reference` | `TEXT` | URL, nº boletim, hash PDF ou linha CSV |
| 4 | `instrument_id` | `TEXT` | Estável (ou `entity_id`/`item_code` fora de Markets) |
| 5 | `observation_date` | `DATE` | Data económica de referência |
| 6 | `publication_timestamp` | `TIMESTAMPTZ` | Quando a fonte publicou (essencial anti *look-ahead bias*) |
| 7 | `ingestion_timestamp` | `TIMESTAMPTZ` | UTC aware (corrige `V-SW-06`) |
| 8 | `currency` | `CHAR(3)` | ISO-4217 (`AOA`, `USD`, `ZAR`, `NAD`, etc.) |
| 9 | `unit` | `TEXT` | Ex.: `share`, `kg`, `t`, `pct`, `index_pts`, `unit` |
| 10 | `raw_value` | `NUMERIC` / `TEXT` | Exacto como recebido |
| 11 | `normalized_value` | `NUMERIC` | Pós-normalização de unidade/escala |
| 12 | `quality_class` | `TEXT CHECK` | `'D1' \| 'D2' \| 'D3' \| 'D4' \| 'D5' \| 'D6'` |
| 13 | `validation_status` | `TEXT CHECK` | `'pending' \| 'validated' \| 'quarantined' \| 'rejected' \| 'superseded'` |
| 14 | `transformation_version` | `TEXT` | SemVer da regra de normalização |
| 15 | `dataset_version` | `TEXT` | Snapshot reproduzível para auditoria histórica |
| 16 | `licence_id` | `TEXT` (FK) | Condições de utilização/redistribuição |

*Extensão para dados de projectos:* acrescentar `organization_id`, `project_id` e política de autorização RLS multi-tenant.

---

## 6. Política de Fontes e Registo Formal

Nenhuma integração comercial é considerada aprovada sem verificação formal das condições de utilização (`licence_status`, `redistribution_allowed`). Cada fonte em `DATA_SOURCE_REGISTRY.md` deve conter: identificação institucional, canal autorizado, tipo de dados, frequência, método autorizado de aquisição, limitações, permissões de redistribuição, histórico de falhas, procedimento de reconciliação e responsável interno.

---

## 7. Fluxo de Tratamento de Erros e Anomalias

1. **Detecção:** regra automática identifica variação anómala, quebra de unidade, data futura ou duplicado.
2. **Quarentena:** o registo passa para `validation_status = 'quarantined'` (nunca é sobrescrito em silêncio — corrige `market_repository.py:69-86`).
3. **Notificação:** sistemas dependentes e responsável de qualidade recebem alerta.
4. **Reconciliação:** confronto com documento original e verificação de eventos societários (*splits*, dividendos, alterações fiscais).
5. **Correcção versionada:** insere-se novo registo com nova `dataset_version`; o anterior passa a `superseded` (mantendo evidência).
6. **Reavaliação:** indicadores dependentes (ex.: índices `iVAB`, `V-MICO`, carteiras) são recalculados de forma rastreável.

> **Proibição:** nunca corrigir automaticamente uma grande variação apenas por parecer improvável — pode reflectir choque económico real (ex.: desvalorização cambial).

---

## 8. Regras Adicionais para Dados Financeiros da SADC / África

- **Regra A — Identidade de instrumentos:** identificador estável, bolsa/mercado, moeda, classe (`equity`, `ot_nr`, `bt`, `mcop`, etc.) e `listing_status` (`listed`, `pre_ipo_reference`, `suspended`, `delisted`).
- **Regra B — Conversão cambial histórica:** usar taxa correspondente à data da observação (tabela `fx_rates_history`), sem `ripple`/`drift` sintético. Cobrir explicitamente pares atrelados (`NAD`/`SZL`/`LSL` ↔ `ZAR`, `CVE`/`XOF`/`XAF` ↔ `EUR`).
- **Regra C — Calendário de negociação:** tabela `exchange_calendars` por bolsa (BODIVA, JSE, BSE, BVM, NSX, LuSE, SEM, NGX, CSE, BVC, EGX, etc.).
- **Regra D — Eventos societários:** tabela `corporate_actions` para desdobramentos, grupamentos, dividendos, direitos de subscrição e fusões.
- **Regra E — Anti *look-ahead bias*:** nunca utilizar pesos, constituintes ou `publication_timestamp` futuros para reconstruir decisões históricas sem assinalar explicitamente análise retrospectiva. (Corrige directamente o viés identificado na família `iVAB`).

---

## 9. Política de Publicação e Transparência na UI / API

- **Verificado (`D1`–`D3` + `validated`):** apenas quando houver proveniência completa, validações aprovadas, licença compatível, unidade/data correctas, fora de quarentena e adequação à finalidade.
- **Estimado (`D4`) / Simulado (`D5`):** podem ser exibidos em áreas próprias (ex.: cenários, backtests, ensino, âncoras históricas), **sempre com selo inequívoco** de classe e metodologia.
- **Não verificado (`D6`) ou `quarantined`:** nunca exibidos como oficiais nem injectados automaticamente em `iVAB`, `V-MICO` ou estudos bancáveis (ex.: `POST /prices/contribute` deve entrar como `D6` + `pending`).

---

## 10. Dependências e Próxima Acção (Não Executado)

- Desenho SQL declarativo proposto para `072_vfta_data_quality_and_ivab_governance.sql` (apenas após aprovação dos Sprints 09–12; **nenhuma migração foi criada ou executada nesta etapa**).
- Revisão jurídica/contratual das licenças em `DATA_SOURCE_REGISTRY.md`.
