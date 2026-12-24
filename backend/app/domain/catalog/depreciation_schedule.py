"""Tabela Legal de Reintegrações e Amortizações (Angola Decreto Presidencial n.º 207/15 + Perfis SADC).

Fornece o catálogo fiscal oficial por classe de activo imobilizado, inferência
automática para itens de CAPEX e cálculo ponderado ano-a-ano em regime SSoT.
"""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue

# Base legal principal: Decreto Presidencial n.º 207/15 (Angola) e equivalentes fiscais SADC
LEGAL_ASSET_CLASSES: list[dict[str, Any]] = [
    {
        "code": "land",
        "label_pt": "Terrenos, Solos e Recursos Naturais",
        "label_en": "Land & Natural Resource Sites",
        "label_fr": "Terrains, Sols & Ressources Naturelles",
        "rate_pct": 0.0,
        "useful_life_years": 0,
        "depreciable": False,
        "pgc_account": "11.1",
        "legal_note_pt": "Não amortizável (Art. 5.º DP 207/15 / IAS 16)",
        "legal_note_en": "Non-depreciable asset (DP 207/15 / IAS 16)",
        "legal_note_fr": "Actif non amortissable (Art. 5 DP 207/15 / IAS 16)",
    },
    {
        "code": "buildings_commercial",
        "label_pt": "Edifícios Comerciais, Escritórios & Habitação",
        "label_en": "Commercial, Office & Residential Buildings",
        "label_fr": "Bâtiments Commerciaux, Bureaux & Logements",
        "rate_pct": 2.0,
        "useful_life_years": 50,
        "depreciable": True,
        "pgc_account": "11.2.1",
        "legal_note_pt": "Taxa anual de 2% (50 anos — Anexo DP 207/15)",
        "legal_note_en": "2.0% annual straight-line (50 yrs — Statutory Table)",
        "legal_note_fr": "Taux annuel de 2,0% (50 ans — Tableau Légal)",
    },
    {
        "code": "buildings_industrial",
        "label_pt": "Edifícios Industriais, Armazéns & Agrícolas",
        "label_en": "Industrial Buildings, Warehouses & Agro-Structures",
        "label_fr": "Bâtiments Industriels, Entrepôts & Agricoles",
        "rate_pct": 4.0,
        "useful_life_years": 25,
        "depreciable": True,
        "pgc_account": "11.2.2",
        "legal_note_pt": "Taxa anual de 4% (25 anos — Anexo DP 207/15)",
        "legal_note_en": "4.0% annual straight-line (25 yrs — Statutory Table)",
        "legal_note_fr": "Taux annuel de 4,0% (25 ans — Tableau Légal)",
    },
    {
        "code": "heavy_infrastructure",
        "label_pt": "Obras Civis, Redes, Energia, Estradas & Regadio",
        "label_en": "Civil Works, Power/Water Networks & Roads",
        "label_fr": "Génie Civil, Réseaux, Énergie, Routes & Irrigation",
        "rate_pct": 5.0,
        "useful_life_years": 20,
        "depreciable": True,
        "pgc_account": "11.2.5",
        "legal_note_pt": "Taxa anual de 5% (20 anos — Infraestruturas Permanentes)",
        "legal_note_en": "5.0% annual straight-line (20 yrs — Heavy Infrastructure)",
        "legal_note_fr": "Taux annuel de 5,0% (20 ans — Infrastructures Lourdes)",
    },
    {
        "code": "machinery_industrial",
        "label_pt": "Máquinas, Aparelhos & Instalações Industriais",
        "label_en": "Industrial Machinery & Manufacturing Plant",
        "label_fr": "Machines, Appareils & Installations Industrielles",
        "rate_pct": 12.5,
        "useful_life_years": 8,
        "depreciable": True,
        "pgc_account": "11.3.1",
        "legal_note_pt": "Taxa anual de 12,5% (8 anos — Grupo I Máquinas DP 207/15)",
        "legal_note_en": "12.5% annual straight-line (8 yrs — Industrial Plant)",
        "legal_note_fr": "Taux annuel de 12,5% (8 ans — Équipements Industriels)",
    },
    {
        "code": "equipment_general",
        "label_pt": "Equipamentos Operacionais, Frio, Geradores & Clínicos",
        "label_en": "Operating Equipment, Cold-Chain & Generators",
        "label_fr": "Équipements Opérationnels, Froid, Groupes & Cliniques",
        "rate_pct": 20.0,
        "useful_life_years": 5,
        "depreciable": True,
        "pgc_account": "11.3.4",
        "legal_note_pt": "Taxa anual de 20% (5 anos — Equipamento Diverso DP 207/15)",
        "legal_note_en": "20.0% annual straight-line (5 yrs — General Equipment)",
        "legal_note_fr": "Taux annuel de 20,0% (5 ans — Équipements Généraux)",
    },
    {
        "code": "vehicles_heavy",
        "label_pt": "Viaturas Pesadas, Camiões, Tractores & Máquinas de Obra",
        "label_en": "Heavy Vehicles, Trucks, Tractors & Earthmoving",
        "label_fr": "Véhicules Lourds, Camions, Tracteurs & Engins",
        "rate_pct": 20.0,
        "useful_life_years": 5,
        "depreciable": True,
        "pgc_account": "11.4.1",
        "legal_note_pt": "Taxa anual de 20% (5 anos — Transporte de Carga DP 207/15)",
        "legal_note_en": "20.0% annual straight-line (5 yrs — Heavy Transport)",
        "legal_note_fr": "Taux annuel de 20,0% (5 ans — Transport Lourd)",
    },
    {
        "code": "vehicles_light",
        "label_pt": "Viaturas Ligeiras de Serviço & Passageiros",
        "label_en": "Light Commercial & Passenger Vehicles",
        "label_fr": "Véhicules Utilitaires Légers & de Tourisme",
        "rate_pct": 25.0,
        "useful_life_years": 4,
        "depreciable": True,
        "pgc_account": "11.4.2",
        "legal_note_pt": "Taxa anual de 25% (4 anos — Viaturas Ligeiras DP 207/15)",
        "legal_note_en": "25.0% annual straight-line (4 yrs — Light Vehicles)",
        "legal_note_fr": "Taux annuel de 25,0% (4 ans — Véhicules Légers)",
    },
    {
        "code": "furniture",
        "label_pt": "Mobiliário & Equipamento Administrativo",
        "label_en": "Office Furniture & Administrative Fixtures",
        "label_fr": "Mobilier & Équipement Administratif",
        "rate_pct": 10.0,
        "useful_life_years": 10,
        "depreciable": True,
        "pgc_account": "11.5.1",
        "legal_note_pt": "Taxa anual de 10% (10 anos — Mobiliário DP 207/15)",
        "legal_note_en": "10.0% annual straight-line (10 yrs — Furniture & Fixtures)",
        "legal_note_fr": "Taux annuel de 10,0% (10 ans — Mobilier & Agencements)",
    },
    {
        "code": "it_software",
        "label_pt": "Equipamento Informático, POS, Telecom & Software",
        "label_en": "IT Hardware, POS, Telecom & Software",
        "label_fr": "Matériel Informatique, TPV, Télécoms & Logiciels",
        "rate_pct": 33.33,
        "useful_life_years": 3,
        "depreciable": True,
        "pgc_account": "11.5.3 / 12.2",
        "legal_note_pt": "Taxa anual de 33,33% (3 anos — Informática & Software DP 207/15)",
        "legal_note_en": "33.33% annual straight-line (3 yrs — IT & Software)",
        "legal_note_fr": "Taux annuel de 33,33% (3 ans — Informatique & Logiciels)",
    },
    {
        "code": "intangibles",
        "label_pt": "Despesas de Instalação, Licenças & Activos Intangíveis",
        "label_en": "Pre-Operating Costs, Licenses & Intangibles",
        "label_fr": "Frais d'Établissement, Licences & Actifs Incorporels",
        "rate_pct": 20.0,
        "useful_life_years": 5,
        "depreciable": True,
        "pgc_account": "12.1",
        "legal_note_pt": "Taxa anual de 20% (5 anos — Activos Intangíveis DP 207/15)",
        "legal_note_en": "20.0% annual straight-line (5 yrs — Intangibles & Licenses)",
        "legal_note_fr": "Taux annuel de 20,0% (5 ans — Incorporels & Licences)",
    },
]

