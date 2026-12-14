"""Taxonomia Operacional Multissetorial (Primário, Secundário, Terciário & Quaternário).

Fornece:
  1. Catálogo declarativo de Fontes de Receita e Grupos/Sub-rubricas de OPEX para todos os 21 sectores;
  2. Regras regulatórias explícitas por sector/país (ex.: exclusão BNA Aviso n.º 4/25 em Fintech/Pagamentos);
  3. Construtor analítico SSoT (`build_operational_model_summary`) consumido por PDF, Excel, DOCX e UI.
"""

from __future__ import annotations

import re
from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue


MACRO_TIER_LABELS: dict[str, tuple[str, str, str]] = {
    "primary": (
        "Primário (Extracção & Produção Biológica)",
        "Primary (Extraction & Biological Production)",
        "Primaire (Extraction & Production Biologique)",
    ),
    "secondary": (
        "Secundário (Indústria, Agroindústria, Energia & Obras)",
        "Secondary (Manufacturing, Agro-Industry, Energy & Civil Works)",
        "Secondaire (Industrie, Agro-industrie, Énergie & BTP)",
    ),
    "tertiary": (
        "Terciário (Comércio, Saúde, Educação, Serviços & Turismo)",
        "Tertiary (Retail, Healthcare, Education, Services & Hospitality)",
        "Tertiaire (Commerce, Santé, Éducation, Services & Tourisme)",
    ),
    "quaternary": (
        "Quaternário (Fintech, Tecnologia, Software, Telecom & I&D)",
        "Quaternary (Fintech, Technology, Software, Telecom & R&D)",
        "Quaternaire (Fintech, Technologie, Logiciels, Télécoms & R&D)",
    ),
}

_FR_STREAM_MAP: dict[str, tuple[str, str, str]] = {
    # Fintech / Tech
    "payment_acceptance": ("Services d'acceptation des paiements", "% du volume traité / MDR", "Paiements & Acquisition"),
    "merchant_services": ("Services aux commerçants", "Abonnement mensuel / intégration commerçant", "Commerçants"),
    "bill_payments": ("Paiement de factures et services", "Commission par facture réglée", "Factures & Utilités"),
    "enterprise_services": ("Services aux entreprises & trésorerie B2B", "Abonnement B2B / packs paie", "Entreprises B2B"),
    "apis": ("APIs ouvertes & points de terminaison paiement", "Tarif par appel API / palier", "Plateforme & APIs"),
    "integration_services": ("Services d'intégration et de mise en service", "Frais uniques d'installation et d'intégration", "Services Techniques"),
    "institutional_contracts": ("Contrats institutionnels et publics", "Contrat annuel / SLA dédié", "Institutionnel"),
    "legal_vas": ("Services à valeur ajoutée autorisés (VAS)", "Recharges, micro-services & données autorisés", "Valeur Ajoutée"),
    # Agriculture
    "main_crop": ("Vente de la culture principale", "Tonnes nettes × Prix/tonne", "Revenus d'Exploitation"),
    "secondary_crop": ("Cultures de rotation / secondaires", "Surface secondaire × Rendement × Prix", "Revenus d'Exploitation"),
    "byproducts": ("Sous-produits agricoles & biomasse", "Volume résiduel × Prix unitaire", "Revenus d'Exploitation"),
    # Livestock
    "meat_animals": ("Vente d'animaux vivants / viande", "Têtes × Prix moyen", "Revenus d'Exploitation"),
    "milk_eggs": ("Lait, œufs ou produits dérivés", "Volume annuel × Prix unitaire", "Revenus d'Exploitation"),
    "manure_byprod": ("Fumier organique & compost", "Volume annuel × Prix unitaire", "Revenus d'Exploitation"),
    # Fisheries
    "fresh_catch": ("Poisson frais / récolte aquacole", "Tonnes × Prix débarqué", "Revenus d'Exploitation"),
    "processed_fish": ("Poisson congelé / filets transformés", "Tonnes transformées × Prix", "Revenus d'Exploitation"),
    # Mining
    "primary_ore": ("Vente de minerai / concentré principal", "Tonnes marchandes × Prix/tonne", "Revenus d'Exploitation"),
    "aggregates": ("Granulats / pierre concassée / sous-produits", "Tonnes × Prix régional", "Revenus d'Exploitation"),
    # Agroindustry
    "main_output": ("Vente du produit alimentaire transformé principal", "Unités vendues × Prix départ usine", "Revenus d'Exploitation"),
    "coproducts": ("Coproduits industriels / alimentation animale", "Volume résiduel × Prix", "Revenus d'Exploitation"),
    "tolling": ("Prestations à façon & conditionnement (tolling)", "Contrat / tarif par lot", "Revenus d'Exploitation"),
    # Manufacturing
    "core_sku": ("Vente de la gamme industrielle principale", "Capacité × Utilisation × Prix départ usine", "Revenus d'Exploitation"),
    "secondary_sku": ("Gammes complémentaires & pièces de rechange", "Volume × Prix moyen", "Revenus d'Exploitation"),
    # Health
    "consultations": ("Consultations & soins ambulatoires", "Visites/mois × 12 × Tarif consultation", "Revenus d'Exploitation"),
    "diagnostics": ("Examens, imagerie & laboratoire", "Examens/mois × 12 × Tarif examen", "Revenus d'Exploitation"),
    "procedures": ("Hospitalisation, chirurgie & actes médicaux", "Actes cliniques × Tarif moyen", "Revenus d'Exploitation"),
    "pharmacy": ("Pharmacie clinique & consommables facturés", "Ordonnances × Panier moyen", "Revenus d'Exploitation"),
    # Energy
    "ppa_tariff": ("Vente d'électricité PPA / tarif réglementé", "kWh/MWh injectés × Tarif/kWh", "Revenus d'Exploitation"),
    "ci_offtake": ("Contrats industriels C&I / mini-réseaux B2B", "Capacité contractée + consommation MWh", "Revenus d'Exploitation"),
    "carbon_ancillary": ("Crédits carbone & services auxiliaires réseau", "tCO2 évitées × Prix + services réseau", "Revenus d'Exploitation"),
    # Construction
    "building_works": ("Entreprise générale & travaux de bâtiment", "m² exécutés × Prix/m² / situations", "Revenus d'Exploitation"),
    "public_works": ("Travaux publics, terrassement & VRD", "Marchés publics / contrats d'infrastructure", "Revenus d'Exploitation"),
    "eng_supervision": ("Maîtrise d'œuvre, études & ingénierie", "% du montant des travaux / honoraires", "Revenus d'Exploitation"),
    # Roads & Bridges
    "toll_revenues": ("Recettes de péage routier", "TMJA × 365 × Tarif moyen pondéré", "Revenus d'Exploitation"),
    "availability_ppp": ("Loyers de disponibilité PPP", "Annuité contractuelle du concédant", "Revenus d'Exploitation"),
    "corridor_ancillary": ("Aires de service, fibre optique & signalétique", "Concessions commerciales de corridor", "Revenus d'Exploitation"),
    # Ports
    "container_teu": ("Manutention de conteneurs (EVP / TEU)", "EVP annuels × Tarif de manutention", "Revenus d'Exploitation"),
    "bulk_cargo": ("Fret général, vrac solide & liquide", "Tonnes métriques × Tarif par tonne", "Revenus d'Exploitation"),
    "storage_reefer": ("Stockage terminal, prises reefer & services navires", "Jours de séjour / prises / lamanage", "Revenus d'Exploitation"),
    # Water & Sanitation
    "billed_water": ("Facturation d'eau potable (m³)", "m³ facturés (nets de NRW) × Tarif/m³", "Revenus d'Exploitation"),
    "sanitation_fees": ("Redevances d'assainissement & eaux usées", "Branchements × Tarif assainissement", "Revenus d'Exploitation"),
    "new_connections": ("Nouveaux branchements & frais de raccordement", "Nouveaux branchements/an × Frais d'installation", "Revenus d'Exploitation"),
    # Retail
    "store_b2c": ("Ventes en magasin / détail B2C", "Clients/mois × 12 × Panier moyen", "Revenus d'Exploitation"),
    "wholesale_b2b": ("Distribution de gros & clients B2B", "Commandes B2B × Prix de gros", "Revenus d'Exploitation"),
    "ecommerce_delivery": ("E-commerce & livraison à domicile", "Commandes en ligne × Panier + livraison", "Revenus d'Exploitation"),
    "promo_slotting": ("Campagnes fournisseurs & référencement", "Contrats annuels promotionnels fournisseurs", "Revenus d'Exploitation"),
    # Tourism
    "rooms_adr": ("Hébergement (Nuitées × ADR)", "Chambres × Occupation × 365 × ADR", "Revenus d'Exploitation"),
    "fb_restaurant": ("Restauration & bars (F&B)", "Clients + passants × Dépense F&B moyenne", "Revenus d'Exploitation"),
    "events_mice": ("Conférences, séminaires & banquets (MICE)", "Événements/an × Valeur moyenne", "Revenus d'Exploitation"),
    "wellness_tours": ("Spa, transferts, blanchisserie & excursions", "Dépenses annexes par séjour", "Revenus d'Exploitation"),
    # Education
    "tuition_fees": ("Frais de scolarité & mensualités", "Étudiants inscrits × Mois académiques × Scolarité", "Revenus d'Exploitation"),
    "enrollment_exams": ("Frais d'inscription, examens & diplômes", "Étudiants × Frais académiques annuels", "Revenus d'Exploitation"),
    "exec_training": ("Formation continue, executive & certifiante", "Cohortes/an × Apprenants × Tarif", "Revenus d'Exploitation"),
    "grants_research": ("Bourses institutionnelles, subventions & R&D", "Protocoles & financements de recherche", "Revenus d'Exploitation"),
    # Transport
    "cargo_freight": ("Transport de fret & affrètement dédié", "Trajets/tonnes-km × Tarif par axe", "Revenus d'Exploitation"),
    "passenger_routes": ("Transport de passagers / lignes régulières", "Passagers/sièges × RPK × Tarif", "Revenus d'Exploitation"),
    "warehouse_3pl": ("Contrats logistiques 3PL & entreposage", "Forfaits mensuels logistiques 3PL", "Revenus d'Exploitation"),
    "express_ancillary": ("Messagerie express & services annexes", "Colis express × Tarif unitaire", "Revenus d'Exploitation"),
    # Airports
    "aero_fees": ("Redevances aéronautiques (PAX, atterrissage & stationnement)", "PAX/an × Redevance aéro + mouvements ATM", "Revenus d'Exploitation"),
    "non_aero_comm": ("Revenus commerciaux (Duty-Free, boutiques & parking)", "PAX/an × Dépense commerciale + loyers", "Revenus d'Exploitation"),
    "air_cargo": ("Terminal de fret aérien & chaîne du froid", "Tonnes aériennes × Tarif de manutention", "Revenus d'Exploitation"),
    # Services
    "project_fees": ("Honoraires de conseil & missions par projet", "Missions/an × Honoraire moyen", "Revenus d'Exploitation"),
    "monthly_retainers": ("Contrats mensuels récurrents B2B (Retainers)", "Contrats actifs × 12 × Forfait mensuel", "Revenus d'Exploitation"),
    "specialized_bpo": ("Externalisation technique & BPO spécialisé", "Heures / livrables facturés", "Revenus d'Exploitation"),
    "workshops_training": ("Formations corporate & ateliers certifiants", "Sessions/an × Tarif entreprise", "Revenus d'Exploitation"),
    # Real Estate
    "leasing_rent": ("Loyers locatifs (résidentiel / commercial)", "Lots occupés × Mois × Loyer mensuel", "Revenus d'Exploitation"),
    "unit_sales": ("Vente de lots / parcelles achevés", "Unités vendues × Prix moyen de cession", "Revenus d'Exploitation"),
    "condo_mgmt": ("Charges de copropriété & gestion immobilière", "Lots × Redevance mensuelle de gestion", "Revenus d'Exploitation"),
    "parking_tech": ("Parkings, réserves & surfaces techniques", "Emplacements / m² loués × Tarif mensuel", "Revenus d'Exploitation"),
    # Other
    "core_product_service": ("Chiffre d'affaires principal biens ou services", "Volume / unités × Prix / panier moyen", "Revenus d'Exploitation"),
    "recurring_b2b": ("Contrats récurrents & abonnements", "Contrats actifs × Mensualité", "Revenus d'Exploitation"),
    "ancillary_vas": ("Services complémentaires & valeur ajoutée", "Opérations additionnelles × Tarif unitaire", "Revenus d'Exploitation"),
}

