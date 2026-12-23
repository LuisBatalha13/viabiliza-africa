# DATA_SOURCE_REGISTRY.md — Inventário Formal de Fontes e Licenças

| Campo | Valor |
|---|---|
| **Código** | `VFTA-REG-SRC-001` |
| **Versão** | `1.0.0` (Inventário Real `HEAD a42ae1b`) |
| **Data** | `2026-12-23` |
| **Regra Obrigatória** | `VFTA-DQ-001 §5`: nenhuma fonte é aprovada para redistribuição comercial sem verificação jurídica/contratual (`licence_status = 'verified'`). |

---

## 1. Registo das Fontes e Adaptadores Actuais no Repositório

> **Transparência:** todas as fontes externas actualmente ligadas por código/scraping ou seed entram como `licence_status: "pending_verification"` até evidência documental de contrato/termos de utilização. Nenhum acordo comercial é presumido.

| `source_id` | Adaptador / Ficheiro Real | País / Âmbito | `source_type` | `collection_method` | Frequência | Classe Alvo / Classe Real Hoje | `licence_status` | `redistribution_allowed` | `validation_status` | Notas / Riscos Actuais |
|---|---|---|---|---|---|---|---|---|---|---|
| `BODIVA_BULLETIN` | `market_routes.py` (`parse_bodiva_bulletin_file`) + `047` / `071` | `AO` | `official` | `authorized_import` (CSV/XLSX manual) | `EOD` | Alvo `D1` / Hoje `D6` (parcial) | `pending_verification` | `false` | `pending` | Descarta `prev_close` no parser; `provenance_audit` rotula como `"Referência Baseline"`. |
| `BNA_FX_POLICY` | `country_packs.py` + `fx_service.py` + `048` | `AO` | `official` | `manual_curated` / API futura | `Diária / Mensal` | Alvo `D1` / Hoje `D4`–`D6` | `pending_verification` | `false` | `quarantined` | Divergência `policy_rate_pct`: `14.0%` vs AEO `19.5%`. Falta tabela `fx_rates_history` oficial. |
| `YAHOO_FINANCE_FEED` | `infrastructure/market_data/market_feed_adapter.py` | `ZA/EG/NG/MU/...` | `third_party_delayed` | `unofficial_api` | `EOD / delayed` | Alvo `D2` (se licenciado) / Hoje `D6` | `pending_verification` | `false` | `pending` | Só cobre tickers com `yahoo_symbol`; 8 acções regionais ficam congeladas no seed. |
| `IPO_HISTORICAL_CATALOG` | `domain/financial/market_analytics.py` | `AO / SADC` | `reference_anchors` | `static_catalog` | `Estático` | **`D4`** (Estimado / Esparso) | `internal` | `true` *(com disclaimer)* | `validated` *(como âncora, não diário)* | Pára em `2026-06`/`2026-09`. Nunca misturar com séries diárias `D1`. |
| `SYNTHETIC_INTERPOLATION` | `market_analytics.py` (`60S` sine/SHA-256, `FX ripple/drift`, `iVAB-OT jitter`) | `AO / SADC` | `synthetic` | `internal_generator` | `On-demand` | **`D5`** (Simulado) | `internal` | `false` *(proibido como observado)* | **`rejected`** *(p/ índices oficiais)* | Remover dos índices e séries históricas oficiais no Sprint 12. |
| `WORLD_BANK_OPEN_DATA` | `infrastructure/market_data/world_bank_adapter.py` | `África` | `multilateral` | `public_api` | `Anual` | Alvo `D1` / Hoje `D6` | `pending_verification` *(confirmar CC-BY 4.0)* | `true` *(a confirmar atribuição)* | `pending` | Validar cobertura de séries macro e `publication_timestamp`. |
| `NUMBEO_ADAPTER` | `infrastructure/market_data/numbeo_adapter.py` + `061` | `África / Global` | `third_party` | `api_or_scrape` | `Mensal` | Alvo `D2` ou `D4` / Hoje `D6` | `pending_verification` | `false` | `pending` | Validar direitos de redistribuição e fallback em `vmico_benchmark_engine.py` (`0.403x` EUA!). |
| `ICP_PARAMETRIC` | `vmico_benchmark_engine.py` + `061` | `África` | `estimated` | `internal_model` | `Estático` | **`D4`** (Estimado) | `internal` | `true` *(com metodologia)* | `quarantined` | Viés `V-FIN-26`: aplica factor `EUA = 1.0` a `AOA`. |
| `ANGOLA_API_CLIENT` | `infrastructure/external/angola_api_client.py` | `AO` | `third_party` | `http_api` | `On-demand` | Alvo `D3` / Hoje `D6` | `pending_verification` | `false` | `pending` | Verificar SLA, limites e fallback. |
| `AGT_NIF_LOOKUP` | `infrastructure/scraping/agt_nif_lookup.py` | `AO` | `official` | `http_scrape` | `On-demand` | Alvo `D1`/`D3` / Hoje `D6` | `pending_verification` | `false` | `pending` | WIP remove `verify=False` (`V-SEC-06`); falta early-return p/ NIF conhecido (`V-SW-07`). |
| `AO_BANK_RATE_SCRAPER` | `infrastructure/scraping/angolan_bank_rate_scraper.py` | `AO` | `public_web` | `scraping` | `Diária / Semanal` | Alvo `D3` / Hoje `D6` | `pending_verification` | `false` | `pending` | Aplicar `validate_public_http_url` (`V-SEC-20/21`). |
| `AO_MARKET_RETAIL_SCRAPERS` | `angolan_market_scrapers.py`, `angolan_retail_scrapers.py`, `generic_html_scraper.py` (`~60+` lojas em `014..016`) | `AO` | `public_web` | `scraping` | `On-demand` | Alvo `D3` / Hoje `D6` | `pending_verification` | `false` | `pending` | Sujeitos a ToS individuais de cada retalhista; risco SSRF `http_utils.py`. |
| `JIJI_JUMIA_SCRAPERS` | `jiji_scraper.py`, `jumia_scraper.py` (`003`) | `AO / África` | `marketplace_web` | `scraping` | `On-demand` | Alvo `D3` / Hoje `D6` | `pending_verification` | `false` | `pending` | Verificar termos de utilização antes de escala comercial. |
| `CONNECT_USER_CONTRIB` | `connect_routes.py` (`POST /prices/contribute`) + `049` | `África` | `crowdsourced` | `user_submission` | `Tempo real` | **`D6`** até reconciliação | `user_terms` *(a formalizar)* | `false` | `pending` | **`V-SEC-19`:** hoje insere directo em `cost_market_prices` sem quarentena! |
| `EXCEL_MANUAL_INGESTION` | `ingestion_routes.py` + `003` / `011..012` | `Multi-país` | `user_upload` | `manual_upload` | `Por projecto` | **`D3`** (com NIF/comprovativo) ou **`D6`** | `client_owned` | `false` *(tenant-scoped)* | `pending` | Aplicar `sanitize_spreadsheet_cell` (`V-SEC-23`) e teto de streaming (`V-SEC-25`). |

---

## 2. Schema Obrigatório de Registo (JSON Canónico)

```json
{
  "source_id": "BODIVA_BULLETIN",
  "source_name": "BODIVA — Boletim Diário Oficial",
  "country": "AO",
  "source_type": "official",
  "collection_method": "authorized_import",
  "update_frequency": "EOD",
  "licence_status": "pending_verification",
  "redistribution_allowed": false,
  "validation_status": "pending",
  "last_successful_sync": null,
  "reconciliation_procedure": "Comparar hash SHA-256 do ficheiro original + prev_close + volume com snapshot anterior",
  "failure_sla_hours": 24,
  "internal_owner": null
}
```

> **Nota:** `last_successful_sync: null` e `internal_owner: null` reflectem honestamente que a monitorização automática e atribuição formal só serão activadas no **Sprint 09**.

---

## 3. Regra de Prioridade de Investimento (VFTA §25)

**Não contratar fornecedores pagos internacionais antes do Sprint 11.** Primeiro garantir que o pipeline `RAW → STAGING → QUALITY → CANONICAL → SERVING` e os motores financeiros processam, preservam e auditam dados sem erros ou contaminação sintética.