_ASSET_CLASS_MAP: dict[str, dict[str, Any]] = {c["code"]: c for c in LEGAL_ASSET_CLASSES}

_COUNTRY_DEP_REGIME: dict[str, dict[str, str]] = {
    "AO": {
        "statute_pt": "Decreto Presidencial n.º 207/15 (Regime Jurídico das Reintegrações e Amortizações — AGT)",
        "statute_en": "Presidential Decree No. 207/15 (Angola Statutory Depreciation & Amortization Regime — AGT)",
        "statute_fr": "Décret Présidentiel n° 207/15 (Régime Légal des Amortissements — AGT Angola)",
    },
    "MZ": {
        "statute_pt": "Decreto n.º 72/2013 (Regime das Amortizações do IRPC/IRPS — Autoridade Tributária MZ)",
        "statute_en": "Decree No. 72/2013 (Mozambique Corporate Tax Depreciation Schedule — AT)",
        "statute_fr": "Décret n° 72/2013 (Régime des Amortissements IRPC/IRPS — AT Mozambique)",
    },
    "ZA": {
        "statute_pt": "Income Tax Act No. 58 of 1962 (SARS Section 11(e), 12C & 13 — Wear & Tear Allowances)",
        "statute_en": "Income Tax Act No. 58 of 1962 (SARS Section 11(e), 12C & 13 Allowances)",
        "statute_fr": "Income Tax Act n° 58 de 1962 (SARS Sec. 11(e), 12C & 13 — Dotations fiscales)",
    },
    "NA": {
        "statute_pt": "Income Tax Act 24 of 1981 (NamRA Section 17 — Capital & Wear-and-Tear Allowances)",
        "statute_en": "Income Tax Act 24 of 1981 (NamRA Section 17 — Capital & Wear-and-Tear Allowances)",
        "statute_fr": "Income Tax Act 24 de 1981 (NamRA Sec. 17 — Dotations aux amortissements)",
    },
    "BW": {
        "statute_pt": "Income Tax Act (Cap. 52:01), Section 41 (BURS — Annual & Initial Allowances)",
        "statute_en": "Income Tax Act (Cap. 52:01), Section 41 (BURS — Annual & Initial Allowances)",
        "statute_fr": "Income Tax Act (Cap. 52:01), Sec. 41 (BURS — Dotations annuelles et initiales)",
    },
    "ZM": {
        "statute_pt": "Income Tax Act (Cap. 323), Section 33 & Fifth Schedule (ZRA — Capital & Wear-and-Tear)",
        "statute_en": "Income Tax Act (Cap. 323), Section 33 & Fifth Schedule (ZRA — Capital Allowances)",
        "statute_fr": "Income Tax Act (Cap. 323), Sec. 33 & 5e Annexe (ZRA — Dotations fiscales)",
    },
    "TZ": {
        "statute_pt": "Income Tax Act (Cap. 332, R.E. 2023), Section 17 & Third Schedule (TRA — Asset Pools)",
        "statute_en": "Income Tax Act (Cap. 332, R.E. 2023), Section 17 & Third Schedule (TRA — Asset Pools)",
        "statute_fr": "Income Tax Act (Cap. 332, R.E. 2023), Sec. 17 & 3e Annexe (TRA — Amortissements)",
    },
    "NG": {
        "statute_pt": "Companies Income Tax Act (CITA), Second Schedule (FIRS — Qualifying Capital Expenditure)",
        "statute_en": "Companies Income Tax Act (CITA), Second Schedule (FIRS — Capital Allowances)",
        "statute_fr": "Companies Income Tax Act (CITA), 2e Annexe (FIRS — Dotations sur immobilisations)",
    },
    "KE": {
        "statute_pt": "Income Tax Act (Cap. 470), Second Schedule (KRA — Investment Allowances)",
        "statute_en": "Income Tax Act (Cap. 470), Second Schedule (KRA — Investment Allowances)",
        "statute_fr": "Income Tax Act (Cap. 470), 2e Annexe (KRA — Déductions d'investissement)",
    },
    "GH": {
        "statute_pt": "Income Tax Act, 2015 (Act 896), Section 14 & Third Schedule (GRA — Capital Allowances)",
        "statute_en": "Income Tax Act, 2015 (Act 896), Section 14 & Third Schedule (GRA — Capital Allowances)",
        "statute_fr": "Income Tax Act, 2015 (Act 896), Sec. 14 & 3e Annexe (GRA — Dotations fiscales)",
    },
}

