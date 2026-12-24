"""Matriz de Inteligência Setorial SADC & Pan-Africana (16 Estados-Membros SADC + África).

Classifica cada par (País, Setor) com as duas tags institucionais do motor ViabilizA+:
- PROMOVIDO_COM_INCENTIVOS: Prioridade estatal explícita (ZEEs, isenções fiscais, exportação, IDE)
- NECESSIDADE_ESTRUTURAL: Défice de oferta, gargalo de infraestruturas ou substituição de importações
"""

from __future__ import annotations

from typing import Any

TAG_PROMOTED = "PROMOVIDO_COM_INCENTIVOS"
TAG_STRUCTURAL_NEED = "NECESSIDADE_ESTRUTURAL"


def _entry(
    code: str,
    name_pt: str,
    currency: str,
    agency_name: str,
    agency_url: str,
    promoted: dict[str, tuple[list[str], str]],
    structural: dict[str, tuple[list[str], str]],
    is_sadc: bool = True,
) -> dict[str, Any]:
    sectors: dict[str, dict[str, Any]] = {}
    for sec in set(promoted) | set(structural):
        tags: list[str] = []
        p_niches: list[str] = []
        p_note = ""
        s_niches: list[str] = []
        s_note = ""
        if sec in promoted:
            tags.append(TAG_PROMOTED)
            p_niches, p_note = promoted[sec]
        if sec in structural:
            tags.append(TAG_STRUCTURAL_NEED)
            s_niches, s_note = structural[sec]
        sectors[sec] = {
            "tags": tags,
            "promoted_niches_pt": p_niches,
            "promoted_note_pt": p_note,
            "deficit_niches_pt": s_niches,
            "deficit_note_pt": s_note,
        }
    return {
        "country": code,
        "country_name_pt": name_pt,
        "default_currency": currency,
        "agency_name": agency_name,
        "agency_url": agency_url,
        "is_sadc": is_sadc,
        "sectors": sectors,
    }


