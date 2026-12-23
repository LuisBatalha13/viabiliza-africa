---
name: viabiliza-wise-minimal-ui
description: >
  Sistema visual minimalista estilo Wise + Unslop adaptado ao Viabiliza+Africa
  (e ecossistema Contabiliza / EMPRESA_AUTONOMA): superfícies limpas de alta
  confiança fintech, zero rastro de IA (sem néon, sem pills com bolinha brilhante,
  sem roxo/violeta, sem emojis como ícones), vidro fumado legível em modais,
  autofill escuro blindado, números tabulares clicáveis com rastreio 3 níveis
  e navegação instantânea sem spinners bloqueantes.
---

# Viabiliza+Africa Wise-Minimal UI — Padrões Visuais Permanentes

## Quando usar
- Sempre que criar, refatorar ou auditar páginas, painéis financeiros, modais, tabelas, formulários ou ecrãs de autenticação no **Viabiliza+Africa** (incluindo `Viabiliza+Markets`, `Connect & Cost DB`, `InvestControl 360`, `IPO & Valuation` e `Consola Admin`).

## 1. Filosofia Visual (Fintech Minimalista de Alta Confiança)
- **Clareza e precisão institucional acima de decoração:** espaços respiráveis, hierarquia óbvia por tamanho/peso/contraste e um único acento funcional (esmeralda para acções principais/estados positivos, azul institucional `#0B2265` para navegação/âncoras no modo claro).
- **Anti-Slop (proibido):**
  - ZERO glows néon em botões, cartões ou logos (`blur-xl` decorativo, halos coloridos fortes).
  - ZERO pills decorativas com bolinha brilhante (`● Angola · PGC · AGT`) em cabeçalhos.
  - ZERO gradientes roxos/violeta, ZERO texto gradiente, ZERO emojis como ícones de UI.
  - ZERO *bounce* exagerado ou animações em loop sem propósito.

## 2. Paleta Oficial (Light & Dark / COMFAR 4)
### Modo Claro
- Canvas: `#F6F7F6` / `#F7F9F8`
- Superfície/Cartão: `#FFFFFF`, borda fina `border-black/[0.08]`, sombra neutra suave
- Texto: primário `#111312` | secundário `#525B56` | subtil `#6B7570`
- Acento positivo: `#047857` / `#059669` (contraste >= 4.5:1)

### Modo Escuro
- Canvas/Cartão: `#111413` (carvão arquitectónico quente) com borda `border-white/[0.08]`
- Inputs/Superfície elevada: `#161A19` com borda `border-white/[0.09]`
- Autofill blindado (Chrome/Edge):
  ```css
  [&:-webkit-autofill]:shadow-[inset_0_0_0_1000px_#161A19]
  [&:-webkit-autofill]:[-webkit-text-fill-color:#F3F6F4]
  ```
- Botão primário: `bg-[#10B981] hover:bg-[#0EA572] text-[#041A12] font-semibold` (sem halo néon).

## 3. Compatibilidade de Tema no Viabiliza
- O componente `Card` (`variant="panel"`) adapta automaticamente classes semânticas (`bg-white`, `bg-slate-50`, `text-slate-800`, `text-slate-500`, `border-slate-200`) nos modos Claro e COMFAR 4 Escuro — **nunca** misturar `text-white` fixo com `bg-white` dentro de `Card` sem prefixo `dark:`.

## 4. Modais em Vidro Fumado (*Smoked Frosted Glass*)
- Backdrop: `bg-black/55 backdrop-blur-md`
- Cartão: `bg-[#F7F9F8]/92 dark:bg-[#111715]/92 backdrop-blur-2xl border border-black/10 dark:border-white/12`
- Blocos internos: `bg-white/85 dark:bg-white/[0.06] border border-black/[0.08] dark:border-white/[0.10]`

## 5. Tipografia Financeira & Drill-Down Auditável
- Títulos com tracking `-0.02em`, peso `600–700`.
- Valores monetários, NIFs, hashes SHA-256, múltiplos, taxas e códigos PGC: sempre **`font-mono tabular-nums`**, alinhados à direita em tabelas.
- Sempre mostrar selos claros de proveniência VFTA (`D1–D6`, `validated` vs `quarantined`).
- Navegação instantânea: evitar spinners de ecrã inteiro ao trocar de aba; preferir `transition-colors` / `transition-[transform,opacity]` (150–220ms `ease-out`), nunca `transition-all`.

## 6. Trilingue Obrigatório (PT / EN / FR)
- Todo texto visível usa `tri(locale, pt, en, fr)` ou dicionários `messages/{pt,en,fr}.ts`. Nunca deixar rótulos hardcoded apenas em português.
