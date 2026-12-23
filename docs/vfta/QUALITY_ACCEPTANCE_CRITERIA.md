# QUALITY_ACCEPTANCE_CRITERIA.md — Marcos de Aprovação e Governação VFTA

| Campo | Valor |
|---|---|
| **Código** | `VFTA-GOV-001` |
| **Versão** | `1.0.0` |
| **Data** | `2026-12-23` |
| **Regra Fundamental** | Aprovação de cada marco exige **evidências verificáveis** (logs, relatórios de teste, checksums), nunca percepção visual do produto. |

---

## 1. Marcos Formais de Prontidão (Marcos A / B / C)

| Marco | Designação | Condições Obrigatórias de Aprovação | Estado Hoje (`a42ae1b` + WIP) |
|---|---|---|---|
| **Marco A** | **Plataforma Tecnicamente Estabilizada** | • Vulnerabilidades críticas/altas P0 (`V-SEC-01..21`) corrigidas e testadas<br>• `V-SW-01..03` (crashes HTTP 500) e `V-PERF-01` (SSE bloqueante) resolvidos<br>• Testes essenciais verdes (incl. `28/28` direcionados e suite Node `proxy.ts`)<br>• Staging separado + backups com restauração testada<br>• Processo de deploy controlado com protecção de branch | **Não atingido** *(1 falha no WIP, `V-SEC-07..21`, `V-SW-01..03` e `V-PERF-01` abertos)* |
| **Marco B** | **Plataforma Financeiramente Fiável** | • Fórmulas críticas (`VFTA-FIN-001`) em estado `Validated` com tolerância `<= 1e-6`<br>• Dados críticos em `RAW→CANONICAL` com `D1..D6` + `validation_status`<br>• Família `iVAB v2` invariante por horizonte e sem dados sintéticos disfarçados<br>• Relatórios (PDF/DOCX/Excel) reconciliados com API e BD<br>• Snapshots reproduzíveis com `dataset_version` e `formula_version` | **Não atingido** *(Sprints 04–12 pendentes)* |
| **Marco C** | **Preparada para Clientes Institucionais** | • Tudo de A e B<br>• Revisão independente apropriada (matemática e segurança)<br>• Testes E2E dos 5 domínios integrados<br>• Isolamento multi-tenant entre organizações (RLS testado com 2+ orgs)<br>• Performance validada sob carga (`V-PERF-02..04`)<br>• Gestão de incidentes, continuidade e SLAs documentados<br>• `licence_status = 'verified'` para dados redistribuídos<br>• Documentação pública de limitações e metodologias | **Não atingido** *(Sprints 13–18 pendentes)* |

---

## 2. Governação e Regras de Alteração (5 Eixos VFTA-002)

1. **Regras de aprovação:** nenhum item fecha sem (a) diff isolado, (b) teste de regressão reproduzível, (c) validação de impacto em resultados históricos, e (d) aprovação humana explícita.
2. **Gestão de alterações:** branches curtos por `V-*` ID; proibição de misturar segurança, fórmulas financeiras e UI no mesmo commit. Fórmulas que alterem resultados históricos preservam versão anterior (`v1-legacy` vs `v2`).
3. **Controlo de deploys:**
   - CI obrigatório: testes unitários backend, `node --test` frontend/edge (`proxy.ts`), SAST/dependency check, zero segredos em diff.
   - **Checklist pré-deploy específico (obrigatório antes de publicar `proxy.ts`):** confirmar existência de `JWT_SECRET_KEY` na Vercel idêntica ao Render (sem expor valor).
   - Migrações SQL `072+` sempre append-only, testadas em staging com backup prévio e plano de rollback.
4. **Registo de incidentes & quarentena:** cada anomalia de dados (`D1..D6`), falha de segurança ou erro `500` gera registo com severidade, causa raiz, acção de contenção (quarentena), correcção versionada e reavaliação de cálculos dependentes.
5. **Controlo de versões:** `formula_version` e `dataset_version` (SemVer / data-versão) obrigatórios nos relatórios gerados e respostas de API críticas.

---

## 3. Painéis do `VFTA Control Center` (Colecta Automática Primeiro)

| Pilar | Indicadores Automáticos (Fase 1 — JSON/CI) | Meta Marco C |
|---|---|---|
| **Data Quality** | `%` registos em `CANONICAL` c/ 16 metadados, `# quarantined`, SLA actualidade | `100%` proveniência, `>= 99%` SLA |
| **Financial Validation** | `#` fórmulas `Validated`/`Approved`, divergências vs testes de referência | `100%` críticas `Validated` |
| **Security** | `#` `V-SEC` abertos por severidade, falhas auth/RBAC, pins desactualizados | `0` Críticas/Altas abertas |
| **Code Quality** | Testes passados/falhados, cobertura módulos financeiros/rotas, regressões | `100%` suites verdes |
| **Database** | Integridade RLS multi-tenant, migrações aplicadas, última restauração testada | Restore testado `<= 30d` |
| **Markets** | Desvio de continuidade do divisor `iVAB`, `%` barras `D1` vs `D4`/`D5` | `<= 1e-9` divisor; `0%` `D5` em índices |
| **Operations** | Disponibilidade, latência p95 (`/health`, listagens), erros `5xx` | p95 `< 500ms`; `< 0.1%` 5xx |
| **Releases** | Checksum commit, status de aprovação Gate, changelog de fórmulas | `100%` deploys rastreáveis |