_ALIASES = {
    "AO": "AO",
    "ANGOLA": "AO",
    "MZ": "MZ",
    "MOCAMBIQUE": "MZ",
    "MOÇAMBIQUE": "MZ",
    "MOZAMBIQUE": "MZ",
    "ZA": "ZA",
    "AFRICA DO SUL": "ZA",
    "ÁFRICA DO SUL": "ZA",
    "SOUTH AFRICA": "ZA",
    "NA": "NA",
    "NAMIBIA": "NA",
    "NAMÍBIA": "NA",
    "BW": "BW",
    "BOTSWANA": "BW",
    "ZM": "ZM",
    "ZAMBIA": "ZM",
    "ZÂMBIA": "ZM",
    "TZ": "TZ",
    "TANZANIA": "TZ",
    "TANZÂNIA": "TZ",
    "NG": "NG",
    "NIGERIA": "NG",
    "NIGÉRIA": "NG",
    "KE": "KE",
    "KENYA": "KE",
    "QUÉNIA": "KE",
    "QUENIA": "KE",
    "GH": "GH",
    "GHANA": "GH",
    "GANA": "GH",
}


def get_country_depreciation_regime(country_code: str | None, language: str = "pt") -> dict[str, str]:
    raw = (country_code or "AO").strip().upper()
    code = _ALIASES.get(raw, raw)
    lang = normalize_report_lang(language)
    entry = _COUNTRY_DEP_REGIME.get(code)
    if entry:
        return {
            "country": code,
            "statute": trilingue(lang, entry["statute_pt"], entry["statute_en"], entry["statute_fr"]),
            "statute_pt": entry["statute_pt"],
            "statute_en": entry["statute_en"],
            "statute_fr": entry["statute_fr"],
        }
    s_pt = f"IAS 16 / IFRS Activos Tangíveis & Regime Fiscal Nacional ({code})"
    s_en = f"IAS 16 / IFRS Property, Plant & Equipment & {code} National Tax Allowances"
    s_fr = f"IAS 16 / IFRS Immobilisations Corporelles & Régime Fiscal National ({code})"
    return {
        "country": code,
        "statute": trilingue(lang, s_pt, s_en, s_fr),
        "statute_pt": s_pt,
        "statute_en": s_en,
        "statute_fr": s_fr,
    }


