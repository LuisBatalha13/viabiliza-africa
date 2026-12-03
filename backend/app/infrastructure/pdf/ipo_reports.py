"""Gerador de Relatórios PDF Institucionais para IPO & Corporate Valuation (Padrão Big Four / BDC Editorial).

Cobre 5 pacotes documentais exportáveis em PDF:
  - valuation_10ch: Relatório Final de Valuation (10 Capítulos Banco de Investimento)
  - ipo_prospectus: Prospecto Preliminar de IPO (Capa + 14 Capítulos PARTE II)
  - due_diligence_pack: Due Diligence Completa (Jurídica, Financeira, Fiscal, Operacional, Tecnológica)
  - governance_esg_pack: Relatório ESG & Governação Corporativa (incl. Checklist da Bolsa)
  - legal_audit_growth_pack: Parecer Jurídico, Minuta Carta do Auditor Externo, Riscos & Crescimento Pós-IPO
"""

from __future__ import annotations

from datetime import datetime, timezone
import io
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.catalog.ipo_checklists import get_exchange_checklist_items

_NAVY = colors.HexColor("#0B2265")
_GOLD = colors.HexColor("#F5A623")
_CREAM = colors.HexColor("#FAF5EE")
_BORDER = colors.HexColor("#CBD5E1")
_DARK = colors.HexColor("#0F172A")
_MUTED = colors.HexColor("#475569")

IPO_DOC_TYPES = (
    "valuation_10ch",
    "ipo_prospectus",
    "due_diligence_pack",
    "governance_esg_pack",
    "legal_audit_growth_pack",
)


def _money(v: Any, ccy: str) -> str:
    try:
        n = float(v or 0.0)
    except (TypeError, ValueError):
        n = 0.0
    if n < 0:
        return f"({abs(n):,.2f}) {ccy}"
    return f"{n:,.2f} {ccy}"