_FR_OPEX_MAP: dict[str, tuple[str, tuple[str, ...]]] = {
    "tech_costs": ("Coûts technologiques", ("Développement logiciel", "Infrastructure cloud & serveurs", "Cybersécurité & lutte anti-fraude", "Licences logicielles", "Télécommunications & passerelles", "Supervision & observabilité")),
    "regulatory_costs": ("Coûts réglementaires", ("Constitution & formalités", "Licences réglementaires", "Audit externe & légal", "Conformité, KYC & LAB", "Conseil juridique", "Certifications (PCI-DSS / ISO)")),
    "commercial_costs": ("Coûts commerciaux", ("Commissions réseau d'agents", "Acquisition & incitations commerçants", "Marketing & croissance", "Distribution par canaux", "Formation agents & commerçants")),
    "operational_costs": ("Coûts d'exploitation", ("Support client & centre d'appels", "Trésorerie & gestion de liquidité", "Compensation & réconciliation", "Opérations quotidiennes & back-office", "Gestion des incidents & SLA")),
    "agri_inputs": ("Intrants agronomiques", ("Semences & plants", "Engrais & fertilisants", "Protection phytosanitaire")),
    "agri_field": ("Mécanisation, eau & énergie", ("Carburants & lubrifiants", "Énergie / pompage solaire", "Maintenance des tracteurs")),
    "agri_labor": ("Main-d'œuvre agricole & agronomie", ("Personnel agricole permanent", "Main-d'œuvre saisonnière de récolte", "Assistance agronomique")),
    "agri_reg": ("Post-récolte, logistique & conformité", ("Stockage & conditionnement", "Transport & évacuation", "Certification phytosanitaire & assurance récolte")),
    "liv_feed": ("Alimentation & nutrition animale", ("Aliments concentrés & fourrage", "Compléments minéraux", "Eau d'abreuvement")),
    "liv_vet": ("Santé vétérinaire & génétique", ("Vaccins & déparasitage", "Services vétérinaires", "Reproduction & renouvellement du cheptel")),
    "liv_ops": ("Conduite d'élevage & utilités", ("Soigneurs & personnel de ferme", "Énergie traite & chaîne du froid", "Entretien des étables & clôtures")),
    "liv_reg": ("Logistique, abattage & inspection", ("Transport du bétail", "Inspection sanitaire & certificats", "Assurances & administration")),
    "fish_fleet": ("Exploitation flotte & bassins", ("Carburant maritime & glace", "Alevins & aliments aquacoles", "Appâts & engins de pêche")),
    "fish_crew": ("Équipage, techniciens & chaîne du froid", ("Salaires & parts d'équipage", "Énergie chambres froides", "Entretien navires & bassins")),
    "fish_reg": ("Licences, quotas & HACCP", ("Quotas & redevances de pêche", "Certification sanitaire HACCP", "Assurances maritimes")),
    "mine_ext": ("Extraction & traitement (Cash Cost C1)", ("Explosifs & forage", "Concassage & traitement", "Consommables d'usine")),
    "mine_fleet": ("Énergie, engins lourds & maintenance", ("Gazole & groupes électrogènes", "Maintenance engins lourds", "Roulage & logistique")),
    "mine_hr": ("Géologie, opérateurs & HSE", ("Géologues & ingénieurs miniers", "Opérateurs d'engins", "Sécurité minière & HSE")),
    "mine_reg": ("Redevances, permis & réhabilitation", ("Redevances minières", "Audit environnemental & EIES", "Permis & provision de fermeture")),
    "agro_bom": ("Matières premières & emballages", ("Matières premières agricoles", "Emballages & étiquettes", "Additifs & ingrédients")),
    "agro_util": ("Énergie, vapeur & chaîne du froid", ("Électricité / solaire", "Eau & traitement des effluents", "Chaudière / chambre froide")),
    "agro_hr": ("Opérations d'usine & maintenance", ("Opérateurs de ligne", "Maintenance préventive", "Laboratoire & contrôle qualité")),
    "agro_comm": ("Commercial, logistique & HACCP", ("Distribution & flotte", "Marketing & réseaux de détail", "Conformité ISO 22000 / HACCP")),
    "mfg_bom": ("Matières premières & nomenclature (BOM)", ("Matières premières directes", "Emballages industriels", "Consommables de ligne")),
    "mfg_ops": ("Énergie, maintenance & TRS/OEE", ("Énergie industrielle", "Maintenance & pièces d'usure", "Contrôle qualité & HSE")),
    "mfg_hr": ("Personnel d'usine & ingénierie", ("Opérateurs & chefs d'équipe", "Ingénierie de production", "Logistique d'entrepôt")),
    "mfg_ga": ("Commercial, administration & conformité", ("Ventes B2B & marketing", "Administration & audit légal", "Assurances & permis industriels")),
    "hlth_med": ("Consommables médicaux & réactifs", ("Médicaments & matériel clinique", "Réactifs de laboratoire", "Gaz médicaux")),
    "hlth_staff": ("Corps médical & personnel soignant", ("Honoraires médecins / rétrocession", "Infirmiers & techniciens labo", "Accueil & triage")),
    "hlth_infra": ("Utilités, biomédical & déchets", ("Énergie & groupe de secours", "Maintenance équipements médicaux", "Collecte déchets hospitaliers")),
    "hlth_reg": ("Agrément sanitaire, assurances & gestion", ("Agrément sanitaire MINSA", "Assurance responsabilité clinique", "Administration, SIH & facturation")),
    "eng_om": ("Exploitation & maintenance (O&M)", ("Nettoyage & inspection panneaux/turbines", "Maintenance onduleurs & BESS", "Supervision SCADA & télémétrie")),
    "eng_backup": ("Secours, réseau & remplacements", ("Carburant groupes de secours", "Réserve remplacement batteries/onduleurs", "Sous-station & pertes techniques")),
    "eng_hr": ("Équipe technique & sécurité HSE", ("Ingénieurs électriciens", "Techniciens O&M terrain", "Gardiennage & HSE")),
    "eng_reg": ("Régulation IRSEA, assurances & ESG", ("Redevances réglementaires & concession", "Assurances centrale & perte d'exploitation", "Audit environnemental SFI PS3")),
    "cst_mat": ("Matériaux de construction & granulats", ("Ciment, acier & béton prêt", "Granulats, gravier, sable & parpaings", "Second œuvre, menuiserie & MEP")),
    "cst_sub": ("Sous-traitance & engins de chantier", ("Sous-traitants spécialisés", "Location & entretien grues/engins", "Carburant & logistique chantier")),
    "cst_hr": ("Encadrement chantier & main-d'œuvre", ("Ingénieurs génie civil & chefs de chantier", "Chefs d'équipe, maçons & ouvriers", "Sécurité & santé au travail HSE")),
    "cst_reg": ("Agréments, cautions & gestion", ("Agréments & licences municipales", "Assurances TRC & cautions de bonne exécution", "Comptabilité de chantier & juridique")),
    "rd_maint": ("Entretien routier & chaussées", ("Entretien courant par km", "Reprofilage périodique & drainage", "Inspection structurelle des ouvrages d'art")),
    "rd_toll": ("Exploitation péages & systèmes STI", ("Agents de péage & supervision", "Portiques STI & télécoms", "Éclairage autoroutier & signalisation")),
    "rd_sos": ("Patrouille SOS, sécurité & HSE", ("Patrouille routière, dépannage & secours", "Gestion environnementale du corridor", "Flotte de patrouille et soutien")),
    "rd_reg": ("Concession, assurances & audit PPP", ("Frais de contrôle du concédant", "Assurances infrastructures & RC tiers", "Audit indépendant & juridique PPP")),
    "prt_ops": ("Opérations de quai, manutention & énergie", ("Dockers & équipes de terminal", "Opération portiques STS & RTG", "Énergie terminal & prises reefer")),
    "prt_maint": ("Dragage d'entretien, grues & TOS", ("Dragage chenal & bassin", "Maintenance portiques, défenses & terre-plein", "Logiciel TOS & automatisation")),
    "prt_royalty": ("Redevances & droits portuaires", ("Redevance variable autorité portuaire", "Droits maritimes, pilotage & capitainerie")),
    "prt_isps": ("Sûreté ISPS, douanes & assurances", ("Sûreté portuaire Code ISPS", "Contrôles environnementaux marins & HSE", "Assurances terminal, audit & juridique")),
    "wtr_chem": ("Traitement de l'eau, réactifs & labo OMS", ("Réactifs chimiques (chlore/floculants)", "Analyses qualité eau normes OMS", "Traitement & évacuation des boues STEP")),
    "wtr_power": ("Énergie de pompage & secours", ("Électricité captage & pompage", "Carburant groupes électrogènes de secours")),
    "wtr_nrw": ("Maintenance réseau & réduction NRW", ("Équipes réparation fuites & conduites", "Remplacement compteurs & branchements", "Opérateurs stations ETA / STEP")),
    "wtr_reg": ("Régulation, relevés & facturation", ("Droits de prélèvement & régulateur", "Relevé compteurs, facturation & service client", "Assurances, audit & administration")),
    "rtl_cmv": ("Coût des marchandises vendues (CMV)", ("Achat & réapprovisionnement stocks", "Démarque, casse & péremption", "Sacs, emballages & bobines TPV")),
    "rtl_store": ("Exploitation magasin, loyer & froid", ("Caissiers & vendeurs en magasin", "Loyer magasin & entrepôt", "Électricité, froid & livraison dernier km")),
    "rtl_mkt": ("Marketing, TPV & fidélisation", ("Promotions, prospectus & campagnes", "Frais TPE / acquisition cartes", "Formation vente & service client")),
    "rtl_reg": ("ERP, fiscalité & conformité", ("Logiciel ERP, stocks & facturation certifiée", "Comptabilité, audit & conformité fiscale", "Licence commerciale, hygiène & assurance")),
    "trm_fb": ("Coûts directs F&B & accueil", ("Matières premières cuisine & boissons", "Produits d'accueil, linge & blanchisserie", "Traiteur & mise en place événements")),
    "trm_staff": ("Personnel hôtelier & hospitalité", ("Réception, gouvernance & conciergerie", "Chefs, cuisine & service en salle", "Maintenance bâtiment & espaces verts")),
    "trm_util": ("Énergie, climatisation & Wi-Fi", ("Électricité, groupe & CVC", "Eau, piscine & traitement", "Wi-Fi hôtel, TV & logiciel PMS")),
    "trm_comm": ("OTA, marketing & licences hôtelières", ("Commissions OTA & agences de voyage", "Marketing digital & ventes corporate", "Licence hôtelière, sécurité & assurance")),
    "edu_fac": ("Corps enseignant & direction pédagogique", ("Salaires & vacations des enseignants", "Coordination pédagogique & recherche", "Formation continue des professeurs")),
    "edu_mat": ("Supports pédagogiques, LMS & laboratoires", ("Manuels, supports & licences LMS", "Maintenance laboratoires IT & sciences", "Ressources bibliothèque & examens")),
    "edu_cmp": ("Campus, utilités & sécurité", ("Entretien, nettoyage & sécurité campus", "Électricité, fibre optique & eau", "Loyer campus & installations annexes")),
    "edu_reg": ("Administration, accréditation & admissions", ("Scolarité & comptabilité", "Accréditation ministérielle & audit", "Marketing admissions & bourses sociales")),
    "trn_fuel": ("Carburant, péages & frais de route", ("Gazole / Jet-A1 carburant de flotte", "Péages, frais de terminal & parking", "Indemnités de route & découchés")),
    "trn_fleet": ("Maintenance flotte, pneus & GPS", ("Entretien préventif en atelier", "Pneumatiques, lubrifiants & pièces d'usure", "Télématique GPS, tachygraphes & dispatch")),
    "trn_crew": ("Chauffeurs, équipage & manutention", ("Salaires & primes chauffeurs/équipage", "Manutentionnaires & magasiniers", "Formation sécurité & conduite défensive")),
    "trn_reg": ("Assurances flotte, licences & gestion", ("Assurances flotte, corps & marchandises", "Licences transport & visites techniques", "Ventes B2B, audit & administration")),
    "air_ops": ("Opérations piste, contrôle & assistance", ("Maintenance piste, taxiways & balisage", "Systèmes de navigation ILS & tour", "Assistance en escale, bagages & fret")),
    "air_avsec": ("Sûreté AVSEC & pompiers ARFF", ("Sûreté aéroportuaire AVSEC & contrôle rayons X", "Pompiers aéronautiques (ARFF) & secours", "Contrôle d'accès & périmètre")),
    "air_term": ("Aérogare, CVC & informatique", ("Énergie terminal, CVC & passerelles", "Nettoyage & entretien aérogare", "Systèmes FIDS, CUTE & IT aéroportuaire")),
    "air_reg": ("Conformité OACI / régulateur, assurances & commerce", ("Conformité OACI Annexe 14 & autorité civile", "Assurances aviation & responsabilité civile", "Gestion commerciale des espaces & audit")),
    "srv_team": ("Équipe technique & sous-traitance B2B", ("Consultants & analystes seniors", "Sous-traitants spécialisés B2B", "Logiciels & outils professionnels")),
    "srv_office": ("Frais de bureau & déplacements", ("Loyer bureaux & charges locatives", "Énergie, fibre & télécommunications", "Déplacements clients & représentation")),
    "srv_comm": ("Développement commercial & B2B", ("Prospection commerciale & appels d'offres", "Marketing institutionnel & événements")),
    "srv_reg": ("Fiscalité, comptabilité & conformité", ("Comptabilité, audit & conseil juridique", "Assurance responsabilité professionnelle", "Licences & conformité retenues fiscales")),
    "re_maint": ("Maintenance immobilière & MEP", ("Maintenance préventive MEP, ascenseurs & CVC", "Réparations, peinture & espaces verts", "Fonds de réserve travaux & structure")),
    "re_common": ("Services communs, gardiennage & énergie", ("Sécurité 24/7 & conciergerie", "Énergie & eau des parties communes", "Nettoyage & gestion des déchets")),
    "re_comm": ("Courtage, commercialisation & baux", ("Commissions d'agence & location", "Marketing immobilier & showroom", "Gestion des baux & recouvrement loyers")),
    "re_reg": ("Taxe foncière, assurances & juridique", ("Taxe foncière & redevances municipales", "Assurance multirisques immeuble", "Conservation foncière, notariat & audit")),
    "oth_direct": ("Coûts directs opérationnels / intrants", ("Intrants directs / marchandises", "Sous-traitance opérationnelle", "Logistique & livraison")),
    "oth_hr": ("Personnel & infrastructure d'exploitation", ("Personnel technique & opérationnel", "Loyer & entretien des locaux", "Énergie, eau & télécommunications")),
    "oth_comm": ("Coûts commerciaux & distribution", ("Marketing & acquisition clients", "Équipe commerciale & commissions")),
    "oth_reg": ("Administration, IT & conformité", ("Logiciels & licences d'exploitation", "Permis sectoriels & assurances", "Comptabilité, audit & juridique")),
}