def _accelerated_weights(
    country_code: str,
    class_code: str,
    default_life: int,
    *,
    solar_ratio: float = 0.0,
) -> tuple[list[float] | None, str | None, str | None, str | None]:
    """Retorna pesos anuais estatutários (somando 1.0) para regimes SADC com depreciação acelerada."""
    if country_code == "ZA":
        if class_code == "machinery_industrial":
            if solar_ratio >= 0.999:
                return (
                    [1.0],
                    "100% Ano 1 (SARS Sec. 12B Energia Renovável/Solar)",
                    "100% Year 1 (SARS Sec. 12B Renewable/Solar)",
                    "100% Année 1 (SARS Sec. 12B Énergie Renouvelable/Solaire)",
                )
            if solar_ratio > 0.0:
                std_w = [0.40, 0.20, 0.20, 0.20]
                mix = [
                    round(solar_ratio * 1.0 + (1.0 - solar_ratio) * std_w[0], 6),
                    round((1.0 - solar_ratio) * std_w[1], 6),
                    round((1.0 - solar_ratio) * std_w[2], 6),
                    round((1.0 - solar_ratio) * std_w[3], 6),
                ]
                return (
                    mix,
                    "Mix SARS Sec. 12B (100% Solar) + Sec. 12C (40/20/20/20 Maquinaria)",
                    "Blend SARS Sec. 12B (100% Solar) + Sec. 12C (40/20/20/20 Machinery)",
                    "Mix SARS Sec. 12B (100% Solaire) + Sec. 12C (40/20/20/20 Machines)",
                )
            return (
                [0.40, 0.20, 0.20, 0.20],
                "40% Ano 1, 20% Anos 2–4 (SARS Sec. 12C)",
                "40% Year 1, 20% Years 2–4 (SARS Sec. 12C)",
                "40% Année 1, 20% Années 2–4 (SARS Sec. 12C)",
            )
        if class_code == "equipment_general":
            return (
                [0.40, 0.20, 0.20, 0.20],
                "40% Ano 1, 20% Anos 2–4 (SARS Sec. 12C)",
                "40% Year 1, 20% Years 2–4 (SARS Sec. 12C)",
                "40% Année 1, 20% Années 2–4 (SARS Sec. 12C)",
            )
        if class_code in ("buildings_industrial", "buildings_commercial"):
            return (
                [0.05] * 20,
                "5% ao ano — 20 anos (SARS Sec. 13 / Sec. 13quin)",
                "5% p.a. — 20 yrs (SARS Sec. 13 / Sec. 13quin)",
                "5% par an — 20 ans (SARS Sec. 13 / Sec. 13quin)",
            )
    elif country_code == "NA":
        if class_code in ("machinery_industrial", "equipment_general", "vehicles_heavy", "vehicles_light", "it_software"):
            return (
                [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0],
                "33,33% ao ano — 3 anos (NamRA Sec. 17)",
                "33.33% p.a. — 3 yrs (NamRA Sec. 17)",
                "33,33% par an — 3 ans (NamRA Sec. 17)",
            )
    elif country_code == "MZ":
        if class_code == "machinery_industrial":
            return (
                [0.20] * 5,
                "20% ao ano — 5 anos (Dec. 72/2013 AT)",
                "20% p.a. — 5 yrs (Decree 72/2013 AT)",
                "20% par an — 5 ans (Décret 72/2013 AT)",
            )
        if class_code == "it_software":
            return (
                [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0],
                "33,33% ao ano — 3 anos (Dec. 72/2013 AT)",
                "33.33% p.a. — 3 yrs (Decree 72/2013 AT)",
                "33,33% par an — 3 ans (Décret 72/2013 AT)",
            )
    elif country_code == "ZM":
        if class_code == "buildings_commercial":
            return (
                [0.02] * 50,
                "2% ao ano — 50 anos (ZRA Cap. 323, 5th Schedule)",
                "2% p.a. — 50 yrs (ZRA Cap. 323, Fifth Schedule)",
                "2% par an — 50 ans (ZRA Cap. 323, 5e Annexe)",
            )
        if class_code == "buildings_industrial":
            return (
                [0.05] * 20,
                "5% ao ano — 20 anos (ZRA Cap. 323, 5th Schedule)",
                "5% p.a. — 20 yrs (ZRA Cap. 323, Fifth Schedule)",
                "5% par an — 20 ans (ZRA Cap. 323, 5e Annexe)",
            )
        if class_code in ("machinery_industrial", "equipment_general", "vehicles_heavy", "vehicles_light", "furniture", "it_software"):
            return (
                [0.25] * 4,
                "25% ao ano — 4 anos (ZRA Cap. 323, 5th Schedule)",
                "25% p.a. — 4 yrs (ZRA Cap. 323, Fifth Schedule)",
                "25% par an — 4 ans (ZRA Cap. 323, 5e Annexe)",
            )
    elif country_code == "BW":
        if class_code == "buildings_commercial":
            return (
                [0.025] * 40,
                "2,5% ao ano — 40 anos (BURS Cap. 52:01 Sec. 41)",
                "2.5% p.a. — 40 yrs (BURS Cap. 52:01 Sec. 41)",
                "2,5% par an — 40 ans (BURS Cap. 52:01 Sec. 41)",
            )
    return (None, None, None, None)


