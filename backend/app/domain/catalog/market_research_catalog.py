"""Catálogo institucional de Research, Factbooks BODIVA, Documentos Regulatórios & Briefings Pan-Africanos (Sprint 6)."""

from __future__ import annotations

from typing import Any


_RESEARCH_LIBRARY: list[dict[str, Any]] = [
    {
        "id": "res-bodiva-equity-bai",
        "category": "equity_research",
        "exchange_code": "BODIVA",
        "ticker": "BAIAAAAA",
        "country": "AO",
        "published_date": "2026-12-10",
        "rating": "COMPRA / OVERWEIGHT",
        "target_price_native": 108500.0,
        "currency": "AOA",
        "source": "ViabilizA+ Equity Research & Relatório e Contas BODIVA",
        "title_pt": "BAI (BAIAAAAA) — Liderança em Activos, Cartões & Rendibilidade sobre Capitais Próprios",
        "title_en": "BAI (BAIAAAAA) — Asset Leadership, Cards & High Return on Equity",
        "title_fr": "BAI (BAIAAAAA) — Leadership en Actifs, Cartes & Rendement des Fonds Propres",
        "summary_pt": "O BAI mantém ROE acima de 26% suportado por comissões transaccionais e carteira soberana, com caixa líquida confortável face aos mínimos do BNA e desconto em EV/EBITDA face a pares regionais.",
        "summary_en": "BAI sustains ROE above 26% backed by transactional fee growth and sovereign yield carry, maintaining ample liquidity buffers over BNA minimums.",
        "summary_fr": "BAI maintient un ROE supérieur à 26 % porté par les commissions et le portage souverain, avec un matelas de liquidité confortable.",
        "catalysts": [
            "Expansão da base digital BAI Directo e receitas de comissões não-financeiras",
            "Benefício fiscal IAC 10% (Lei n.º 14/25) sobre dividendos em bolsa BODIVA",
            "Consolidação de BAI Europa e NOSSA Seguros no resultado líquido",
        ],
    },
    {
        "id": "res-bodiva-equity-bfa",
        "category": "equity_research",
        "exchange_code": "BODIVA",
        "ticker": "BFAAAAAA",
        "country": "AO",
        "published_date": "2026-12-12",
        "rating": "COMPRA / QUALITY",
        "target_price_native": 116000.0,
        "currency": "AOA",
        "source": "ViabilizA+ Research & Prospecto MBA BODIVA",
        "title_pt": "BFA (BFAAAAAA) — Dividend Yield Superior a 10% & Eficiência Operacional",
        "title_en": "BFA (BFAAAAAA) — 10%+ Dividend Yield & Cost-to-Income Leadership",
        "title_fr": "BFA (BFAAAAAA) — Rendement Dividende > 10% & Efficience Opérationnelle",
        "summary_pt": "Com rácio cost-to-income líder de mercado e ROE ~30,4%, o BFA posiciona-se como activo core de rendimento para carteiras institucionais com baixa alavancagem e histórico consistente de dividendos.",
        "summary_en": "With industry-leading cost-to-income efficiency and ~30.4% ROE, BFA serves as a core dividend compounder for institutional AOA portfolios.",
        "summary_fr": "Avec un coefficient d'exploitation leader et ~30,4 % de ROE, BFA constitue un actif cœur générateur de dividendes.",
        "catalysts": [
            "Payout consistente com retenção reduzida de IAC a 10% para residentes",
            "Forte captação de depósitos corporativos no sector petrolífero e logístico",
            "Potencial valorização por maior liquidez secundária no MBA BODIVA",
        ],
    },
    {
        "id": "res-bodiva-equity-ensa",
        "category": "equity_research",
        "exchange_code": "BODIVA",
        "ticker": "ENSAAAAA",
        "country": "AO",
        "published_date": "2026-12-08",
        "rating": "NEUTRAL+ / INCOME",
        "target_price_native": 28400.0,
        "currency": "AOA",
        "source": "ViabilizA+ Insurance Desk & IGAPE PROPRIV",
        "title_pt": "ENSA Seguros (ENSAAAAA) — Crescimento em Ramos Saúde/Petro & Desconto P/BV",
        "title_en": "ENSA Insurance (ENSAAAAA) — Health/Energy Underwriting & Valuation Discount",
        "title_fr": "ENSA Assurance (ENSAAAAA) — Croissance Santé/Énergie & Décote P/BV",
        "summary_pt": "Líder segurador angolano com reservas técnicas indexadas a OT-NR/OT-ME e forte recuperação de margem financeira após ajustamento de sinistralidade nos contratos corporativos.",
        "summary_en": "Angola's leading insurer with technical reserves anchored in sovereign OT-NR/OT-ME yields and improving combined ratio.",
        "summary_fr": "Premier assureur angolais doté de réserves adossées aux obligations souveraines et d'un ratio combiné en amélioration.",
        "catalysts": [
            "Crescimento de prémios no ramo saúde e seguros industriais (Corredor do Lobito)",
            "Gestão activa de reservas em títulos indexados ao USD reduzindo risco cambial",
            "Re-rating pós-privatização gradual via BODIVA",
        ],
    },
    {
        "id": "res-bodiva-equity-bcga",
        "category": "equity_research",
        "exchange_code": "BODIVA",
        "ticker": "BCGAAAAA",
        "country": "AO",
        "published_date": "2026-12-05",
        "rating": "COMPRA / VALUE",
        "target_price_native": 23800.0,
        "currency": "AOA",
        "source": "ViabilizA+ Equity Research & CEVAMA",
        "title_pt": "BCGA (BCGAAAAA) — Múltiplo P/E de 7,6x com Elevado Carry de Tesouraria",
        "title_en": "BCGA (BCGAAAAA) — Deep Value 7.6x P/E with Treasury Carry Support",
        "title_fr": "BCGA (BCGAAAAA) — Valeur Décotée à 7,6x P/E et Portage de Trésorerie",
        "summary_pt": "Negociando abaixo de 2x valor contabilístico com ROE ~25,9% e margem EBITDA sólida, o BCGA oferece entrada descontada no sector bancário angolano.",
        "summary_en": "Trading below 2.0x P/BV with ~25.9% ROE, BCGA offers an attractive valuation entry among BODIVA-listed banks.",
        "summary_fr": "Cotée sous 2,0x P/BV avec ~25,9 % de ROE, BCGA offre un point d'entrée attractif sur BODIVA.",
        "catalysts": [
            "Financiamento ao comércio externo e garantias bancárias em divisas",
            "Alívio gradual na carteira de títulos soberanos com normalização da inflação",
        ],
    },
    {
        "id": "res-macro-bna-otnr",
        "category": "fixed_income_macro",
        "exchange_code": "BODIVA",
        "ticker": "AO-OTNR-4Y",
        "country": "AO",
        "published_date": "2026-12-14",
        "rating": "ATRATIVO / REAL YIELD",
        "target_price_native": 100.0,
        "currency": "AOA",
        "source": "BNA / MINFIN · Nota Curva de Rendimentos Nelson-Siegel",
        "title_pt": "Nota de Política Monetária BNA & Estratégia na Curva OT-NR vs OT-ME (Lei n.º 14/25)",
        "title_en": "BNA Monetary Policy & Sovereign Curve Strategy: OT-NR vs OT-ME (Law 14/25)",
        "title_fr": "Politique Monétaire BNA & Stratégie Courbe Souveraine OT-NR vs OT-ME",
        "summary_pt": "Com a taxa BNA e LUIBOR a ancorarem o tramo curto, a diferença entre OT-NR 4Y (~17,6%) e a taxa de inflação cria juro real positivo após IAC reduzido de 10% para maturidades >= 3 anos.",
        "summary_en": "Positive real yields on >=3Y OT-NR instruments benefit from the reduced 10% IAC tax regime under Law 14/25 compared to standard 15%.",
        "summary_fr": "Les rendements réels sur OT-NR >= 3 ans bénéficient du taux réduit IAC de 10 % selon la Loi 14/25.",
        "catalysts": [
            "Redução de IAC de 15% para 10% em Obrigações do Tesouro >= 3 anos",
            "Arbitragem entre OT-ME (indexada USD) e OT-NR como escudo cambial em stress AOA",
            "Aumento da liquidez no segmento secundário BODIVA via criadores de mercado",
        ],
    },
    {
        "id": "res-factbook-sadc-jse",
        "category": "factbook_sadc",
        "exchange_code": "JSE",
        "ticker": "NPN.JO",
        "country": "ZA",
        "published_date": "2026-12-11",
        "rating": "DIVERSIFICAÇÃO SADC",
        "target_price_native": 4450.0,
        "currency": "ZAR",
        "source": "ViabilizA+ Pan-African Factbook (JSE / NSE / ZSE / EGX)",
        "title_pt": "Diversificação Pan-Africana: JSE & Corredores Industriais vs Concentração Local",
        "title_en": "Pan-African Diversification: JSE & Industrial Corridors vs Domestic Concentration",
        "title_fr": "Diversification Panafricaine : JSE & Corridors Industriels vs Concentration Locale",
        "summary_pt": "A combinação de 10%–20% em acções líquidas da JSE (ex.: Naspers, Standard Bank Group, MTN) reduz a volatilidade em USD de carteiras centradas na BODIVA e melhora os dias médios de saída.",
        "summary_en": "Allocating 10–20% to liquid JSE equities meaningfully lowers USD portfolio drawdown and tightens liquidation horizon.",
        "summary_fr": "Allouer 10 à 20 % aux actions liquides du JSE réduit le drawdown en USD et raccourcit le délai de sortie.",
        "catalysts": [
            "Descorrelação parcial face ao ciclo petrolífero e cambial angolano",
            "Exposição a tecnologia, telecomunicações e mineração verde na SADC",
            "Integração com estudos de viabilidade CAPEX/DCF do Corredor do Lobito",
        ],
    },
]