def _stream(
    key: str,
    pt: str,
    en: str,
    billing_pt: str,
    billing_en: str,
    group_pt: str = "Receita Operacional",
    group_en: str = "Operating Revenue",
) -> dict[str, str]:
    fr_name, fr_billing, fr_group = _FR_STREAM_MAP.get(
        key,
        (
            translate_en_to_fr_report_text(en),
            translate_en_to_fr_report_text(billing_en),
            translate_en_to_fr_report_text(group_en),
        ),
    )
    return {
        "key": key,
        "name_pt": pt,
        "name_en": en,
        "name_fr": fr_name,
        "billing_model_pt": billing_pt,
        "billing_model_en": billing_en,
        "billing_model_fr": fr_billing,
        "category_pt": group_pt,
        "category_en": group_en,
        "category_fr": fr_group,
    }


def _opex_group(
    key: str,
    pt: str,
    en: str,
    cost_center: str,
    items_pt: tuple[str, ...],
    items_en: tuple[str, ...],
    keywords: tuple[str, ...],
) -> dict[str, Any]:
    fr_label, fr_items = _FR_OPEX_MAP.get(
        key,
        (
            translate_en_to_fr_report_text(en),
            tuple(translate_en_to_fr_report_text(x) for x in items_en),
        ),
    )
    return {
        "key": key,
        "label_pt": pt,
        "label_en": en,
        "label_fr": fr_label,
        "cost_center": cost_center,
        "sub_items": [
            {"key": f"{key}_{idx + 1}", "label_pt": l_pt, "label_en": l_en, "label_fr": l_fr}
            for idx, (l_pt, l_en, l_fr) in enumerate(zip(items_pt, items_en, fr_items))
        ],
        "keywords": keywords,
    }


# ---------------------------------------------------------------------------
# Catálogo Sectorial de Receitas & OPEX Estruturado (Primário -> Quaternário)
# ---------------------------------------------------------------------------

_FINTECH_TECH_REVENUES: tuple[dict[str, str], ...] = (
    _stream("payment_acceptance", "Serviços de aceitação de pagamentos", "Payment acceptance services", "% sobre volume transaccionado / MDR", "% on processed volume / MDR", "Pagamentos & Adquirência", "Payments & Acquiring"),
    _stream("merchant_services", "Serviços comerciais", "Merchant services", "Fee mensal / onboarding comerciante", "Monthly / merchant onboarding fee", "Comerciantes", "Merchants"),
    _stream("bill_payments", "Pagamentos de facturas", "Bill & utility payments", "Comissão por factura liquidada", "Commission per settled bill", "Pagamentos & Utilidades", "Bills & Utilities"),
    _stream("enterprise_services", "Serviços empresariais", "Enterprise & corporate treasury services", "Mensalidade B2B / pacotes folha", "B2B subscription / payroll bundles", "Empresarial B2B", "Corporate B2B"),
    _stream("apis", "APIs", "Open APIs & payment endpoints", "Taxa por chamada API / subscrição", "Per-call API fee / tier plan", "Plataforma & APIs", "Platform & APIs"),
    _stream("integration_services", "Serviços de integração", "System integration & onboarding services", "Fee único de setup & integração", "One-time setup & integration fee", "Serviços Técnicos", "Technical Services"),
    _stream("institutional_contracts", "Contratos institucionais", "Institutional & government contracts", "Contrato anual / SLA dedicado", "Annual contract / dedicated SLA", "Institucional", "Institutional"),
    _stream("legal_vas", "Serviços de valor acrescentado legalmente permitidos", "Legally permitted value-added services (VAS)", "Recargas, micro-serviços & dados autorizados", "Top-ups, micro-services & authorized VAS", "Valor Acrescentado", "Value-Added Services"),
)

_FINTECH_TECH_OPEX_GROUPS: tuple[dict[str, Any], ...] = (
    _opex_group(
        "tech_costs",
        "Custos tecnológicos",
        "Technology costs",
        "CC-07",
        ("Desenvolvimento", "Infraestrutura", "Segurança", "Licenciamento", "Telecomunicações", "Monitorização"),
        ("Software Development", "Cloud & Server Infrastructure", "Cybersecurity & Fraud Controls", "Software Licensing", "Telecommunications & Gateways", "System Monitoring & Observability"),
        ("tecnol", "desenvolv", "infraestrut", "cloud", "seguran", "ciber", "licenciamen", "telecom", "monitoriz", "api", "software", "hosting", "servidor", "dev", "soc", "siem"),
    ),
    _opex_group(
        "regulatory_costs",
        "Custos regulatórios",
        "Regulatory costs",
        "CC-08",
        ("Constituição", "Licenciamento", "Auditoria", "Compliance", "Assessoria jurídica", "Certificação"),
        ("Incorporation & Setup", "Regulatory Licensing", "External & Statutory Audit", "Compliance, KYC & AML", "Legal Advisory", "Certifications (PCI-DSS / ISO)"),
        ("regulat", "constitui", "licen", "auditor", "compliance", "jurid", "juríd", "legal", "certific", "pci", "kyc", "aml", "bna", "normativ"),
    ),
    _opex_group(
        "commercial_costs",
        "Custos comerciais",
        "Commercial costs",
        "CC-03",
        ("Agentes", "Comerciantes", "Marketing", "Distribuição", "Formação"),
        ("Agent Network Commissions", "Merchant Acquisition & Incentives", "Marketing & Growth", "Channel Distribution", "Agent & Merchant Training"),
        ("agente", "comerciant", "marketing", "distribui", "formaç", "formac", "comercial", "vendas", "cac", "publicidade"),
    ),
    _opex_group(
        "operational_costs",
        "Custos operacionais",
        "Operating costs",
        "CC-01",
        ("Atendimento", "Tesouraria", "Reconciliação", "Operações", "Gestão de incidentes"),
        ("Customer Support & Call Center", "Treasury & Liquidity Management", "Settlement & Reconciliation", "Daily Operations & Back-Office", "Incident Management & SLA"),
        ("atendimento", "suporte", "tesouraria", "reconcilia", "liquida", "operaç", "operac", "incidente", "pessoal", "salário", "renda"),
    ),
)

_FINTECH_REGULATORY_RULES_AO: tuple[dict[str, str], ...] = (
    {
        "code": "BNA_AVISO_4_25",
        "country": "AO",
        "title_pt": "Enquadramento Aviso n.º 4/25 (Moeda Electrónica & Serviços de Pagamento)",
        "title_en": "BNA Directive (Aviso) No. 4/25 Compliance (E-Money & Payment Services)",
        "title_fr": "Conformité Avis BNA n° 4/25 (Monnaie Électronique & Services de Paiement)",
        "rule_pt": "Não deverá ser prevista receita de comissão pela gestão ou manutenção de contas de moeda electrónica, dado o enquadramento do Aviso n.º 4/25.",
        "rule_en": "No fee or commission revenue shall be projected for managing or maintaining electronic money accounts under BNA Directive No. 4/25.",
        "rule_fr": "Aucun revenu de commission ne doit être projeté pour la gestion ou la tenue de comptes de monnaie électronique, conformément à l'Avis BNA n° 4/25.",
        "forbidden_pattern": r"(gest[aã]o|manuten[cç][aã]o|mensalidade).{0,32}(conta|moeda\s*electr[oó]nica|e-?money)|moeda\s*electr[oó]nica.{0,28}(manuten|gest[aã]o)",
    },
)