def _country_legal_note(c_spec: dict[str, Any], country_code: str) -> tuple[str, str, str]:
    """Parametriza nota legal da classe de ativo por regime país (evita 'DP 207/15' fora de Angola)."""
    note_pt = c_spec["legal_note_pt"]
    note_en = c_spec["legal_note_en"]
    note_fr = c_spec["legal_note_fr"]
    if country_code != "AO":
        tag_pt = "Regime Fiscal Local / IAS 16" if country_code != "MZ" else "Dec. 72/2013"
        tag_en = "Local Tax Table / IAS 16"
        tag_fr = "Tableau Fiscal Local / IAS 16"
        if country_code == "MZ":
            tag_en = "Decree 72/2013 (AT)"
            tag_fr = "Décret 72/2013 (AT)"
        elif country_code == "ZA":
            tag_pt = "SARS Sec. 11(e)/12C"
            tag_en = "SARS Sec. 11(e)/12C"
            tag_fr = "SARS Sec. 11(e)/12C"
        elif country_code == "NA":
            tag_pt = "NamRA Sec. 17"
            tag_en = "NamRA Sec. 17"
            tag_fr = "NamRA Sec. 17"
        elif country_code == "BW":
            tag_pt = tag_en = tag_fr = "BURS Cap. 52:01 Sec. 41"
        elif country_code == "ZM":
            tag_pt = tag_en = tag_fr = "ZRA Cap. 323 5th Sch."
        elif country_code == "TZ":
            tag_pt = tag_en = tag_fr = "TRA Cap. 332 3rd Sch."
        elif country_code == "NG":
            tag_pt = tag_en = tag_fr = "CITA 2nd Sch. (FIRS)"
        elif country_code == "KE":
            tag_pt = tag_en = tag_fr = "KRA Cap. 470 2nd Sch."
        elif country_code == "GH":
            tag_pt = tag_en = tag_fr = "GRA Act 896 3rd Sch."
        note_pt = note_pt.replace("Art. 5.º DP 207/15 / IAS 16", tag_pt).replace("DP 207/15", tag_pt)
        note_en = note_en.replace("DP 207/15 / IAS 16", tag_en).replace("Statutory Table", tag_en)
        note_fr = note_fr.replace("Art. 5 DP 207/15 / IAS 16", tag_fr).replace("Tableau Légal", tag_fr)
    return note_pt, note_en, note_fr