SADC_COUNTRY_SECTOR_CATALOG: dict[str, dict[str, Any]] = {
    "AO": _entry(
        "AO", "Angola", "AOA", "AIPEX", "https://www.aipex.gov.ao/",
        promoted={
            "agriculture": (["Cereais, café, leguminosas, regadio"], "PDN/PRODESI e incentivos AIPEX até 85% em Zonas C/D."),
            "agroindustry": (["Moagens, óleos vegetais, açúcar, bebidas"], "Benefícios aduaneiros ZEE Luanda-Bengo e crédito bonificado."),
            "livestock": (["Avicultura, suinicultura, bovinocultura"], "Aviso BNA 10/2020 e FADA para proteína animal."),
            "fisheries": (["Frota costeira, aquacultura, frio marítimo"], "Prioridade atlântica e isenção de direitos CAPEX."),
            "manufacturing": (["Materiais de construção, embalagens, química leve"], "Regime Especial e ZEE para bens industriais."),
            "mining": (["Rochas ornamentais, ferro, cobre, fosfatos"], "Diversificação mineira não-petrolífera e beneficiação."),
            "energy": (["Solar fotovoltaico, minirredes rurais, biomassa"], "Tarifa regulada e apoio climático para electrificação."),
            "tourism": (["Ecoturismo, hotelaria em Pólos Turísticos"], "Deduções de investimento em zonas de desenvolvimento."),
            "technology": (["Fintech, digitalização B2B, software"], "Elegível para benefícios de formação local."),
        },
        structural={
            "agriculture": (["Segurança alimentar e substituição da cesta básica"], "Forte défice estrutural face às importações alimentares."),
            "agroindustry": (["Processamento pós-colheita e frio"], "Descompasso entre produção agrícola e capacidade transformadora."),
            "manufacturing": (["Insumos industriais, farmacêutica, embalagem"], "Substituição directa de importações e retenção de divisas."),
            "roads_bridges": (["Vias secundárias, corredores agrícolas e pontes"], "Ligação logística ao Corredor do Lobito e interior."),
            "ports_maritime": (["Terminais multipropósito e cabotagem"], "Descongestionamento portuário e exportação SADC."),
            "airports": (["Carga aérea e aeroportos regionais"], "Conectividade continental e escoamento de perecíveis."),
            "water_sanitation": (["Abastecimento urbano e tratamento de água"], "Défice hídrico e saneamento em polos urbanos."),
            "energy": (["Transmissão e geração distribuída fora de Luanda"], "Estabilidade energética industrial sem dependência de diesel."),
            "health": (["Clínicas, diagnóstico, indústria farmacêutica"], "Redução de evacuações médicas e importação de fármacos."),
            "education": (["Ensino técnico, universidades, formação STEM"], "Capacitação de capital humano qualificado."),
            "construction": (["Habitação económica e materiais locais"], "Défice habitacional e infraestrutural."),
        },
    ),
    "ZA": _entry(
        "ZA", "África do Sul", "ZAR", "InvestSA", "https://www.investsa.gov.za/",
        promoted={
            "energy": (["Energias renováveis (REIPPPP), hidrogénio verde, BESS"], "Incentivos à transição energética, descarbonização e aço verde."),
            "mining": (["Minerais críticos, PGM, terras raras e beneficiação"], "Prioridade estatal na agregação de valor mineral."),
            "manufacturing": (["Aço verde, automóvel/EV, manufatura avançada"], "Zonas Económicas Especiais (SEZ) e incentivos APDP/AIS."),
            "agroindustry": (["Agroprocessamento de exportação, fruticultura/vinhos"], "Cadeias agroexportadoras com suporte InvestSA."),
            "ports_maritime": (["Infraestrutura portuária, terminais verdes"], "Concessões privadas Transnet e logística de exportação."),
            "transport": (["Corredores ferroviários e logística de exportação"], "Parcerias público-privadas de carga ferroviária."),
            "services": (["Global Business Services (BPO/GBS)"], "Subsídios por posto de trabalho qualificado em BPO."),
            "technology": (["ICT, serviços digitais, data centers verdes"], "Hub tecnológico regional com incentivos P&D."),
        },
        structural={
            "energy": (["Capacidade de transmissão elétrica e estabilidade de rede"], "Défice estrutural de transmissão e mitigação de loadshedding."),
            "ports_maritime": (["Eficiência de terminais de contentores e granel"], "Gargalo portuário com forte procura de operadores privados."),
            "transport": (["Rede ferroviária de mercadorias e logística"], "Substituição rodoviária por ferrovia eficiente."),
            "manufacturing": (["Modernização industrial intensiva em emprego"], "Necessidade de absorção de mão-de-obra e redução do desemprego."),
            "water_sanitation": (["Segurança hídrica municipal e dessalinização"], "Investimento estrutural em redes hídricas resilientes."),
        },
    ),
    "NA": _entry(
        "NA", "Namíbia", "NAD", "NIPDB", "https://nipdb.com/",
        promoted={
            "energy": (["Hidrogénio verde, amónia limpa, solar e eólica"], "Hub continental de descarbonização industrial e H2 verde."),
            "mining": (["Beneficiação de urânio, lítio, cobre e diamantes"], "Forte atração de IDE com valor acrescentado local."),
            "ports_maritime": (["Porto de Walvis Bay e corredores logísticos SADC"], "Plataforma marítima para países sem litoral (BW/ZM/ZW)."),
            "transport": (["Corredores Trans-Kalahari e Walvis Bay-Ndola-Lubumbashi"], "Integração logística regional SADC."),
            "agriculture": (["Agricultura irrigada e culturas resilientes"], "Expansão produtiva e segurança alimentar."),
            "agroindustry": (["Processamento de carne, cereais e laticínios"], "Transformação local de matérias-primas."),
            "fisheries": (["Pescas sustentáveis, aquacultura e processamento"], "Exportação certificada de pescado atlântico."),
            "tourism": (["Turismo sustentável e ecoturismo de alto valor"], "Conservação comunitária e hotelaria premium."),
        },
        structural={
            "manufacturing": (["Transformação local de matérias-primas brutas"], "Substituir exportação primária sem processamento."),
            "agriculture": (["Aumento da produção alimentar interna"], "Reduzir dependência de importações alimentares da região."),
            "water_sanitation": (["Dessalinização e infraestrutura hídrica"], "Gargalo hídrico nacional e suporte a H2 verde."),
            "education": (["Emprego qualificado técnico e engenharias"], "Capacitação para cadeias de energia limpa e mineração."),
        },
    ),
    "BW": _entry(
        "BW", "Botswana", "BWP", "BITC", "https://www.bitc.co.bw/",
        promoted={
            "mining": (["Lapidação de diamantes, cobre, níquel, carvão, manganês"], "Beneficiação mineral obrigatória e parques diamantíferos."),
            "manufacturing": (["Manufatura leve, componentes automóveis"], "Incentivos SEZA e taxa IRC reduzida de 15% para manufatura."),
            "services": (["Serviços financeiros / IFSC e BPO"], "Regime fiscal competitivo IFSC Botswana."),
            "technology": (["ICT, inovação digital e fintech"], "Diversificação baseada em conhecimento."),
            "tourism": (["Turismo de alto valor (Okavango / Chobe)"], "Modelo sustentável de baixa densidade e alta receita."),
            "agriculture": (["Agricultura comercial e cadeias agropecuárias"], "Programas estatais de segurança alimentar."),
            "livestock": (["Pecuária bovina de exportação e laticínios"], "Tradição exportadora e carne certificada."),
            "transport": (["Logística seca e armazenagem no centro da SADC"], "Hub central entre ZA, NA, ZM e ZW."),
        },
        structural={
            "agriculture": (["Substituição de importações hortícolas e cereais"], "Forte dependência histórica de importações alimentares."),
            "agroindustry": (["Processamento alimentar e embalamento"], "Redução do défice agroalimentar."),
            "manufacturing": (["Bens de consumo e insumos não-mineiros"], "Diversificação económica para além dos diamantes."),
            "water_sanitation": (["Redes hídricas resilientes à seca"], "Infraestrutura hídrica crítica no Kalahari."),
            "energy": (["Solar em larga escala e segurança energética"], "Autonomia face a importações de eletricidade."),
        },
    ),
    "ZM": _entry(
        "ZM", "Zâmbia", "ZMW", "ZDA", "https://www.zda.org.zm/",
        promoted={
            "mining": (["Cobre, cobalto e minerais estratégicos + processamento"], "Zonas Multi-Facility (MFEZ) e metas de expansão cuprífera."),
            "agriculture": (["Agricultura comercial (milho, soja, trigo, açúcar)"], "Farm blocks e acesso preferencial COMESA/SADC."),
            "agroindustry": (["Agroprocessamento e moagem industrial"], "Isenções fiscais ZDA para transformação local."),
            "energy": (["Solar, biomassa, térmica limpa e transmissão"], "Diversificação rápida para além da hidroelectricidade."),
            "manufacturing": (["Manufatura ligeira, cabos de cobre, químicos"], "Beneficiação industrial ligada aos corredores mineiros."),
            "tourism": (["Turismo de natureza (Victoria Falls / safaris)"], "Incentivos a estâncias e infraestruturas turísticas."),
            "transport": (["Corredores rodoviários e ferroviários regionais"], "Eixo central ligando CD, TZ, NA, MZ e ZA."),
        },
        structural={
            "energy": (["Segurança da matriz elétrica não dependente de cheias"], "Vulnerabilidade severa a secas na bacia hidroeléctrica."),
            "agroindustry": (["Processamento e silos pós-colheita"], "Redução de perdas pós-colheita agrícolas."),
            "roads_bridges": (["Corredores de transporte pesado mineiro/agrícola"], "Gargalos rodoviários e fronteiriços (Kasumbalesa/Chirundu)."),
            "manufacturing": (["Refinaria e valor acrescentado local do cobre"], "Capturar margens industriais dentro do país."),
        },
    ),
    "MZ": _entry(
        "MZ", "Moçambique", "MZN", "APIEX", "https://apiex.gov.mz/",
        promoted={
            "energy": (["Gás natural (GNL), energia elétrica e renováveis"], "Estatuto de ZEEs/ZFI e grandes projetos âncora energéticos."),
            "ports_maritime": (["Portos de Maputo, Beira e Nacala"], "Concessões estratégicas de exportação regional SADC."),
            "roads_bridges": (["Estradas nacionais, pontes e corredores de desenvolvimento"], "Integração Norte-Sul e corredores Leste-Oeste."),
            "transport": (["Logística ferroviária, telecomunicações e armazenagem"], "Escoamento regional de carga para hinterland."),
            "agriculture": (["Agricultura comercial nos vales férteis"], "Incentivos Código de Benefícios Fiscais (CBF)."),
            "agroindustry": (["Processamento de caju, açúcar, cereais e mandioca"], "Redução de perdas e exportação de alto valor."),
            "fisheries": (["Pescas marítimas e aquacultura de camarão"], "Cadeia costeira de exportação no Índico."),
            "tourism": (["Turismo costeiro, ilhas e ecoturismo"], "Zonas de interesse turístico prioritário."),
            "manufacturing": (["Indústria transformadora e alumínio/materiais"], "Zonas Francas Industriais (Beluluane / Nacala)."),
            "mining": (["Grafite, titânio, carvão e minerais críticos"], "Extracção e processamento em larga escala."),
        },
        structural={
            "roads_bridges": (["Pontes resilientes ao clima e ligação regional/interna"], "Défice severo de conectividade norte-sul e estradas secundárias."),
            "energy": (["Acesso elétrico doméstico e redes resilientes a ciclones"], "Expansão da rede para distritos produtivos."),
            "agroindustry": (["Cadeias alimentares de substituição de importações"], "Substituir arroz, óleos e farinhas importados."),
            "manufacturing": (["Conteúdo local para megaprojetos de gás/energia"], "Integração de PMEs moçambicanas na cadeia EPC."),
        },
    ),
    "CD": _entry(
        "CD", "Rep. Dem. do Congo", "CDF", "ANAPI", "https://www.investindrc.cd/",
        promoted={
            "mining": (["Cobalto, cobre, lítio, ouro e minerais críticos"], "Regime do Código Mineiro e ZEEs industriais (Katanga/Kinshasa)."),
            "energy": (["Hidroelectricidade (Inga/regionais), minirredes e distribuição"], "Forte procura industrial por energia fiável para minas e cidades."),
            "agriculture": (["Culturas alimentares e agro-florestais de larga escala"], "80 milhões de ha aráveis com isenções Código dos Investimentos."),
            "livestock": (["Pecuária e produção de proteína animal"], "Fomento produtivo para grandes centros urbanos."),
            "fisheries": (["Pesca fluvial/lacustre e aquacultura"], "Abastecimento proteico de bacias fluviais."),
            "construction": (["Obras públicas, estradas e infraestruturas"], "Reconstrução nacional em escala continental."),
            "manufacturing": (["Indústria transformadora de baterias/cobre e bens básicos"], "Beneficiação local apoiada por ZEE Maluku."),
            "real_estate": (["Habitação e imobiliário urbano"], "Pressão demográfica em Kinshasa, Lubumbashi e Goma."),
            "services": (["Seguros, finanças e serviços empresariais"], "Formalização financeira e seguros corporativos."),
            "technology": (["Telecomunicações, fibra ótica e mobile money/ICT"], "Conectividade nacional continental."),
        },
        structural={
            "energy": (["Rede elétrica nacional e transmissão de alta tensão"], "Défice elétrico crónico em parques industriais e urbanos."),
            "roads_bridges": (["Eixos rodoviários e pontes de escala continental"], "Interligação de províncias isoladas e acesso ao Lobito."),
            "transport": (["Logística multimodal fluvial, ferroviária e portuária"], "Escoamento eficiente entre interior e Atlântico/Índico."),
            "agroindustry": (["Processamento agrícola e alimentar urbano"], "Substituição massiva de importações de alimentos em Kinshasa."),
            "real_estate": (["Habitação condigna em escala urbana"], "Défice habitacional agudo nas metrópoles."),
        },
    ),
    "TZ": _entry(
        "TZ", "Tanzânia", "TZS", "TIC", "https://www.tic.go.tz/",
        promoted={
            "agriculture": (["Culturas de exportação e segurança alimentar"], "Certificado de Incentivos TIC e parques agroindustriais."),
            "livestock": (["Pecuária, curtumes e processamento de carne/leite"], "Valorização de um dos maiores rebanhos africanos."),
            "fisheries": (["Pescas do Índico e Lagos Vitória/Tanganica"], "Exportação e processamento de pescado."),
            "manufacturing": (["Indústria transformadora, têxtil, materiais e farmacêutica"], "EPZ/SEZ com incentivos fiscais à exportação."),
            "mining": (["Ouro, tanzanite, grafite, níquel e refino local"], "Obrigatoriedade de valor acrescentado interno."),
            "energy": (["Gás natural, renováveis e eletrificação rural"], "Expansão da matriz nacional (Julius Nyerere / renováveis)."),
            "tourism": (["Turismo (Serengeti, Zanzibar, Kilimanjaro)"], "Infraestrutura hoteleira e aviação turística."),
            "real_estate": (["Imobiliário comercial e construção urbana"], "Crescimento em Dar es Salaam, Dodoma e Arusha."),
            "health": (["Indústria farmacêutica e infraestruturas de saúde"], "Prioridade estratégica de produção local de fármacos."),
        },
        structural={
            "agroindustry": (["Agroprocessamento e cadeias de frio pós-colheita"], "Redução de perdas agrícolas e aumento de exportações processadas."),
            "energy": (["Infraestrutura elétrica estável para zonas industriais"], "Apoiar industrialização rápida."),
            "transport": (["Logística ferroviária SGR e corredores agrícolas"], "Escoamento rápido para a região dos Grandes Lagos e SADC."),
            "manufacturing": (["Bens de consumo e insumos farmacêuticos locais"], "Substituição de importações comerciais."),
            "real_estate": (["Habitação urbana acessível"], "Urbanização acelerada em corredores costeiros."),
        },
    ),
    "ZW": _entry(
        "ZW", "Zimbabué", "ZWG", "ZIDA", "https://zidainvest.com/",
        promoted={
            "mining": (["Lítio, platina (PGM), ouro, cromite e beneficiação"], "Licença ZIDA balcão único e incentivos de processamento de lítio."),
            "agriculture": (["Agronegócio comercial (tabaco, milho, citrinos, algodão)"], "Joint ventures agrícolas e irrigação comercial."),
            "energy": (["Solar comercial, biomassa e projetos independentes IPP"], "Garantias para autoprodução e IPPs."),
            "construction": (["Desenvolvimento de infraestruturas urbanas e rodoviárias"], "Parcerias PPP de reabilitação."),
            "manufacturing": (["Manufatura, reindustrialização e farmacêutica"], "ZEEs (Sunway City / Beitbridge) com isenções fiscais."),
            "tourism": (["Turismo em Victoria Falls e conservação"], "Incentivos aduaneiros de hotelaria."),
            "technology": (["ICT, economia digital e fintech"], "Inclusão financeira digital e outsourcing."),
            "health": (["Produção farmacêutica local e clínicas"], "Substituição regional de medicamentos essenciais."),
        },
        structural={
            "energy": (["Reabilitação e expansão de capacidade elétrica fiável"], "Défice severo de geração elétrica industrial e mineira."),
            "roads_bridges": (["Reabilitação rodoviária e fronteiras (Beitbridge/Chirundu)"], "Corredor Norte-Sul estratégico da SADC."),
            "agriculture": (["Sistemas de irrigação resilientes à seca"], "Estabilização produtiva climática."),
            "manufacturing": (["Capital de longo prazo para reindustrialização"], "Substituição de bens transformados importados."),
        },
    ),
    "MG": _entry(
        "MG", "Madagáscar", "MGA", "EDBM", "https://www.edbm.mg/",
        promoted={
            "agriculture": (["Agronegócio (baunilha, especiarias, cacau, arroz)"], "Regimes ZFI e apoio EDBM para agroexportação."),
            "manufacturing": (["Indústria têxtil, vestuário e transformação alimentar"], "Acesso preferencial AGOA/UE e zonas francas."),
            "tourism": (["Ecoturismo biodiversidade e turismo costeiro"], "Incentivos para estâncias sustentáveis."),
            "mining": (["Níquel, cobalto, ilmenite, grafite e minerais críticos"], "Grandes concessões de exportação."),
            "energy": (["Renováveis solares, minirredes e hidroelétrica"], "Descarbonização e acesso rural."),
            "technology": (["ICT, BPO francófono e serviços digitais"], "Crescimento rápido de centros de outsourcing digital."),
        },
        structural={
            "roads_bridges": (["Infraestruturas rodoviárias de ligação nacional"], "Redução do isolamento territorial interno e custo logístico."),
            "ports_maritime": (["Modernização portuária (Toamasina e regionais)"], "Redução do isolamento insular e tempos aduaneiros."),
            "energy": (["Geração elétrica acessível e redes regionais"], "Superar défice energético industrial e urbano."),
            "agroindustry": (["Transformação agroindustrial e resiliência climática"], "Agregar valor antes da exportação agrícola."),
        },
    ),
    "MW": _entry(
        "MW", "Malawi", "MWK", "MITC", "https://www.mitc.mw/",
        promoted={
            "agriculture": (["Culturas de exportação/diversificação (soja, macadâmia, chá, tabaco)"], "Mega-fazendas e incentivos fiscais MITC."),
            "agroindustry": (["Agroprocessamento alimentar e biocombustíveis"], "Agregação de valor pós-colheita."),
            "fisheries": (["Aquacultura e pescas sustentáveis no Lago Malawi"], "Segurança alimentar proteica."),
            "mining": (["Terras raras, grafite, urânio e rutilo"], "Novos contratos mineiros estratégicos."),
            "manufacturing": (["Indústria transformadora em ZEEs (Lilongwe/Blantyre)"], "Substituição de importações em bens essenciais."),
            "tourism": (["Turismo ecológico e ecolodges (Lago Malawi)"], "Incentivos a turismo sustentável."),
            "energy": (["Bioenergia, solar e transmissão regional"], "Apoio multilateral a projetos energéticos."),
            "water_sanitation": (["Saneamento urbano, águas residuais e redes hídricas"], "Prioridade PPPs de serviços públicos."),
        },
        structural={
            "agroindustry": (["Diversificação para além de culturas tradicionais"], "Reduzir vulnerabilidade externa de commodities brutas."),
            "energy": (["Energia fiável e acessível para indústria e PMEs"], "Gargalo severo de fornecimento elétrico."),
            "transport": (["Corredores ferroviários/rodoviários até portos de Nacala/Beira"], "Reduzir alto custo de frete de país encravado."),
            "water_sanitation": (["Acesso universal a água potável e saneamento"], "Infraestrutura social básica prioritária."),
            "technology": (["Fibra ótica nacional e conectividade digital"], "Redução dos custos de banda larga."),
        },
    ),
    "MU": _entry(
        "MU", "Maurício", "MUR", "EDB Mauritius", "https://edbmauritius.org/",
        promoted={
            "fisheries": (["Economia azul (Blue Economy), aquacultura e processamento marítimo"], "Incentivos marítimos EDB e hub pesqueiro do Índico."),
            "services": (["Serviços financeiros internacionais (IFC) e gestão de fundos"], "Jurisdição financeira líder para investimento em África."),
            "transport": (["Freeport, logística regional e hubs marítimo/aéreo"], "Isenções Freeport para reexportação africana."),
            "technology": (["ICT, AI, cibersegurança e life sciences"], "Incentivos para inovação, patentes e R&D."),
            "education": (["Hub regional de ensino superior internacional"], "Política de atração de campus universitários globais."),
            "real_estate": (["Real estate sustentável (Smart Cities / PDS) e hotelaria"], "Regime atrativo para promotores e investidores globais."),
            "health": (["Ciências da vida, saúde privada e turismo médico"], "Infraestrutura médica de referência regional."),
            "agroindustry": (["Agroindústria de especialidade e manufatura de alto valor"], "Modernização e automação industrial."),
            "energy": (["Energias renováveis e transição climática insular"], "Meta nacional 60% renováveis até 2030."),
        },
        structural={
            "energy": (["Descarbonização e resiliência climática insular"], "Reduzir dependência de combustíveis fósseis importados."),
            "technology": (["Inovação de alto valor acrescentado e automação"], "Manter competitividade salarial face à região."),
            "ports_maritime": (["Gestão sustentável da zona económica exclusiva marítima"], "Infraestrutura logística azul."),
            "education": (["Qualificação e retenção de talento STEM/digital"], "Sustentar serviços financeiros e life sciences."),
        },
    ),
    "SZ": _entry(
        "SZ", "Eswatini", "SZL", "EIPA", "https://investeswatini.org.sz/",
        promoted={
            "agroindustry": (["Agronegócio e processamento (açúcar, madeira, citrinos, alimentos)"], "Incentivos industriais EIPA e ZEE Phocweni."),
            "manufacturing": (["Indústria transformadora (têxteis, componentes, bebidas)"], "Acesso SACU/SADC e benefícios fiscais industriais."),
            "mining": (["Carvão antracite, ferro e minerais industriais"], "Exploração com valor local."),
            "technology": (["ICT e serviços empresariais digitais"], "Parques tecnológicos reais (Royal Science & Tech Park)."),
            "tourism": (["Turismo cultural e reservas naturais"], "Hospitalidade regional."),
            "energy": (["Energias renováveis, biomassa e solar"], "Geração independente para reduzir importações elétricas."),
        },
        structural={
            "manufacturing": (["Diversificação industrial e criação de emprego formal"], "Redução do desemprego jovem através de manufatura exportadora."),
            "agriculture": (["Modernização agrícola e irrigação para pequenos produtores"], "Elevar produtividade e segurança alimentar."),
            "energy": (["Energia competitiva e autossuficiência elétrica"], "Menos dependência energética externa."),
            "transport": (["Integração nos corredores ferroviários e portuários Maputo/Durban"], "Reduzir custos de exportação."),
        },
    ),
    "LS": _entry(
        "LS", "Lesoto", "LSL", "LNDC", "https://www.lndc.org.ls/",
        promoted={
            "manufacturing": (["Têxteis/vestuário, couro/calçado, montagem elétrica e embalagens"], "Regime fiscal preferencial de manufatura LNDC e fábricas-chave."),
            "agroindustry": (["Processamento alimentar e engarrafamento de água"], "Aproveitamento de recursos hídricos puros e acesso SACU."),
            "mining": (["Diamantes, minerais industriais e pedreiras"], "Extracção e lapidação de alto valor."),
            "construction": (["Materiais de construção (cerâmica, tijolos, arenito) e reciclagem"], "Substituição de insumos de obras civis."),
            "water_sanitation": (["Captação hídrica e transferência regional de água"], "Projetos estratégicos Lesotho Highlands."),
        },
        structural={
            "manufacturing": (["Expansão da base produtiva fora do vestuário tradicional"], "Diversificar exportações industriais e emprego."),
            "water_sanitation": (["Infraestrutura hídrica e saneamento industrial"], "Base essencial para indústria alimentar/têxtil."),
            "energy": (["Capacidade elétrica renovável local (solar/eólica/hidro)"], "Reduzir dependência energética externa."),
            "construction": (["Zonas industriais equipadas para PMEs e exportação"], "Infraestrutura fabril pronta."),
        },
    ),
    "SC": _entry(
        "SC", "Seicheles", "SCR", "SIB", "https://investinseychelles.com/",
        promoted={
            "tourism": (["Turismo sustentável de luxo e ecolodges"], "Motor económico com exigência ambiental rigorosa."),
            "fisheries": (["Economia azul (Blue Economy), atum e processamento marinho"], "ZEE marítima gigante com incentivos de transformação local."),
            "services": (["Serviços financeiros e consultoria profissional"], "Hub empresarial marítimo do Índico."),
            "technology": (["ICT, economia digital e conectividade submarina"], "Serviços digitais de alto valor."),
            "energy": (["Energias renováveis (solar flutuante/eólica)"], "Redução do custo elétrico insular."),
            "health": (["Saúde especializada e wellness"], "Diversificação de serviços."),
            "agriculture": (["Agricultura climática protegida e hidropónica"], "Incentivos para produção alimentar local."),
            "real_estate": (["Imobiliário turístico e comercial sustentável"], "Projetos de baixo impacto ambiental."),
            "education": (["Educação marinha, economia azul e formação superior"], "Desenvolvimento de competências."),
        },
        structural={
            "agriculture": (["Segurança alimentar e redução de importações alimentares"], "Elevadíssima dependência externa de bens alimentares."),
            "energy": (["Transição rápida para energias renováveis"], "Redução da importação de combustíveis fósseis."),
            "manufacturing": (["Diversificação económica para além do turismo"], "Nichos transformadores de pequeno porte e alto valor."),
            "water_sanitation": (["Dessalinização e gestão marinha/ambiental"], "Sustentabilidade insular perante alterações climáticas."),
        },
    ),
    "KM": _entry(
        "KM", "Comores", "KMF", "ANPI Comores", "https://www.anpi-comores.org/",
        promoted={
            "tourism": (["Turismo sustentável, artesanato e hotelaria insular"], "Incentivos Código de Investimentos para estâncias."),
            "fisheries": (["Economia azul, pescas oceânicas e cadeia de frio"], "Modernização da frota pesqueira e transformação."),
            "agriculture": (["Culturas aromáticas (ylang-ylang, baunilha, cravo) e alimentares"], "Exportação de nicho e agroprocessamento."),
            "services": (["Serviços financeiros e logística comercial"], "Apoio à formalização empresarial e comércio."),
            "manufacturing": (["Nichos industriais e transformação local de recursos"], "Unidades compactas de processamento."),
        },
        structural={
            "ports_maritime": (["Infraestruturas portuárias e ligação inter-ilhas"], "Superar fragmentação logística entre Grande Comore, Anjouan e Mohéli."),
            "airports": (["Conectividade aérea regional"], "Acesso turístico e carga aérea."),
            "energy": (["Energia fiável (solar/geotérmica/híbrida)"], "Estabilizar fornecimento elétrico nas ilhas."),
            "agriculture": (["Modernização agrícola e segurança alimentar"], "Reduzir dependência externa de bens essenciais."),
            "agroindustry": (["Transformação local para reduzir importações"], "Embalagem e processamento alimentar básico."),
        },
    ),
    # ------------------------------------------------------------------
    # Mercados Estratégicos Pan-Africanos (Nigéria, Ruanda, Egipto, Quénia, Senegal)
    # ------------------------------------------------------------------
    "NG": _entry(
        "NG", "Nigéria", "NGN", "NIPC Nigeria", "https://www.nipc.gov.ng/", is_sadc=False,
        promoted={
            "technology": (["Fintech, pagamentos instantâneos, IA e centros BPO/SaaS em Lagos/Abuja"], "Pioneer Status Tax Holiday (3–5 anos NIPC) e hubs de inovação."),
            "agroindustry": (["Processamento de mandioca, arroz, cacau, óleo de palma e fertilizantes"], "Special Agro-Industrial Processing Zones (SAPZ) com incentivos aduaneiros."),
            "manufacturing": (["Cimento, têxteis, farmacêutica, montagem automóvel e embalagens"], "Isenção CIT Pioneer Status e financiamento BOI a taxa preferencial."),
            "energy": (["Mini-redes solares, gás-to-power e energia distribuída industrial"], "Programa NEP/DFI e off-grid comercial."),
            "ports_maritime": (["Zonas Francas portuárias (Lekki Free Zone / Onne) e terminais de exportação"], "Isenções NEPZA Free Trade Zone."),
        },
        structural={
            "energy": (["Geração térmica/solar fiável e armazenamento BESS para indústria e PME"], "Défice crítico na rede nacional obriga a geração cativa."),
            "roads_bridges": (["Corredores rodoviários inter-estaduais e pontes logísticas"], "Alto volume de tráfego e escoamento norte-sul."),
            "water_sanitation": (["Estações de tratamento de água industrial e urbana"], "Procura crescente nas áreas metropolitanas."),
            "health": (["Produção farmacêutica local e hospitais de especialidade"], "Substituição de importações médicas."),
        },
    ),
    "RW": _entry(
        "RW", "Ruanda", "RWF", "RDB Rwanda", "https://rdb.rw/", is_sadc=False,
        promoted={
            "technology": (["Kigali Innovation City, Fintech, GovTech, IA e serviços BPO regionais"], "Taxa CIT preferencial 15% (ou 3% para HQs/Holding via KIFC/RDB)."),
            "tourism": (["Turismo MICE, eco-turismo de montanha e hotelaria executiva"], "Incentivos RDB para hotelaria e centros de conferência."),
            "manufacturing": (["Kigali Special Economic Zone (indústria ligeira, têxtil, electrónica)"], "Isenção aduaneira na importação de maquinaria e CIT reduzido para exportadores."),
            "agroindustry": (["Café especial, chá, horticultura de exportação e laticínios"], "Cadeias de valor premium voltadas para exportação EAC/Europa."),
            "airports": (["Bugesera International Airport & hub logístico aéreo da África Oriental"], "Parcerias PPP e carga refrigerada."),
        },
        structural={
            "energy": (["Renováveis (solar, metano do Lago Kivu, mini-hídricas)"], "Acompanhamento da expansão industrial e urbana."),
            "agriculture": (["Irrigação em encostas, fertilizantes e armazenagem pós-colheita"], "Produtividade intensiva pela limitação territorial."),
            "education": (["Engenharia, STEM, saúde e formação profissional"], "Sustentação do hub de serviços da África Oriental."),
        },
    ),
    "EG": _entry(
        "EG", "Egipto", "EGP", "GAFI Egypt", "https://www.investinegypt.gov.eg/", is_sadc=False,
        promoted={
            "energy": (["Hidrogénio verde, eólica/solar (Benban) e interconexões regionais"], "Zona Económica do Canal de Suez (SCZone) com incentivos Golden License."),
            "manufacturing": (["Automóvel, química, fertilizantes, farmacêutica, aço e têxteis"], "Redução tributária GAFI de 30%–50% do CAPEX elegível pela Lei do Investimento."),
            "ports_maritime": (["Hub logístico e bunkering do Canal de Suez (Ain Sokhna / East Port Said)"], "Zonas francas e concessões portuárias estratégicas."),
            "tourism": (["Resorts Mar Vermelho, turismo cultural (Cairo/Luxor) e MICE"], "Incentivos fiscais e concessão de solos turísticos."),
            "technology": (["Engenharia de software, datacenters, cabos submarinos e BPO multilingue"], "Subsídios à exportação de serviços digitais (ITIDA)."),
        },
        structural={
            "water_sanitation": (["Dessalinização de grande escala e reutilização de águas agrícolas"], "Prioridade nacional estratégica face à escassez hídrica."),
            "agriculture": (["Recuperação de terras desérticas, regadio de precisão e grãos"], "Segurança alimentar para >110M habitantes."),
            "transport": (["Ferrovia de alta velocidade, metro e logística portuária intermodal"], "Substituição e descongestionamento urbano/industrial."),
        },
    ),
    "KE": _entry(
        "KE", "Quénia", "KES", "KenInvest", "https://www.invest.go.ke/", is_sadc=False,
        promoted={
            "technology": (["Silicon Savannah: Fintech, Mobile Money, SaaS, AgriTech e datacenters verdes"], "Konza Technopolis e incentivos para datacenters e BPO."),
            "energy": (["Geotérmica (Rift Valley), eólica (Turkana) e solar industrial"], "Contratos PPA de longo prazo e transição >85% renovável."),
            "agroindustry": (["Chá, café, abacate/flores de exportação e processamento alimentar"], "Exportação EAC e acordos comerciais UE/EUA."),
            "tourism": (["Safari, turismo costeiro (Mombasa/Diani) e conferências em Nairobi"], "Isenções para equipamentos turísticos e ecolodges."),
            "ports_maritime": (["Corredor Norte (Porto de Mombasa / Lamu LAPSSET & SGR Ferroviário)"], "Integração logística para Uganda, Ruanda e RDC."),
        },
        structural={
            "water_sanitation": (["Abastecimento urbano (Nairobi/Mombasa) e barragens PPP"], "Crescimento metropolitano rápido."),
            "manufacturing": (["Têxteis EPZ, materiais de construção e farmacêutica regional"], "Substituição de importações industriais na EAC."),
            "agriculture": (["Irrigação resistente à seca e cadeias de frio pós-colheita"], "Resiliência climática rural."),
        },
    ),
    "SN": _entry(
        "SN", "Senegal", "XOF", "APIX Sénégal", "https://investinsenegal.sn/", is_sadc=False,
        promoted={
            "ports_maritime": (["Porto de Dakar, Porto em águas profundas de Ndayane & Corredor Dakar–Bamako"], "Zonas Económicas Especiais (ZES Diass/Diamniadio) com taxa CIT 15% e isenções aduaneiras."),
            "agroindustry": (["Amendoim, horticultura de exportação (Vale do Rio Senegal), pesca e laticínios"], "Agropoles du Sénégal e redução de importação alimentar."),
            "energy": (["Gás-to-power, solar PV e acesso eléctrico rural"], "Plano Senegal Emergente / Visão 2050."),
            "technology": (["Parque Tecnológico de Diamniadio, Fintech UEMOA e serviços francófonos"], "Incentivos fiscais ZES digitais."),
            "mining": (["Fosfatos, zircão, ouro e calcário/cimento"], "Código Mineiro e transformação local de fertilizantes."),
        },
        structural={
            "water_sanitation": (["Redes hídricas, dessalinização em Dakar e saneamento"], "Crescimento rápido de Dakar–Diamniadio–Thiès."),
            "roads_bridges": (["Auto-estradas, BRT e ligação ferroviária regional"], "Escoamento para o Mali e África Ocidental."),
            "health": (["Produção regional de vacinas/fármacos (Polo Pasteur Dakar) e clínicas"], "Polo médico de referência na UEMOA."),
        },
    ),
    "CI": _entry(
        "CI", "Côte d'Ivoire", "XOF", "CEPICI", "https://cepici.gouv.ci/", is_sadc=False,
        promoted={
            "agroindustry": (["Processamento local de cacau, caju, óleo de palma e borracha"], "Incentivos do Código de Investimento CEPICI e transformação agrícola."),
            "energy": (["Energia solar, biomassa de cacau e reforço da rede UEMOA"], "Hub energético da África Ocidental."),
            "manufacturing": (["Materiais de construção, embalagens e têxteis"], "Zonas industriais de Abidjan (PK24) e San-Pédro."),
        },
        structural={
            "ports_maritime": (["Porto Autónomo de Abidjan e San-Pédro"], "Escoamento regional Burkina/Mali."),
            "technology": (["Fintech UEMOA, pagamentos digitais e logística inteligente"], "Crescimento urbano de Abidjan."),
        },
    ),
    "CM": _entry(
        "CM", "Cameroon", "XAF", "API Cameroun", "https://investincameroon.net/", is_sadc=False,
        promoted={
            "agroindustry": (["Cacau, café, madeira certificada e agroalimentar CEMAC"], "Lei de incentivos ao investimento privado (isenções fiscais de instalação)."),
            "energy": (["Hidroelectricidade (Nachtigal/Sanaga) e solar distribuído"], "Défice energético industrial CEMAC."),
            "mining": (["Ferro (Mbalam), bauxite e materiais industriais"], "Diversificação não-petrolífera."),
        },
        structural={
            "ports_maritime": (["Porto de águas profundas de Kribi e Douala"], "Corredor estratégico Chade/RCA."),
            "transport": (["Corredores ferroviários e logística de frio"], "Integração regional CEMAC."),
        },
    ),
    "CV": _entry(
        "CV", "Cabo Verde", "CVE", "Cabo Verde TradeInvest", "https://cvtradeinvest.com/", is_sadc=False,
        promoted={
            "tourism": (["Turismo sustentável, resorts eco e turismo de negócios"], "Paridade fixa CVE/EUR e segurança jurídica."),
            "fisheries": (["Economia azul, aquacultura e conservação de pescado"], "Cluster marítimo do Mindelo."),
            "energy": (["Solar, eólica e dessalinização renovável"], "Meta de transição energética >50% renovável."),
        },
        structural={
            "technology": (["TechPark Cabo Verde, cabos submarinos e BPO lusófono"], "Hub digital atlântico."),
            "ports_maritime": (["Transbordo marítimo e estaleiros de São Vicente"], "Posição geoestratégica Europa–África–Américas."),
        },
    ),
    "ET": _entry(
        "ET", "Ethiopia", "ETB", "EIC Ethiopia", "https://www.investethiopia.gov.et/", is_sadc=False,
        promoted={
            "manufacturing": (["Parques industriais têxteis, couro e farmacêutica"], "Acesso ao mercado de >120M habitantes."),
            "agroindustry": (["Café especial, cereais, horticultura e laticínios"], "Transformação de valor acrescentado agrícola."),
            "energy": (["Hidroelectricidade, geotermia e exportação eléctrica regional"], "Energia de baixo custo na África Oriental."),
        },
        structural={
            "transport": (["Corredor ferroviário Adis Abeba–Djibouti e logística seca"], "Acesso marítimo estratégico."),
            "technology": (["Telecomunicações, fintech e serviços digitais"], "Liberalização recente do sector."),
        },
    ),
    "GA": _entry(
        "GA", "Gabon", "XAF", "ANPI-Gabon", "https://www.investingabon.ga/", is_sadc=False,
        promoted={
            "manufacturing": (["Transformação de madeira certificada (GSEZ Nkok)"], "ZEE Nkok com benefícios fiscais CEMAC."),
            "mining": (["Manganês, ferro e processamento metalúrgico local"], "Adição de valor antes da exportação."),
            "agroindustry": (["Óleo de palma, avicultura e segurança alimentar"], "Redução de importações alimentares."),
        },
        structural={
            "ports_maritime": (["Porto de Owendo e terminais especializados"], "Escoamento florestal e mineral."),
            "energy": (["Hidroelectricidade e gás para indústria"], "Fiabilidade energética industrial."),
        },
    ),
    "GH": _entry(
        "GH", "Ghana", "GHS", "GIPC Ghana", "https://gipc.gov.gh/", is_sadc=False,
        promoted={
            "agroindustry": (["Cacau processado, frutas, arroz e proteína avícola"], "Estratégia industrialização local e AfCFTA (sede em Acra)."),
            "mining": (["Ouro, bauxite e lítio com refinação local"], "Novas cadeias de valor de minerais críticos."),
            "technology": (["Fintech, hubs tecnológicos de Acra e serviços digitais"], "Ecossistema anglófono em forte expansão."),
        },
        structural={
            "ports_maritime": (["Portos de Tema e Takoradi"], "Corredor África Ocidental."),
            "energy": (["Gás-to-power, solar comercial e eficiência energética"], "Estabilidade industrial."),
        },
    ),
    "MA": _entry(
        "MA", "Morocco", "MAD", "AMDIE", "https://morocconow.com/", is_sadc=False,
        promoted={
            "manufacturing": (["Automóvel, aeronáutica e componentes eléctricos"], "Plataforma industrial África–Europa (Tanger Med)."),
            "energy": (["Energia solar (Noor), eólica e hidrogénio verde"], "Liderança continental em renováveis."),
            "agroindustry": (["Fertilizantes (fosfatos), citrinos e irrigação inteligente"], "Segurança alimentar africana."),
        },
        structural={
            "ports_maritime": (["Tanger Med e futuro porto Dakhla Atlantique"], "Principal hub logístico atlântico/mediterrâneo."),
            "tourism": (["Hotelaria, ecoturismo e infraestruturas Copa 2030"], "Crescimento acelerado de receitas externas."),
        },
    ),
    "UG": _entry(
        "UG", "Uganda", "UGX", "UIA Uganda", "https://www.ugandainvest.go.ug/", is_sadc=False,
        promoted={
            "agroindustry": (["Café, lacticínios, açúcar e processamento de grãos"], "Exportação regional para EAC/RDC."),
            "energy": (["Hidroelectricidade, solar rural e mini-redes"], "Integração da rede África Oriental."),
            "mining": (["Ouro, calcário, fosfatos e minerais industriais"], "Substituição de importações de cimento/fertilizantes."),
        },
        structural={
            "roads_bridges": (["Corredores rodoviários para Mombasa e Dar es Salaam"], "Ligação logística interior-costa."),
            "technology": (["Mobile money, agritech e serviços BPO"], "Base demográfica jovem e crescente."),
        },
    ),
}

