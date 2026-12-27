"""Catálogo Normativo de Protecção de Dados dos 30 Países Africanos (Viabiliza+Africa)."""

from __future__ import annotations

from typing import Any

DATA_PROTECTION_30_COUNTRIES: list[dict[str, Any]] = [
    {"code": "AO", "country": "Angola", "law": "Lei n.º 22/11 (Lei da Protecção de Dados Pessoais)", "authority": "APD — Agência de Protecção de Dados", "dsar_days": 30, "cross_border": "Autorização / cláusulas contratuais APD"},
    {"code": "ZA", "country": "África do Sul", "law": "POPIA — Protection of Personal Information Act (Act 4 of 2013)", "authority": "Information Regulator (South Africa)", "dsar_days": 30, "cross_border": "Secção 72 POPIA (nível adequado / consentimento / contrato)"},
    {"code": "MZ", "country": "Moçambique", "law": "Lei das Transacções Electrónicas (Lei n.º 3/2017) & Quadro Constitucional Art. 71", "authority": "INTIC / Autoridade Sectorial", "dsar_days": 30, "cross_border": "Consentimento explícito e salvaguardas contratuais"},
    {"code": "NA", "country": "Namíbia", "law": "Data Protection Bill / Electronic Transactions Act 2019", "authority": "CRAN / Ministry of ICT", "dsar_days": 30, "cross_border": "Salvaguardas contratuais e encriptação"},
    {"code": "BW", "country": "Botswana", "law": "Data Protection Act 2018 (em vigor 2021)", "authority": "Information and Data Protection Commission", "dsar_days": 30, "cross_border": "Nível adequado ou cláusulas contratuais"},
    {"code": "ZM", "country": "Zâmbia", "law": "Data Protection Act No. 3 of 2021", "authority": "Office of the Data Protection Commissioner", "dsar_days": 30, "cross_border": "Autorização / consentimento e DPA"},
    {"code": "ZW", "country": "Zimbabwe", "law": "Cyber and Data Protection Act [Chapter 12:07] (2021)", "authority": "POTRAZ — Data Protection Authority", "dsar_days": 30, "cross_border": "Nível adequado ou consentimento expresso"},
    {"code": "TZ", "country": "Tanzânia", "law": "Personal Data Protection Act, 2022", "authority": "Personal Data Protection Commission (PDPC)", "dsar_days": 30, "cross_border": "Autorização PDPC / salvaguardas adequadas"},
    {"code": "CD", "country": "RD Congo", "law": "Ordonnance-Loi n.º 23/010 (Code du Numérique, 2023)", "authority": "Autorité de Protection des Données (APD-RDC)", "dsar_days": 30, "cross_border": "Cláusulas contratuais / consentimento"},
    {"code": "MG", "country": "Madagáscar", "law": "Loi n.º 2014-038 sur la protection des données personnelles", "authority": "CMIL — Commission Malagasy sur l'Informatique et les Libertés", "dsar_days": 30, "cross_border": "Nível adequado ou autorização CMIL"},
    {"code": "MW", "country": "Malawi", "law": "Data Protection Act, 2024", "authority": "MACRA — Data Protection Authority", "dsar_days": 30, "cross_border": "Salvaguardas adequadas / DPA"},
    {"code": "MU", "country": "Maurícias", "law": "Data Protection Act 2017 (alinhado RGPD)", "authority": "Data Protection Office (DPO Mauritius)", "dsar_days": 30, "cross_border": "Provas de salvaguardas adequadas (Secção 36)"},
    {"code": "SZ", "country": "Eswatini", "law": "Data Protection Act, 2022", "authority": "ESCCOM — Eswatini Communications Commission", "dsar_days": 30, "cross_border": "Nível adequado ou consentimento"},
    {"code": "LS", "country": "Lesotho", "law": "Data Protection Act No. 5 of 2011", "authority": "Data Protection Commission", "dsar_days": 30, "cross_border": "Consentimento ou cláusulas contratuais"},
    {"code": "SC", "country": "Seychelles", "law": "Data Protection Act, 2023", "authority": "Information Commission", "dsar_days": 30, "cross_border": "Salvaguardas adequadas / consentimento"},
    {"code": "KM", "country": "Comores", "law": "Loi relative à la protection des données / Convenção de Malabo", "authority": "ANRTIC / Autoridade Nacional", "dsar_days": 30, "cross_border": "Consentimento explícito e DPA"},
    {"code": "NG", "country": "Nigéria", "law": "Nigeria Data Protection Act (NDPA 2023)", "authority": "NDPC — Nigeria Data Protection Commission", "dsar_days": 30, "cross_border": "Decisão de adequação ou cláusulas contratuais NDPC"},
    {"code": "KE", "country": "Quénia", "law": "Data Protection Act, 2019", "authority": "ODPC — Office of the Data Protection Commissioner", "dsar_days": 21, "cross_border": "Prova de salvaguardas adequadas (Secção 48)"},
    {"code": "GH", "country": "Gana", "law": "Data Protection Act, 2012 (Act 843)", "authority": "Data Protection Commission (DPC Ghana)", "dsar_days": 30, "cross_border": "Consentimento ou contrato DPA"},
    {"code": "EG", "country": "Egipto", "law": "Personal Data Protection Law No. 151 of 2020", "authority": "Personal Data Protection Center", "dsar_days": 30, "cross_border": "Licença / nível adequado / consentimento"},
    {"code": "MA", "country": "Marrocos", "law": "Loi n.º 09-08 relative à la protection des personnes physiques", "authority": "CNDP — Commission Nationale", "dsar_days": 30, "cross_border": "Autorização CNDP / nível adequado"},
    {"code": "SN", "country": "Senegal", "law": "Loi n.º 2008-12 portant sur la protection des données", "authority": "CDP — Commission de Protection des Données", "dsar_days": 30, "cross_border": "Autorização CDP / salvaguardas"},
    {"code": "CI", "country": "Costa do Marfim", "law": "Loi n.º 2013-450 relative à la protection des données", "authority": "ARTCI — Autorité de Régulation", "dsar_days": 30, "cross_border": "Autorização ARTCI / nível adequado"},
    {"code": "UG", "country": "Uganda", "law": "Data Protection and Privacy Act, 2019", "authority": "PDPO — Personal Data Protection Office", "dsar_days": 30, "cross_border": "Nível adequado ou consentimento"},
    {"code": "RW", "country": "Ruanda", "law": "Law No. 058/2021 Relating to the Protection of Personal Data", "authority": "NCSA — Data Protection and Privacy Office", "dsar_days": 30, "cross_border": "Autorização / salvaguardas adequadas"},
    {"code": "ET", "country": "Etiópia", "law": "Personal Data Protection Proclamation No. 1321/2024", "authority": "Ethiopian Communications Authority (ECA)", "dsar_days": 30, "cross_border": "Nível adequado / consentimento"},
    {"code": "CM", "country": "Camarões", "law": "Loi n.º 2010/012 (Cybersécurité & Données) / Convenção de Malabo", "authority": "ANTIC", "dsar_days": 30, "cross_border": "Consentimento e encriptação TLS/AES-256"},
    {"code": "CV", "country": "Cabo Verde", "law": "Lei n.º 133/V/2001 (alterada pela Lei n.º 121/IX/2021)", "authority": "CNPD — Comissão Nacional de Protecção de Dados", "dsar_days": 30, "cross_border": "Nível adequado / autorização CNPD"},
    {"code": "ST", "country": "São Tomé e Príncipe", "law": "Lei n.º 03/2016 de Protecção de Dados Pessoais", "authority": "ANPDP", "dsar_days": 30, "cross_border": "Nível adequado ou cláusulas contratuais"},
    {"code": "TN", "country": "Tunísia", "law": "Loi Organique n.º 2004-63 portant sur la protection des données", "authority": "INPDP", "dsar_days": 30, "cross_border": "Autorização INPDP / consentimento"},
]


def get_country_data_protection(country_code: str) -> dict[str, Any]:
    cc = (country_code or "AO").strip().upper()
    for item in DATA_PROTECTION_30_COUNTRIES:
        if item["code"] == cc:
            return item
    return DATA_PROTECTION_30_COUNTRIES[0]