def list_legal_asset_classes(language: str = "pt", country: str | None = "AO") -> list[dict[str, Any]]:
    lang = normalize_report_lang(language)
    c_code = _ALIASES.get((country or "AO").strip().upper(), (country or "AO").strip().upper())
    out: list[dict[str, Any]] = []
    for c in LEGAL_ASSET_CLASSES:
        note_pt, note_en, note_fr = _country_legal_note(c, c_code)
        out.append({
            "code": c["code"],
            "label_pt": c["label_pt"],
            "label_en": c["label_en"],
            "label_fr": c["label_fr"],
            "label": trilingue(lang, c["label_pt"], c["label_en"], c["label_fr"]),
            "rate_pct": c["rate_pct"],
            "useful_life_years": c["useful_life_years"],
            "depreciable": c["depreciable"],
            "pgc_account": c["pgc_account"] if c_code == "AO" else f"IAS 16 ({c['pgc_account']})",
            "legal_note": trilingue(lang, note_pt, note_en, note_fr),
            "legal_note_pt": note_pt,
            "legal_note_en": note_en,
            "legal_note_fr": note_fr,
        })
    return out


def resolve_asset_class(code: str | None) -> dict[str, Any]:
    if code and code.strip() in _ASSET_CLASS_MAP:
        return _ASSET_CLASS_MAP[code.strip()]
    return _ASSET_CLASS_MAP["equipment_general"]


def infer_asset_class(category: str | None, description: str | None) -> str:
    """Infere a classe legal do activo a partir da categoria e descrição CAPEX."""
    text = f"{category or ''} {description or ''}".lower()
    if any(k in text for k in ("terreno", "lote", "solo", "parcela", "land", "plot")):
        return "land"
    # Energia / Solar ANTES de IT/Software para que 'Sistema Solar' nunca caia em IT (3 anos)
    if any(k in text for k in ("solar", "fotovolta", "inversor", "bateria", "energia", "gerador", "wind", "pv ")):
        return "machinery_industrial"
    if any(k in text for k in ("armazém", "armazem", "nave", "fábrica", "fabrica", "galpão", "silo", "estufa", "warehouse", "industrial building", "plant")):
        return "buildings_industrial"
    if any(k in text for k in ("escritório", "edifício", "edificio", "hotel", "clínica", "escola", "building", "loja")):
        return "buildings_commercial"
    if any(k in text for k in ("obra civil", "terraplan", "estrada", "ponte", "rede eléctrica", "rega", "pivô", "subestação", "cais", "infraestrutura", "civil", "infrastructure")):
        return "heavy_infrastructure"
    if any(k in text for k in ("tractor", "trator", "camião", "camiao", "pesad", "empilhador", "escavadora", "forklift", "truck", "heavy")):
        return "vehicles_heavy"
    if any(k in text for k in ("viatura", "carro", "carrinha", "pickup", "frota", "automóvel", "vehicle", "fleet")):
        return "vehicles_light"
    if any(k in text for k in ("mobili", "secretária", "cadeira", "furniture", "office fixture")):
        return "furniture"
    if any(k in text for k in ("licença", "licenca", "alvará", "alvara", "estudo", "constitui", "intang", "marca", "eia", "licensing", "patent")):
        return "intangibles"
    if any(k in text for k in ("software", "erp", "pos ", "comput", "servidor", "informátic", "informatic", "it ", "telecom", "cloud")):
        return "it_software"
    if any(k in text for k in ("linha", "máquina", "maquina", "industrial", "turbina", "moagem", "machinery")):
        return "machinery_industrial"
    return "equipment_general"


