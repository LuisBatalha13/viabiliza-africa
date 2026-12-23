# INTEGRATION_ARCHITECTURE.md — Arquitectura Integrada dos 5 Domínios VFTA

| Campo | Valor |
|---|---|
| **Código** | `VFTA-ARCH-001` |
| **Versão** | `1.0.0` (Arquitectura Alvo sobre `HEAD a42ae1b`) |
| **Data** | `2026-12-23` |
| **Objectivo** | Conectar os 5 domínios estratégicos sobre uma única camada de dados, identidade, segurança e validação matemática — evitando duplicação de fontes e motores. |

---

## 1. Visão Macro (Os 5 Domínios + Camada Central VFTA)

```mermaid
flowchart TD
    subgraph S["Fontes Externas & Submissões (DATA_SOURCE_REGISTRY)"]
        EXT["Boletins, BNA, WB, Numbeo, Feeds, Scrapers, Uploads, ERP"]
    end

    subgraph DQ["Camada Central de Dados VFTA-DQ-001"]
        RAW["RAW (imutável + SHA-256)"]
        STG["STAGING (normalização UTC/ISO-4217/unidades)"]
        QTY["QUALITY (D1..D6 + pending/validated/quarantined)"]
        CAN["CANONICAL (dataset_version)"]
        RAW --> STG --> QTY --> CAN
    end

    EXT --> RAW

    subgraph CORE["Serviços Transversais (Segurança, Auth, Formula Registry)"]
        AUTH["Auth / RBAC / Multi-Tenant RLS / Audit Trail"]
        REG["Financial Formula Registry (VFTA-FIN-001)"]
        FX["FX Service Histórico (fx_rates_history)"]
    end

    CAN --> D1["1. Mercados Financeiros (Markets / iVAB / IPO)"]
    CAN --> D2["2. Economia Real (V-MICO / Price Observatory / Connect / Geo / Imports)"]
    D1 --> D3["3. Engenharia de Investimentos (Viabilidade / DCF / MC / ValLab)"]
    D2 --> D3
    D3 --> D4["4. Financiamento (Financiador / Office / Summit 2028 / Data Room)"]
    D4 --> D5["5. Monitorização (InvestControl / EVM / CPM / Covenants)"]
    D5 -->|"Feedback real de custos e desempenho (D3)"| QTY

    CORE --- D1
    CORE --- D2
    CORE --- D3
    CORE --- D4
    CORE --- D5
```

---

## 2. Mapeamento dos 5 Domínios aos Módulos e Rotas Reais

| Domínio | Rotas API (`backend/app/presentation/api/v1/`) | Motores Principais | Migrações SQL Actuais |
|---|---|---|---|
| **1. Mercados Financeiros** | `market_routes.py`, `ipo_routes.py`, `fx_routes.py` | `market_analytics.py`, `portfolio_optimizer.py`, `ipo_valuation_engine.py` | `045..048, 067..068, 070..071` |
| **2. Economia Real** | `connect_routes.py`, `ingestion_routes.py`, `import_routes.py`, `geo_routes.py`, `terminal_routes.py` | `vmico_*_engine.py`, `africa_geo_engine.py`, `import_intelligence_engine.py` | `003, 011..016, 039, 049, 058..062` |
| **3. Engenharia de Investimentos** | `project_routes.py`, `analysis_routes.py`, `automation_routes.py`, `validation_routes.py`, `report_routes.py` | `viability_calculator.py`, `financial_math.py`, `reconciliation_engine.py`, `sensitivity_engine.py`, `monte_carlo_engine.py`, `validation_lab_engine.py` | `002, 004, 007, 017..019, 036, 038, 040..043, 053` |
| **4. Financiamento** | `financier_routes.py`, `office_routes.py`, `summit_routes.py`, `academia_routes.py`, `verify_routes.py`, `ecosystem_routes.py` | Fluxos de aprovação, Data Rooms, certificados QR | `026..030, 044, 063..066` |
| **5. Monitorização** | `investcontrol_routes.py`, `collaboration_routes.py`, `notification_routes.py` | `investcontrol_evm_engine.py`, `pip_cpm_engine.py` | `005..006, 055..057` |
| **Plataforma & Admin** | `auth_routes.py`, `admin_routes.py`, `command_center_routes.py`, `marketing_routes.py`, `subscription_routes.py`, `erp_billing_routes.py`, `cron_routes.py`, `telemetry_routes.py` | `error_remediation_engine.py`, `country_packs.py` | `001, 008, 020..025, 031..035, 037, 050..052, 054, 069` |