_TAXONOMY_BY_TIER_OR_SECTOR: dict[str, dict[str, Any]] = {
    "technology": {
        "macro_tier": "quaternary",
        "revenues": _FINTECH_TECH_REVENUES,
        "opex_groups": _FINTECH_TECH_OPEX_GROUPS,
        "regulatory_rules": _FINTECH_REGULATORY_RULES_AO,
    },
    "agriculture": {
        "macro_tier": "primary",
        "revenues": (
            _stream("main_crop", "Venda da cultura principal", "Primary crop sales", "Toneladas líquidas × Preço/ton", "Net tons × Price/ton"),
            _stream("secondary_crop", "Culturas de rotação / secundárias", "Rotation / secondary crops", "Área secundária × Rendimento × Preço", "Secondary area × Yield × Price"),
            _stream("byproducts", "Subprodutos agrícolas & biomassa", "Agricultural by-products & biomass", "Volume residual × Valor unitário", "Residual volume × Unit price"),
        ),
        "opex_groups": (
            _opex_group("agri_inputs", "Insumos agronómicos", "Agronomic inputs", "CC-01", ("Sementes & mudas", "Fertilizantes", "Fitossanitários"), ("Seeds & seedlings", "Fertilizers", "Crop protection"), ("semente", "fertiliz", "adubo", "insumo", "fitossan", "defensiv", "matéria", "materia")),
            _opex_group("agri_field", "Mecanização, água & energia", "Mechanization, water & power", "CC-02", ("Combustível & lubrificantes", "Energia / bombagem solar", "Manutenção de tractores"), ("Fuel & lubricants", "Power / solar pumping", "Tractor maintenance"), ("combust", "gasóleo", "energia", "irrig", "água", "agua", "manuten", "tractor", "frota")),
            _opex_group("agri_labor", "Capital humano & agronomia", "Field labor & agronomy", "CC-01", ("Mão-de-obra permanente", "Jornaleiros / colheita", "Assistência agronómica"), ("Permanent farm staff", "Seasonal harvest labor", "Agronomic advisory"), ("pessoal", "salár", "mão-de-obra", "mao-de-obra", "agron", "operador", "técnic")),
            _opex_group("agri_reg", "Pós-colheita, logística & certificação", "Post-harvest, logistics & compliance", "CC-08", ("Armazenagem & embalagens", "Escoamento / fretes", "Certificação fitossanitária & seguros"), ("Storage & packaging", "Transport & haulage", "Phytosanitary cert. & crop insurance"), ("armaz", "embalag", "frete", "logíst", "logistic", "certific", "seguro", "licen", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "livestock": {
        "macro_tier": "primary",
        "revenues": (
            _stream("meat_animals", "Venda de animais vivos / abate", "Live animals / meat sales", "Cabeças × Preço médio", "Heads × Avg price"),
            _stream("milk_eggs", "Leite, ovos ou derivados", "Milk, eggs or dairy outputs", "Produção anual × Tarifa unitária", "Annual volume × Unit price"),
            _stream("manure_byprod", "Subprodutos orgânicos & composto", "Organic manure & compost", "Volume anual × Valor unitário", "Annual volume × Unit price"),
        ),
        "opex_groups": (
            _opex_group("liv_feed", "Nutrição & ração animal", "Animal feed & nutrition", "CC-01", ("Ração concentrada & forragem", "Suplementos minerais", "Água de abeberamento"), ("Concentrate feed & forage", "Mineral supplements", "Livestock water"), ("ração", "racao", "forrag", "aliment", "suplement", "milho", "soja")),
            _opex_group("liv_vet", "Sanidade veterinária & genética", "Veterinary & genetics", "CC-05", ("Vacinas & desparasitação", "Assistência veterinária", "Inseminação / reposição"), ("Vaccines & deworming", "Veterinary services", "Breeding & herd renewal"), ("vacin", "veterin", "sanidad", "genét", "medicam")),
            _opex_group("liv_ops", "Maneio, pessoal & instalações", "Herd labor & utilities", "CC-01", ("Tratadores & capatazia", "Energia / ordenha / frio", "Manutenção de currais"), ("Herdsmen & farm crew", "Milking & cold-room power", "Barn & fence maintenance"), ("tratador", "pessoal", "salár", "energia", "frio", "manuten", "curral")),
            _opex_group("liv_reg", "Logística, abate & inspecção", "Logistics, abattoir & inspection", "CC-08", ("Transporte animal", "Inspecção sanitária & guias", "Seguros & gestão"), ("Animal transport", "Sanitary inspection & permits", "Insurance & admin"), ("transp", "inspec", "licen", "segur", "admin", "jurid", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "fisheries": {
        "macro_tier": "primary",
        "revenues": (
            _stream("fresh_catch", "Pescado fresco / aquacultura", "Fresh catch / aquaculture harvest", "Toneladas × Preço ex-cais", "Tons × Ex-quay price"),
            _stream("processed_fish", "Pescado congelado / filetes", "Frozen / processed fish", "Toneladas processadas × Preço", "Processed tons × Price"),
        ),
        "opex_groups": (
            _opex_group("fish_fleet", "Operação de frota & aquacultura", "Fleet & pond operations", "CC-01", ("Combustível marítimo & gelo", "Alevinos & ração aquícola", "Isco & artes de pesca"), ("Marine fuel & ice", "Fingerlings & aquafeed", "Bait & fishing gear"), ("combust", "gelo", "alevin", "ração", "racao", "pesca", "isco")),
            _opex_group("fish_crew", "Tripulação, técnicos & frio", "Crew, technicians & cold chain", "CC-02", ("Soldos / quinhão tripulação", "Energia câmaras de frio", "Manutenção embarcações/tanques"), ("Crew wages & shares", "Cold-storage power", "Vessel & pond maintenance"), ("tripul", "pessoal", "salár", "frio", "energia", "manuten")),
            _opex_group("fish_reg", "Licenças, quotas & HACCP", "Licensing, quotas & HACCP", "CC-08", ("Taxas de pesca / quotas", "Certificação sanitária HACCP", "Seguros marítimos"), ("Fishing quotas & fees", "HACCP sanitary certification", "Marine insurance"), ("quota", "haccp", "licen", "segur", "auditor", "porto")),
        ),
        "regulatory_rules": (),
    },
    "mining": {
        "macro_tier": "primary",
        "revenues": (
            _stream("primary_ore", "Venda de minério / concentrado principal", "Primary ore / concentrate sales", "Toneladas vendáveis × Preço/ton", "Payable tons × Price/ton"),
            _stream("aggregates", "Agregados / brita / subprodutos", "Aggregates / crushed stone", "Toneladas × Preço regional", "Tons × Regional price"),
        ),
        "opex_groups": (
            _opex_group("mine_ext", "Extracção & desmonte (Cash Cost C1)", "Extraction & blasting (C1)", "CC-01", ("Explosivos & perfuração", "Britagem & beneficiação", "Consumíveis de planta"), ("Explosives & drilling", "Crushing & processing", "Plant consumables"), ("explos", "perfur", "britag", "insumo", "reagent", "lavra")),
            _opex_group("mine_fleet", "Energia, frota & manutenção", "Power, heavy fleet & maint.", "CC-02", ("Diesel & grupos geradores", "Manutenção maquinaria pesada", "Transporte / escoamento"), ("Diesel & gensets", "Heavy machinery maintenance", "Haulage & logistics"), ("diesel", "combust", "gerador", "energia", "manuten", "frota", "transp")),
            _opex_group("mine_hr", "Geologia, operadores & HSE", "Geology, operators & HSE", "CC-05", ("Geólogos & engenheiros de mina", "Operadores de equipamentos", "Segurança & ambiente HSE"), ("Geologists & mining engineers", "Equipment operators", "Mine safety & HSE"), ("geol", "pessoal", "salár", "operador", "hse", "seguran")),
            _opex_group("mine_reg", "Royalties, licenciamento & reabilitação", "Royalties, licensing & closure", "CC-08", ("Royalties mineiros", "Auditoria ambiental & EIA", "Licenças & provisão fecho"), ("Mining royalties", "Environmental audit & EIA", "Permits & closure reserve"), ("royalt", "regulat", "licen", "ambient", "auditor", "eia", "jurid")),
        ),
        "regulatory_rules": (),
    },
    "agroindustry": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("main_output", "Venda de produto transformado principal", "Core processed food output", "Unidades vendidas × Preço ex-fábrica", "Sold units × Ex-factory price"),
            _stream("coproducts", "Subprodutos industriais / ração", "Industrial by-products / feed", "Volume residual × Preço", "Residual volume × Price"),
            _stream("tolling", "Serviços industriais / embalamento (maquila)", "Tolling & co-packing services", "Contrato / tarifa por lote", "Contract / batch fee"),
        ),
        "opex_groups": (
            _opex_group("agro_bom", "Matéria-prima & embalagens", "Raw materials & packaging", "CC-01", ("Matéria-prima agrícola", "Embalagens & rótulos", "Aditivos & conservantes"), ("Agricultural raw material", "Packaging & labels", "Additives & ingredients"), ("matéria", "materia", "bom", "embalag", "rótulo", "rotulo", "ingred", "aditiv", "insumo")),
            _opex_group("agro_util", "Energia, vapor & cadeia de frio", "Power, steam & utilities", "CC-01", ("Electricidade / solar", "Água & tratamento efluentes", "Gás / caldeira / frio"), ("Electricity / solar", "Water & effluent treatment", "Boiler / cold storage"), ("energia", "electr", "vapor", "água", "agua", "frio", "combust")),
            _opex_group("agro_hr", "Operações fabris & manutenção", "Plant operations & maintenance", "CC-05", ("Operadores de linha", "Manutenção preventiva", "Laboratório & controlo qualidade"), ("Line operators", "Preventive maintenance", "Lab & QA control"), ("pessoal", "salár", "operador", "manuten", "qualidad", "laborat")),
            _opex_group("agro_comm", "Comercial, logística & HACCP", "Commercial, logistics & HACCP", "CC-03", ("Distribuição & frota", "Marketing & canais retalho", "Certificação ISO 22000 / HACCP"), ("Distribution & fleet", "Marketing & retail channels", "ISO 22000 / HACCP compliance"), ("comerc", "market", "distrib", "logíst", "logistic", "frete", "haccp", "iso", "licen", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "manufacturing": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("core_sku", "Venda de linha principal de fabrico", "Core manufactured product line", "Capacidade × OEE/Util. × Preço ex-fábrica", "Capacity × Utilization × Ex-factory price"),
            _stream("secondary_sku", "Linhas complementares & peças", "Secondary SKUs & spare parts", "Volume × Preço médio", "Volume × Avg price"),
        ),
        "opex_groups": (
            _opex_group("mfg_bom", "Matérias-primas & componentes (BOM)", "Raw materials & BOM", "CC-01", ("Matérias-primas directas", "Embalagens industriais", "Consumíveis de linha"), ("Direct raw materials", "Industrial packaging", "Line consumables"), ("matéria", "materia", "bom", "insumo", "embalag", "compon")),
            _opex_group("mfg_ops", "Energia, manutenção & OEE", "Power, maintenance & OEE", "CC-05", ("Energia industrial", "Manutenção & peças de desgaste", "Controlo de qualidade & HSE"), ("Industrial power", "Maintenance & spare parts", "QA & HSE"), ("energia", "manuten", "qualidad", "hse", "subesta", "calibr")),
            _opex_group("mfg_hr", "Pessoal fabril & engenharia", "Plant labor & engineering", "CC-01", ("Operadores & chefes de turno", "Engenharia de produção", "Logística de armazém"), ("Shift operators", "Production engineering", "Warehouse logistics"), ("pessoal", "salár", "operador", "engenh", "armaz", "logíst")),
            _opex_group("mfg_ga", "Comercial, administração & fiscalidade", "Commercial, admin & compliance", "CC-04", ("Força de vendas B2B", "Administração & auditoria", "Seguros & licenciamento industrial"), ("B2B sales & marketing", "Admin & statutory audit", "Industrial insurance & permits"), ("comerc", "vendas", "market", "admin", "auditor", "licen", "segur", "jurid")),
        ),
        "regulatory_rules": (),
    },
    "health": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("consultations", "Consultas & ambulatório", "Outpatient consultations", "Pacientes/mês × 12 × Tarifa consulta", "Monthly visits × 12 × Consult fee"),
            _stream("diagnostics", "Exames, imagiologia & laboratório", "Diagnostics, imaging & lab", "Exames/mês × 12 × Tarifa exame", "Monthly exams × 12 × Exam fee"),
            _stream("procedures", "Internamento, cirurgia & procedimentos", "Inpatient, surgery & procedures", "Actos clínicos × Valor médio", "Clinical acts × Avg ticket"),
            _stream("pharmacy", "Farmácia clínica & consumíveis facturados", "Clinical pharmacy & billed supplies", "Prescrições × Margem / ticket", "Prescriptions × Ticket"),
        ),
        "opex_groups": (
            _opex_group("hlth_med", "Consumíveis médicos & reagentes", "Clinical consumables & reagents", "CC-01", ("Medicamentos & material clínico", "Reagentes de laboratório", "Gases medicinais"), ("Drugs & medical supplies", "Lab reagents", "Medical gases"), ("consum", "reagent", "medicam", "fármac", "farmac", "laborat", "material cl")),
            _opex_group("hlth_staff", "Corpo clínico & enfermagem", "Medical staff & physicians", "CC-01", ("Honorários médicos / repasse", "Enfermagem & técnicos diagnóstico", "Recepção & atendimento"), ("Physician fees / revenue share", "Nurses & lab technicians", "Front-desk & triage"), ("médic", "medic", "enferm", "pessoal", "salár", "honor", "atendimento")),
            _opex_group("hlth_infra", "Infraestrutura, energia & biomédicos", "Utilities, maint. & bio-waste", "CC-05", ("Energia & gerador back-up", "Manutenção equipamento médico", "Recolha resíduos hospitalares"), ("Power & backup genset", "Medical equipment maint.", "Bio-hazardous waste disposal"), ("energia", "manuten", "resídu", "residu", "bioméd", "biomed", "calibr")),
            _opex_group("hlth_reg", "Regulatório MINSA, seguros & gestão", "MINSA licensing, insurance & admin", "CC-08", ("Licenciamento sanitário MINSA", "Seguro responsabilidade clínica", "Administração, TI & facturação"), ("MINSA sanitary licensing", "Malpractice & facility insurance", "Admin, HIS software & billing"), ("minsa", "sanit", "licen", "segur", "admin", "auditor", "jurid", "software")),
        ),
        "regulatory_rules": (),
    },
    "energy": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("ppa_tariff", "Venda de energia PPA / tarifa regulada", "PPA / regulated power tariff sales", "kWh/MWh injectados × Tarifa/kWh", "Injected kWh/MWh × Tariff/kWh"),
            _stream("ci_offtake", "Contratos industriais C&I / micro-redes B2B", "C&I industrial & mini-grid B2B contracts", "Capacidade contratada + consumo MWh", "Contracted capacity + MWh consumption"),
            _stream("carbon_ancillary", "Créditos de carbono & serviços auxiliares", "Carbon credits & ancillary grid services", "tCO2 evitadas × Preço + serviços rede", "Avoided tCO2 × Price + grid services"),
        ),
        "opex_groups": (
            _opex_group("eng_om", "Operação & manutenção (O&M técnico)", "Technical O&M & SCADA", "CC-05", ("Limpeza & inspecção painéis/turbinas", "Manutenção inversores & BESS", "Monitorização SCADA & telemetria"), ("Panel/turbine cleaning & inspection", "Inverter & BESS maintenance", "SCADA & telemetry monitoring"), ("o&m", "manuten", "pain", "inversor", "bess", "scada", "monitoriz", "turbin")),
            _opex_group("eng_backup", "Back-up, rede & substituição componentes", "Backup fuel, grid & replacements", "CC-01", ("Combustível geradores back-up", "Reserva substituição baterias/inversores", "Subestação & perdas técnicas"), ("Backup genset fuel", "Battery & inverter replacement reserve", "Substation & technical losses"), ("combust", "diesel", "gerador", "bater", "substit", "subesta", "rede")),
            _opex_group("eng_hr", "Equipa técnica & segurança HSE", "Engineering staff & HSE", "CC-01", ("Engenheiros electrotécnicos", "Técnicos de operação de campo", "Vigilância patrimonial & HSE"), ("Electrical engineers", "Field O&M technicians", "Site security & HSE"), ("engen", "técnic", "tecnic", "pessoal", "salár", "seguran", "hse")),
            _opex_group("eng_reg", "Regulatório IRSEA, seguros & ambiental", "IRSEA regulation, insurance & ESG", "CC-08", ("Taxas regulatórias IRSEA / concessão", "Seguros de planta & interrupção negócio", "Auditoria ambiental IFC PS3"), ("IRSEA regulatory & concession fees", "Plant & business-interruption insurance", "Environmental audit IFC PS3"), ("irsea", "regulat", "licen", "segur", "auditor", "ambient", "ifc")),
        ),
        "regulatory_rules": (),
    },
    "construction": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("building_works", "Empreitadas gerais & construção civil", "General contracting & building works", "m² executados × Preço/m² / autos medição", "Executed sqm × Price/sqm / progress billing"),
            _stream("public_works", "Obras públicas, terraplanagem & redes", "Public works, earthworks & utilities", "Contratos de empreitada pública / PPP", "Public works / infrastructure contracts"),
            _stream("eng_supervision", "Fiscalização, projectos & consultoria técnica", "Design, supervision & engineering fees", "% sobre valor de obra / honorários", "% of contract value / engineering fee"),
        ),
        "opex_groups": (
            _opex_group("cst_mat", "Materiais de construção & inertes", "Construction materials & aggregates", "CC-01", ("Cimento, aço & betão pronto", "Inertes, brita, areia & blocos", "Acabamentos, carpintaria & MEP"), ("Cement, steel & ready-mix concrete", "Aggregates, gravel, sand & blocks", "Finishes, carpentry & MEP"), ("ciment", "aço", "aco", "bet", "inert", "areia", "brita", "material", "acabam")),
            _opex_group("cst_sub", "Subempreitadas & maquinaria de obra", "Subcontracting & plant hire", "CC-02", ("Subempreitadas especializadas", "Aluguer & manutenção de gruas/máquinas", "Combustível & transporte de estaleiro"), ("Specialized subcontractors", "Crane & heavy equipment hire/maint.", "Site fuel & haulage"), ("subempr", "máquin", "maquin", "grua", "aluguer", "combust", "transp", "estaleir")),
            _opex_group("cst_hr", "Equipa de obra & engenharia", "Site engineering & labor", "CC-01", ("Engenheiros civis & directores de obra", "Mestres, pedreiros & operários", "Segurança & saúde no trabalho HSE"), ("Civil engineers & site managers", "Foremen, masons & site crew", "Occupational health & safety HSE"), ("engen", "mestre", "pedreir", "operár", "pessoal", "salár", "hse", "seguran")),
            _opex_group("cst_reg", "Alvarás INOPOP, seguros & gestão", "Permits, bonds & administration", "CC-08", ("Alvarás INOPOP & licenças municipais", "Seguros de obra & garantias bancárias", "Contabilidade de empreitadas & jurídica"), ("INOPOP permits & municipal licenses", "CAR insurance & performance bonds", "Contract accounting & legal"), ("alvar", "inopop", "licen", "segur", "cauç", "garant", "auditor", "jurid", "admin")),
        ),
        "regulatory_rules": (),
    },
    "roads_bridges": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("toll_revenues", "Receitas de portagem por tráfego", "Traffic toll revenues", "TMDA (AADT) × 365 × Tarifa média", "AADT × 365 × Weighted toll tariff"),
            _stream("availability_ppp", "Pagamentos de disponibilidade PPP", "PPP availability payments", "Anuidade contratual Concedente", "Contracted grantor annuity"),
            _stream("corridor_ancillary", "Áreas de serviço, fibra & publicidade viária", "Rest areas, fiber ducting & signage", "Concessões comerciais de corredor", "Corridor commercial leases"),
        ),
        "opex_groups": (
            _opex_group("rd_maint", "Conservação rodoviária & pavimento", "Road & bridge maintenance", "CC-05", ("Conservação rotineira por km", "Repavimentação periódica & drenagem", "Inspecção estrutural de obras de arte"), ("Routine maintenance per km", "Periodic resurfacing & drainage", "Structural bridge inspections"), ("conserv", "pavim", "asfal", "drenag", "ponte", "manuten", "repar")),
            _opex_group("rd_toll", "Operação de portagens & sistemas ITS", "Tolling & ITS operations", "CC-01", ("Operadores de portagens & supervisão", "Sistemas ITS, pórticos & telecom", "Iluminação & sinalização rodoviária"), ("Toll booth staff & supervision", "ITS gantries & telecom systems", "Highway lighting & road signage"), ("portag", "its", "pórtic", "telecom", "ilumin", "sinaliz", "operaç", "operac")),
            _opex_group("rd_sos", "Assistência SOS, patrulha & HSE", "SOS patrol, safety & HSE", "CC-02", ("Patrulha viária, reboque & socorro", "Gestão ambiental & fauna de corredor", "Frota de apoio operacional"), ("Highway patrol, towing & rescue", "Corridor environmental management", "Support patrol fleet"), ("sos", "patrulh", "reboq", "socor", "ambient", "frota", "hse")),
            _opex_group("rd_reg", "Concessão, seguros & auditoria PPP", "Concession oversight, insurance & audit", "CC-08", ("Taxas de fiscalização & regulador", "Seguros de infraestruturas & resp. civil", "Auditoria independente & jurídica PPP"), ("Grantor supervision fees", "Infrastructure & third-party insurance", "Independent audit & PPP legal"), ("concess", "fiscaliz", "regulat", "segur", "auditor", "jurid", "admin")),
        ),
        "regulatory_rules": (),
    },
    "ports_maritime": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("container_teu", "Movimentação de contentores (TEUs)", "Container terminal handling (TEUs)", "TEUs/ano × Tarifa de movimentação", "Annual TEUs × Handling tariff"),
            _stream("bulk_cargo", "Carga geral, granel sólido & líquido", "General, dry & liquid bulk cargo", "Toneladas × Tarifa por tonelada", "Metric tons × Tariff per ton"),
            _stream("storage_reefer", "Armazenagem portuária, reefer & serviços ao navio", "Yard storage, reefer plugs & marine services", "Dias de estadia / tomadas / amarração", "Dwell days / reefer plugs / berthing"),
        ),
        "opex_groups": (
            _opex_group("prt_ops", "Operações de cais, estiva & energia", "Quayside operations, stevedoring & power", "CC-01", ("Estiva & operadores de terminal", "Operação de pórticos STS & RTG", "Energia eléctrica & tomadas reefer"), ("Stevedoring & terminal crew", "STS & RTG crane operations", "Terminal power & reefer energy"), ("estiva", "cais", "pórtic", "portic", "energia", "reefer", "operador", "operaç")),
            _opex_group("prt_maint", "Dragagem de manutenção & sistemas TOS", "Maintenance dredging, cranes & TOS", "CC-05", ("Dragagem periódica de canal & bacia", "Manutenção de pórticos, defensas & pátio", "Licenciamento TOS & gate automation"), ("Channel & basin dredging", "Crane, fender & yard maintenance", "TOS software & gate automation"), ("dragag", "manuten", "tos", "defens", "pátio", "patio", "autom")),
            _opex_group("prt_royalty", "Royalties & taxas portuárias", "Port royalties & maritime fees", "CC-08", ("Royalty variável à autoridade portuária", "Taxas marítimas, pilotagem & capitania"), ("Port authority variable royalty", "Maritime, pilotage & harbor fees"), ("royalt", "autorid", "capitan", "pilot", "concess")),
            _opex_group("prt_isps", "Segurança ISPS, alfândega & seguros", "ISPS security, customs & insurance", "CC-08", ("Segurança portuária Código ISPS", "Controlo ambiental marinho & HSE", "Seguros terminais, auditoria & jurídica"), ("ISPS Code port security", "Marine environmental & HSE controls", "Terminal insurance, audit & legal"), ("isps", "alfând", "alfand", "segur", "ambient", "hse", "auditor", "jurid")),
        ),
        "regulatory_rules": (),
    },
    "water_sanitation": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("billed_water", "Facturação de água potável (m³)", "Potable water billing (m³)", "m³ facturados (líq. NRW) × Tarifa/m³", "Billed m³ (net of NRW) × Tariff/m³"),
            _stream("sanitation_fees", "Tarifas de saneamento & drenagem", "Sanitation & wastewater tariffs", "Ligações × Sobretaxa / m³ tratado", "Connections × Wastewater tariff"),
            _stream("new_connections", "Novas ligações & taxas de ramal", "New household connections & meter fees", "Novos ramais/ano × Taxa de instalação", "New connections/yr × Installation fee"),
        ),
        "opex_groups": (
            _opex_group("wtr_chem", "Tratamento, reagentes & qualidade OMS", "Water treatment, chemicals & WHO lab", "CC-01", ("Reagentes químicos (cloro/coagulantes)", "Análises laboratoriais qualidade OMS", "Gestão & secagem de lamas ETAR"), ("Chemical reagents (chlorine/flocculants)", "WHO water quality lab testing", "WWTP sludge treatment & disposal"), ("reagent", "químic", "quimic", "cloro", "laborat", "oms", "lama", "tratam")),
            _opex_group("wtr_power", "Energia & estações elevatórias", "Pumping power & backup gensets", "CC-01", ("Energia eléctrica de captação & bombagem", "Combustível geradores de emergência"), ("Intake & pumping electricity", "Emergency backup generator fuel"), ("energia", "bombag", "electr", "combust", "gerador")),
            _opex_group("wtr_nrw", "Manutenção de rede & redução NRW", "Network maintenance & NRW reduction", "CC-05", ("Brigadas de fugas & condutas adutoras", "Substituição de contadores & ramais", "Operadores de ETA / ETAR"), ("Leak repair & trunk main crews", "Meter & branch replacement", "WTP / WWTP plant operators"), ("fuga", "nrw", "condut", "contador", "ramal", "manuten", "eta", "etar", "pessoal")),
            _opex_group("wtr_reg", "Regulação IRSEA, leitura & gestão", "IRSEA regulation, metering & billing", "CC-08", ("Licenças hídricas & regulação IRSEA", "Leitura de contadores, facturação & apoio", "Seguros, auditoria & administração"), ("Water abstraction & IRSEA fees", "Meter reading, billing & support", "Insurance, audit & admin"), ("irsea", "hídric", "hidric", "regulat", "leitur", "factur", "segur", "auditor", "admin")),
        ),
        "regulatory_rules": (),
    },
    "retail": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("store_b2c", "Vendas em loja / retalho B2C", "In-store retail sales (B2C)", "Clientes/mês × 12 × Ticket médio", "Monthly shoppers × 12 × Avg basket"),
            _stream("wholesale_b2b", "Distribuição grossista & clientes B2B", "Wholesale & B2B distribution", "Encomendas B2B × Preço grossista", "B2B orders × Wholesale price"),
            _stream("ecommerce_delivery", "Comércio electrónico & entregas ao domicílio", "E-commerce & home delivery", "Pedidos online × Ticket + taxa entrega", "Online orders × Basket + delivery fee"),
            _stream("promo_slotting", "Campanhas de marca & espaço promocional", "Supplier promo & slotting allowances", "Contratos anuais com fornecedores", "Annual vendor promo contracts"),
        ),
        "opex_groups": (
            _opex_group("rtl_cmv", "Custo das mercadorias vendidas (CMV)", "Cost of goods sold (COGS)", "CC-01", ("Aquisição & reposição de mercadoria", "Quebras de stock, furtos & validade", "Embalagens, sacos & consumíveis caixa"), ("Inventory procurement & restocking", "Shrinkage, spoilage & expiry", "Bags, packaging & POS rolls"), ("cmv", "mercad", "stock", "quebra", "embalag", "forneced", "compra")),
            _opex_group("rtl_store", "Operação de loja, renda & frio", "Store operations, rent & cold chain", "CC-02", ("Pessoal de loja, caixas & reposição", "Arrendamento de loja & armazém", "Energia eléctrica, frio & entregas"), ("Store cashiers & floor staff", "Store & warehouse rent", "Power, refrigeration & last-mile delivery"), ("loja", "caixa", "pessoal", "salár", "arrend", "renda", "energia", "frio", "entreg")),
            _opex_group("rtl_mkt", "Comercial, POS & fidelização", "Marketing, POS & loyalty", "CC-03", ("Marketing, folhetos & campanhas", "Taxas POS / TPA & meios de pagamento", "Formação de atendimento & vendas"), ("Promotions, flyers & campaigns", "POS / card acquiring fees", "Sales & service training"), ("market", "campanh", "pos", "tpa", "fideliz", "formaç", "comerc", "vendas")),
            _opex_group("rtl_reg", "ERP, fiscalidade AGT & compliance", "ERP, tax & compliance", "CC-08", ("Software ERP, stock & facturação certificada", "Contabilidade, auditoria & retenções AGT", "Alvará comercial, higiene & seguros"), ("ERP, inventory & certified billing software", "Accounting, audit & tax compliance", "Trade license, hygiene & insurance"), ("erp", "software", "contab", "auditor", "agt", "iva", "alvar", "licen", "segur")),
        ),
        "regulatory_rules": (),
    },
    "tourism": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("rooms_adr", "Alojamento (Quartos × Diárias ADR)", "Room accommodation (Nights × ADR)", "Quartos × Taxa ocupação × 365 × ADR", "Rooms × Occupancy × 365 × ADR"),
            _stream("fb_restaurant", "Alimentos & bebidas (Restaurante / Bar)", "Food & beverage (Restaurant / Bar)", "Hóspedes + clientes externos × Consumo", "Guests + walk-ins × Avg F&B spend"),
            _stream("events_mice", "Salas de conferência, eventos & banquetes", "Conferences, events & banqueting (MICE)", "Eventos/ano × Valor médio evento", "Events/yr × Avg event value"),
            _stream("wellness_tours", "Spa, transfer, lavandaria & experiências", "Spa, transfers, laundry & excursions", "Serviços acessórios por estadia", "Ancillary spend per stay"),
        ),
        "opex_groups": (
            _opex_group("trm_fb", "Custos directos F&B & amenities", "Direct F&B & guest amenities", "CC-01", ("Matérias-primas de cozinha & bebidas", "Amenities de quarto, roupa & lavandaria", "Decoração & apoio de eventos"), ("Kitchen food & beverage COGS", "Room amenities, linen & laundry", "Event catering & setup supplies"), ("alimento", "bebid", "f&b", "cozinh", "amenit", "lavand", "event")),
            _opex_group("trm_staff", "Equipa hoteleira & hospitalidade", "Hotel staff & hospitality", "CC-01", ("Recepção, governança & concierge", "Chefs, cozinheiros & serviço de sala", "Manutenção predial & jardinagem"), ("Front-desk, housekeeping & concierge", "Chefs, kitchen & dining service", "Property maintenance & grounds"), ("recep", "govern", "staff", "hoteleir", "pessoal", "salár", "cozin", "manuten")),
            _opex_group("trm_util", "Energia, climatização & telecom", "Energy, HVAC & Wi-Fi", "CC-05", ("Energia eléctrica, gerador & HVAC", "Água, piscina & tratamento", "Wi-Fi hoteleiro, TV & PMS"), ("Electricity, genset & HVAC", "Water, pool & water treatment", "Hotel Wi-Fi, TV & PMS systems"), ("energia", "hvac", "climat", "água", "agua", "piscin", "wi-fi", "telecom", "pms")),
            _opex_group("trm_comm", "OTAs, marketing & licenças MINHOTUR", "OTAs, marketing & hospitality licensing", "CC-03", ("Comissões OTAs (Booking/Expedia) & agências", "Marketing digital & vendas corporativas", "Licenciamento MINHOTUR, segurança & seguros"), ("OTA commissions & travel agencies", "Digital marketing & corporate sales", "Hospitality licensing, security & insurance"), ("ota", "booking", "comiss", "market", "agênc", "minhotur", "licen", "segur", "seguran")),
        ),
        "regulatory_rules": (),
    },
    "education": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("tuition_fees", "Propinas & mensalidades lectivas", "Academic tuition & monthly fees", "Alunos matriculados × Meses lectivos × Propina", "Enrolled students × Academic mos × Tuition"),
            _stream("enrollment_exams", "Matrículas, inscrições, exames & diplomas", "Registration, exam & graduation fees", "Alunos × Taxas anuais de secretaria", "Students × Annual academic fees"),
            _stream("exec_training", "Formação executiva, pós-graduação & cursos livres", "Executive & vocational short courses", "Turmas/ano × Formandos × Tarifa curso", "Cohorts/yr × Trainees × Course fee"),
            _stream("grants_research", "Bolsas institucionais, patrocínios & I&D", "Institutional grants, subsidies & R&D", "Protocolos & financiamento investigacional", "Research & institutional grants"),
        ),
        "opex_groups": (
            _opex_group("edu_fac", "Corpo docente & coordenação pedagógica", "Faculty & academic leadership", "CC-01", ("Salários & honorários de docentes", "Direcção pedagógica & investigação", "Formação contínua de professores"), ("Faculty salaries & lecturer fees", "Academic coordination & R&D", "Teacher professional development"), ("docent", "profess", "pedagóg", "pedagog", "pessoal", "salár", "investiga")),
            _opex_group("edu_mat", "Material didáctico, LMS & laboratórios", "Learning materials, LMS & labs", "CC-05", ("Manuais, consumíveis & licenças LMS", "Manutenção laboratórios TI & ciências", "Acervo bibliotecário & exames"), ("Textbooks, materials & LMS licenses", "IT & science lab maintenance", "Library resources & assessments"), ("didáct", "didact", "material", "lms", "laborat", "bibliot", "exame")),
            _opex_group("edu_cmp", "Campus, energia & serviços escolares", "Campus utilities, maintenance & security", "CC-04", ("Conservação, limpeza & segurança do campus", "Energia eléctrica, internet fibra & água", "Arrendamento / infraestruturas de apoio"), ("Campus cleaning, maint. & security", "Electricity, fiber internet & water", "Campus rent & support facilities"), ("campus", "limpez", "energia", "internet", "água", "arrend", "manuten", "seguran")),
            _opex_group("edu_reg", "Administração, MED/MESCTI & captação", "Administration, accreditation & admissions", "CC-08", ("Secretaria académica & contabilidade", "Acreditação MED / MESCTI & auditorias", "Marketing de admissões & bolsas sociais"), ("Academic registry & accounting", "MED / MESCTI accreditation & audit", "Student admissions marketing & waivers"), ("admin", "secret", "med", "mescti", "acredit", "licen", "auditor", "market", "bolsa")),
        ),
        "regulatory_rules": (),
    },
    "transport": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("cargo_freight", "Transporte de carga & fretes dedicados", "Cargo haulage & dedicated freight", "Viagens/ton-km × Tarifa por rota", "Trips/ton-km × Route tariff"),
            _stream("passenger_routes", "Transporte de passageiros / linhas regulares", "Passenger transport / scheduled routes", "Passageiros/assentos × RPK × Tarifa", "Passengers/seats × RPK × Fare"),
            _stream("warehouse_3pl", "Contratos logísticos 3PL & armazenagem", "3PL logistics contracts & warehousing", "Contratos mensais de operação logística", "Monthly 3PL logistics retainers"),
            _stream("express_ancillary", "Encomendas expressas & serviços acessórios", "Express parcels & ancillary fees", "Volumes express × Tarifa unitária", "Express parcels × Unit tariff"),
        ),
        "opex_groups": (
            _opex_group("trn_fuel", "Combustível, portagens & custos de rota", "Fuel, tolls & route expenses", "CC-02", ("Gasóleo / Jet-A1 / combustível de frota", "Portagens, taxas de terminal & estacionamento", "Ajudas de custo & pernoitas em rota"), ("Diesel / Jet-A1 fleet fuel", "Road tolls, terminal & parking fees", "Route per-diems & layover costs"), ("combust", "gasóleo", "jet", "portag", "rota", "estacion", "viagem")),
            _opex_group("trn_fleet", "Manutenção de frota, pneus & telemetria", "Fleet maintenance, tires & GPS", "CC-05", ("Manutenção preventiva & oficina", "Pneus, lubrificantes & peças de desgaste", "Telemetria GPS, tacógrafos & despacho"), ("Preventive workshop maintenance", "Tires, lubricants & wear parts", "GPS tracking, tachographs & dispatch"), ("manuten", "pneu", "oficin", "peça", "gps", "telemet", "frota")),
            _opex_group("trn_crew", "Motoristas, tripulação & operações", "Drivers, flight crew & cargo ops", "CC-01", ("Salários & prémios de motoristas/tripulação", "Operadores de carga, descarga & armazém", "Formação de condução defensiva & segurança"), ("Driver / crew wages & allowances", "Cargo handling & warehouse staff", "Safety & defensive driving training"), ("motorist", "tripul", "pessoal", "salár", "carga", "armaz", "formaç")),
            _opex_group("trn_reg", "Seguros frota, licenças INAVIC/ANTT & gestão", "Insurance, transport licenses & admin", "CC-08", ("Seguros de frota, casco & mercadorias", "Licenças INAVIC / ANTT & inspecções", "Comercial B2B, auditoria & administração"), ("Fleet, hull & cargo insurance", "INAVIC / ANTT licenses & inspections", "B2B sales, audit & admin"), ("segur", "inavic", "antt", "licen", "inspec", "auditor", "admin", "comerc")),
        ),
        "regulatory_rules": (),
    },
    "airports": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("aero_fees", "Taxas aeronáuticas (PAX, aterragem & placa)", "Aeronautical fees (PAX, landing & parking)", "PAX/ano × Taxa aeronáutica + movimentos ATM", "Annual PAX × Aero fee + ATM movements"),
            _stream("non_aero_comm", "Receitas comerciais (Duty-Free, lojas & parking)", "Non-aeronautical commercial (Duty-Free & parking)", "PAX/ano × Gasto comercial + rendas lojas", "Annual PAX × Commercial spend + concessions"),
            _stream("air_cargo", "Terminal de carga aérea & câmara fria", "Air cargo terminal & cold-chain handling", "Toneladas aéreas × Tarifa handling", "Air freight tons × Handling fee"),
        ),
        "opex_groups": (
            _opex_group("air_ops", "Operações de pista, torre & handling", "Airside, ATC & ground handling", "CC-01", ("Manutenção de pista, taxiways & balizagem", "Sistemas de navegação aérea ILS & torre", "Operações de rampa, bagagem & carga"), ("Runway, taxiway & lighting maint.", "ILS navigation & ATC systems", "Ramp, baggage & cargo handling"), ("pista", "taxi", "ils", "torre", "rampa", "handl", "bagag", "manuten")),
            _opex_group("air_avsec", "Segurança AVSEC, raio-X & bombeiros", "AVSEC security & ARFF fire brigade", "CC-05", ("Segurança aeroportuária AVSEC & rastreio", "Bombeiros aeronáuticos (ARFF) & emergência", "Controlo de acessos & perímetro"), ("AVSEC screening & x-ray security", "Airport fire & rescue (ARFF)", "Perimeter & access control"), ("avsec", "bombeir", "arff", "raio", "seguran", "emergên")),
            _opex_group("air_term", "Terminal de passageiros, HVAC & TI", "Passenger terminal, HVAC & IT", "CC-04", ("Energia, climatização & escadas/mangas", "Limpeza & conservação do terminal", "Sistemas FIDS, check-in CUTE & Wi-Fi"), ("Terminal power, HVAC & boarding bridges", "Terminal cleaning & upkeep", "FIDS, CUTE check-in & airport IT"), ("terminal", "hvac", "climat", "energia", "limpez", "manga", "fids", "software")),
            _opex_group("air_reg", "Regulatório ICAO / INAVIC, seguros & comercial", "ICAO / INAVIC compliance, insurance & commercial", "CC-08", ("Conformidade ICAO Anexo 14 & INAVIC", "Seguros aeronáuticos & responsabilidade civil", "Gestão comercial de espaços & auditoria"), ("ICAO Annex 14 & INAVIC compliance", "Aviation & third-party liability insurance", "Commercial leasing & audit"), ("icao", "inavic", "regulat", "segur", "auditor", "licen", "comerc")),
        ),
        "regulatory_rules": (),
    },
    "services": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("project_fees", "Honorários por projecto & consultoria", "Project & advisory consulting fees", "Projectos/ano × Honorário médio", "Projects/yr × Average fee"),
            _stream("monthly_retainers", "Contratos mensais recorrentes (Retainers / B2B)", "Monthly B2B retainers & SLAs", "Contratos activos × 12 × Mensalidade", "Active contracts × 12 × Monthly retainer"),
            _stream("specialized_bpo", "Subcontratação técnica & BPO especializado", "Technical outsourcing & specialized BPO", "Horas / entregas facturadas", "Billable hours / deliverables"),
            _stream("workshops_training", "Formação corporativa & certificações", "Corporate training & workshops", "Sessões/ano × Tarifa corporativa", "Workshops/yr × Corporate fee"),
        ),
        "opex_groups": (
            _opex_group("srv_team", "Equipa técnica & subcontratação B2B", "Technical staff & B2B subcontracting", "CC-01", ("Consultores, analistas & técnicos seniores", "Subcontratação especializada / parceiros", "Ferramentas profissionais & subscrições"), ("Senior consultants & analysts", "Specialized B2B subcontractors", "Professional software & tools"), ("técnic", "tecnic", "consult", "subcontr", "pessoal", "salár", "parceir")),
            _opex_group("srv_office", "Escritório, deslocações & infraestrutura", "Office overhead & travel", "CC-04", ("Arrendamento de escritório & condomínio", "Energia, internet fibra & comunicações", "Deslocações, visitas & representação"), ("Office rent & facility charges", "Power, fiber & communications", "Client travel & representation"), ("arrend", "escrit", "energia", "telecom", "desloc", "viagem", "renda")),
            _opex_group("srv_comm", "Comercial, propostas & marketing B2B", "Business development & B2B sales", "CC-03", ("Prospecção comercial & concursos", "Marketing institucional & eventos"), ("Business development & tenders", "Institutional marketing & events"), ("comerc", "market", "vendas", "prospec", "concurs")),
            _opex_group("srv_reg", "Fiscalidade, contabilidade & compliance", "Tax, accounting & compliance", "CC-08", ("Contabilidade, auditoria & assessoria jurídica", "Seguros de responsabilidade profissional", "Licenciamento & gestão de retenções AGT"), ("Accounting, audit & legal advisory", "Professional indemnity insurance", "Licensing & tax withholding compliance"), ("contab", "auditor", "jurid", "segur", "licen", "reten", "compliance")),
        ),
        "regulatory_rules": (),
    },
    "real_estate": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("leasing_rent", "Rendas de arrendamento (habitacional / comercial)", "Residential & commercial leasing rents", "Fracções ocupadas × Meses × Renda mensal", "Occupied units × Months × Monthly rent"),
            _stream("unit_sales", "Venda de fracções / lotes concluídos", "Completed unit / plot sales", "Unidades vendidas × Preço médio realização", "Units sold × Avg realization price"),
            _stream("condo_mgmt", "Taxas de condomínio & gestão predial", "Condominium & property management fees", "Fracções × Quota mensal serviços comuns", "Units × Monthly CAM fee"),
            _stream("parking_tech", "Estacionamento, arrecadações & áreas técnicas", "Parking bays, storage & rooftop leases", "Lugares / m² técnicos × Tarifa mensal", "Bays / leased sqm × Monthly fee"),
        ),
        "opex_groups": (
            _opex_group("re_maint", "Conservação & manutenção predial", "Building maintenance & MEP", "CC-05", ("Manutenção preventiva, elevadores & AVAC", "Reparações estruturais, pintura & jardins", "Reserva de fundo de conservação"), ("Preventive MEP, lifts & HVAC maint.", "Repairs, painting & landscaping", "Capex reserve & structural upkeep"), ("conserv", "manuten", "elevad", "avac", "pintur", "jard", "repar")),
            _opex_group("re_common", "Serviços comuns, portaria & energia", "Common utilities & 24/7 security", "CC-01", ("Segurança patrimonial & portaria 24/7", "Energia & água das zonas comuns", "Limpeza & recolha de resíduos"), ("24/7 building security & concierge", "Common-area power & water", "Cleaning & waste management"), ("portar", "seguran", "comun", "energia", "água", "limpez", "resíd")),
            _opex_group("re_comm", "Mediação imobiliária & comercialização", "Brokerage, leasing & marketing", "CC-03", ("Comissões de mediação & angariação", "Marketing imobiliário & showroom", "Gestão de contratos & cobrança de rendas"), ("Brokerage & leasing commissions", "Real estate marketing & showrooms", "Lease administration & collection"), ("mediaç", "mediac", "corret", "market", "angari", "comerc", "vendas")),
            _opex_group("re_reg", "Imposto Predial (IPU), seguros & jurídica", "Property tax (IPU), insurance & legal", "CC-08", ("Imposto Predial (IPU / AGT) & taxas autárquicas", "Seguros multirriscos de edifícios", "Registo predial, notariado & auditoria"), ("Property tax (IPU) & municipal rates", "Multi-risk building insurance", "Land registry, notary & audit"), ("ipu", "predial", "impost", "segur", "regist", "notar", "jurid", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "other": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("core_product_service", "Receita principal de bens ou serviços", "Core product or service revenue", "Volume / unidades × Preço / ticket médio", "Volume / units × Avg price/ticket"),
            _stream("recurring_b2b", "Contratos recorrentes / assinaturas", "Recurring contracts & subscriptions", "Contratos activos × Mensalidade", "Active contracts × Monthly fee"),
            _stream("ancillary_vas", "Serviços complementares & valor acrescentado", "Ancillary & value-added services", "Operações adicionais × Tarifa unitária", "Additional ops × Unit fee"),
        ),
        "opex_groups": (
            _opex_group("oth_direct", "Custos directos operacionais / insumos", "Direct operating costs / inputs", "CC-01", ("Insumos directos / mercadorias", "Subcontratação operacional", "Logística, transporte & entregas"), ("Direct inputs / goods", "Operational subcontracting", "Logistics & delivery"), ("direct", "insum", "mercad", "subcontr", "logíst", "logistic", "transp", "entreg")),
            _opex_group("oth_hr", "Capital humano & instalações", "Staff & facility infrastructure", "CC-04", ("Pessoal técnico & operacional", "Arrendamento & conservação", "Energia, água & telecomunicações"), ("Technical & operating staff", "Facility rent & upkeep", "Power, water & telecoms"), ("pessoal", "salár", "arrend", "renda", "energia", "telecom", "água")),
            _opex_group("oth_comm", "Custos comerciais & distribuição", "Commercial & distribution costs", "CC-03", ("Marketing & aquisição de clientes", "Equipa comercial & comissões"), ("Marketing & customer acquisition", "Sales team & commissions"), ("market", "comerc", "vendas", "comiss", "distrib")),
            _opex_group("oth_reg", "Administração, TI & conformidade", "Administration, IT & compliance", "CC-08", ("Software & licenças operacionais", "Licenciamento sectorial & seguros", "Contabilidade, auditoria & jurídica"), ("Software & operating licenses", "Sector permits & insurance", "Accounting, audit & legal"), ("software", "licen", "segur", "contab", "auditor", "jurid", "regulat", "admin")),
        ),
        "regulatory_rules": (),
    },
}


