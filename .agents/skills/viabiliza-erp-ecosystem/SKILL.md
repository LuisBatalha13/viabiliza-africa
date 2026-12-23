---
name: viabiliza-erp-ecosystem
description: >
  Arquitectura permanente do Hub Universal ERP/CRM do Viabiliza+Africa e das
  integrações oficiais Contabiliza (www.contabiliza.website) e API JSON MINFIN
  para reconhecimento de empresas via NIF (invoice.minfin.gov.ao), respeitando
  a Lei n.º 22/11 APD de Angola (k >= 5 no RH, zero PII, opt-in explícito e
  webhooks HMAC-SHA256).
---

# Viabiliza ERP Ecosystem Hub — Contabiliza & MINFIN

## 1. Conectores Plugáveis (`BaseErpCrmConnector`)
- Todo ERP/CRM externo (`contabiliza`, `odoo`, `primavera`, `sage`, `sap`, `generic_crm`) implementa `backend/app/infrastructure/erp/connectors/base_connector.py`.
- Usam sempre `safe_erp_get_json` (anti-SSRF, `_NoRedirectHandler`, timeout `15s`, tecto `10 MB`).

## 2. Contabiliza (`https://www.contabiliza.website`)
- **ATENÇÃO:** usar sempre **`https://www.contabiliza.website`** (o domínio apex redirecciona com 301/308 e é bloqueado por `_NoRedirectHandler`).
- **Autenticação:** `Authorization: Bearer <CONTABILIZA_API_KEY>` (multi-empresa por escritório com opt-in `viabilizaEnabled`).
- **Aliases defensivos em `/companies`:** normalizar `id`/`_id`/`company_id` → `companyId`, `nome`/`legalName`/`companyName`/`razaoSocial` → `name`, `nif` → `taxId`, `moeda` → `currency`.
- **Regras por pack:**
  - `financial_pack` → valida identidade `Activo = Passivo + CP` (`D3 validated` ou `D6 quarantined`).
  - `valuation_inputs` → séries históricas para DCF / `ipo_mandates` (`D3 validated`).
  - `sales_pack?anonymized=1` → remove PII de clientes/NIF/email e entra em **quarentena `D6`** até aprovação humana.
  - `hr_pack?anonymized=1` → impõe **`k >= 5`** (`activeEmployees >= 5`) em Python **e** via `CHECK chk_payroll_k_anonymity_strict` na BD; remove nomes, BI, IBAN e listas individuais.
- **Webhooks Push:** `POST /api/v1/connect/webhooks/contabiliza` autenticado por **`X-Contabiliza-Signature` (HMAC-SHA256 em tempo constante, fail-closed)**. Eventos: `month.closed`, `invoice.paid`, `journal.posted`, `cashflow.low_alert`, `tax.deadline`.
- **Auditoria:** todo sync e webhook regista `erp_sync_runs` com `payload_sha256` e `quality_class`.

## 3. API Oficial MINFIN (Reconhecimento Automático por NIF)
- Endpoint primário em `AgtNifLookupService`:
  `GET https://invoice.minfin.gov.ao/commonServer/common/taxpayer/get/{nif}`
- Validação estrita do NIF: `^[A-Z0-9]{5,20}$`.
- **TLS estrito (`verify=True`)** e **`allow_redirects=False`**.
- **Filtro obrigatório de PII:** remover sempre `nsrfrdb` e `nsrcwfzr` (números de BI de representantes legais).
- Ordem de fallback: cache → MINFIN JSON API → `KNOWN_ANGOLAN_COMPANIES` → histórico Supabase → scraping JSF legado da AGT.