def _build_sections(mandate: Any, val: dict[str, Any], doc_type: str, language: str = "pt") -> tuple[str, str, list[dict[str, Any]]]:
    """Retorna (title, subtitle, lista de capítulos {heading, paragraphs, table})."""
    is_en = (language or "pt").strip().lower().startswith("en")
    ccy = val.get("currency") or "AOA"
    company = val.get("company_name") or getattr(mandate, "company_name", "Empresa")
    ex = val.get("exchange") or {}
    ex_code = ex.get("code") or "BODIVA"
    ex_name = ex.get("name_en" if is_en else "name_pt") or ex_code
    hist = val.get("historical") or {}
    hist_years = hist.get("years") or []
    latest_h = hist.get("latest") or {}
    ratios = latest_h.get("ratios") or {}
    wacc = val.get("macro_wacc_capm") or {}
    proj = val.get("projections") or {}
    proj_years = proj.get("years") or []
    dcf = val.get("dcf") or {}
    mult = val.get("multiples") or {}
    nav = val.get("nav") or {}
    sotp = val.get("sotp") or {}
    ff = val.get("football_field") or []
    ipo = val.get("ipo_offer") or {}
    mkt = val.get("market") or {}
    ft = val.get("fintech") or {}
    esg = val.get("esg") or {}
    risk = val.get("risk_profile") or {}
    gov = val.get("governance_meta") or {}
    div = val.get("dividend_policy") or {}
    readiness = val.get("readiness") or {}
    uop = ipo.get("use_of_proceeds") or {}

    auditor = getattr(mandate, "auditor_name", None) or "Auditor Externo Independente"
    legal = getattr(mandate, "legal_advisor", None) or "Sociedade de Advogados / Legal Counsel"
    coord = getattr(mandate, "lead_coordinator", None) or "Banco de Investimento / Coordenador Líder"

    if doc_type == "valuation_10ch":
        title = f"RELATÓRIO FINAL DE VALUATION ({ex_code})" if not is_en else f"FINAL EQUITY VALUATION REPORT ({ex_code})"
        subtitle = f"{company} · Corporate Finance & Equity Capital Markets"
        chapters = [
            {
                "heading": "Capítulo 1 — Resumo Executivo" if not is_en else "Chapter 1 — Executive Summary",
                "paragraphs": [
                    f"Avaliação independente de <b>{escape(company)}</b> com vista à preparação para admissão à cotação na <b>{escape(ex_name)}</b> ({escape(ex.get('regulator', ''))}).",
                    f"Valor Patrimonial Justo (Equity Value Pré-Money): <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b> · Faixa indicativa por acção: <b>{ipo.get('share_price_low', 0):,.2f} – {ipo.get('share_price_high', 0):,.2f} {ccy}</b> (Mid: <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}</b>).",
                ],
                "table": [
                    ["Indicador Chave", "Valor"],
                    ["Enterprise Value Implícito (EV)", _money(ipo.get("enterprise_value_implied"), ccy)],
                    ["Equity Value Pré-Money (Blend)", _money(ipo.get("valuation_pre_money"), ccy)],
                    ["Captação Primária Proposta (IPO)", _money(ipo.get("capital_to_raise"), ccy)],
                    ["Capitalização Pós-Money Estimada", _money(ipo.get("valuation_post_money"), ccy)],
                    ["WACC / CAPM Ke", f"{wacc.get('wacc_pct', 0):.2f}% / {wacc.get('cost_of_equity_ke_pct', 0):.2f}%"],
                ],
            },
            {
                "heading": "Capítulo 2 — Descrição da Empresa" if not is_en else "Chapter 2 — Company Overview",
                "paragraphs": [
                    f"Sociedade: <b>{escape(company)}</b> · País: <b>{val.get('country')}</b> · Sector: <b>{val.get('sector')}</b> · Moeda Funcional: <b>{ccy}</b>.",
                    f"Coordenador da Oferta: {escape(coord)} | Auditor Externo: {escape(auditor)} | Consultor Jurídico: {escape(legal)}.",
                ],
                "table": None,
            },
            {
                "heading": "Capítulo 3 — Análise Sectorial & Mercado (TAM/SAM/SOM)" if not is_en else "Chapter 3 — Industry & Market Analysis",
                "paragraphs": [
                    f"O mercado endereçável total (TAM) ascende a <b>{_money(mkt.get('tam'), ccy)}</b>, com segmento servido (SAM) de <b>{_money(mkt.get('sam'), ccy)}</b> e mercado alvo (SOM) de <b>{_money(mkt.get('som'), ccy)}</b> (CAGR sectorial: {mkt.get('market_cagr_pct', 0):.1f}%).",
                    f"Quota de mercado actual sobre SAM: <b>{mkt.get('market_share_pct', 0):.2f}%</b>. Tendências: {escape(str(mkt.get('trends_summary', '')))}",
                ],
                "table": (
                    [
                        ["Métrica Fintech / Digital", "Valor"],
                        ["Utilizadores Registados / Activos", f"{ft.get('registered_users', 0):,} / {ft.get('active_users', 0):,}"],
                        ["MAU / DAU (Stickiness)", f"{ft.get('mau', 0):,} / {ft.get('dau', 0):,} ({ft.get('stickiness_dau_mau_pct', 0):.1f}%)"],
                        ["ARPU Mensal / Churn", f"{ft.get('arpu_monthly', 0):,.2f} {ccy} / {ft.get('churn_rate_monthly_pct', 0):.1f}%"],
                        ["LTV / CAC & Payback", f"{_money(ft.get('ltv'), ccy)} / {_money(ft.get('cac'), ccy)} ({ft.get('ltv_cac_ratio', 0):.2f}x · {ft.get('cac_payback_months', 0):.1f} m)"],
                    ]
                    if ft.get("enabled")
                    else None
                ),
            },
            {
                "heading": "Capítulo 4 — Análise Financeira Histórica (3–5 Anos Auditados)" if not is_en else "Chapter 4 — Historical Financial Analysis",
                "paragraphs": [
                    f"Série histórica auditada cobrindo {hist.get('years_count', 3)} exercícios (CAGR Receita: {hist.get('historical_revenue_cagr_pct', 0):.2f}%, CAGR EBITDA: {hist.get('historical_ebitda_cagr_pct', 0):.2f}%).",
                    f"Último exercício: Liquidez Corrente {ratios.get('current_ratio', 0):.2f}x · Liquidez Rápida {ratios.get('quick_ratio', 0):.2f}x · ROE {ratios.get('roe_pct', 0):.2f}% · ROA {ratios.get('roa_pct', 0):.2f}% · Debt/Equity {ratios.get('debt_to_equity', 0):.2f}x.",
                ],
                "table": [["Ano", "Receita", "EBITDA", "Lucro Líquido", "Activos Totais", "Capital Próprio", "FCF"]]
                + [
                    [
                        y["year"],
                        _money(y["revenue"], ccy),
                        _money(y["ebitda"], ccy),
                        _money(y["net_income"], ccy),
                        _money(y["total_assets"], ccy),
                        _money(y["equity"], ccy),
                        _money(y["fcf"], ccy),
                    ]
                    for y in hist_years
                ],
            },
            {
                "heading": "Capítulo 5 — Projecções Financeiras" if not is_en else "Chapter 5 — Financial Projections",
                "paragraphs": [f"Horizonte de projecção de {proj.get('horizon_years', 5)} anos com crescimento inicial de {proj.get('revenue_growth_pct', 0):.1f}%/ano e margem EBITDA estabilizada em {proj.get('ebitda_margin_pct', 0):.1f}%."],
                "table": [["Ano", "Receita", "EBITDA", "EBIT", "Lucro Líquido", "FCFF", "VP do FCFF"]]
                + [
                    [
                        y["year"],
                        _money(y["revenue"], ccy),
                        _money(y["ebitda"], ccy),
                        _money(y["ebit"], ccy),
                        _money(y["net_income"], ccy),
                        _money(y["fcff"], ccy),
                        _money(y["pv_fcff"], ccy),
                    ]
                    for y in proj_years
                ],
            },
            {
                "heading": "Capítulo 6 — Avaliação por DCF (Discounted Cash Flow)" if not is_en else "Chapter 6 — DCF Valuation",
                "paragraphs": [
                    f"WACC de {wacc.get('wacc_pct', 0):.2f}% (Ke CAPM: {wacc.get('cost_of_equity_ke_pct', 0):.2f}%, Beta Alavancado: {wacc.get('beta_levered', 1.0):.3f}, CRP: {wacc.get('country_risk_premium_pct', 0):.2f}%).",
                    f"Enterprise Value DCF (Média Gordon Growth & Exit {proj.get('exit_ev_ebitda', 5.5)}x): <b>{_money(dcf.get('enterprise_value_dcf'), ccy)}</b> · Equity Value DCF: <b>{_money(dcf.get('equity_value_dcf'), ccy)}</b>.",
                ],
                "table": None,
            },
            {
                "heading": "Capítulo 7 — Múltiplos Comparáveis, NAV & Sum-of-the-Parts" if not is_en else "Chapter 7 — Comparable Multiples, NAV & SOTP",
                "paragraphs": [
                    f"Medianas de mercado: EV/EBITDA <b>{mult.get('median_ev_ebitda', 0):.2f}x</b> · EV/Receita <b>{mult.get('median_ev_revenue', 0):.2f}x</b> · P/E <b>{mult.get('median_pe', 0):.2f}x</b> · PEG <b>{mult.get('median_peg', 0):.2f}x</b> · P/BV <b>{mult.get('median_pbv', 0):.2f}x</b> · P/Sales <b>{mult.get('median_psales', 0):.2f}x</b>.",
                    f"Valor Patrimonial Líquido (NAV): <b>{_money(nav.get('net_asset_value'), ccy)}</b> · Soma das Partes (SOTP): <b>{_money(sotp.get('sotp_equity_value'), ccy)}</b>.",
                ],
                "table": [["Par Cotado", "Bolsa", "EV/EBITDA", "EV/Receita", "P/E", "PEG", "P/BV"]]
                + [[p["name"], p["exchange"], f"{p['ev_ebitda']}x", f"{p['ev_revenue']}x", f"{p['pe']}x", f"{p['peg']}x", f"{p['pbv']}x"] for p in (mult.get("peers") or [])],
            },
            {
                "heading": "Capítulo 8 — Análise de Sensibilidade & Cenários" if not is_en else "Chapter 8 — Sensitivity & Scenarios",
                "paragraphs": ["Stress-test da avaliação a variações de WACC (±2 p.p.) e crescimento na perpetuidade (g ±1 p.p.)."],
                "table": [["Cenário", "Enterprise Value", "Equity Value"]]
                + [[sc["label"], _money(sc["ev"], ccy), _money(sc["equity_value"], ccy)] for sc in (dcf.get("scenarios") or {}).values()],
            },
            {
                "heading": "Capítulo 9 — Avaliação Final (Football Field Valuation)" if not is_en else "Chapter 9 — Final Valuation Summary (Football Field)",
                "paragraphs": [f"Consolidação de todas as metodologias em torno da faixa de Equity Value entre <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[0], ccy)}</b> e <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[2], ccy)}</b>."],
                "table": [["Metodologia", "Mínimo", "Base (Mid)", "Máximo"]]
                + [[it["method"], _money(it["low"], ccy), _money(it["mid"], ccy), _money(it["high"], ccy)] for it in ff],
            },
            {
                "heading": "Capítulo 10 — Recomendação Final & Preço Indicativo IPO" if not is_en else "Chapter 10 — Final Recommendation & IPO Offer Pricing",
                "paragraphs": [
                    f"Recomenda-se a estruturação da oferta na <b>{ex_code}</b> com preço indicativo de <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}/acção</b>, captação primária de <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> e free float pós-IPO de <b>{ipo.get('actual_free_float_pct', 0):.1f}%</b>.",
                    f"Estado de prontidão actual: <b>{readiness.get('score_pct', 0):.1f}%</b> — {readiness.get('recommendation_en' if is_en else 'recommendation_pt', '')}",
                ],
                "table": None,
            },
        ]
        return title, subtitle, chapters

    if doc_type == "ipo_prospectus":
        title = f"PROSPECTO PRELIMINAR DE OFERTA PÚBLICA (IPO) — {ex_code}" if not is_en else f"PRELIMINARY IPO PROSPECTUS — {ex_code}"
        subtitle = f"Emitente: {company} | Coordenador: {coord} | Auditores: {auditor} | Consultor Jurídico: {legal}"
        chk_items = get_exchange_checklist_items(ex_code)
        chk_state = getattr(mandate, "readiness_checklist", None) or {}
        chapters = [
            {"heading": "Capítulo 1 — Resumo da Oferta", "paragraphs": [f"1.1 Sumário Executivo & 1.2 Objectivos: Oferta pública inicial de acções ordinárias de {escape(company)} na {escape(ex_name)}.", f"1.3 Montante a Captar: <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> · 1.4 Emissão: {ipo.get('new_shares_issued', 0):,} novas acções a {ipo.get('share_price_mid', 0):,.2f} {ccy} (Free Float {ipo.get('actual_free_float_pct', 0):.1f}%). · 1.5 Calendário indicativo: D0 Due Diligence → D+45 Registo Regulador ({escape(ex.get('regulator', ''))}) → D+75 Roadshow & Bookbuilding → D+90 Admissão à Negociação."], "table": None},
            {"heading": "Capítulo 2 — Factores de Risco", "paragraphs": [f"2.1 Macroeconómico & 2.2 Cambial: {escape(str(risk.get('fx_exposure_level', '')))}.", f"2.3 Operacional & 2.4 Tecnológico · 2.5 Regulatório ({escape(str(risk.get('regulatory_framework', '')))}). · 2.6 Mercado & Liquidez · 2.7 ESG & Alterações Climáticas."], "table": None},
            {"heading": "Capítulo 3 — Informação da Empresa", "paragraphs": [f"3.1–3.5 História, Estrutura Jurídica, Grupo Económico, Organograma e Participações da {escape(company)} ({val.get('country')}, sector {val.get('sector')})."], "table": None},
            {"heading": "Capítulo 4 — Modelo de Negócio", "paragraphs": ["4.1 Produtos, 4.2 Serviços, 4.3 Segmentação de Clientes, 4.4 Estratégia Comercial e 4.5 Vantagens Competitivas sustentadas por escala regional e integração SADC/AfCFTA."], "table": None},
            {"heading": "Capítulo 5 — Mercado e Concorrência", "paragraphs": [f"5.1 TAM {_money(mkt.get('tam'), ccy)} · 5.2 SAM {_money(mkt.get('sam'), ccy)} · 5.3 SOM {_money(mkt.get('som'), ccy)} · 5.4 Concorrentes ({escape(str(mkt.get('competitors_summary', '')))}). · 5.5 Tendências: {escape(str(mkt.get('trends_summary', '')))}."], "table": None},
            {"heading": "Capítulo 6 — Governação Corporativa", "paragraphs": [f"6.1 Accionistas & Free Float {ipo.get('actual_free_float_pct', 0):.1f}% · 6.2 Conselho de Administração ({gov.get('board_members', 7)} membros, {gov.get('independent_directors', 3)} independentes) · 6.3 Direcção Executiva · 6.4 Comités (Auditoria {'Activo' if gov.get('audit_committee_active') else 'Pendente'}, Conselho Fiscal {'Activo' if gov.get('fiscal_board_active') else 'Pendente'}) · 6.5 Política ESG (Score {esg.get('esg_compliance_score', 78):.0f}/100)."], "table": None},
            {"heading": "Capítulo 7 — Informação Financeira Histórica Auditada", "paragraphs": [f"7.1–7.5 Demonstrações financeiras auditadas por {escape(auditor)} segundo {escape(ex.get('accounting_standard', 'IFRS'))}."], "table": [["Ano", "Receita", "EBITDA", "Lucro Líquido", "Total Activo", "Capital Próprio"]] + [[y["year"], _money(y["revenue"], ccy), _money(y["ebitda"], ccy), _money(y["net_income"], ccy), _money(y["total_assets"], ccy), _money(y["equity"], ccy)] for y in hist_years]},
            {"heading": "Capítulo 8 — Análise Financeira (Rácios)", "paragraphs": [f"8.1 Liquidez (Corrente {ratios.get('current_ratio', 0):.2f}x / Rápida {ratios.get('quick_ratio', 0):.2f}x) · 8.2 Rentabilidade (ROE {ratios.get('roe_pct', 0):.2f}% / ROA {ratios.get('roa_pct', 0):.2f}% / Margem EBITDA {ratios.get('ebitda_margin_pct', 0):.2f}%) · 8.3 Eficiência · 8.4 Solvabilidade (D/E {ratios.get('debt_to_equity', 0):.2f}x) · 8.5 Crescimento (CAGR {hist.get('historical_revenue_cagr_pct', 0):.2f}%)."], "table": None},
            {"heading": "Capítulo 9 — Projecções Financeiras", "paragraphs": [f"9.1–9.5 Receitas, Custos, EBITDA e FCFF para {proj.get('horizon_years', 5)} anos sob premissas auditadas."], "table": [["Ano", "Receita", "EBITDA", "Lucro Líquido", "FCFF"]] + [[y["year"], _money(y["revenue"], ccy), _money(y["ebitda"], ccy), _money(y["net_income"], ccy), _money(y["fcff"], ccy)] for y in proj_years]},
            {"heading": "Capítulo 10 — Valuation da Oferta", "paragraphs": [f"10.1 DCF ({_money(dcf.get('equity_value_dcf'), ccy)}) · 10.2 Múltiplos Comparáveis ({_money(mult.get('implied_equity_median'), ccy)}) · 10.3 NAV/SOTP · 10.4 Sensibilidade · 10.5 Fair Value Pré-Money: <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b>."], "table": [["Metodologia", "Mínimo", "Base", "Máximo"]] + [[it["method"], _money(it["low"], ccy), _money(it["mid"], ccy), _money(it["high"], ccy)] for it in ff]},
            {"heading": "Capítulo 11 — Utilização dos Recursos (Use of Proceeds)", "paragraphs": [f"Alocação integral dos <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> a captar na emissão primária."], "table": [["Destino dos Recursos", "%", "Montante"], ["11.1 Expansão", f"{uop.get('expansion_pct', 40):.1f}%", _money(uop.get("expansion_amount"), ccy)], ["11.2 Tecnologia", f"{uop.get('technology_pct', 20):.1f}%", _money(uop.get("technology_amount"), ccy)], ["11.3 Capital Circulante", f"{uop.get('working_capital_pct', 15):.1f}%", _money(uop.get("working_capital_amount"), ccy)], ["11.4 Aquisições", f"{uop.get('acquisitions_pct', 10):.1f}%", _money(uop.get("acquisitions_amount"), ccy)], ["11.5 Desendividamento", f"{uop.get('debt_reduction_pct', 15):.1f}%", _money(uop.get("debt_reduction_amount"), ccy)]]},
            {"heading": "Capítulo 12 — Política de Dividendos", "paragraphs": [f"12.1 Target Payout Ratio: <b>{div.get('target_payout_ratio_pct', 30):.1f}%</b> · 12.2 Crescimento Alvo: {div.get('dividend_growth_target_pct', 8):.1f}%/ano · 12.3 Restrições: {escape(str(div.get('covenants', '')))}."], "table": None},
            {"heading": "Capítulo 13 — Aspectos Legais", "paragraphs": [f"13.1 Litígios, 13.2 Contratos Relevantes e 13.3 Licenças Operacionais sob revisão do Consultor Jurídico ({escape(legal)})."], "table": None},
            {"heading": "Capítulo 14 — Anexos (Auditoria, ESG, Certidões & Pareceres)", "paragraphs": [f"Matriz de conformidade da bolsa {ex_code}: {readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} documentos validados."], "table": [["Requisito / Anexo", "Pilar", "Estado"]] + [[it["label_pt"], it["pillar"], (chk_state.get(it["code"]) or "pending").upper()] for it in chk_items[:18]]},
        ]
        return title, subtitle, chapters

    if doc_type == "due_diligence_pack":
        title = f"RELATÓRIO DE DUE DILIGENCE COMPLETA (5 FRENTES) — {ex_code}"
        subtitle = f"Emitente: {company} | Prontidão Global: {readiness.get('score_pct', 0):.1f}%"
        chk_items = get_exchange_checklist_items(ex_code)
        chk_state = getattr(mandate, "readiness_checklist", None) or {}
        chapters = [
            {
                "heading": "1. Síntese Executiva de Due Diligence (Jurídica, Financeira, Fiscal, Operacional & Tech)",
                "paragraphs": [
                    f"Auditoria de prontidão pré-IPO em conformidade com os padrões <b>{ex_code}</b> e Big Four.",
                    f"Anos auditados apresentados: <b>{hist.get('years_count', 0)}</b> (mínimo exigido na {ex_code}: {ex.get('min_audit_years', 3)} anos).",
                ],
                "table": [["Frente / Item de Verificação", "Grupo", "Estado Actual"]]
                + [[it["label_pt"], it["group"], (chk_state.get(it["code"]) or "pending").upper()] for it in chk_items],
            }
        ]
        return title, subtitle, chapters

    if doc_type == "governance_esg_pack":
        title = f"RELATÓRIO INTEGRADO DE GOVERNAÇÃO CORPORATIVA & ESG — {ex_code}"
        subtitle = f"Emitente: {company} | Regulador: {ex.get('regulator', '')}"
        chapters = [
            {
                "heading": "1. Arquitectura de Governação Corporativa",
                "paragraphs": [
                    f"Conselho de Administração com <b>{gov.get('board_members', 7)}</b> administradores ({gov.get('independent_directors', 3)} independentes). Comité de Auditoria: {'Operacional' if gov.get('audit_committee_active') else 'A constituir'}. Conselho Fiscal: {'Operacional' if gov.get('fiscal_board_active') else 'A constituir'}.",
                ],
                "table": None,
            },
            {
                "heading": "2. Desempenho Ambiental, Social & Compliance (ESG)",
                "paragraphs": [f"Score ESG Composto: <b>{esg.get('esg_compliance_score', 78):.0f}/100</b> (Alinhado a King IV / GRI / ISSB / IFC PS1–PS8)."],
                "table": [
                    ["Dimensão ESG", "Indicador", "Valor / Estado"],
                    ["Environmental", "Emissões Scope 1+2 (tCO2e)", f"{esg.get('emissions_tco2e', 0):,.1f} tCO2e"],
                    ["Environmental", "Quota de Energia Renovável", f"{esg.get('renewable_energy_pct', 0):.1f}%"],
                    ["Social", "Diversidade / Liderança Feminina", f"{esg.get('female_leadership_pct', 0):.1f}%"],
                    ["Social", "Formação Anual / Colaborador", f"{esg.get('training_hours_per_employee', 0):.1f} h/ano"],
                    ["Governance", "Directores Independentes / Auditoria", f"{gov.get('independent_directors', 3)} indep. · Comité {'Sim' if gov.get('audit_committee_active') else 'Não'}"],
                ],
            },
        ]
        return title, subtitle, chapters

    # legal_audit_growth_pack
    title = f"PARECERES (JURÍDICO & AUDITOR), RISCOS E PLANO PÓS-IPO — {ex_code}"
    subtitle = f"Emitente: {company} | Consultor Jurídico: {legal} | Auditor: {auditor}"
    chapters = [
        {
            "heading": "1. Minuta Estruturada de Parecer Jurídico de Admissão à Bolsa",
            "paragraphs": [
                f"Parecer de elegibilidade jurídica emitido por <b>{escape(legal)}</b> confirmando a validade da constituição societária de {escape(company)}, regularidade fiscal/INSS, ausência de litígios materiais não provisionados e conformidade estatutária perante a {escape(ex.get('regulator', ''))}.",
            ],
            "table": None,
        },
        {
            "heading": "2. Minuta de Carta de Conforto / Declaração do Auditor Externo",
            "paragraphs": [
                f"Atestado de revisão das demonstrações financeiras históricas auditadas ({hist.get('years_count', 3)} exercícios) sob normas <b>{escape(ex.get('accounting_standard', 'IFRS'))}</b> emitido por <b>{escape(auditor)}</b>.",
            ],
            "table": None,
        },
        {
            "heading": "3. Plano Estratégico de Crescimento Pós-IPO (5–10 Anos) & Gestão de Riscos",
            "paragraphs": [
                f"Aplicação dos recursos captados ({_money(ipo.get('capital_to_raise'), ccy)}) em expansão ({uop.get('expansion_pct', 40):.0f}%), tecnologia ({uop.get('technology_pct', 20):.0f}%), fundo de maneio ({uop.get('working_capital_pct', 15):.0f}%) e desendividamento ({uop.get('debt_reduction_pct', 15):.0f}%).",
                f"Exposição cambial: {escape(str(risk.get('fx_exposure_level', '')))}. Meta de crescimento de receitas projectada: {proj.get('revenue_growth_pct', 18):.1f}%/ano nos próximos {proj.get('horizon_years', 5)} exercícios.",
            ],
            "table": None,
        },
    ]
    return title, subtitle, chapters