# Agências pan-africanas fora da SADC para coerência continental completa
PAN_AFRICAN_AGENCIES: dict[str, tuple[str, str, str]] = {
    "NG": ("NIPC Nigeria", "https://www.nipc.gov.ng/", "NGN"),
    "KE": ("KenInvest", "https://www.invest.go.ke/", "KES"),
    "GH": ("GIPC Ghana", "https://gipc.gov.gh/", "GHS"),
    "SN": ("APIX Senegal", "https://investinsenegal.sn/", "XOF"),
    "CM": ("API Cameroon", "https://investincameroon.net/", "XAF"),
    "CI": ("CEPICI Côte d'Ivoire", "https://cepici.gouv.ci/", "XOF"),
    "ET": ("EIC Ethiopia", "https://www.investethiopia.gov.et/", "ETB"),
    "EG": ("GAFI Egypt", "https://www.investinegypt.gov.eg/", "EGP"),
    "MA": ("AMDIE Morocco", "https://morocconow.com/", "MAD"),
    "RW": ("RDB Rwanda", "https://rdb.rw/", "RWF"),
    "UG": ("UIA Uganda", "https://www.ugandainvest.go.ug/", "UGX"),
    "GA": ("ANPI Gabon", "https://www.investingabon.ga/", "XAF"),
}


