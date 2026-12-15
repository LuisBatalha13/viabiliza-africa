"""Motor trilingue (PT / EN / FR) para relatórios bancáveis, capas, Word e e-mails."""

from __future__ import annotations

import re
from typing import Any

# Dicionário curado de frases exactas e termos financeiros/institucionais EN -> FR
_EXACT_EN_TO_FR: dict[str, str] = {
    "VIABLE PROJECT": "PROJET VIABLE",
    "ECONOMICALLY VIABLE": "ÉCONOMIQUEMENT VIABLE",
    "CONDITIONALLY VIABLE": "VIABLE SOUS CONDITIONS",
    "UNVIABLE PROJECT": "PROJET NON VIABLE",
    "ECONOMIC & FINANCIAL FEASIBILITY STUDY": "ÉTUDE DE FAISABILITÉ ÉCONOMIQUE ET FINANCIÈRE",
    "EXECUTIVE SUMMARY": "RÉSUMÉ EXÉCUTIF",
    "INVESTMENT MEMORANDUM": "MÉMORANDUM D'INVESTISSEMENT",
    "FINANCIAL STATEMENTS": "ÉTATS FINANCIERS",
    "CASH FLOW STATEMENT": "TABLEAU DES FLUX DE TRÉSORERIE",
    "INCOME STATEMENT (P&L)": "COMPTE DE RÉSULTAT",
    "BALANCE SHEET": "BILAN PRÉVISIONNEL",
    "SENSITIVITY ANALYSIS": "ANALYSE DE SENSIBILITÉ",
    "MONTE CARLO SIMULATION": "SIMULATION MONTE-CARLO",
    "RISK MANAGEMENT": "GESTION DES RISQUES",
    "IMPLEMENTATION SCHEDULE": "CALENDRIER DE MISE EN ŒUVRE",
    "LEGAL & REGULATORY FRAMEWORK": "CADRE JURIDIQUE ET RÉGLEMENTAIRE",
    "ENVIRONMENTAL & SOCIAL IMPACT (IFC ESG)": "IMPACT ENVIRONNEMENTAL ET SOCIAL (IFC ESG)",
    "CAPEX & INITIAL INVESTMENT": "CAPEX & INVESTISSEMENT INITIAL",
    "OPEX & OPERATING COSTS": "OPEX & COÛTS D'EXPLOITATION",
    "CAPITAL STRUCTURE & FINANCING": "STRUCTURE DU CAPITAL & FINANCEMENT",
    "VALUATION & MULTIPLES": "ÉVALUATION & MULTIPLES",
    "Year": "Année",
    "Years": "Ans",
    "Total": "Total",
    "Subtotal": "Sous-total",
    "Description": "Description",
    "Unit": "Unité",
    "Quantity": "Quantité",
    "Unit Price": "Prix unitaire",
    "Amount": "Montant",
    "Revenue": "Chiffre d'affaires",
    "Gross Profit": "Marge brute",
    "EBITDA": "EBE / EBITDA",
    "EBIT": "Résultat d'exploitation (EBIT)",
    "Net Income": "Résultat net",
    "Working Capital": "Besoin en fonds de roulement (BFR)",
    "Depreciation": "Amortissements",
    "Debt Service": "Service de la dette",
    "Payback Period": "Délai de récupération (Payback)",
    "Discounted Payback": "Délai de récupération actualisé",
    "Discount Rate (WACC)": "Taux d'actualisation (CMPC/WACC)",
    "NPV (Net Present Value)": "VAN (Valeur Actuelle Nette)",
    "IRR (Internal Rate of Return)": "TRI (Taux de Rentabilité Interne)",
    "Profitability Index": "Indice de profitabilité",
    "Country": "Pays",
    "Sector": "Secteur",
    "Currency": "Devise",
    "Promoter Company": "Entreprise promotrice",
    "Location": "Localisation",
    "Technical Specifications": "Spécifications techniques",
    "Market Analysis": "Analyse de marché",
    "Operational Model": "Modèle opérationnel",
    "Conclusive Technical Opinion": "Avis technique conclusif",
}

