---
name: viabiliza-vfta-assurance
description: >
  Norma operacional permanente do programa VFTA (Viabiliza+Africa Financial &
  Technology Assurance): qualidade e proveniência de dados D1-D6, quarentena,
  FormulaRegistry VFTA-FIN-001, segurança zero-trust (fail-closed JWT/HMAC/TLS,
  anti-SSRF, uploads em streaming, RPCs atómicos PostgreSQL) e migrações
  append-only no Supabase.
---

# Viabiliza VFTA Assurance — Padrões Permanentes de Engenharia

## 1. Qualidade e Proveniência de Dados (`VFTA-DQ-001`)
- Classificar sempre os dados externos/calculados em `D1` (oficial verificado) até `D6` (não verificado / quarentena).
- Estados de validação: `pending`, `validated`, `quarantined`, `rejected`, `superseded`.
- **Nunca** fabricar números fictícios para mascarar ausência de dados (`None` permanece `None`, nunca `0` arbitrário).
- Toda resposta crítica de mercado ou cálculo financeiro carimba `vfta_meta` (`norm`, `formula_id`/`document_code`, `methodology_version`, `quality_class`, `validation_status`).

## 2. Integridade Matemática & Financeira (`VFTA-FIN-001`)
- Registar fórmulas validadas em `backend/app/domain/financial/formula_registry.py` com testes determinísticos independentes.
- `WACC/CAPM`: delegar sempre ao SSoT `country_packs.compute_capm_wacc` (`rf_usd_pct=4.25`, `rf_eur_pct=2.60`, `rf_local_pct` com `crp_pct=0.0` para moeda local sem dupla contagem).
- `TIR`: aceitar raízes negativas reais e detectar múltiplas raízes.
- `DSCR`/`LLCR`/`PLCR`: quando denominador <= 0, retornar `None`.
- `EVM` (`CPI`/`SPI`/`EAC`/`VAC`): tratar valores nulos no backend e no frontend antes de `float()` ou `.toFixed()`.
- `iVAB`: excluir séries demonstrativas/sintéticas (`UNTLAAAA`/`reference_baseline`), usar câmbio histórico coerente (`NAD`/`SZL`/`LSL -> ZAR`, `CVE`/`XOF`/`XAF -> EUR`).

## 3. Segurança Zero-Trust (Checklist Obrigatório)
- **Segredos:** nunca colar, repetir, logar ou commitar chaves live (`JWT_SECRET_KEY`, `CONTABILIZA_API_KEY`, `CONTABILIZA_WEBHOOK_SECRET`, etc.). Guardar cifrado via `SecretCipher` (`IntegrationConfigService`) ou env vars no Vercel (`Secret / Sensitive`).
- **Autenticação:** `va_refresh_token` em cookie `HttpOnly; SameSite=Lax; Secure; Path=/api/v1/auth` (com verificação CSRF `X-Requested-With` / `Origin`). Nunca guardar refresh tokens em `localStorage` no modo web.
- **Outbound HTTP:** `validate_public_http_url()` (anti-SSRF) + `allow_redirects=False` / `_NoRedirectHandler` + **`verify=True` (TLS estrito)** + timeouts curtos + tecto de bytes.
- **Uploads:** sempre usar `read_upload_bounded()` (`max_bytes + 1`) — proibido `file.read()` ilimitado.
- **Exportadores Excel/CSV/Scripts:** usar `sanitize_spreadsheet_cell()` e `sanitize_workbook_dangerous_formulas(wb)`, e remover `\r\n` de comentários de scripts gerados.
- **Concorrência DB:** rate limiting, OTP e quotas de API key via RPCs PostgreSQL atómicos (`FOR UPDATE`, `SECURITY DEFINER`, `SET search_path = public`, `GRANT EXECUTE TO service_role`).
- **Erros:** nunca vazar `exc.message` bruto do PostgREST/SQL para o cliente.

## 4. Migrações & Deploy
- Migrações em `backend/migrations/supabase/` são **sempre append-only** (nunca editar migração já executada).
- Nunca executar SQL destrutivo automaticamente em produção: entregar o ficheiro `.sql` e pedir execução manual no Supabase SQL Editor.
- Lembrar que **`api.viabiliza-africa.com`** aponta para o projecto **`viabiliza-africa-backend` no Vercel** (não Render).
- Sempre correr testes unitários focados + `node node_modules/typescript/bin/tsc --noEmit` + `proxy-auth.test.mjs` antes de fazer merge em `main`.