def _resolve_macro_tier(sector: str) -> str:
    sec = (sector or "").lower().strip()
    if sec in ("technology", "fintech", "saas", "software"):
        return "quaternary"
    if sec in ("agriculture", "livestock", "fisheries", "mining"):
        return "primary"
    if sec in ("agroindustry", "manufacturing", "energy", "construction", "roads_bridges", "ports_maritime", "water_sanitation"):
        return "secondary"
    return "tertiary"


def _default_tier_blueprint(macro_tier: str) -> dict[str, Any]:
    if macro_tier == "primary":
        return _TAXONOMY_BY_TIER_OR_SECTOR["agriculture"]
    if macro_tier == "secondary":
        return _TAXONOMY_BY_TIER_OR_SECTOR["manufacturing"]
    if macro_tier == "quaternary":
        return _TAXONOMY_BY_TIER_OR_SECTOR["technology"]
    return _TAXONOMY_BY_TIER_OR_SECTOR["other"]


def get_operational_taxonomy(
    sector: str | None,
    *,
    country: str | None = "AO",
    currency: str = "AOA",
    language: str = "pt",
) -> dict[str, Any]:
    """Devolve a taxonomia operacional completa (Receitas, OPEX em 2 níveis e Regras Regulatórias)."""
    sec = (sector or "other").lower().strip()
    lang = normalize_report_lang(language)
    ctry = (country or "AO").upper().strip()
    macro_tier = _resolve_macro_tier(sec)
    bp = _TAXONOMY_BY_TIER_OR_SECTOR.get(sec) or _default_tier_blueprint(macro_tier)
    tier_pt, tier_en, tier_fr = MACRO_TIER_LABELS[macro_tier]

    rules_out = []
    for r in bp.get("regulatory_rules") or ():
        r_ctry = (r.get("country") or "").upper()
        if not r_ctry or r_ctry == ctry:
            rules_out.append({
                "code": r["code"],
                "country": r_ctry or ctry,
                "title": trilingue(lang, r["title_pt"], r["title_en"], r.get("title_fr", r["title_en"])),
                "rule": trilingue(lang, r["rule_pt"], r["rule_en"], r.get("rule_fr", r["rule_en"])),
                "forbidden_pattern": r.get("forbidden_pattern", ""),
            })

    return {
        "sector": sec,
        "country": ctry,
        "currency": currency,
        "macro_tier": macro_tier,
        "macro_tier_label": trilingue(lang, tier_pt, tier_en, tier_fr),
        "macro_tier_label_pt": tier_pt,
        "macro_tier_label_en": tier_en,
        "macro_tier_label_fr": tier_fr,
        "revenue_stream_templates": [
            {
                "key": s["key"],
                "name": trilingue(lang, s["name_pt"], s["name_en"], s["name_fr"]),
                "name_pt": s["name_pt"],
                "name_en": s["name_en"],
                "name_fr": s["name_fr"],
                "category": trilingue(lang, s["category_pt"], s["category_en"], s["category_fr"]),
                "billing_model": trilingue(lang, s["billing_model_pt"], s["billing_model_en"], s["billing_model_fr"]),
            }
            for s in bp["revenues"]
        ],
        "opex_group_templates": [
            {
                "key": g["key"],
                "label": trilingue(lang, g["label_pt"], g["label_en"], g["label_fr"]),
                "label_pt": g["label_pt"],
                "label_en": g["label_en"],
                "label_fr": g["label_fr"],
                "cost_center": g["cost_center"],
                "sub_items": [
                    {
                        "key": si["key"],
                        "label": trilingue(lang, si["label_pt"], si["label_en"], si["label_fr"]),
                        "label_pt": si["label_pt"],
                        "label_en": si["label_en"],
                        "label_fr": si["label_fr"],
                    }
                    for si in g["sub_items"]
                ],
                "keywords": list(g.get("keywords") or ()),
            }
            for g in bp["opex_groups"]
        ],
        "regulatory_rules": rules_out,
    }