# Substituições ordenadas por especificidade (mais longas primeiro)
_PHRASE_EN_TO_FR: tuple[tuple[str, str], ...] = (
    ("Economic & Financial Feasibility Study", "Étude de Faisabilité Économique et Financière"),
    ("Investment Feasibility Study", "Étude de Faisabilité d'Investissement"),
    ("Feasibility Study", "Étude de Faisabilité"),
    ("Executive Summary", "Résumé Exécutif"),
    ("Net Present Value", "Valeur Actuelle Nette (VAN)"),
    ("Internal Rate of Return", "Taux de Rentabilité Interne (TRI)"),
    ("Discounted Payback", "Délai de Récupération Actualisé"),
    ("Payback Period", "Délai de Récupération"),
    ("Working Capital", "Besoin en Fonds de Roulement (BFR)"),
    ("Debt Service Coverage Ratio", "Ratio de Couverture du Service de la Dette (DSCR)"),
    ("Debt Service", "Service de la Dette"),
    ("Cash Flow Statement", "Tableau des Flux de Trésorerie"),
    ("Free Cash Flow", "Flux de Trésorerie Disponible"),
    ("Cash Flow", "Flux de Trésorerie"),
    ("Income Statement", "Compte de Résultat"),
    ("Balance Sheet", "Bilan Prévisionnel"),
    ("Financial Statements", "États Financiers"),
    ("Sensitivity Analysis", "Analyse de Sensibilité"),
    ("Monte Carlo Simulation", "Simulation Monte-Carlo"),
    ("Environmental & Social", "Environnemental et Social"),
    ("Operating Costs", "Coûts d'Exploitation"),
    ("Initial Investment", "Investissement Initial"),
    ("Capital Structure", "Structure du Capital"),
    ("Value Added", "Valeur Ajoutée"),
    ("Risk Matrix", "Matrice des Risques"),
    ("Break-Even Point", "Seuil de Rentabilité"),
    ("Project Overview", "Vue d'Ensemble du Projet"),
    ("Market Analysis", "Analyse de Marché"),
    ("Implementation Schedule", "Calendrier de Mise en Œuvre"),
    ("Approval Recommended", "Approbation Recommandée"),
    ("Technical Opinion", "Avis Technique"),
    ("Key Performance Indicators", "Indicateurs Clés de Performance"),
    ("Key Messages", "Messages Clés"),
    ("Annual Revenue", "Chiffre d'Affaires Annuel"),
    ("Net Income", "Résultat Net"),
    ("Gross Margin", "Marge Brute"),
    ("Gross Profit", "Marge Brute"),
    ("Operating Profit", "Résultat d'Exploitation"),
    ("Depreciation", "Amortissements"),
    ("Corporate Income Tax", "Impôt sur les Sociétés"),
    ("Discount Rate", "Taux d'Actualisation"),
    ("Promoter Company", "Entreprise Promotrice"),
    ("Study Title", "Titre de l'Étude"),
    ("Scenario", "Scénario"),
    ("Optimistic", "Optimiste"),
    ("Pessimistic", "Pessimiste"),
    ("Base Case", "Scénario de Base"),
    ("Summary", "Synthèse"),
    ("Conclusion", "Conclusion"),
    ("Recommendations", "Recommandations"),
    ("Operating Trend", "Évolution Opérationnelle"),
    ("No operating data", "Aucune donnée opérationnelle"),
    ("No cash flow data", "Aucune donnée de trésorerie"),
    ("Margin %", "Marge %"),
    ("Annualized", "Annualisé"),
    ("Cumulative", "Cumulé"),
    ("Payback", "Récupération"),
    ("Break-Even", "Seuil de Rentabilité"),
    ("Issuer ready for", "Émetteur prêt pour"),
    ("Main Board listing", "cotation au Marché Principal"),
    ("Johannesburg Stock Exchange", "Bourse de Johannesburg"),
    ("Sensitivity", "Sensibilité"),
    ("Distribution", "Distribution"),
    ("Percentile", "Percentile"),
    ("Liquidity", "Liquidité"),
    ("Solvency", "Solvabilité"),
    ("Average", "Moyenne"),
    ("Median", "Médiane"),
    ("Minimum", "Minimum"),
    ("Maximum", "Maximum"),
    ("Equity", "Fonds Propres"),
    ("Debt", "Dette"),
    ("Indicator", "Indicateur"),
    ("Value", "Valeur"),
    ("Year ", "Année "),
    ("Years", "Ans"),
    ("Yr", "An"),
    ("NPV", "VAN"),
    ("IRR", "TRI"),
)

_COMPILED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(re.escape(src), re.IGNORECASE), dst) for src, dst in _PHRASE_EN_TO_FR
]


def normalize_report_lang(lang: str | None) -> str:
    code = (lang or "pt").strip().lower()
    if code.startswith("fr"):
        return "fr"
    if code.startswith("en"):
        return "en"
    return "pt"


def translate_en_to_fr_report_text(en_text: Any) -> Any:
    """Converte títulos, quadros, listas e frases financeiras de relatório EN -> FR de modo determinístico."""
    if isinstance(en_text, list):
        return [translate_en_to_fr_report_text(item) for item in en_text]
    if isinstance(en_text, tuple):
        return tuple(translate_en_to_fr_report_text(item) for item in en_text)
    if not isinstance(en_text, str):
        return en_text
    if not en_text:
        return ""
    stripped = en_text.strip()
    if stripped in _EXACT_EN_TO_FR:
        return _EXACT_EN_TO_FR[stripped]
    out = en_text
    for pattern, repl in _COMPILED_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def trilingue(lang: str | None, pt: Any, en: Any, fr: Any = None) -> Any:
    """Devolve o texto (ou lista de itens) no idioma pedido ('pt', 'en' ou 'fr') com fallback seguro para FR."""
    norm = normalize_report_lang(lang)
    if norm == "en":
        return en
    if norm == "fr":
        return fr if fr is not None else translate_en_to_fr_report_text(en)
    return pt