class IpoReportPdfGenerator:
    """Renderiza documentos IPO profissionais em PDF (ReportLab estilo BDC)."""

    def generate(self, mandate: Any, val: dict[str, Any], *, doc_type: str = "valuation_10ch", language: str = "pt") -> bytes:
        title, subtitle, chapters = _build_sections(mandate, val, doc_type, language)
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=2.2 * cm, bottomMargin=2.0 * cm)
        styles = getSampleStyleSheet()
        st_title = ParagraphStyle("IpoTitle", parent=styles["Title"], textColor=_NAVY, fontSize=18, leading=22, spaceAfter=6)
        st_sub = ParagraphStyle("IpoSub", parent=styles["Normal"], textColor=_MUTED, fontSize=9.5, leading=13, spaceAfter=14)
        st_h = ParagraphStyle("IpoCh", parent=styles["Heading2"], textColor=_NAVY, fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=6)
        st_p = ParagraphStyle("IpoBody", parent=styles["Normal"], textColor=_DARK, fontSize=9.5, leading=14, spaceAfter=6)

        story: list[Any] = [
            Paragraph(escape(title), st_title),
            Paragraph(escape(subtitle), st_sub),
            Spacer(1, 0.2 * cm),
        ]

        for idx, ch in enumerate(chapters):
            story.append(Paragraph(escape(ch["heading"]), st_h))
            for para in ch["paragraphs"]:
                story.append(Paragraph(para, st_p))
            tbl_data = ch.get("table")
            if tbl_data:
                story.append(Spacer(1, 0.15 * cm))
                t = Table(tbl_data, repeatRows=1)
                t.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                            ("FONTSIZE", (0, 0), (-1, -1), 8),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                            ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
                            ("LINEBELOW", (0, 0), (-1, 0), 1.5, _GOLD),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                story.append(t)
                story.append(Spacer(1, 0.25 * cm))
            if doc_type == "ipo_prospectus" and idx in (0, 5, 9):
                story.append(PageBreak())

        def _chrome(canvas, doc_obj):
            canvas.saveState()
            w, h = A4
            canvas.setStrokeColor(_GOLD)
            canvas.setLineWidth(1.5)
            canvas.line(1.8 * cm, h - 1.5 * cm, w - 1.8 * cm, h - 1.5 * cm)
            canvas.setFont("Helvetica-Bold", 8)
            canvas.setFillColor(_NAVY)
            canvas.drawString(1.8 * cm, h - 1.3 * cm, f"ViabilizA+ IPO & Corporate Valuation · {val.get('exchange', {}).get('code', 'BODIVA')}")
            canvas.setStrokeColor(_NAVY)
            canvas.setLineWidth(0.6)
            canvas.line(1.8 * cm, 1.4 * cm, w - 1.8 * cm, 1.4 * cm)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(_MUTED)
            canvas.drawString(1.8 * cm, 1.0 * cm, f"Emitido em {datetime.now(timezone.utc).strftime('%Y-%m-%d')} · Confidencial / ECM")
            canvas.drawRightString(w - 1.8 * cm, 1.0 * cm, f"{doc_obj.page}")
            canvas.restoreState()

        doc.build(story, onFirstPage=_chrome, onLaterPages=_chrome)
        return buf.getvalue()