def validate_revenue_streams_compliance(
    sector: str | None,
    country: str | None,
    revenue_streams: list[dict[str, Any]] | None,
    *,
    language: str = "pt",
) -> list[dict[str, Any]]:
    """Verifica cada fonte de receita contra regras regulatórias (ex.: BNA Aviso 4/25)."""
    if not revenue_streams:
        return []
    tax = get_operational_taxonomy(sector, country=country, language=language)
    rules = tax.get("regulatory_rules") or []
    violations: list[dict[str, Any]] = []
    for idx, st in enumerate(revenue_streams):
        if not isinstance(st, dict):
            continue
        enabled = st.get("enabled", True)
        status = str(st.get("regulatory_status") or "allowed").lower().strip()
        name = str(st.get("name") or st.get("label") or f"Fonte {idx + 1}")
        note = str(st.get("regulatory_note") or "")
        amt = float(st.get("annual_amount") or 0.0)
        if not enabled or status == "excluded_by_regulation" or amt <= 0:
            continue
        blob = f"{name} {note}".lower()
        for rule in rules:
            pat = rule.get("forbidden_pattern")
            if pat and re.search(pat, blob, flags=re.IGNORECASE):
                violations.append({
                    "stream_name": name,
                    "rule_code": rule["code"],
                    "title": rule["title"],
                    "message": rule["rule"],
                })
    return violations