---

## 3. Fluxo Integrado de Ponta a Ponta (Exemplo: Fábrica de Milho na Zâmbia)

1. **Economia Real (`D2`):** consulta preços de milho, energia, transporte e mão-de-obra (`ZMW`), com `source_id`, `observation_date`, `quality_class` (`D1..D4`) e `fx_rates_history`.
2. **Engenharia (`D3`):** instancia `ViabilityCalculator` com `country_packs('ZM', 'ZMW')` e fórmulas `VFTA-FIN-*` (`dataset_version` + `formula_version` gravadas no snapshot).
3. **Mercados (`D1`):** compara `TIR` / risco do projecto com yields soberanos e `iVAB-SADC` na mesma moeda (`ZMW` ou `USD` histórico), explicitando diferenças de liquidez e prazo.
4. **Financiamento (`D4`):** gera Data Room e submete a financiadores com isolamento RLS multi-tenant e consentimento explícito do promotor.
5. **Monitorização (`D5`):** pós-aprovação, o `InvestControl` acompanha `EV`/`PV`/`AC`/`CFADS`/`DSCR` e realimenta anomalias de custos reais para a camada `QUALITY` (como `D3`/`D6` até reconciliação).

---

## 4. Duplicações e Acoplamentos a Eliminar (Sem Alterar Código Nesta Etapa)

| Problema Actual | Onde Ocorre | Arquitectura Alvo (Elimina Duplicação) |
|---|---|---|
| **Duplo `WACC` / `Rf` inconsistente** | `ipo_valuation_engine.py` (`Rf=4.25%`) vs `country_packs.py` (`Rf_local=16.5%`) | Delegar **100%** ao `country_packs.compute_capm_wacc(..., currency=...)`. |
| **Dupla fórmula `iVAB`** | `market_analytics.py` (`5S`/`60S` fixa vs `1A`/`MAX` encadeada) | Motor único Laspeyres com divisor trimestral (`VFTA-FIN-IVAB-EQ-001`). |
| **Duplo câmbio (spot vs histórico)** | `build_company_ohlc_series` (spot) vs `iVAB-AO20-USD` (histórico) | Serviço único `fx_rates_history` sem `ripple`/`drift`. |
| **Taxa BNA divergente** | `country_packs.py` (`14.0%`) vs AEO (`19.5%`) | Fonte canónica única `BNA_FX_POLICY` na camada `CANONICAL`. |
| **Motor de `DSCR`/`CFADS` duplicado** | `viability_calculator.py` vs `investcontrol_evm_engine.py` | Extrair função pura partilhada e registar em `FINANCIAL_FORMULA_REGISTRY.md`. |
| **Estado in-memory por worker** | `fx_service.py`, `integration_config_service.py`, `market_routes.py` (`V-PERF-03`) | Cache TTL partilhado (Redis opcional ou tabela versionada Supabase). |
| **Prefixos SQL duplicados (`011..013`)** | `backend/migrations/supabase/` | Política append-only: novas migrações começam estritamente em **`072+`** (não renomear migrações já aplicadas em produção). |

---

## 5. Contratos de API e `VFTA Control Center`

- **Envelope de proveniência recomendado** nas respostas `SERVING` críticas:
  ```json
  {
    "data": {},
    "vfta_meta": {
      "quality_class": "D1",
      "validation_status": "validated",
      "source_id": "BODIVA_BULLETIN",
      "dataset_version": "2026.12.18-v1",
      "formula_id": "VFTA-FIN-IVAB-EQ-001",
      "formula_version": "2.0.0",
      "observation_date": "2026-12-18"
    }
  }
  ```
- **Regra para o `VFTA Control Center` (8 pilares: Data Quality, Financial Validation, Security, Code Quality, Database, Markets, Operations, Releases):** implementar primeiro **colectores automáticos de evidências (CLI/CI/JSON)** — **a interface visual vem depois** para não atrasar as correcções críticas (Sprint 17).