def classify_country_sector(country: str | None, sector: str | None) -> dict[str, Any]:
    """Devolve classificação SADC/Pan-Africana automática para o par (País, Setor)."""
    cc = (country or "AO").strip().upper()
    sec = (sector or "other").strip().lower()

    if cc in SADC_COUNTRY_SECTOR_CATALOG:
        c_entry = SADC_COUNTRY_SECTOR_CATALOG[cc]
        sec_info = c_entry["sectors"].get(sec)
        if sec_info:
            tags = list(sec_info["tags"])
            p_niches = list(sec_info["promoted_niches_pt"])
            s_niches = list(sec_info["deficit_niches_pt"])
            p_note = sec_info["promoted_note_pt"]
            s_note = sec_info["deficit_note_pt"]
        else:
            tags = []
            p_niches = []
            s_niches = []
            p_note = ""
            s_note = ""

        parts: list[str] = []
        parts_en: list[str] = []
        if TAG_PROMOTED in tags:
            parts.append(
                f"Prioridade com Incentivos ({c_entry['agency_name']}): {p_note or 'elegível a incentivos e zonas económicas especiais.'}"
            )
            parts_en.append(
                f"State-Promoted Incentives ({c_entry['agency_name']}): eligible for SEZ, customs and fiscal incentives ({', '.join(p_niches) or sec})."
            )
        if TAG_STRUCTURAL_NEED in tags:
            parts.append(
                f"Procura Estrutural de Mercado: {s_note or 'substituição de importações e reforço de infraestruturas.'}"
            )
            parts_en.append(
                f"Structural Market Priority: import substitution & core infrastructure demand ({', '.join(s_niches) or sec})."
            )
        if not parts:
            parts.append(
                f"Enquadramento geral junto da {c_entry['agency_name']} ({c_entry['country_name_pt']}): elegível a regime padrão de investimento privado ou PPP sectorial."
            )
            parts_en.append(
                f"General private-investment / PPP regime via {c_entry['agency_name']} ({c_entry['country_name_pt']})."
            )

        return {
            "country": cc,
            "country_name_pt": c_entry["country_name_pt"],
            "sector": sec,
            "is_sadc": c_entry.get("is_sadc", True),
            "agency_name": c_entry["agency_name"],
            "agency_url": c_entry["agency_url"],
            "default_currency": c_entry["default_currency"],
            "tags": tags,
            "is_promoted": TAG_PROMOTED in tags,
            "is_structural_need": TAG_STRUCTURAL_NEED in tags,
            "is_dual_priority": TAG_PROMOTED in tags and TAG_STRUCTURAL_NEED in tags,
            "promoted_niches_pt": p_niches,
            "deficit_niches_pt": s_niches,
            "incentive_guidance_pt": p_note,
            "structural_guidance_pt": s_note,
            "advisory_summary_pt": " ".join(parts),
            "advisory_summary_en": " ".join(parts_en),
            "advisory_summary_fr": (
                f"Priorité nationale via {c_entry['agency_name']} ({c_entry['country_name_pt']}) : "
                f"éligible aux incitations ZES/investissements et forte demande structurelle."
            ),
        }

    agency_name, agency_url, def_ccy = PAN_AFRICAN_AGENCIES.get(
        cc, ("Agência Nacional de Investimento (AfCFTA)", "https://au-afcfta.org/", "USD")
    )
    # Regras continentais gerais para países africanos fora da SADC
    infra_or_deficit = sec in {
        "energy", "roads_bridges", "ports_maritime", "airports",
        "water_sanitation", "agriculture", "agroindustry", "manufacturing", "health",
    }
    promoted_core = sec in {
        "agriculture", "agroindustry", "manufacturing", "energy",
        "mining", "technology", "tourism", "ports_maritime",
    }
    tags: list[str] = []
    if promoted_core:
        tags.append(TAG_PROMOTED)
    if infra_or_deficit:
        tags.append(TAG_STRUCTURAL_NEED)

    return {
        "country": cc,
        "country_name_pt": cc,
        "sector": sec,
        "is_sadc": False,
        "agency_name": agency_name,
        "agency_url": agency_url,
        "default_currency": def_ccy,
        "tags": tags,
        "is_promoted": TAG_PROMOTED in tags,
        "is_structural_need": TAG_STRUCTURAL_NEED in tags,
        "is_dual_priority": TAG_PROMOTED in tags and TAG_STRUCTURAL_NEED in tags,
        "promoted_niches_pt": [],
        "deficit_niches_pt": [],
        "incentive_guidance_pt": f"Incentivos ZEE / AfCFTA enquadrados pela {agency_name}." if TAG_PROMOTED in tags else "",
        "structural_guidance_pt": "Substituição de importações e reforço da capacidade produtiva/infraestrutural continental." if TAG_STRUCTURAL_NEED in tags else "",
        "advisory_summary_pt": f"Mercado Africano (AfCFTA) apoiado por {agency_name} — alinhado a prioridades de industrialização e segurança infraestrutural.",
        "advisory_summary_en": f"African Market (AfCFTA) backed by {agency_name} — aligned with industrialization and infrastructure development priorities.",
    }