def _infer_opex_group(
    category: str,
    description: str,
    explicit_group: str | None,
    opex_groups: list[dict[str, Any]],
) -> tuple[str, str]:
    """Resolve (group_key, group_label) preservando grupo explícito quando informado."""
    if explicit_group and explicit_group.strip():
        eg = explicit_group.strip()
        for g in opex_groups:
            if eg.lower() in (
                g["key"].lower(),
                g["label_pt"].lower(),
                g["label_en"].lower(),
                g.get("label_fr", "").lower(),
                g["label"].lower(),
            ):
                return g["key"], g["label"]
        return f"custom_{eg.lower().replace(' ', '_')[:24]}", eg

    cat_clean = (category or "").strip()
    desc_clean = (description or "").strip()
    # Match exact group name in category first
    for g in opex_groups:
        if cat_clean.lower() in (
            g["label_pt"].lower(),
            g["label_en"].lower(),
            g.get("label_fr", "").lower(),
            g["label"].lower(),
        ):
            return g["key"], g["label"]

    blob = f"{cat_clean} {desc_clean}".lower()
    # Check exact sub-item label match first (handles e.g. "Licenciamento" existing in both Tech & Regulatory by prioritizing category)
    for g in opex_groups:
        if any(kw in cat_clean.lower() for kw in (g.get("keywords") or ())):
            return g["key"], g["label"]
    for g in opex_groups:
        for si in g.get("sub_items") or ():
            if (
                si["label_pt"].lower() == desc_clean.lower()
                or si["label_en"].lower() == desc_clean.lower()
                or si.get("label_fr", "").lower() == desc_clean.lower()
            ):
                return g["key"], g["label"]
    for g in opex_groups:
        if any(kw in blob for kw in (g.get("keywords") or ())):
            return g["key"], g["label"]

    if opex_groups:
        last = opex_groups[-1]
        return last["key"], last["label"]
    return "operational_costs", "Custos operacionais"