def get_institutional_research_briefs(
    *,
    category: str | None = None,
    exchange_code: str | None = None,
    ticker: str | None = None,
    query: str | None = None,
) -> dict[str, Any]:
    """Filtra biblioteca de Research, Notas Macro e Factbooks BODIVA/SADC."""
    cat = (category or "").strip().lower()
    ex = (exchange_code or "").strip().upper()
    tk = (ticker or "").strip().upper()
    q = (query or "").strip().lower()

    filtered = []
    for item in _RESEARCH_LIBRARY:
        if cat and cat != "all" and item["category"] != cat:
            continue
        if ex and ex != "ALL" and item["exchange_code"] != ex:
            continue
        if tk and item["ticker"] != tk:
            continue
        if q:
            hay = " ".join(
                [
                    item["ticker"],
                    item["title_pt"],
                    item["title_en"],
                    item["title_fr"],
                    item["summary_pt"],
                    item["summary_en"],
                    item["source"],
                ]
            ).lower()
            if q not in hay:
                continue
        filtered.append(item)

    return {
        "total": len(filtered),
        "categories": [
            {"id": "all", "label_pt": "Todos", "label_en": "All", "label_fr": "Tous"},
            {"id": "equity_research", "label_pt": "Equity Research", "label_en": "Equity Research", "label_fr": "Recherche Actions"},
            {"id": "fixed_income_macro", "label_pt": "Renda Fixa & BNA", "label_en": "Fixed Income & Macro", "label_fr": "Obligations & Macro"},
            {"id": "factbook_sadc", "label_pt": "Factbooks & SADC", "label_en": "Factbooks & SADC", "label_fr": "Factbooks & SADC"},
        ],
        "items": filtered,
    }