def compute_legal_depreciation_schedule(
    cost_items: list[dict[str, Any]] | list[Any] | None,
    *,
    horizon_years: int = 5,
    construction_years: int = 0,
    salvage_value_pct: float = 10.0,
    fallback_capex: float = 0.0,
    fallback_depreciation_years: int = 5,
    country: str = "AO",
    exchange_rate: float = 1.0,
    language: str = "pt",
) -> dict[str, Any]:
    """Calcula o Mapa Legal de Reintegrações e Amortizações por classe de activo (DP 207/15 + SADC)."""
    lang = normalize_report_lang(language)
    horizon = max(1, int(horizon_years or 5))
    constr = max(0, min(max(0, horizon - 1), int(construction_years or 0)))
    salv_pct = max(0.0, float(salvage_value_pct or 0.0)) / 100.0
    fx = float(exchange_rate or 1.0)
    regime = get_country_depreciation_regime(country, language=language)

    capex_rows: list[dict[str, Any]] = []
    for raw in (cost_items or []):
        if isinstance(raw, dict):
            itype = str(raw.get("type") or raw.get("item_type") or "").lower()
            cat = str(raw.get("category") or "")
            desc = str(raw.get("description") or "")
            tot = float(raw.get("total") or raw.get("total_amount") or 0.0)
            meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
            explicit_cls = raw.get("asset_class") or meta.get("asset_class")
        else:
            itype = str(getattr(getattr(raw, "item_type", None), "value", getattr(raw, "item_type", ""))).lower()
            cat = str(getattr(raw, "category", "") or "")
            desc = str(getattr(raw, "description", "") or "")
            tot = float(getattr(raw, "total_amount", 0.0) or 0.0)
            meta = getattr(raw, "metadata", None) or {}
            explicit_cls = meta.get("asset_class") if isinstance(meta, dict) else None
        if itype == "capex" and tot > 0:
            cls_code = str(explicit_cls).strip() if (explicit_cls and str(explicit_cls).strip() in _ASSET_CLASS_MAP) else infer_asset_class(cat, desc)
            blob = f"{cat} {desc}".lower()
            is_solar = any(k in blob for k in ("solar", "fotovolta", "inversor", "pv ", "wind"))
            capex_rows.append({"asset_class": cls_code, "total": tot, "category": cat, "description": desc, "is_solar": is_solar})

    if not capex_rows and fallback_capex > 0:
        capex_rows.append({
            "asset_class": "machinery_industrial" if fallback_depreciation_years >= 8 else "equipment_general",
            "total": float(fallback_capex),
            "category": "CAPEX",
            "description": "Global CAPEX",
            "is_solar": False,
        })

    grouped: dict[str, float] = {}
    solar_grouped: dict[str, float] = {}
    items_count: dict[str, int] = {}
    for row in capex_rows:
        code = row["asset_class"]
        grouped[code] = grouped.get(code, 0.0) + row["total"]
        if row.get("is_solar"):
            solar_grouped[code] = solar_grouped.get(code, 0.0) + row["total"]
        items_count[code] = items_count.get(code, 0) + 1

    total_capex_base = round(sum(grouped.values()), 2)
    annual_series_base = [0.0 for _ in range(horizon + 1)]
    classes_out: list[dict[str, Any]] = []

    for c_spec in LEGAL_ASSET_CLASSES:
        code = c_spec["code"]
        gross_base = round(grouped.get(code, 0.0), 2)
        if gross_base <= 0:
            continue
        depreciable = bool(c_spec["depreciable"])
        life = int(c_spec["useful_life_years"])
        rate_pct = float(c_spec["rate_pct"])
        solar_ratio = (solar_grouped.get(code, 0.0) / gross_base) if gross_base > 0 else 0.0
        acc_weights, acc_note_pt, acc_note_en, acc_note_fr = (
            _accelerated_weights(regime["country"], code, life, solar_ratio=solar_ratio)
            if depreciable
            else (None, None, None, None)
        )
        if acc_weights:
            life = len(acc_weights)
            rate_pct = round(acc_weights[0] * 100.0, 2)

        if not depreciable or life <= 0:
            residual_base = gross_base
            dep_base = 0.0
            annual_dep_base = 0.0
            cumulative_horizon_base = 0.0
        elif acc_weights:
            residual_base = round(gross_base * salv_pct, 2)
            dep_base = max(0.0, round(gross_base - residual_base, 2))
            annual_dep_base = round(dep_base * acc_weights[0], 2)
            cum_c = 0.0
            for y in range(1, horizon + 1):
                if y <= constr:
                    continue
                op_y = y - constr
                if op_y < life:
                    d_y = round(min(dep_base * acc_weights[op_y - 1], max(0.0, dep_base - cum_c)), 2)
                elif op_y == life:
                    d_y = round(max(0.0, dep_base - cum_c), 2)
                else:
                    d_y = 0.0
                annual_series_base[y] = round(annual_series_base[y] + d_y, 2)
                cum_c = round(cum_c + d_y, 2)
            cumulative_horizon_base = cum_c
        else:
            residual_base = round(gross_base * salv_pct, 2)
            dep_base = max(0.0, round(gross_base - residual_base, 2))
            annual_dep_base = round(dep_base / life, 2)
            cum_c = 0.0
            for y in range(1, horizon + 1):
                if y <= constr:
                    continue
                op_y = y - constr
                if op_y < life:
                    d_y = round(min(annual_dep_base, max(0.0, dep_base - cum_c)), 2)
                elif op_y == life:
                    d_y = round(max(0.0, dep_base - cum_c), 2)
                else:
                    d_y = 0.0
                annual_series_base[y] = round(annual_series_base[y] + d_y, 2)
                cum_c = round(cum_c + d_y, 2)
            cumulative_horizon_base = cum_c

        share_pct = round((gross_base / total_capex_base * 100.0), 1) if total_capex_base > 0 else 0.0
        note_pt, note_en, note_fr = (
            (acc_note_pt, acc_note_en, acc_note_fr)
            if (acc_note_pt and acc_note_en and acc_note_fr)
            else _country_legal_note(c_spec, regime["country"])
        )
        classes_out.append({
            "code": code,
            "pgc_account": c_spec["pgc_account"] if regime["country"] == "AO" else f"IAS 16 ({c_spec['pgc_account']})",
            "label": trilingue(lang, c_spec["label_pt"], c_spec["label_en"], c_spec["label_fr"]),
            "label_pt": c_spec["label_pt"],
            "label_en": c_spec["label_en"],
            "label_fr": c_spec["label_fr"],
            "items_count": items_count.get(code, 0),
            "gross_value_base": gross_base,
            "gross_value": round(gross_base * fx, 2),
            "share_pct": share_pct,
            "depreciable": depreciable,
            "rate_pct": rate_pct,
            "useful_life_years": life,
            "residual_value_base": residual_base,
            "residual_value": round(residual_base * fx, 2),
            "depreciable_base_aoa": dep_base,
            "depreciable_base": round(dep_base * fx, 2),
            "annual_depreciation_base": annual_dep_base,
            "annual_depreciation": round(annual_dep_base * fx, 2),
            "cumulative_horizon_base": cumulative_horizon_base,
            "cumulative_horizon": round(cumulative_horizon_base * fx, 2),
            "net_book_value_end_base": round(gross_base - cumulative_horizon_base, 2),
            "net_book_value_end": round((gross_base - cumulative_horizon_base) * fx, 2),
            "legal_note": trilingue(lang, note_pt, note_en, note_fr),
            "legal_note_pt": note_pt,
            "legal_note_en": note_en,
            "legal_note_fr": note_fr,
        })

    total_depreciable_base = round(sum(c["depreciable_base_aoa"] for c in classes_out), 2)
    total_annual_base = round(sum(c["annual_depreciation_base"] for c in classes_out), 2)
    total_residual_base = round(sum(c["residual_value_base"] for c in classes_out), 2)
    effective_rate_pct = round((total_annual_base / total_capex_base * 100.0), 2) if total_capex_base > 0 else 0.0
    weighted_life_years = round((total_depreciable_base / total_annual_base), 1) if total_annual_base > 0 else float(fallback_depreciation_years)

    return {
        "country": regime["country"],
        "statute": regime["statute"],
        "statute_pt": regime["statute_pt"],
        "statute_en": regime["statute_en"],
        "statute_fr": regime["statute_fr"],
        "total_capex_base": total_capex_base,
        "total_capex": round(total_capex_base * fx, 2),
        "total_depreciable_base": total_depreciable_base,
        "total_depreciable": round(total_depreciable_base * fx, 2),
        "total_residual_base": total_residual_base,
        "total_residual": round(total_residual_base * fx, 2),
        "total_annual_depreciation_base": total_annual_base,
        "total_annual_depreciation": round(total_annual_base * fx, 2),
        "effective_annual_rate_pct": effective_rate_pct,
        "weighted_useful_life_years": weighted_life_years,
        "annual_series_base": annual_series_base,
        "annual_series": [round(v * fx, 2) for v in annual_series_base],
        "classes": classes_out,
    }