def build_operational_model_summary(
    *,
    sector: str | None,
    country: str | None = "AO",
    currency: str = "AOA",
    language: str = "pt",
    assumptions: dict[str, Any] | None = None,
    cost_items: list[dict[str, Any]] | None = None,
    cash_flows: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Constrói o resumo SSoT do Modelo Financeiro Operacional (Receitas, Normas e OPEX Agrupado)."""
    lang = normalize_report_lang(language)
    assump = assumptions if isinstance(assumptions, dict) else {}
    tax = get_operational_taxonomy(sector, country=country, currency=currency, language=lang)
    cf = cash_flows if isinstance(cash_flows, dict) else {}

    # 1. Fontes de Receita
    raw_streams = assump.get("revenue_streams")
    if not isinstance(raw_streams, list):
        raw_drivers = assump.get("operational_drivers")
        raw_streams = raw_drivers.get("revenue_streams") if isinstance(raw_drivers, dict) else []

    cf_rev = cf.get("revenue") or []
    rev_y1_cf = float(cf_rev[1]) if len(cf_rev) > 1 else float(assump.get("annual_revenue_year1") or 0.0)
    rev_growth = float(assump.get("revenue_growth_rate") or 0.0)

    streams_out: list[dict[str, Any]] = []
    exclusions: list[dict[str, str]] = []
    allowed_sum = 0.0

    if isinstance(raw_streams, list) and raw_streams:
        for idx, rs in enumerate(raw_streams, start=1):
            if not isinstance(rs, dict):
                continue
            name = str(rs.get("name") or rs.get("label") or f"{trilingue(lang, 'Fonte', 'Stream', 'Source')} {idx}").strip()
            cat = str(
                rs.get("category")
                or (tax["revenue_stream_templates"][0]["category"] if tax["revenue_stream_templates"] else trilingue(lang, "Operacional", "Operating", "Opérationnel"))
            ).strip()
            billing = str(
                rs.get("billing_model")
                or trilingue(lang, "Recorrente / Transaccional", "Recurring / Transactional", "Récurrent / Transactionnel")
            ).strip()
            vol = float(rs.get("volume") or 0.0)
            up = float(rs.get("unit_price") or 0.0)
            amt = rs.get("annual_amount")
            annual_val = float(amt) if amt not in (None, "") else round(vol * up, 2)
            enabled = bool(rs.get("enabled", True))
            reg_status = str(rs.get("regulatory_status") or "allowed").strip().lower()
            reg_note = str(rs.get("regulatory_note") or "").strip()

            is_excluded = (not enabled) or (reg_status == "excluded_by_regulation")
            if not is_excluded and annual_val > 0:
                allowed_sum += annual_val
            if reg_status == "excluded_by_regulation":
                exclusions.append({
                    "stream": name,
                    "note": reg_note or (tax["regulatory_rules"][0]["rule"] if tax["regulatory_rules"] else ""),
                })
            streams_out.append({
                "name": name,
                "category": cat,
                "billing_model": billing,
                "volume": vol,
                "unit_price": up,
                "annual_amount_base": 0.0 if is_excluded else round(annual_val, 2),
                "enabled": not is_excluded,
                "regulatory_status": reg_status,
                "regulatory_note": reg_note,
            })

    if not streams_out:
        # Deriva estrutura compatível para projectos legados sem lista explícita
        streams_out.append({
            "name": trilingue(
                lang,
                "Receita operacional principal (modelo agregado)",
                "Core operating revenue (aggregated model)",
                "Chiffre d'affaires opérationnel principal (modèle agrégé)",
            ),
            "category": tax["macro_tier_label"],
            "billing_model": trilingue(lang, f"+{rev_growth:.1f}%/ano", f"+{rev_growth:.1f}%/yr", f"+{rev_growth:.1f}%/an"),
            "volume": 1.0,
            "unit_price": rev_y1_cf,
            "annual_amount_base": round(rev_y1_cf, 2),
            "enabled": True,
            "regulatory_status": "allowed",
            "regulatory_note": "",
        })
        allowed_sum = rev_y1_cf

    denom_rev = allowed_sum if allowed_sum > 0 else (rev_y1_cf or 1.0)
    for st in streams_out:
        st["share_pct"] = round((st["annual_amount_base"] / denom_rev * 100.0), 1) if st["enabled"] and denom_rev > 0 else 0.0

    # Notas regulatórias explícitas (ex.: Aviso 4/25) + notas personalizadas do utilizador
    custom_notes = assump.get("operational_notes")
    notes_list: list[str] = []
    if isinstance(custom_notes, list):
        notes_list.extend(str(n).strip() for n in custom_notes if str(n).strip())
    for rule in tax.get("regulatory_rules") or ():
        if rule["rule"] not in notes_list:
            notes_list.append(rule["rule"])
    for ex in exclusions:
        if ex["note"] and ex["note"] not in notes_list:
            notes_list.append(f"{ex['stream']}: {ex['note']}")

    # 2. OPEX Agrupado por Bloco Funcional e Sub-rubricas
    opex_groups_tpl = tax["opex_group_templates"]
    grouped: dict[str, dict[str, Any]] = {}

    def _add_opex_entry(group_key: str, group_label: str, sub_label: str, amt: float, cc: str = "") -> None:
        if amt <= 0:
            return
        grp = grouped.get(group_key)
        if grp is None:
            grp = {
                "key": group_key,
                "label": group_label,
                "total_base": 0.0,
                "items": [],
            }
            grouped[group_key] = grp
        grp["total_base"] = round(grp["total_base"] + amt, 2)
        grp["items"].append({
            "label": sub_label,
            "annual_amount_base": round(amt, 2),
            "cost_center": cc,
        })

    # Fonte A: cost_items OPEX reais
    opex_items_src = [
        it for it in (cost_items or [])
        if str(it.get("type") or it.get("item_type") or "").lower() == "opex"
    ]
    for it in opex_items_src:
        cat = str(it.get("category") or "")
        desc = str(it.get("description") or it.get("name") or cat or trilingue(lang, "Item OPEX", "OPEX Item", "Poste OPEX")).strip()
        meta = it.get("metadata") if isinstance(it.get("metadata"), dict) else {}
        explicit_grp = it.get("cost_group") or meta.get("cost_group")
        cc = str(it.get("cost_center") or meta.get("cost_center") or "")
        amt = float(it.get("total") if it.get("total") is not None else it.get("total_amount") or 0.0)
        gk, gl = _infer_opex_group(cat, desc, str(explicit_grp) if explicit_grp else None, opex_groups_tpl)
        _add_opex_entry(gk, gl, desc, amt, cc)

    # Fonte B: opex_breakdown estruturado em assumptions (se não houver cost_items OPEX)
    if not grouped and isinstance(assump.get("opex_breakdown"), list):
        for row in assump["opex_breakdown"]:
            if not isinstance(row, dict):
                continue
            grp_lbl = str(row.get("group") or row.get("category") or "")
            sub_lbl = str(row.get("name") or row.get("description") or row.get("sub_item") or trilingue(lang, "Item OPEX", "OPEX Item", "Poste OPEX")).strip()
            amt = float(row.get("annual_amount") or 0.0)
            gk, gl = _infer_opex_group(grp_lbl, sub_lbl, grp_lbl, opex_groups_tpl)
            _add_opex_entry(gk, gl, sub_lbl, amt, str(row.get("cost_center") or ""))

    cf_opx = cf.get("opex") or []
    opex_y1_cf = float(cf_opx[1]) if len(cf_opx) > 1 else float(assump.get("opex_annual") or 0.0)
    items_opex_sum = sum(g["total_base"] for g in grouped.values())

    if not grouped and opex_y1_cf > 0 and opex_groups_tpl:
        # Quando o projecto ainda só tem OPEX agregado por driver, mostra a estrutura de referência do sector
        weights = [0.35, 0.25, 0.20, 0.20]
        for idx, g in enumerate(opex_groups_tpl):
            w = weights[idx] if idx < len(weights) else (1.0 / max(1, len(opex_groups_tpl)))
            est_amt = round(opex_y1_cf * w, 2)
            _add_opex_entry(
                g["key"],
                g["label"],
                ", ".join(si["label"] for si in g["sub_items"]),
                est_amt,
                g["cost_center"],
            )
        items_opex_sum = sum(g["total_base"] for g in grouped.values())

    # Preserva ordem canónica da taxonomia sectorial + eventuais grupos personalizados no fim
    order_idx = {g["key"]: i for i, g in enumerate(opex_groups_tpl)}
    ordered_groups = sorted(grouped.values(), key=lambda g: (order_idx.get(g["key"], 999), -g["total_base"]))
    denom_opex = items_opex_sum if items_opex_sum > 0 else (opex_y1_cf or 1.0)
    for g in ordered_groups:
        g["share_pct"] = round((g["total_base"] / denom_opex * 100.0), 1) if denom_opex > 0 else 0.0
        for si in g["items"]:
            si["share_pct"] = round((si["annual_amount_base"] / denom_opex * 100.0), 1) if denom_opex > 0 else 0.0

    compliance_alerts = validate_revenue_streams_compliance(
        sector, country, raw_streams if isinstance(raw_streams, list) else None, language=language
    )

    return {
        "sector": tax["sector"],
        "country": tax["country"],
        "macro_tier": tax["macro_tier"],
        "macro_tier_label": tax["macro_tier_label"],
        "has_explicit_revenue_streams": bool(isinstance(raw_streams, list) and len(raw_streams) > 0),
        "has_explicit_opex_items": len(opex_items_src) > 0 or bool(assump.get("opex_breakdown")),
        "revenue_streams": streams_out,
        "total_revenue_y1_base": round(allowed_sum if allowed_sum > 0 else rev_y1_cf, 2),
        "regulatory_exclusions": exclusions,
        "regulatory_notes": notes_list,
        "compliance_alerts": compliance_alerts,
        "opex_groups": ordered_groups,
        "total_opex_y1_base": round(items_opex_sum if items_opex_sum > 0 else opex_y1_cf, 2),
        "revenue_growth_rate_pct": rev_growth,
        "opex_growth_rate_pct": float(assump.get("opex_growth_rate") or 0.0),
    }