def build_sadc_metadata_payload() -> dict[str, Any]:
    """Estrutura enxuta para /api/v1/projects/metadata (filtros e badges no frontend)."""
    agencies: dict[str, dict[str, Any]] = {}
    matrix: dict[str, dict[str, Any]] = {}

    for cc, data in SADC_COUNTRY_SECTOR_CATALOG.items():
        agencies[cc] = {
            "country": cc,
            "country_name_pt": data["country_name_pt"],
            "agency_name": data["agency_name"],
            "agency_url": data["agency_url"],
            "default_currency": data["default_currency"],
            "is_sadc": data.get("is_sadc", True),
        }
        matrix[cc] = {
            sec: {
                "tags": info["tags"],
                "promoted_niches_pt": info["promoted_niches_pt"],
                "deficit_niches_pt": info["deficit_niches_pt"],
                "promoted_note_pt": info["promoted_note_pt"],
                "deficit_note_pt": info["deficit_note_pt"],
            }
            for sec, info in data["sectors"].items()
        }

    for cc, (agency_name, agency_url, def_ccy) in PAN_AFRICAN_AGENCIES.items():
        if cc in agencies:
            continue
        agencies[cc] = {
            "country": cc,
            "agency_name": agency_name,
            "agency_url": agency_url,
            "default_currency": def_ccy,
            "is_sadc": False,
        }

    return {
        "agencies": agencies,
        "country_sector_matrix": matrix,
        "classification_tags": [
            {
                "code": TAG_PROMOTED,
                "label_pt": "Promovido c/ Incentivos Estatais",
                "label_en": "State-Promoted w/ Incentives",
                "label_fr": "Prioritaire avec incitations d'État",
                "description_pt": "Prioridade oficial da agência de investimento (ZEEs, isenções fiscais, exportação/IDE).",
            },
            {
                "code": TAG_STRUCTURAL_NEED,
                "label_pt": "Necessidade Estrutural / Défice",
                "label_en": "Structural Deficit / Priority Need",
                "label_fr": "Besoin structurel / Déficit d'offre",
                "description_pt": "Défice de oferta, gargalo de infraestruturas, substituição de importações ou PPP/DFI.",
            },
        ],
    }
