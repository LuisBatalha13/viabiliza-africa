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
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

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
    lang = normalize_report_lang(language)
    ccy = val.get("currency") or "AOA"
    company = val.get("company_name") or getattr(mandate, "company_name", trilingue(lang, "Empresa", "Company", "Entreprise"))
    ex = val.get("exchange") or {}
    ex_code = ex.get("code") or "BODIVA"
    ex_name = (
        ex.get("name_fr")
        if lang == "fr" and ex.get("name_fr")
        else trilingue(lang, ex.get("name_pt") or ex_code, ex.get("name_en") or ex_code)
    )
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

    auditor = getattr(mandate, "auditor_name", None) or trilingue(lang, "Auditor Externo Independente", "Independent External Auditor", "Commissaire aux Comptes Indépendant")
    legal = getattr(mandate, "legal_advisor", None) or trilingue(lang, "Sociedade de Advogados / Legal Counsel", "Law Firm / Legal Counsel", "Cabinet d'Avocats / Conseil Juridique")
    coord = getattr(mandate, "lead_coordinator", None) or trilingue(lang, "Banco de Investimento / Coordenador Líder", "Investment Bank / Lead Coordinator", "Banque d'Investissement / Chef de File")

    yr_hdr = trilingue(lang, "Ano", "Year", "Année")
    rev_hdr = trilingue(lang, "Receita", "Revenue", "Chiffre d'affaires")
    ni_hdr = trilingue(lang, "Lucro Líquido", "Net Income", "Résultat Net")
    share_unit = trilingue(lang, "acção", "share", "action")
    yr_unit = trilingue(lang, "ano", "yr", "an")
    yrs_unit = trilingue(lang, "anos", "years", "ans")
    chk_label_key = "label_en" if lang == "en" else ("label_fr" if lang == "fr" else "label_pt")

    def _chk_lbl(it: dict[str, Any]) -> str:
        return str(it.get(chk_label_key) or trilingue(lang, it.get("label_pt", ""), it.get("label_en") or it.get("label_pt", "")))

    if doc_type == "valuation_10ch":
        title = trilingue(
            lang,
            f"RELATÓRIO FINAL DE VALUATION ({ex_code})",
            f"FINAL EQUITY VALUATION REPORT ({ex_code})",
            f"RAPPORT FINAL D'ÉVALUATION D'ENTREPRISE ({ex_code})",
        )
        subtitle = f"{company} · Corporate Finance & Equity Capital Markets"
        chapters = [
            {
                "heading": trilingue(lang, "Capítulo 1 — Resumo Executivo", "Chapter 1 — Executive Summary", "Chapitre 1 — Résumé Exécutif"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Avaliação independente de <b>{escape(company)}</b> com vista à preparação para admissão à cotação na <b>{escape(ex_name)}</b> ({escape(ex.get('regulator', ''))}).",
                        f"Independent valuation of <b>{escape(company)}</b> in preparation for listing on <b>{escape(ex_name)}</b> ({escape(ex.get('regulator', ''))}).",
                        f"Évaluation indépendante de <b>{escape(company)}</b> en vue de son introduction en bourse sur <b>{escape(ex_name)}</b> ({escape(ex.get('regulator', ''))}).",
                    ),
                    trilingue(
                        lang,
                        f"Valor Patrimonial Justo (Equity Value Pré-Money): <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b> · Faixa indicativa por acção: <b>{ipo.get('share_price_low', 0):,.2f} – {ipo.get('share_price_high', 0):,.2f} {ccy}</b> (Mid: <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}</b>).",
                        f"Fair Equity Value (Pre-Money): <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b> · Indicative share price range: <b>{ipo.get('share_price_low', 0):,.2f} – {ipo.get('share_price_high', 0):,.2f} {ccy}</b> (Mid: <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}</b>).",
                        f"Juste Valeur des Capitaux Propres (Pré-Money) : <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b> · Fourchette indicative par action : <b>{ipo.get('share_price_low', 0):,.2f} – {ipo.get('share_price_high', 0):,.2f} {ccy}</b> (Médian : <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}</b>).",
                    ),
                ],
                "table": [
                    [trilingue(lang, "Indicador Chave", "Key Metric", "Indicateur Clé"), trilingue(lang, "Valor", "Value", "Valeur")],
                    [trilingue(lang, "Enterprise Value Implícito (EV)", "Implied Enterprise Value (EV)", "Valeur d'Entreprise Implicite (VE)"), _money(ipo.get("enterprise_value_implied"), ccy)],
                    [trilingue(lang, "Equity Value Pré-Money (Blend)", "Pre-Money Equity Value (Blend)", "Valeur des Capitaux Propres Pré-Money"), _money(ipo.get("valuation_pre_money"), ccy)],
                    [trilingue(lang, "Captação Primária Proposta (IPO)", "Proposed Primary Raise (IPO)", "Levée Primaire Proposée (IPO)"), _money(ipo.get("capital_to_raise"), ccy)],
                    [trilingue(lang, "Capitalização Pós-Money Estimada", "Estimated Post-Money Market Cap", "Capitalisation Post-Money Estimée"), _money(ipo.get("valuation_post_money"), ccy)],
                    [trilingue(lang, "WACC / CAPM Ke", "WACC / CAPM Ke", "CMPC (WACC) / CAPM Ke"), f"{wacc.get('wacc_pct', 0):.2f}% / {wacc.get('cost_of_equity_ke_pct', 0):.2f}%"],
                ],
            },
            {
                "heading": trilingue(lang, "Capítulo 2 — Descrição da Empresa", "Chapter 2 — Company Overview", "Chapitre 2 — Présentation de l'Entreprise"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Sociedade: <b>{escape(company)}</b> · País: <b>{val.get('country')}</b> · Sector: <b>{val.get('sector')}</b> · Moeda Funcional: <b>{ccy}</b>.",
                        f"Company: <b>{escape(company)}</b> · Country: <b>{val.get('country')}</b> · Sector: <b>{val.get('sector')}</b> · Functional Currency: <b>{ccy}</b>.",
                        f"Société : <b>{escape(company)}</b> · Pays : <b>{val.get('country')}</b> · Secteur : <b>{val.get('sector')}</b> · Devise Fonctionnelle : <b>{ccy}</b>.",
                    ),
                    trilingue(
                        lang,
                        f"Coordenador da Oferta: {escape(coord)} | Auditor Externo: {escape(auditor)} | Consultor Jurídico: {escape(legal)}.",
                        f"Lead Coordinator: {escape(coord)} | External Auditor: {escape(auditor)} | Legal Counsel: {escape(legal)}.",
                        f"Chef de File : {escape(coord)} | Commissaire aux Comptes : {escape(auditor)} | Conseil Juridique : {escape(legal)}.",
                    ),
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 3 — Análise Sectorial & Mercado (TAM/SAM/SOM)", "Chapter 3 — Industry & Market Analysis", "Chapitre 3 — Analyse Sectorielle & de Marché (TAM/SAM/SOM)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"O mercado endereçável total (TAM) ascende a <b>{_money(mkt.get('tam'), ccy)}</b>, com segmento servido (SAM) de <b>{_money(mkt.get('sam'), ccy)}</b> e mercado alvo (SOM) de <b>{_money(mkt.get('som'), ccy)}</b> (CAGR sectorial: {mkt.get('market_cagr_pct', 0):.1f}%).",
                        f"Total Addressable Market (TAM) stands at <b>{_money(mkt.get('tam'), ccy)}</b>, with Serviceable Available Market (SAM) of <b>{_money(mkt.get('sam'), ccy)}</b> and Serviceable Obtainable Market (SOM) of <b>{_money(mkt.get('som'), ccy)}</b> (sector CAGR: {mkt.get('market_cagr_pct', 0):.1f}%).",
                        f"Le marché total adressable (TAM) s'élève à <b>{_money(mkt.get('tam'), ccy)}</b>, avec un segment accessible (SAM) de <b>{_money(mkt.get('sam'), ccy)}</b> et une cible obtenable (SOM) de <b>{_money(mkt.get('som'), ccy)}</b> (TCAC sectoriel : {mkt.get('market_cagr_pct', 0):.1f}%).",
                    ),
                    trilingue(
                        lang,
                        f"Quota de mercado actual sobre SAM: <b>{mkt.get('market_share_pct', 0):.2f}%</b>. Tendências: {escape(str(mkt.get('trends_summary', '')))}",
                        f"Current SAM market share: <b>{mkt.get('market_share_pct', 0):.2f}%</b>. Trends: {escape(str(mkt.get('trends_summary', '')))}",
                        f"Part de marché actuelle sur le SAM : <b>{mkt.get('market_share_pct', 0):.2f}%</b>. Tendances : {escape(str(mkt.get('trends_summary', '')))}",
                    ),
                ],
                "table": (
                    [
                        [trilingue(lang, "Métrica Fintech / Digital", "Fintech / Digital Metric", "Indicateur Fintech / Digital"), trilingue(lang, "Valor", "Value", "Valeur")],
                        [trilingue(lang, "Utilizadores Registados / Activos", "Registered / Active Users", "Utilisateurs Inscrits / Actifs"), f"{ft.get('registered_users', 0):,} / {ft.get('active_users', 0):,}"],
                        ["MAU / DAU (Stickiness)", f"{ft.get('mau', 0):,} / {ft.get('dau', 0):,} ({ft.get('stickiness_dau_mau_pct', 0):.1f}%)"],
                        [trilingue(lang, "ARPU Mensal / Churn", "Monthly ARPU / Churn", "ARPU Mensuel / Churn"), f"{ft.get('arpu_monthly', 0):,.2f} {ccy} / {ft.get('churn_rate_monthly_pct', 0):.1f}%"],
                        ["LTV / CAC & Payback", f"{_money(ft.get('ltv'), ccy)} / {_money(ft.get('cac'), ccy)} ({ft.get('ltv_cac_ratio', 0):.2f}x · {ft.get('cac_payback_months', 0):.1f} m)"],
                    ]
                    if ft.get("enabled")
                    else None
                ),
            },
            {
                "heading": trilingue(lang, "Capítulo 4 — Análise Financeira Histórica (3–5 Anos Auditados)", "Chapter 4 — Historical Financial Analysis", "Chapitre 4 — Analyse Financière Historique (3–5 Exercices Audités)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Série histórica auditada cobrindo {hist.get('years_count', 3)} exercícios (CAGR Receita: {hist.get('historical_revenue_cagr_pct', 0):.2f}%, CAGR EBITDA: {hist.get('historical_ebitda_cagr_pct', 0):.2f}%).",
                        f"Audited historical series covering {hist.get('years_count', 3)} fiscal years (Revenue CAGR: {hist.get('historical_revenue_cagr_pct', 0):.2f}%, EBITDA CAGR: {hist.get('historical_ebitda_cagr_pct', 0):.2f}%).",
                        f"Série historique auditée couvrant {hist.get('years_count', 3)} exercices (TCAC CA : {hist.get('historical_revenue_cagr_pct', 0):.2f}%, TCAC EBITDA : {hist.get('historical_ebitda_cagr_pct', 0):.2f}%).",
                    ),
                    trilingue(
                        lang,
                        f"Último exercício: Liquidez Corrente {ratios.get('current_ratio', 0):.2f}x · Liquidez Rápida {ratios.get('quick_ratio', 0):.2f}x · ROE {ratios.get('roe_pct', 0):.2f}% · ROA {ratios.get('roa_pct', 0):.2f}% · Debt/Equity {ratios.get('debt_to_equity', 0):.2f}x.",
                        f"Latest FY: Current Ratio {ratios.get('current_ratio', 0):.2f}x · Quick Ratio {ratios.get('quick_ratio', 0):.2f}x · ROE {ratios.get('roe_pct', 0):.2f}% · ROA {ratios.get('roa_pct', 0):.2f}% · Debt/Equity {ratios.get('debt_to_equity', 0):.2f}x.",
                        f"Dernier exercice : Liquidité Générale {ratios.get('current_ratio', 0):.2f}x · Liquidité Réduite {ratios.get('quick_ratio', 0):.2f}x · ROE {ratios.get('roe_pct', 0):.2f}% · ROA {ratios.get('roa_pct', 0):.2f}% · Dette/Fonds Propres {ratios.get('debt_to_equity', 0):.2f}x.",
                    ),
                ],
                "table": [[
                    yr_hdr,
                    rev_hdr,
                    "EBITDA",
                    ni_hdr,
                    trilingue(lang, "Activos Totais", "Total Assets", "Total Actif"),
                    trilingue(lang, "Capital Próprio", "Total Equity", "Capitaux Propres"),
                    "FCF",
                ]]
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
                "heading": trilingue(lang, "Capítulo 5 — Projecções Financeiras", "Chapter 5 — Financial Projections", "Chapitre 5 — Prévisions Financières"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Horizonte de projecção de {proj.get('horizon_years', 5)} anos com crescimento inicial de {proj.get('revenue_growth_pct', 0):.1f}%/ano e margem EBITDA estabilizada em {proj.get('ebitda_margin_pct', 0):.1f}%.",
                        f"Projection horizon of {proj.get('horizon_years', 5)} years with initial revenue growth of {proj.get('revenue_growth_pct', 0):.1f}%/yr and stabilized EBITDA margin at {proj.get('ebitda_margin_pct', 0):.1f}%.",
                        f"Horizon de prévision de {proj.get('horizon_years', 5)} ans avec croissance initiale de {proj.get('revenue_growth_pct', 0):.1f}%/an et marge d'EBITDA stabilisée à {proj.get('ebitda_margin_pct', 0):.1f}%.",
                    )
                ],
                "table": [[
                    yr_hdr,
                    rev_hdr,
                    "EBITDA",
                    "EBIT",
                    ni_hdr,
                    "FCFF",
                    trilingue(lang, "VP do FCFF", "PV of FCFF", "VA du FCFF"),
                ]]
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
                "heading": trilingue(lang, "Capítulo 6 — Avaliação por DCF (Discounted Cash Flow)", "Chapter 6 — DCF Valuation", "Chapitre 6 — Évaluation par Actualisation des Flux (DCF)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"WACC de {wacc.get('wacc_pct', 0):.2f}% (Ke CAPM: {wacc.get('cost_of_equity_ke_pct', 0):.2f}%, Beta Alavancado: {wacc.get('beta_levered', 1.0):.3f}, CRP: {wacc.get('country_risk_premium_pct', 0):.2f}%).",
                        f"WACC of {wacc.get('wacc_pct', 0):.2f}% (CAPM Ke: {wacc.get('cost_of_equity_ke_pct', 0):.2f}%, Levered Beta: {wacc.get('beta_levered', 1.0):.3f}, CRP: {wacc.get('country_risk_premium_pct', 0):.2f}%).",
                        f"CMPC (WACC) de {wacc.get('wacc_pct', 0):.2f}% (Ke CAPM : {wacc.get('cost_of_equity_ke_pct', 0):.2f}%, Bêta Endetté : {wacc.get('beta_levered', 1.0):.3f}, Prime Pays CRP : {wacc.get('country_risk_premium_pct', 0):.2f}%).",
                    ),
                    trilingue(
                        lang,
                        f"Enterprise Value DCF (Média Gordon Growth & Exit {proj.get('exit_ev_ebitda', 5.5)}x): <b>{_money(dcf.get('enterprise_value_dcf'), ccy)}</b> · Equity Value DCF: <b>{_money(dcf.get('equity_value_dcf'), ccy)}</b>.",
                        f"DCF Enterprise Value (Average Gordon Growth & Exit {proj.get('exit_ev_ebitda', 5.5)}x): <b>{_money(dcf.get('enterprise_value_dcf'), ccy)}</b> · DCF Equity Value: <b>{_money(dcf.get('equity_value_dcf'), ccy)}</b>.",
                        f"Valeur d'Entreprise DCF (Moyenne Gordon-Shapiro & Multiple de Sortie {proj.get('exit_ev_ebitda', 5.5)}x) : <b>{_money(dcf.get('enterprise_value_dcf'), ccy)}</b> · Valeur des Fonds Propres DCF : <b>{_money(dcf.get('equity_value_dcf'), ccy)}</b>.",
                    ),
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 7 — Múltiplos Comparáveis, NAV & Sum-of-the-Parts", "Chapter 7 — Comparable Multiples, NAV & SOTP", "Chapitre 7 — Multiples Comparables, ANR & Somme des Parties (SOTP)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Medianas de mercado: EV/EBITDA <b>{mult.get('median_ev_ebitda', 0):.2f}x</b> · EV/Receita <b>{mult.get('median_ev_revenue', 0):.2f}x</b> · P/E <b>{mult.get('median_pe', 0):.2f}x</b> · PEG <b>{mult.get('median_peg', 0):.2f}x</b> · P/BV <b>{mult.get('median_pbv', 0):.2f}x</b> · P/Sales <b>{mult.get('median_psales', 0):.2f}x</b>.",
                        f"Market medians: EV/EBITDA <b>{mult.get('median_ev_ebitda', 0):.2f}x</b> · EV/Revenue <b>{mult.get('median_ev_revenue', 0):.2f}x</b> · P/E <b>{mult.get('median_pe', 0):.2f}x</b> · PEG <b>{mult.get('median_peg', 0):.2f}x</b> · P/BV <b>{mult.get('median_pbv', 0):.2f}x</b> · P/Sales <b>{mult.get('median_psales', 0):.2f}x</b>.",
                        f"Médianes de marché : VE/EBITDA <b>{mult.get('median_ev_ebitda', 0):.2f}x</b> · VE/CA <b>{mult.get('median_ev_revenue', 0):.2f}x</b> · P/E <b>{mult.get('median_pe', 0):.2f}x</b> · PEG <b>{mult.get('median_peg', 0):.2f}x</b> · P/BV <b>{mult.get('median_pbv', 0):.2f}x</b> · P/Sales <b>{mult.get('median_psales', 0):.2f}x</b>.",
                    ),
                    trilingue(
                        lang,
                        f"Valor Patrimonial Líquido (NAV): <b>{_money(nav.get('net_asset_value'), ccy)}</b> · Soma das Partes (SOTP): <b>{_money(sotp.get('sotp_equity_value'), ccy)}</b>.",
                        f"Net Asset Value (NAV): <b>{_money(nav.get('net_asset_value'), ccy)}</b> · Sum-of-the-Parts (SOTP): <b>{_money(sotp.get('sotp_equity_value'), ccy)}</b>.",
                        f"Actif Net Réévalué (ANR / NAV) : <b>{_money(nav.get('net_asset_value'), ccy)}</b> · Somme des Parties (SOTP) : <b>{_money(sotp.get('sotp_equity_value'), ccy)}</b>.",
                    ),
                ],
                "table": [[
                    trilingue(lang, "Par Cotado", "Listed Peer", "Société Comparable"),
                    trilingue(lang, "Bolsa", "Exchange", "Bourse"),
                    "EV/EBITDA",
                    trilingue(lang, "EV/Receita", "EV/Revenue", "VE/CA"),
                    "P/E",
                    "PEG",
                    "P/BV",
                ]]
                + [[p["name"], p["exchange"], f"{p['ev_ebitda']}x", f"{p['ev_revenue']}x", f"{p['pe']}x", f"{p['peg']}x", f"{p['pbv']}x"] for p in (mult.get("peers") or [])],
            },
            {
                "heading": trilingue(lang, "Capítulo 8 — Análise de Sensibilidade & Cenários", "Chapter 8 — Sensitivity & Scenarios", "Chapitre 8 — Analyse de Sensibilité & Scénarios"),
                "paragraphs": [
                    trilingue(
                        lang,
                        "Stress-test da avaliação a variações de WACC (±2 p.p.) e crescimento na perpetuidade (g ±1 p.p.).",
                        "Valuation stress test across WACC shifts (±2 pp) and perpetuity growth rate changes (g ±1 pp).",
                        "Test de résistance de l'évaluation aux variations du CMPC (±2 p.p.) et du taux de croissance à l'infini (g ±1 p.p.).",
                    )
                ],
                "table": [[trilingue(lang, "Cenário", "Scenario", "Scénario"), "Enterprise Value", "Equity Value"]]
                + [[sc["label"], _money(sc["ev"], ccy), _money(sc["equity_value"], ccy)] for sc in (dcf.get("scenarios") or {}).values()],
            },
            {
                "heading": trilingue(lang, "Capítulo 9 — Avaliação Final (Football Field Valuation)", "Chapter 9 — Final Valuation Summary (Football Field)", "Chapitre 9 — Synthèse d'Évaluation (Football Field)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Consolidação de todas as metodologias em torno da faixa de Equity Value entre <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[0], ccy)}</b> e <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[2], ccy)}</b>.",
                        f"Consolidation of all methodologies within the fair Equity Value range of <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[0], ccy)}</b> to <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[2], ccy)}</b>.",
                        f"Consolidation de toutes les méthodologies dans une fourchette de valeur des fonds propres comprise entre <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[0], ccy)}</b> et <b>{_money(ipo.get('fair_equity_range', [0, 0, 0])[2], ccy)}</b>.",
                    )
                ],
                "table": [[
                    trilingue(lang, "Metodologia", "Methodology", "Méthodologie"),
                    trilingue(lang, "Mínimo", "Low", "Minimum"),
                    trilingue(lang, "Base (Mid)", "Mid", "Médian (Base)"),
                    trilingue(lang, "Máximo", "High", "Maximum"),
                ]]
                + [[it["method"], _money(it["low"], ccy), _money(it["mid"], ccy), _money(it["high"], ccy)] for it in ff],
            },
            {
                "heading": trilingue(lang, "Capítulo 10 — Recomendação Final & Preço Indicativo IPO", "Chapter 10 — Final Recommendation & IPO Offer Pricing", "Chapitre 10 — Recommandation Finale & Prix Indicatif d'IPO"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Recomenda-se a estruturação da oferta na <b>{ex_code}</b> com preço indicativo de <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}/{share_unit}</b>, captação primária de <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> e free float pós-IPO de <b>{ipo.get('actual_free_float_pct', 0):.1f}%</b>.",
                        f"We recommend structuring the IPO on <b>{ex_code}</b> at an indicative mid-price of <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}/{share_unit}</b>, primary capital raise of <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> and post-IPO free float of <b>{ipo.get('actual_free_float_pct', 0):.1f}%</b>.",
                        f"Il est recommandé de structurer l'offre sur <b>{ex_code}</b> à un prix indicatif médian de <b>{ipo.get('share_price_mid', 0):,.2f} {ccy}/{share_unit}</b>, avec une levée primaire de <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> et un flottant post-IPO de <b>{ipo.get('actual_free_float_pct', 0):.1f}%</b>.",
                    ),
                    trilingue(
                        lang,
                        f"Estado de prontidão actual: <b>{readiness.get('score_pct', 0):.1f}%</b> — {readiness.get('recommendation_pt', '')}",
                        f"Current IPO readiness score: <b>{readiness.get('score_pct', 0):.1f}%</b> — {readiness.get('recommendation_en', '')}",
                        f"Score actuel de préparation à l'IPO : <b>{readiness.get('score_pct', 0):.1f}%</b> — {readiness.get('recommendation_fr') or trilingue('fr', readiness.get('recommendation_pt', ''), readiness.get('recommendation_en', ''))}",
                    ),
                ],
                "table": None,
            },
        ]
        return title, subtitle, chapters

    if doc_type == "ipo_prospectus":
        title = trilingue(
            lang,
            f"PROSPECTO PRELIMINAR DE OFERTA PÚBLICA (IPO) — {ex_code}",
            f"PRELIMINARY IPO PROSPECTUS — {ex_code}",
            f"PROSPECTUS PRÉLIMINAIRE D'INTRODUCTION EN BOURSE (IPO) — {ex_code}",
        )
        subtitle = trilingue(
            lang,
            f"Emitente: {company} | Coordenador: {coord} | Auditores: {auditor} | Consultor Jurídico: {legal}",
            f"Issuer: {company} | Lead Coordinator: {coord} | Auditors: {auditor} | Legal Counsel: {legal}",
            f"Émetteur : {company} | Chef de File : {coord} | Commissaires aux Comptes : {auditor} | Conseil Juridique : {legal}",
        )
        chk_items = get_exchange_checklist_items(ex_code)
        chk_state = getattr(mandate, "readiness_checklist", None) or {}
        act_lbl = trilingue(lang, "Activo", "Active", "Actif")
        pend_lbl = trilingue(lang, "Pendente", "Pending", "En attente")
        chapters = [
            {
                "heading": trilingue(lang, "Capítulo 1 — Resumo da Oferta", "Chapter 1 — Offering Summary", "Chapitre 1 — Résumé de l'Offre"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"1.1 Sumário Executivo & 1.2 Objectivos: Oferta pública inicial de acções ordinárias de {escape(company)} na {escape(ex_name)}.",
                        f"1.1 Executive Summary & 1.2 Objectives: Initial public offering of ordinary shares of {escape(company)} on {escape(ex_name)}.",
                        f"1.1 Résumé Exécutif & 1.2 Objectifs : Offre publique initiale d'actions ordinaires de {escape(company)} sur {escape(ex_name)}.",
                    ),
                    trilingue(
                        lang,
                        f"1.3 Montante a Captar: <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> · 1.4 Emissão: {ipo.get('new_shares_issued', 0):,} novas acções a {ipo.get('share_price_mid', 0):,.2f} {ccy} (Free Float {ipo.get('actual_free_float_pct', 0):.1f}%). · 1.5 Calendário indicativo: D0 Due Diligence → D+45 Registo Regulador ({escape(ex.get('regulator', ''))}) → D+75 Roadshow & Bookbuilding → D+90 Admissão à Negociação.",
                        f"1.3 Amount to Raise: <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> · 1.4 Share Issue: {ipo.get('new_shares_issued', 0):,} new shares at {ipo.get('share_price_mid', 0):,.2f} {ccy} (Free Float {ipo.get('actual_free_float_pct', 0):.1f}%). · 1.5 Indicative Timetable: D0 Due Diligence → D+45 Regulator Filing ({escape(ex.get('regulator', ''))}) → D+75 Roadshow & Bookbuilding → D+90 Listing & Trading.",
                        f"1.3 Montant à Lever : <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> · 1.4 Émission : {ipo.get('new_shares_issued', 0):,} actions nouvelles à {ipo.get('share_price_mid', 0):,.2f} {ccy} (Flottant {ipo.get('actual_free_float_pct', 0):.1f}%). · 1.5 Calendrier indicatif : J0 Due Diligence → J+45 Dépôt Régulateur ({escape(ex.get('regulator', ''))}) → J+75 Roadshow & Bookbuilding → J+90 Première Cotation.",
                    ),
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 2 — Factores de Risco", "Chapter 2 — Risk Factors", "Chapitre 2 — Facteurs de Risque"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"2.1 Macroeconómico & 2.2 Cambial: {escape(str(risk.get('fx_exposure_level', '')))}.",
                        f"2.1 Macroeconomic & 2.2 FX Exposure: {escape(str(risk.get('fx_exposure_level', '')))}.",
                        f"2.1 Macroéconomique & 2.2 Risque de Change : {escape(str(risk.get('fx_exposure_level', '')))}.",
                    ),
                    trilingue(
                        lang,
                        f"2.3 Operacional & 2.4 Tecnológico · 2.5 Regulatório ({escape(str(risk.get('regulatory_framework', '')))}). · 2.6 Mercado & Liquidez · 2.7 ESG & Alterações Climáticas.",
                        f"2.3 Operational & 2.4 Technology · 2.5 Regulatory ({escape(str(risk.get('regulatory_framework', '')))}). · 2.6 Market & Liquidity · 2.7 ESG & Climate Change.",
                        f"2.3 Opérationnel & 2.4 Technologique · 2.5 Réglementaire ({escape(str(risk.get('regulatory_framework', '')))}). · 2.6 Marché & Liquidité · 2.7 ESG & Changement Climatique.",
                    ),
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 3 — Informação da Empresa", "Chapter 3 — Company Information", "Chapitre 3 — Informations sur l'Émetteur"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"3.1–3.5 História, Estrutura Jurídica, Grupo Económico, Organograma e Participações da {escape(company)} ({val.get('country')}, sector {val.get('sector')}).",
                        f"3.1–3.5 History, Legal Structure, Corporate Group, Governance Chart and Holdings of {escape(company)} ({val.get('country')}, {val.get('sector')} sector).",
                        f"3.1–3.5 Historique, Forme Juridique, Groupe Économique, Organigramme et Participations de {escape(company)} ({val.get('country')}, secteur {val.get('sector')}).",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 4 — Modelo de Negócio", "Chapter 4 — Business Model", "Chapitre 4 — Modèle Économique"),
                "paragraphs": [
                    trilingue(
                        lang,
                        "4.1 Produtos, 4.2 Serviços, 4.3 Segmentação de Clientes, 4.4 Estratégia Comercial e 4.5 Vantagens Competitivas sustentadas por escala regional e integração SADC/AfCFTA.",
                        "4.1 Products, 4.2 Services, 4.3 Customer Segmentation, 4.4 Commercial Strategy and 4.5 Competitive Advantages backed by regional scale and SADC/AfCFTA integration.",
                        "4.1 Produits, 4.2 Services, 4.3 Segmentation Clientèle, 4.4 Stratégie Commerciale et 4.5 Avantages Compétitifs soutenus par l'échelle régionale et l'intégration SADC/ZLECAf.",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 5 — Mercado e Concorrência", "Chapter 5 — Market & Competition", "Chapitre 5 — Marché et Concurrence"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"5.1 TAM {_money(mkt.get('tam'), ccy)} · 5.2 SAM {_money(mkt.get('sam'), ccy)} · 5.3 SOM {_money(mkt.get('som'), ccy)} · 5.4 Concorrentes ({escape(str(mkt.get('competitors_summary', '')))}). · 5.5 Tendências: {escape(str(mkt.get('trends_summary', '')))}.",
                        f"5.1 TAM {_money(mkt.get('tam'), ccy)} · 5.2 SAM {_money(mkt.get('sam'), ccy)} · 5.3 SOM {_money(mkt.get('som'), ccy)} · 5.4 Competitors ({escape(str(mkt.get('competitors_summary', '')))}). · 5.5 Trends: {escape(str(mkt.get('trends_summary', '')))}.",
                        f"5.1 TAM {_money(mkt.get('tam'), ccy)} · 5.2 SAM {_money(mkt.get('sam'), ccy)} · 5.3 SOM {_money(mkt.get('som'), ccy)} · 5.4 Concurrents ({escape(str(mkt.get('competitors_summary', '')))}). · 5.5 Tendances : {escape(str(mkt.get('trends_summary', '')))}.",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 6 — Governação Corporativa", "Chapter 6 — Corporate Governance", "Chapitre 6 — Gouvernance d'Entreprise"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"6.1 Accionistas & Free Float {ipo.get('actual_free_float_pct', 0):.1f}% · 6.2 Conselho de Administração ({gov.get('board_members', 7)} membros, {gov.get('independent_directors', 3)} independentes) · 6.3 Direcção Executiva · 6.4 Comités (Auditoria {act_lbl if gov.get('audit_committee_active') else pend_lbl}, Conselho Fiscal {act_lbl if gov.get('fiscal_board_active') else pend_lbl}) · 6.5 Política ESG (Score {esg.get('esg_compliance_score', 78):.0f}/100).",
                        f"6.1 Shareholders & Free Float {ipo.get('actual_free_float_pct', 0):.1f}% · 6.2 Board of Directors ({gov.get('board_members', 7)} members, {gov.get('independent_directors', 3)} independent) · 6.3 Executive Management · 6.4 Committees (Audit {act_lbl if gov.get('audit_committee_active') else pend_lbl}, Supervisory Board {act_lbl if gov.get('fiscal_board_active') else pend_lbl}) · 6.5 ESG Policy (Score {esg.get('esg_compliance_score', 78):.0f}/100).",
                        f"6.1 Actionnariat & Flottant {ipo.get('actual_free_float_pct', 0):.1f}% · 6.2 Conseil d'Administration ({gov.get('board_members', 7)} membres, {gov.get('independent_directors', 3)} indépendants) · 6.3 Direction Générale · 6.4 Comités (Audit {act_lbl if gov.get('audit_committee_active') else pend_lbl}, Conseil de Surveillance {act_lbl if gov.get('fiscal_board_active') else pend_lbl}) · 6.5 Politique ESG (Score {esg.get('esg_compliance_score', 78):.0f}/100).",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 7 — Informação Financeira Histórica Auditada", "Chapter 7 — Audited Historical Financial Information", "Chapitre 7 — Informations Financières Historiques Auditées"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"7.1–7.5 Demonstrações financeiras auditadas por {escape(auditor)} segundo {escape(ex.get('accounting_standard', 'IFRS'))}.",
                        f"7.1–7.5 Financial statements audited by {escape(auditor)} under {escape(ex.get('accounting_standard', 'IFRS'))}.",
                        f"7.1–7.5 États financiers audités par {escape(auditor)} selon les normes {escape(ex.get('accounting_standard', 'IFRS'))}.",
                    )
                ],
                "table": [[
                    yr_hdr,
                    rev_hdr,
                    "EBITDA",
                    ni_hdr,
                    trilingue(lang, "Total Activo", "Total Assets", "Total Actif"),
                    trilingue(lang, "Capital Próprio", "Total Equity", "Capitaux Propres"),
                ]] + [[y["year"], _money(y["revenue"], ccy), _money(y["ebitda"], ccy), _money(y["net_income"], ccy), _money(y["total_assets"], ccy), _money(y["equity"], ccy)] for y in hist_years],
            },
            {
                "heading": trilingue(lang, "Capítulo 8 — Análise Financeira (Rácios)", "Chapter 8 — Financial Ratio Analysis", "Chapitre 8 — Analyse Financière (Ratios)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"8.1 Liquidez (Corrente {ratios.get('current_ratio', 0):.2f}x / Rápida {ratios.get('quick_ratio', 0):.2f}x) · 8.2 Rentabilidade (ROE {ratios.get('roe_pct', 0):.2f}% / ROA {ratios.get('roa_pct', 0):.2f}% / Margem EBITDA {ratios.get('ebitda_margin_pct', 0):.2f}%) · 8.3 Eficiência · 8.4 Solvabilidade (D/E {ratios.get('debt_to_equity', 0):.2f}x) · 8.5 Crescimento (CAGR {hist.get('historical_revenue_cagr_pct', 0):.2f}%).",
                        f"8.1 Liquidity (Current {ratios.get('current_ratio', 0):.2f}x / Quick {ratios.get('quick_ratio', 0):.2f}x) · 8.2 Profitability (ROE {ratios.get('roe_pct', 0):.2f}% / ROA {ratios.get('roa_pct', 0):.2f}% / EBITDA Margin {ratios.get('ebitda_margin_pct', 0):.2f}%) · 8.3 Efficiency · 8.4 Leverage (D/E {ratios.get('debt_to_equity', 0):.2f}x) · 8.5 Growth (CAGR {hist.get('historical_revenue_cagr_pct', 0):.2f}%).",
                        f"8.1 Liquidité (Générale {ratios.get('current_ratio', 0):.2f}x / Réduite {ratios.get('quick_ratio', 0):.2f}x) · 8.2 Rentabilité (ROE {ratios.get('roe_pct', 0):.2f}% / ROA {ratios.get('roa_pct', 0):.2f}% / Marge EBITDA {ratios.get('ebitda_margin_pct', 0):.2f}%) · 8.3 Efficacité · 8.4 Solvabilité (Dette/FP {ratios.get('debt_to_equity', 0):.2f}x) · 8.5 Croissance (TCAC {hist.get('historical_revenue_cagr_pct', 0):.2f}%).",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 9 — Projecções Financeiras", "Chapter 9 — Financial Projections", "Chapitre 9 — Prévisions Financières"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"9.1–9.5 Receitas, Custos, EBITDA e FCFF para {proj.get('horizon_years', 5)} anos sob premissas auditadas.",
                        f"9.1–9.5 Revenue, Costs, EBITDA and FCFF over {proj.get('horizon_years', 5)} years under audited assumptions.",
                        f"9.1–9.5 Chiffre d'affaires, Coûts, EBITDA et FCFF sur {proj.get('horizon_years', 5)} ans selon les hypothèses auditées.",
                    )
                ],
                "table": [[yr_hdr, rev_hdr, "EBITDA", ni_hdr, "FCFF"]] + [[y["year"], _money(y["revenue"], ccy), _money(y["ebitda"], ccy), _money(y["net_income"], ccy), _money(y["fcff"], ccy)] for y in proj_years],
            },
            {
                "heading": trilingue(lang, "Capítulo 10 — Valuation da Oferta", "Chapter 10 — Offer Valuation", "Chapitre 10 — Valorisation de l'Offre"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"10.1 DCF ({_money(dcf.get('equity_value_dcf'), ccy)}) · 10.2 Múltiplos Comparáveis ({_money(mult.get('implied_equity_median'), ccy)}) · 10.3 NAV/SOTP · 10.4 Sensibilidade · 10.5 Fair Value Pré-Money: <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b>.",
                        f"10.1 DCF ({_money(dcf.get('equity_value_dcf'), ccy)}) · 10.2 Comparable Multiples ({_money(mult.get('implied_equity_median'), ccy)}) · 10.3 NAV/SOTP · 10.4 Sensitivity · 10.5 Pre-Money Fair Value: <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b>.",
                        f"10.1 DCF ({_money(dcf.get('equity_value_dcf'), ccy)}) · 10.2 Multiples Comparables ({_money(mult.get('implied_equity_median'), ccy)}) · 10.3 ANR/SOTP · 10.4 Sensibilité · 10.5 Juste Valeur Pré-Money : <b>{_money(ipo.get('valuation_pre_money'), ccy)}</b>.",
                    )
                ],
                "table": [[
                    trilingue(lang, "Metodologia", "Methodology", "Méthodologie"),
                    trilingue(lang, "Mínimo", "Low", "Minimum"),
                    trilingue(lang, "Base", "Mid", "Médian"),
                    trilingue(lang, "Máximo", "High", "Maximum"),
                ]] + [[it["method"], _money(it["low"], ccy), _money(it["mid"], ccy), _money(it["high"], ccy)] for it in ff],
            },
            {
                "heading": trilingue(lang, "Capítulo 11 — Utilização dos Recursos (Use of Proceeds)", "Chapter 11 — Use of Proceeds", "Chapitre 11 — Utilisation des Produits de l'Émission"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Alocação integral dos <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> a captar na emissão primária.",
                        f"Full allocation of the <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> primary IPO proceeds.",
                        f"Allocation intégrale des <b>{_money(ipo.get('capital_to_raise'), ccy)}</b> levés lors de l'émission primaire.",
                    )
                ],
                "table": [
                    [trilingue(lang, "Destino dos Recursos", "Use of Proceeds", "Affectation des Fonds"), "%", trilingue(lang, "Montante", "Amount", "Montant")],
                    [trilingue(lang, "11.1 Expansão", "11.1 Expansion", "11.1 Expansion"), f"{uop.get('expansion_pct', 40):.1f}%", _money(uop.get("expansion_amount"), ccy)],
                    [trilingue(lang, "11.2 Tecnologia", "11.2 Technology", "11.2 Technologie"), f"{uop.get('technology_pct', 20):.1f}%", _money(uop.get("technology_amount"), ccy)],
                    [trilingue(lang, "11.3 Capital Circulante", "11.3 Working Capital", "11.3 Fonds de Roulement"), f"{uop.get('working_capital_pct', 15):.1f}%", _money(uop.get("working_capital_amount"), ccy)],
                    [trilingue(lang, "11.4 Aquisições", "11.4 Acquisitions", "11.4 Acquisitions"), f"{uop.get('acquisitions_pct', 10):.1f}%", _money(uop.get("acquisitions_amount"), ccy)],
                    [trilingue(lang, "11.5 Desendividamento", "11.5 Debt Reduction", "11.5 Désendettement"), f"{uop.get('debt_reduction_pct', 15):.1f}%", _money(uop.get("debt_reduction_amount"), ccy)],
                ],
            },
            {
                "heading": trilingue(lang, "Capítulo 12 — Política de Dividendos", "Chapter 12 — Dividend Policy", "Chapitre 12 — Politique de Dividendes"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"12.1 Target Payout Ratio: <b>{div.get('target_payout_ratio_pct', 30):.1f}%</b> · 12.2 Crescimento Alvo: {div.get('dividend_growth_target_pct', 8):.1f}%/{yr_unit} · 12.3 Restrições: {escape(str(div.get('covenants', '')))}.",
                        f"12.1 Target Payout Ratio: <b>{div.get('target_payout_ratio_pct', 30):.1f}%</b> · 12.2 Target Growth: {div.get('dividend_growth_target_pct', 8):.1f}%/{yr_unit} · 12.3 Covenants: {escape(str(div.get('covenants', '')))}.",
                        f"12.1 Taux de Distribution Cible : <b>{div.get('target_payout_ratio_pct', 30):.1f}%</b> · 12.2 Croissance Cible : {div.get('dividend_growth_target_pct', 8):.1f}%/{yr_unit} · 12.3 Clauses : {escape(str(div.get('covenants', '')))}.",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 13 — Aspectos Legais", "Chapter 13 — Legal Matters", "Chapitre 13 — Aspects Juridiques"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"13.1 Litígios, 13.2 Contratos Relevantes e 13.3 Licenças Operacionais sob revisão do Consultor Jurídico ({escape(legal)}).",
                        f"13.1 Litigation, 13.2 Material Contracts and 13.3 Operating Licenses reviewed by Legal Counsel ({escape(legal)}).",
                        f"13.1 Litiges, 13.2 Contrats Significatifs et 13.3 Licences d'Exploitation revus par le Conseil Juridique ({escape(legal)}).",
                    )
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "Capítulo 14 — Anexos (Auditoria, ESG, Certidões & Pareceres)", "Chapter 14 — Appendices (Audit, ESG, Certificates & Opinions)", "Chapitre 14 — Annexes (Audit, ESG, Attestations & Avis)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Matriz de conformidade da bolsa {ex_code}: {readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} documentos validados.",
                        f"Exchange {ex_code} compliance matrix: {readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} documents validated.",
                        f"Matrice de conformité de la bourse {ex_code} : {readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} documents validés.",
                    )
                ],
                "table": [[
                    trilingue(lang, "Requisito / Anexo", "Requirement / Appendix", "Exigence / Annexe"),
                    trilingue(lang, "Pilar", "Pillar", "Pilier"),
                    trilingue(lang, "Estado", "Status", "Statut"),
                ]] + [[_chk_lbl(it), it["pillar"], (chk_state.get(it["code"]) or "pending").upper()] for it in chk_items[:18]],
            },
        ]
        return title, subtitle, chapters

    if doc_type == "due_diligence_pack":
        title = trilingue(
            lang,
            f"RELATÓRIO DE DUE DILIGENCE COMPLETA (5 FRENTES) — {ex_code}",
            f"COMPREHENSIVE DUE DILIGENCE REPORT (5 WORKSTREAMS) — {ex_code}",
            f"RAPPORT DE DUE DILIGENCE COMPLÈTE (5 VOLETS) — {ex_code}",
        )
        subtitle = trilingue(
            lang,
            f"Emitente: {company} | Prontidão Global: {readiness.get('score_pct', 0):.1f}%",
            f"Issuer: {company} | Overall Readiness: {readiness.get('score_pct', 0):.1f}%",
            f"Émetteur : {company} | Préparation Globale : {readiness.get('score_pct', 0):.1f}%",
        )
        chk_items = get_exchange_checklist_items(ex_code)
        chk_state = getattr(mandate, "readiness_checklist", None) or {}
        chapters = [
            {
                "heading": trilingue(
                    lang,
                    "1. Síntese Executiva de Due Diligence (Jurídica, Financeira, Fiscal, Operacional & Tech)",
                    "1. Executive Due Diligence Summary (Legal, Financial, Tax, Operational & Tech)",
                    "1. Synthèse Exécutive de Due Diligence (Juridique, Financière, Fiscale, Opérationnelle & Tech)",
                ),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Auditoria de prontidão pré-IPO em conformidade com os padrões <b>{ex_code}</b> e Big Four.",
                        f"Pre-IPO readiness audit in compliance with <b>{ex_code}</b> and Big Four standards.",
                        f"Audit de préparation pré-IPO conforme aux standards <b>{ex_code}</b> et Big Four.",
                    ),
                    trilingue(
                        lang,
                        f"Anos auditados apresentados: <b>{hist.get('years_count', 0)}</b> (mínimo exigido na {ex_code}: {ex.get('min_audit_years', 3)} {yrs_unit}).",
                        f"Audited years submitted: <b>{hist.get('years_count', 0)}</b> (minimum required by {ex_code}: {ex.get('min_audit_years', 3)} {yrs_unit}).",
                        f"Exercices audités présentés : <b>{hist.get('years_count', 0)}</b> (minimum exigé par {ex_code} : {ex.get('min_audit_years', 3)} {yrs_unit}).",
                    ),
                ],
                "table": [[
                    trilingue(lang, "Frente / Item de Verificação", "Workstream / Checklist Item", "Volet / Point de Contrôle"),
                    trilingue(lang, "Grupo", "Group", "Groupe"),
                    trilingue(lang, "Estado Actual", "Current Status", "Statut Actuel"),
                ]]
                + [[_chk_lbl(it), it["group"], (chk_state.get(it["code"]) or "pending").upper()] for it in chk_items],
            }
        ]
        return title, subtitle, chapters

    if doc_type == "governance_esg_pack":
        title = trilingue(
            lang,
            f"RELATÓRIO INTEGRADO DE GOVERNAÇÃO CORPORATIVA & ESG — {ex_code}",
            f"INTEGRATED CORPORATE GOVERNANCE & ESG REPORT — {ex_code}",
            f"RAPPORT INTÉGRÉ DE GOUVERNANCE D'ENTREPRISE & ESG — {ex_code}",
        )
        subtitle = trilingue(
            lang,
            f"Emitente: {company} | Regulador: {ex.get('regulator', '')}",
            f"Issuer: {company} | Regulator: {ex.get('regulator', '')}",
            f"Émetteur : {company} | Régulateur : {ex.get('regulator', '')}",
        )
        op_lbl = trilingue(lang, "Operacional", "Operational", "Opérationnel")
        to_form_lbl = trilingue(lang, "A constituir", "To be established", "À constituer")
        yes_lbl = trilingue(lang, "Sim", "Yes", "Oui")
        no_lbl = trilingue(lang, "Não", "No", "Non")
        chapters = [
            {
                "heading": trilingue(lang, "1. Arquitectura de Governação Corporativa", "1. Corporate Governance Architecture", "1. Architecture de Gouvernance d'Entreprise"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Conselho de Administração com <b>{gov.get('board_members', 7)}</b> administradores ({gov.get('independent_directors', 3)} independentes). Comité de Auditoria: {op_lbl if gov.get('audit_committee_active') else to_form_lbl}. Conselho Fiscal: {op_lbl if gov.get('fiscal_board_active') else to_form_lbl}.",
                        f"Board of Directors comprising <b>{gov.get('board_members', 7)}</b> directors ({gov.get('independent_directors', 3)} independent). Audit Committee: {op_lbl if gov.get('audit_committee_active') else to_form_lbl}. Supervisory Board: {op_lbl if gov.get('fiscal_board_active') else to_form_lbl}.",
                        f"Conseil d'Administration composé de <b>{gov.get('board_members', 7)}</b> administrateurs ({gov.get('independent_directors', 3)} indépendants). Comité d'Audit : {op_lbl if gov.get('audit_committee_active') else to_form_lbl}. Conseil de Surveillance : {op_lbl if gov.get('fiscal_board_active') else to_form_lbl}.",
                    ),
                ],
                "table": None,
            },
            {
                "heading": trilingue(lang, "2. Desempenho Ambiental, Social & Compliance (ESG)", "2. Environmental, Social & Compliance Performance (ESG)", "2. Performance Environnementale, Sociale & Conformité (ESG)"),
                "paragraphs": [
                    trilingue(
                        lang,
                        f"Score ESG Composto: <b>{esg.get('esg_compliance_score', 78):.0f}/100</b> (Alinhado a King IV / GRI / ISSB / IFC PS1–PS8).",
                        f"Composite ESG Score: <b>{esg.get('esg_compliance_score', 78):.0f}/100</b> (Aligned with King IV / GRI / ISSB / IFC PS1–PS8).",
                        f"Score ESG Composite : <b>{esg.get('esg_compliance_score', 78):.0f}/100</b> (Aligné sur King IV / GRI / ISSB / IFC PS1–PS8).",
                    )
                ],
                "table": [
                    [trilingue(lang, "Dimensão ESG", "ESG Dimension", "Dimension ESG"), trilingue(lang, "Indicador", "Indicator", "Indicateur"), trilingue(lang, "Valor / Estado", "Value / Status", "Valeur / Statut")],
                    [trilingue(lang, "Ambiental", "Environmental", "Environnemental"), trilingue(lang, "Emissões Scope 1+2 (tCO2e)", "Scope 1+2 Emissions (tCO2e)", "Émissions Scope 1+2 (tCO2e)"), f"{esg.get('emissions_tco2e', 0):,.1f} tCO2e"],
                    [trilingue(lang, "Ambiental", "Environmental", "Environnemental"), trilingue(lang, "Quota de Energia Renovável", "Renewable Energy Share", "Part d'Énergie Renouvelable"), f"{esg.get('renewable_energy_pct', 0):.1f}%"],
                    ["Social", trilingue(lang, "Diversidade / Liderança Feminina", "Diversity / Female Leadership", "Diversité / Leadership Féminin"), f"{esg.get('female_leadership_pct', 0):.1f}%"],
                    ["Social", trilingue(lang, "Formação Anual / Colaborador", "Annual Training / Employee", "Formation Annuelle / Employé"), f"{esg.get('training_hours_per_employee', 0):.1f} h/{yr_unit}"],
                    [trilingue(lang, "Governação", "Governance", "Gouvernance"), trilingue(lang, "Directores Independentes / Auditoria", "Independent Directors / Audit", "Administrateurs Indépendants / Audit"), f"{gov.get('independent_directors', 3)} indep. · {trilingue(lang, 'Comité', 'Committee', 'Comité')} {yes_lbl if gov.get('audit_committee_active') else no_lbl}"],
                ],
            },
        ]
        return title, subtitle, chapters

    # legal_audit_growth_pack
    title = trilingue(
        lang,
        f"PARECERES (JURÍDICO & AUDITOR), RISCOS E PLANO PÓS-IPO — {ex_code}",
        f"OPINIONS (LEGAL & AUDITOR), RISKS & POST-IPO GROWTH PLAN — {ex_code}",
        f"AVIS (JURIDIQUE & COMMISSAIRE AUX COMPTES), RISQUES & PLAN POST-IPO — {ex_code}",
    )
    subtitle = trilingue(
        lang,
        f"Emitente: {company} | Consultor Jurídico: {legal} | Auditor: {auditor}",
        f"Issuer: {company} | Legal Counsel: {legal} | Auditor: {auditor}",
        f"Émetteur : {company} | Conseil Juridique : {legal} | Commissaire aux Comptes : {auditor}",
    )
    chapters = [
        {
            "heading": trilingue(lang, "1. Minuta Estruturada de Parecer Jurídico de Admissão à Bolsa", "1. Structured Legal Opinion Draft for Stock Exchange Listing", "1. Projet d'Avis Juridique Structuré pour l'Introduction en Bourse"),
            "paragraphs": [
                trilingue(
                    lang,
                    f"Parecer de elegibilidade jurídica emitido por <b>{escape(legal)}</b> confirmando a validade da constituição societária de {escape(company)}, regularidade fiscal/INSS, ausência de litígios materiais não provisionados e conformidade estatutária perante a {escape(ex.get('regulator', ''))}.",
                    f"Legal eligibility opinion issued by <b>{escape(legal)}</b> confirming the valid incorporation of {escape(company)}, tax/social security good standing, absence of material unprovisioned litigation, and statutory compliance before {escape(ex.get('regulator', ''))}.",
                    f"Avis d'éligibilité juridique émis par <b>{escape(legal)}</b> confirmant la régularité de la constitution de {escape(company)}, la conformité fiscale et sociale, l'absence de litiges significatifs non provisionnés et la conformité statutaire auprès de {escape(ex.get('regulator', ''))}.",
                ),
            ],
            "table": None,
        },
        {
            "heading": trilingue(lang, "2. Minuta de Carta de Conforto / Declaração do Auditor Externo", "2. Draft Comfort Letter / External Auditor Attestation", "2. Projet de Lettre de Confort / Déclaration du Commissaire aux Comptes"),
            "paragraphs": [
                trilingue(
                    lang,
                    f"Atestado de revisão das demonstrações financeiras históricas auditadas ({hist.get('years_count', 3)} exercícios) sob normas <b>{escape(ex.get('accounting_standard', 'IFRS'))}</b> emitido por <b>{escape(auditor)}</b>.",
                    f"Review attestation of audited historical financial statements ({hist.get('years_count', 3)} fiscal years) under <b>{escape(ex.get('accounting_standard', 'IFRS'))}</b> standards issued by <b>{escape(auditor)}</b>.",
                    f"Attestation de revue des états financiers historiques audités ({hist.get('years_count', 3)} exercices) selon les normes <b>{escape(ex.get('accounting_standard', 'IFRS'))}</b> émise par <b>{escape(auditor)}</b>.",
                ),
            ],
            "table": None,
        },
        {
            "heading": trilingue(lang, "3. Plano Estratégico de Crescimento Pós-IPO (5–10 Anos) & Gestão de Riscos", "3. Post-IPO Strategic Growth Plan (5–10 Years) & Risk Management", "3. Plan Stratégique de Croissance Post-IPO (5–10 Ans) & Gestion des Risques"),
            "paragraphs": [
                trilingue(
                    lang,
                    f"Aplicação dos recursos captados ({_money(ipo.get('capital_to_raise'), ccy)}) em expansão ({uop.get('expansion_pct', 40):.0f}%), tecnologia ({uop.get('technology_pct', 20):.0f}%), fundo de maneio ({uop.get('working_capital_pct', 15):.0f}%) e desendividamento ({uop.get('debt_reduction_pct', 15):.0f}%).",
                    f"Deployment of proceeds raised ({_money(ipo.get('capital_to_raise'), ccy)}) into expansion ({uop.get('expansion_pct', 40):.0f}%), technology ({uop.get('technology_pct', 20):.0f}%), working capital ({uop.get('working_capital_pct', 15):.0f}%), and debt reduction ({uop.get('debt_reduction_pct', 15):.0f}%).",
                    f"Déploiement des fonds levés ({_money(ipo.get('capital_to_raise'), ccy)}) dans l'expansion ({uop.get('expansion_pct', 40):.0f}%), la technologie ({uop.get('technology_pct', 20):.0f}%), le fonds de roulement ({uop.get('working_capital_pct', 15):.0f}%) et le désendettement ({uop.get('debt_reduction_pct', 15):.0f}%).",
                ),
                trilingue(
                    lang,
                    f"Exposição cambial: {escape(str(risk.get('fx_exposure_level', '')))}. Meta de crescimento de receitas projectada: {proj.get('revenue_growth_pct', 18):.1f}%/{yr_unit} nos próximos {proj.get('horizon_years', 5)} exercícios.",
                    f"FX exposure: {escape(str(risk.get('fx_exposure_level', '')))}. Projected revenue growth target: {proj.get('revenue_growth_pct', 18):.1f}%/{yr_unit} over the next {proj.get('horizon_years', 5)} fiscal years.",
                    f"Exposition au risque de change : {escape(str(risk.get('fx_exposure_level', '')))}. Objectif de croissance du chiffre d'affaires : {proj.get('revenue_growth_pct', 18):.1f}%/{yr_unit} sur les {proj.get('horizon_years', 5)} prochains exercices.",
                ),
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
            lang = normalize_report_lang(language)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(_MUTED)
            issued_lbl = trilingue(lang, "Emitido em", "Issued on", "Émis le")
            conf_lbl = trilingue(lang, "Confidencial / ECM", "Confidential / ECM", "Confidentiel / ECM")
            canvas.drawString(1.8 * cm, 1.0 * cm, f"{issued_lbl} {datetime.now(timezone.utc).strftime('%Y-%m-%d')} · {conf_lbl}")
            canvas.drawRightString(w - 1.8 * cm, 1.0 * cm, f"{doc_obj.page}")
            canvas.restoreState()

        doc.build(story, onFirstPage=_chrome, onLaterPages=_chrome)
        return buf.getvalue()
