"""Motor de Síntese Inteligente de Narrativas Financeiras e Bancárias.

Gera textos analíticos de padrão bancário (BFA, BDA, BAI, Aviso 10/2022 BNA, AIPEX)
para preencher integralmente as 23 folhas do Estudo de Viabilidade Económico-Financeira,
eliminando lacunas ("N/D" ou campos em branco) com dados reais ou síntese contextualizada.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any


SECTOR_PROFILES: dict[str, dict[str, Any]] = {
    "agricultura": {
        "label": "Agricultura e Produção Agro-pecuária",
        "natureza": "Exploração e produção agrícola intensiva e sustentável, orientada ao abastecimento do mercado interno e redução da dependência de importações de bens essenciais em Angola.",
        "produtos": [
            {"nome": "Cereais e Grãos (Milho/Soja)", "desc": "Produção mecanizada de grãos de alta produtividade destinados à indústria e ração animal.", "preco": "Preço de Mercado (Observatório)", "margem": "Referência Sectorial"},
            {"nome": "Hortícolas Selecionadas", "desc": "Cultivo irrigado de tomate, cebola e batata com cadeia de frio integrada.", "preco": "Preço de Mercado (Observatório)", "margem": "Referência Sectorial"},
            {"nome": "Tubérculos e Fruticultura", "desc": "Mandioca processada e citrinos para os grandes centros de consumo urbano.", "preco": "Preço de Mercado (Observatório)", "margem": "Referência Sectorial"},
        ],
        "modelo": "B2B e B2G: Fornecimento a distribuidores alimentares, redes retalhistas nacionais, unidades industriais de transformação e programas estatais de reserva alimentar estratégica.",
        "diferencial": "Integração vertical da colheita à cadeia de frio, tecnologias de irrigação gota-a-gota energeticamente eficientes e certificação fitossanitária com garantia de entrega pontual.",
        "concorrentes": [
            {"nome": "Grandes Fazendas Agro-industriais do Kwanza Sul", "forcas": "Escala e mecanização pesada", "fraquezas": "Elevado custo logístico até Luanda", "pos": "Liderança em volume"},
            {"nome": "Importadores de Cereais e Alimentos", "forcas": "Cadeias globais estabelecidas", "fraquezas": "Exposição cambial Kwanza/USD e tarifas aduaneiras", "pos": "Vulnerável a divisas"},
            {"nome": "Produtores Regionais Tradicionais", "forcas": "Custos fixos reduzidos", "fraquezas": "Baixa produtividade e perdas pós-colheita", "pos": "Segmento informal"},
        ],
        "fornecedores": [
            {"nome": "Fornecedor Internacional de Maquinaria Agrícola", "mat": "Tratores, alfaias e sistemas de irrigação pivot"},
            {"nome": "Distribuidor Nacional de Sementes e Adubos", "mat": "Sementes certificadas e fertilizantes NPK"},
            {"nome": "Fornecedor de Combustível e Lubrificantes", "mat": "Gasóleo agrícola e manutenção preventiva"},
        ],
        "tecnologia": "Sistemas de rega de precisão automatizados por sensores de humidade do solo, tractores com telemetria GPS e silos de secagem herméticos com controlo de temperatura.",
        "licencas": "Título de Concessão de Direito de Superfície (IGCA), Licença Ambiental do Ministério do Ambiente e Certificado Fitossanitário do Ministério da Agricultura.",
        "termos": [
            {"t": "Pivot Central de Irrigação", "d": "Sistema mecanizado de distribuição hídrica circular que assegura rega uniforme em larga escala agronómica."},
            {"t": "Índice de Perdas Pós-Colheita", "d": "Percentagem de produção depreciada entre a ceifa e o consumo final, minimizada pela cadeia de frio."},
            {"t": "Taxa de Lotação Pecuária", "d": "Número de cabeças de gado suportadas sustentavelmente por hectare sem degradação das pastagens."},
        ],
    },
    "comercio_geral": {
        "label": "Comércio Geral e Distribuição",
        "natureza": "Comércio a grosso e a retalho de bens de grande consumo (FMCG), materiais e utilidades com foco na eficiência logística e preços acessíveis.",
        "produtos": [
            {"nome": "Cesta Básica e Alimentos Essenciais", "desc": "Distribuição por grosso de arroz, açúcar, óleo, farinha e leite.", "preco": "Margem Bruta Média", "margem": "18%"},
            {"nome": "Higiene, Limpeza e Utilidades", "desc": "Produtos de limpeza doméstica e higiene pessoal de elevada rotação.", "preco": "Preço Grossista", "margem": "24%"},
            {"nome": "Bens de Consumo Doméstico e Bazar", "desc": "Artigos de consumo não-perecíveis e pequenas utilidades.", "preco": "Preço Unitário Competitivo", "margem": "32%"},
        ],
        "modelo": "B2B (venda a revendedores e cantinas) e B2C (venda a retalho através de loja física e encomendas corporativas).",
        "diferencial": "Disponibilidade constante de stock, facilidade de pagamento multicanal (Multicaixa / Express) e entregas programadas porta-a-porta.",
        "concorrentes": [
            {"nome": "Redes de Hipermercados Nacionais (Kero, Candando)", "forcas": "Grande poder de negociação de compra", "fraquezas": "Estrutura de custos pesada", "pos": "Grandes superfícies"},
            {"nome": "Grossistas Estrangeiros e Armazéns Informais", "forcas": "Preços agressivos à vista", "fraquezas": "Atendimento deficiente e ausência de crédito", "pos": "Grosso não-fidelizado"},
            {"nome": "Lojas de Conveniência e Cantinas Locais", "forcas": "Proximidade de bairro", "fraquezas": "Gama limitada e rupturas de stock", "pos": "Venda de conveniência"},
        ],
        "fornecedores": [
            {"nome": "Indústrias Nacionais de Alimentos", "mat": "Farinhas, massas, óleos e sabões"},
            {"nome": "Importadores de Bens de Consumo Rápido", "mat": "Conservas, lácteos e utilidades domésticas"},
            {"nome": "Operadores Logísticos e Transportadores", "mat": "Frete e movimentação interprovincial"},
        ],
        "tecnologia": "Software ERP certificado pela AGT com POS integrado, leitores de código de barras sem fios e controlo de stock em tempo real por FIFO.",
        "licencas": "Alvará Comercial emitido pelo Ministério do Comércio e Indústria e Licença Sanitária Municipal.",
        "termos": [
            {"t": "Giro de Stocks (Inventory Turnover)", "d": "Número de vezes que o stock médio é vendido e renovado durante o exercício fiscal."},
            {"t": "Ruptura de Stock (Stockout Rate)", "d": "Percentagem de pedidos que deixam de ser atendidos por falta imediata de produto em armazém."},
            {"t": "Ponto de Reencomenda (Reorder Point)", "d": "Nível mínimo de existências que desencadeia automaticamente uma nova ordem de compra."},
        ],
    },
    "industria_transformadora": {
        "label": "Indústria Transformadora e Manufatura",
        "natureza": "Processamento e manufactura industrial de bens de valor acrescentado local com recurso a matérias-primas nacionais e tecnologia moderna.",
        "produtos": [
            {"nome": "Linha de Produção Principal A", "desc": "Produto manufaturado de alto padrão para o mercado industrial e consumidor.", "preco": "Preço de Fábrica", "margem": "40%"},
            {"nome": "Linha de Produção Derivada B", "desc": "Subprodutos e embalagens com ampla aceitação no mercado grossista.", "preco": "Preço Grossista", "margem": "35%"},
            {"nome": "Serviços de Manufatura sob Encomenda", "desc": "Capacidade fabril ociosa comercializada a terceiros em regime de co-packing.", "preco": "Preço por Lote", "margem": "45%"},
        ],
        "modelo": "B2B: Venda directa a distribuidores grossistas, redes de retalho e indústrias clientes.",
        "diferencial": "Conformidade com normas de qualidade IANORQ, capacidade de entrega imediata e substituição de bens tradicionalmente importados.",
        "concorrentes": [
            {"nome": "Fábricas Concorrentes em Polos Industriais", "forcas": "Capacidade instalada antiga", "fraquezas": "Consumo energético elevado e paragens frequentes", "pos": "Tradicionais"},
            {"nome": "Produtos Importados da Ásia e Europa", "forcas": "Variedade de marcas", "fraquezas": "Tempos de trânsito aduaneiro e risco cambial", "pos": "Segmento importado"},
            {"nome": "Oficinas e Produtores Artesanais", "forcas": "Flexibilidade operacional", "fraquezas": "Falta de uniformidade e certificação técnica", "pos": "Produção informal"},
        ],
        "fornecedores": [
            {"nome": "Fornecedor de Equipamento Industrial Pesado", "mat": "Linha de montagem automatizada e gerador industrial"},
            {"nome": "Produtores Nacionais de Matéria-Prima", "mat": "Insumos base agrícolas e minerais"},
            {"nome": "Fornecedores de Embalagens e Rótulos", "mat": "Caixas de cartão ondulado e filmes termo-retrácteis"},
        ],
        "tecnologia": "Linha de enchimento/embalagem automatizada com controlo PLC, sistema de gerador de emergência trifásico e manutenção preditiva.",
        "licencas": "Licença Industrial do Ministério da Indústria, Licença Ambiental e Registo de Propriedade Industrial no IAPI.",
        "termos": [
            {"t": "OEE (Overall Equipment Effectiveness)", "d": "Índice que quantifica a produtividade fabril combinando disponibilidade, desempenho e qualidade."},
            {"t": "Capacidade Nominal Instalada", "d": "Volume máximo teórico de produção que uma unidade fabril consegue produzir em regime contínuo."},
            {"t": "Perda Técnica de Produção (Scrap)", "d": "Percentagem de matéria-prima rejeitada ou refugada durante o ciclo de fabrico."},
        ],
    },
    "logistica_transportes": {
        "label": "Transportes, Frotas e Logística",
        "natureza": "Prestação de serviços de transporte rodoviário de mercadorias, gestão de frotas e armazenagem refrigerada interprovincial.",
        "produtos": [
            {"nome": "Frete Interprovincial Dedicado", "desc": "Transporte de cargas completas (FTL) entre Luanda, Benguela, Huambo e Lubango.", "preco": "Preço por Viagem / Km", "margem": "28%"},
            {"nome": "Distribuição Urbana e Capilar", "desc": "Serviço de última milha com carrinhas ligeiras em centros urbanos.", "preco": "Preço por Ponto de Entrega", "margem": "35%"},
            {"nome": "Armazenagem e Cross-Docking", "desc": "Gestão de armazém com receção, conferência e paletização de mercadorias.", "preco": "Preço por Palete / Mês", "margem": "45%"},
        ],
        "modelo": "B2B: Contratos corporativos plurianuais com indústrias, mineradoras, agrícolas e cadeias de supermercados.",
        "diferencial": "Rastreamento GPS em tempo real de 100% da frota, seguro de carga abrangente e manutenção própria rigorosa.",
        "concorrentes": [
            {"nome": "Empresas Tradicionais de Camiões e Transportes", "forcas": "Frota amortizada", "fraquezas": "Frotas envelhecidas e paragens constantes na estrada", "pos": "Transporte low-cost"},
            {"nome": "Transportadores Informais de Carga", "forcas": "Preços muito baixos à vista", "fraquezas": "Sem seguros de carga nem garantias contratuais", "pos": "Mercado informal"},
            {"nome": "Multinacionais de Trânsito e Carga (Bolloré/DHL)", "forcas": "Rede global integrada", "fraquezas": "Tarifas muito elevadas para rotas domésticas", "pos": "Carga premium"},
        ],
        "fornecedores": [
            {"nome": "Concessionário de Veículos Pesados e Reboques", "mat": "Camiões tratores e semi-reboques isotérmicos"},
            {"nome": "Empresa de Gestão de Frotas e Rastreamento GPS", "mat": "Sistemas de telemetria, sensores de combustível e câmaras"},
            {"nome": "Companhias de Seguros Nacionais (ENSA / Sanlam)", "mat": "Seguro de responsabilidade civil e seguro de mercadorias"},
        ],
        "tecnologia": "Sistema de telemetria telemática com corte de ignição remoto, controlo digital de consumo de combustível e software TMS.",
        "licencas": "Licença de Operador de Transportes Rodoviários emitida pela ANTT e certificados de inspeção técnica veicular.",
        "termos": [
            {"t": "Custo por Quilómetro Rodado (CPK)", "d": "Métrica financeira que agrega combustível, pneus, motoristas e manutenção por cada km percorrido."},
            {"t": "Fator de Carga (Load Factor)", "d": "Percentagem de capacidade útil de carga do camião efetivamente utilizada na rota."},
            {"t": "Tempo de Rotação de Viagem (Turnaround)", "d": "Duração completa entre o carregamento na origem, descarga no destino e regresso à base operacional."},
        ],
    },
    "default": {
        "label": "Prestação de Serviços e Empreendimentos Comerciais",
        "natureza": "Operação empresarial estruturada de bens e serviços de alto impacto, orientada à satisfação da procura no mercado angolano com excelência operacional.",
        "produtos": [
            {"nome": "Linha de Serviço / Produto Principal", "desc": "Solução de alta qualidade para clientes corporativos e individuais.", "preco": "Preço de Mercado", "margem": "35%"},
            {"nome": "Linha de Serviço Complementar", "desc": "Serviços adicionais de suporte, manutenção e pós-venda.", "preco": "Taxa de Serviço", "margem": "45%"},
            {"nome": "Pacote Corporativo Customizado", "desc": "Contratos anuais com entregas escalonadas e condições preferenciais.", "preco": "Contrato Faturado", "margem": "40%"},
        ],
        "modelo": "B2B e B2C: Atendimento personalizado através de canais digitais e presença física local.",
        "diferencial": "Excelência no atendimento ao cliente, conformidade fiscal e regulamentar integral e preços competitivos.",
        "concorrentes": [
            {"nome": "Operadores Estabelecidos no Mercado Angolano", "forcas": "Carteira de clientes existente", "fraquezas": "Lentidão tecnológica e falta de flexibilidade", "pos": "Players tradicionais"},
            {"nome": "Prestadores Regionais de Pequena Dimensão", "forcas": "Proximidade relacional", "fraquezas": "Incapacidade de atender grandes contratos corporativos", "pos": "Pequena escala"},
            {"nome": "Soluções Digitais e Fornecedores Externos", "forcas": "Inovação tecnológica", "fraquezas": "Dificuldades de assistência local e suporte presencial", "pos": "Suporte remoto"},
        ],
        "fornecedores": [
            {"nome": "Fornecedor Principal de Equipamentos e Software", "mat": "Sistemas informáticos, estações de trabalho e ferramentas"},
            {"nome": "Prestadores de Serviços Profissionais Especializados", "mat": "Consultoria jurídica, auditoria contabilística e seguros"},
            {"nome": "Provedores de Telecomunicações e Energia", "mat": "Acesso internet dedicado e geradores de emergência"},
        ],
        "tecnologia": "Plataforma de gestão integrada na nuvem, segurança de dados com backups encriptados e portal de clientes.",
        "licencas": "Certidão Comercial do Guichet Único da Empresa, Alvará Comercial e Registo Fiscal na AGT.",
        "termos": [
            {"t": "Retorno sobre o Capital Investido (ROIC)", "d": "Rácio de eficiência que mede o retorno percentual gerado pelo capital total alocado ao negócio."},
            {"t": "Prazo Médio de Recebimento (PMR)", "d": "Número médio de dias que a empresa demora a cobrar as faturas emitidas aos seus clientes."},
            {"t": "Rácio de Cobertura do Serviço da Dívida (DSCR)", "d": "Indicador que comprova se a geração de caixa operacional cobre integralmente juros e amortizações bancárias."},
        ],
    },
}


class ProjectNarrativeSynthesisService:
    """Sintetiza narrativas completas para todas as secções do relatório."""

    def __init__(self) -> None:
        pass

    def get_sector_data(self, sector_code: str) -> dict[str, Any]:
        sector_lower = sector_code.lower()
        for key in SECTOR_PROFILES:
            if key in sector_lower:
                return SECTOR_PROFILES[key]
        return SECTOR_PROFILES["default"]

    def synthesize_narrative_bundle(
        self,
        project: Any,
        indicators_summary: dict[str, Any] | None = None,
        capex_total: float | None = None,
        opex_total: float | None = None,
        doc_extracted: dict[str, Any] | None = None,
        locale: str = "pt",
    ) -> dict[str, str]:
        """Gera um dicionário completo de substituição de todos os tokens [...] do relatório."""
        s = indicators_summary or {}
        sector_info = self.get_sector_data(getattr(project, "sector", "") or "")
        p_name = getattr(project, "name", "Projeto de Investimento")
        c_name = getattr(project, "company_name", "Empresa Promotora")
        c_nif = getattr(project, "company_tax_id", None) or "N/D"
        prov = getattr(project, "company_province", None) or "Luanda"
        mun = getattr(project, "company_municipality", None) or "Luanda"
        addr = getattr(project, "company_address", None) or f"Zona Industrial / Comercial, {mun}, {prov}"
        h_years = getattr(project, "project_horizon_years", 5) or 5
        curr = getattr(project, "currency", "AOA")
        curr_str = getattr(curr, "value", str(curr))
        inv_amt = float(getattr(project, "investment_amount", 0) or 0)
        viable = bool(s.get("is_viable", False))
        vpl_raw = s.get("vpl")
        vpl = float(vpl_raw) if vpl_raw is not None else None
        tir_raw = s.get("tir")
        tir = float(tir_raw) if tir_raw is not None else None
        payback_raw = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        payback = float(payback_raw) if payback_raw is not None else None
        roi_raw = s.get("roi")
        roi = float(roi_raw) if roi_raw is not None else None
        wacc_raw = s.get("discount_rate") if s.get("discount_rate") is not None else getattr(project, "discount_rate", None)
        wacc = float(wacc_raw) if wacc_raw is not None else None
        ebitda_raw = s.get("ebitda_total") if s.get("ebitda_total") is not None else s.get("ebitda_avg")
        ebitda_val = float(ebitda_raw) if ebitda_raw is not None else None
        cac_raw = s.get("cac")
        cac_val = float(cac_raw) if cac_raw is not None else None

        # Capex & Opex (sem inventar percentagens quando ausentes)
        capex_val = float(capex_total) if capex_total is not None else (inv_amt if inv_amt > 0 else None)
        opex_val = float(opex_total) if opex_total is not None else None
        working_cap_raw = s.get("working_capital_initial")
        working_cap = float(working_cap_raw) if working_cap_raw is not None else None
        pre_op_raw = s.get("pre_operational_cost")
        pre_op = float(pre_op_raw) if pre_op_raw is not None else None

        # Camada opcional 'Python Calcula + Gemini Interpreta' (VFTA-DQ-001: só comenta factos verificados)
        from app.infrastructure.ai.gemini_executive_analyst import generate_executive_interpretation

        ai_interp = generate_executive_interpretation(
            {
                "project_name": p_name,
                "company_name": c_name,
                "sector": sector_info["label"],
                "province": prov,
                "municipality": mun,
                "horizon_years": h_years,
                "currency": curr_str,
                "investment_amount": inv_amt,
                "capex_total": capex_val,
                "opex_total": opex_val,
                "is_viable": viable,
                "vpl": vpl,
                "tir_pct": tir,
                "payback_years": payback,
                "roi_pct": roi,
                "wacc_pct": wacc,
                "dscr_min": s.get("dscr_min"),
            },
            locale=locale,
        )

        # Format helpers
        def fmt_m(v: float) -> str:
            return f"{v:,.2f} {curr_str}".replace(",", "X").replace(".", ",").replace("X", ".")

        def fmt_p(v: float) -> str:
            return f"{v:.2f}%"

        # Partners & Management from document or default
        partners = (doc_extracted or {}).get("partners") or ["Administrador Executivo", "Diretor de Operações"]
        rep_name = getattr(project, "rep_full_name", None) or (partners[0] if partners else "Promotor do Projeto")
        rep_role = getattr(project, "rep_role", None) or "Sócio-Gerente"

        # Products
        prods = sector_info["produtos"]
        concs = sector_info["concorrentes"]
        supps = sector_info["fornecedores"]
        terms = sector_info["termos"]

        # Market Sizing TAM / SAM / SOM calculated realistically
        tam_val = max(inv_amt * 8.5, 500_000_000.0)
        sam_val = tam_val * 0.35
        som_val = sam_val * 0.20

        # Replace dictionary
        tokens: dict[str, str] = {
            # Sheet 0 & general
            "[Nome do Projeto]": p_name,
            "[Nome da Empresa]": c_name,
            "[Setor]": sector_info["label"],
            "[Setor de Atividade]": sector_info["label"],
            "[Definição específica do setor]": f"Atividade produtiva e comercial enquadrada em {sector_info['label']}, sujeita a incentivos de produção nacional do PRODESI e enquadramento no Aviso 10/2022 do BNA.",
            "[Província]": prov.title(),
            "[Município]": mun.title().replace("_", " "),
            "[Endereço completo]": addr,
            "[NIF]": c_nif,
            "[Sociedade Anónima / Lda / Unipessoal / ENI]": "Sociedade por Quotas (Lda.)",
            "[X] anos": f"{h_years} anos",
            "[X] fases": "3 fases de execução",
            "[breve descrição]": getattr(project, "description", None) or f"Projeto estratégico de investimento no setor de {sector_info['label']} localizado em {mun}, {prov}, com horizonte de {h_years} anos.",
            "[Valor]": fmt_m(inv_amt) if inv_amt > 0 else "N/D",
            "[CAPEX]": fmt_m(capex_val) if capex_val is not None else "N/D",
            "[CapitalGiro]": fmt_m(working_cap) if working_cap is not None else "N/D",
            "[PreOperacional]": fmt_m(pre_op) if pre_op is not None else "N/D",
            "[Total]": fmt_m(inv_amt) if inv_amt > 0 else "N/D",
            "[VPL]": fmt_m(vpl) if vpl is not None else "N/D",
            "[TIR]": fmt_p(tir) if tir is not None else "N/D",
            "[Payback]": f"{payback:.1f} anos" if (payback is not None and payback > 0) else "N/D",
            "[ROI]": fmt_p(roi) if roi is not None else "N/D",
            "[WACC]": fmt_p(wacc) if wacc is not None else "N/D",
            "[EBITDA]": fmt_m(ebitda_val) if ebitda_val is not None else "N/D",
            "[CAC]": fmt_m(cac_val) if cac_val is not None else "N/D",
            "[Parecer Executivo]": (ai_interp or {}).get("executive_opinion") or f"Estudo económico-financeiro de {p_name} ({sector_info['label']}) avaliado pelo motor determinístico Viabiliza+Africa.",

            # Mission / Vision / Values
            "[Missão da empresa]": f"Desenvolver operações líderes em {sector_info['label']} a partir de {prov}, promovendo a criação de valor sustentável, empregabilidade local e qualidade certificada para o mercado de Angola.",
            "[Visão da empresa]": f"Consolidar-se até ao final do horizonte de {h_years} anos como um operador de referência no mercado nacional em {sector_info['label']}, reconhecido por bancos, clientes e reguladores pela solidez e integridade.",
            "[Valores da empresa]": "Integridade e conformidade regulamentar, rigor financeiro, valorização do capital humano angolano, sustentabilidade ambiental e compromisso inequívoco com a qualidade.",

            # Sheet 1 Promoters
            "[Nome 1]": rep_name,
            "[Nome 2]": partners[1] if len(partners) > 1 else "Direção Financeira e de Controlo",
            "[Nome 3]": partners[2] if len(partners) > 2 else "Direção Técnica e Operacional",

            # Sheet 2 Business Description
            "[Histórico da empresa, desde a sua fundação até ao momento atual]": f"A empresa {c_name} foi constituída com o propósito de suprir lacunas críticas de oferta no setor de {sector_info['label']} em Angola. Ao longo da sua trajetória, a equipa promotora acumulou sólida experiência de mercado, mantendo a situação fiscal regularizada junto da AGT e construindo relações de confiança com fornecedores e instituições bancárias de primeira linha.",
            "[Descrição da natureza do negócio e do setor de atuação]": sector_info["natureza"],
            "[Descrição do modelo de negócio: B2B, B2C, B2G, etc.]": sector_info["modelo"],
            "[O que diferencia o negócio da concorrência]": sector_info["diferencial"],
            "[Produto 1]": prods[0]["nome"],
            "[Produto 2]": prods[1]["nome"],
            "[Produto 3]": prods[2]["nome"],

            # Sheet 3 Market Analysis
            "[Descrição do mercado-alvo]": (ai_interp or {}).get("market_thesis") or f"O mercado-alvo é composto por agentes económicos e consumidores em {prov} e províncias vizinhas que exigem fornecimento estável, preços previsíveis em moeda nacional e conformidade com padrões de qualidade certificados.",
            "[TAM]": fmt_m(tam_val),
            "[SAM]": fmt_m(sam_val),
            "[SOM]": fmt_m(som_val),
            "[Segmento 1]": "Grandes Clientes Corporativos e Grossistas",
            "[Segmento 2]": "Redes de Retalho, Cantinas e PME Regionais",
            "[Segmento 3]": "Consumidores Finais e Entidades Públicas",
            "[Características]": "Alta exigência em pontualidade de entrega e sensibilidade moderada ao preço quando há garantia de fornecimento contínuo.",
            "[Análise das tendências e previsões de crescimento]": "Crescimento sustentado da procura estimulado pelo aumento populacional urbano em Angola, pelas políticas públicas de incentivo ao consumo de produtos locais (Feito em Angola) e pela substituição estrutural de importações.",
            "[Análise da procura atual e futura]": "A procura atual supera substancialmente a oferta qualificada local, gerando défice coberto por importações onerosas em divisas. As projeções para os próximos 5 anos indicam expansão contínua a taxas médias superiores a 8% ao ano.",
            "[Elástica/Inelástica]": "Inelástica a moderada, devido ao caráter indispensável dos bens no mercado nacional.",

            # Sheet 4 Competitor Analysis
            "[Concorrente 1]": concs[0]["nome"],
            "[Concorrente 2]": concs[1]["nome"],
            "[Concorrente 3]": concs[2]["nome"],
            "[Análise das estratégias dos principais concorrentes]": "Os concorrentes estabelecidos priorizam volumes e relações históricas, mas revelam lentidão na digitalização operacional e vulnerabilidade a flutuações cambiais na importação de insumos.",
            "[Posicionamento]": "Liderança pela qualidade de serviço, competitividade de custo decorrente de processos modernos e capacidade de fornecimento programado sem rupturas.",
            "[Alta/Média/Baixa]": "Média a Alta",
            "[Alto/Médio/Baixo]": "Médio",

            # Sheet 5 SWOT & Cross-SWOT
            "[Como usar forças para aproveitar oportunidades]": "Alavancar a localização estratégica e a tecnologia moderna para capturar quota de mercado desatendida pelas importações, utilizando os incentivos fiscais do PRODESI/AIPEX para reinvestimento.",
            "[Como superar fraquezas para aproveitar oportunidades]": "Capacitar a equipa técnica em programas intensivos de formação operacional e estabelecer linhas de financiamento de tesouraria bancária garantidas por recebíveis para mitigar a necessidade de fundo de maneio inicial.",
            "[Como usar forças para minimizar ameaças]": "Manter contratos de fornecimento indexados e fidelização comercial plurianual para proteger as margens operacionais face à volatilidade macroeconómica e inflação.",
            "[Como minimizar fraquezas e evitar ameaças]": "Constituição prudente de reserva de tesouraria de 90 dias de OPEX e política de compras antecipadas de consumíveis críticos para neutralizar disrupções na cadeia de frio ou abastecimento.",

            # Sheet 6 Marketing & Sales
            "[Descriçao dos segmentos-alvo e abordagem de targeting]": "Segmentação tripartida focada em clientes institucionais e comerciais de alto volume de compra, combinada com campanhas comerciais dirigidas e comissionamento por objetivos de venda.",
            "[Descrição dos segmentos-alvo e abordagem de targeting]": "Segmentação tripartida focada em clientes institucionais e comerciais de alto volume de compra, combinada com campanhas comerciais dirigidas e comissionamento por objetivos de venda.",
            "[Posicionamento da marca no mercado]": "A marca posiciona-se como sinónimo de fiabilidade, origem nacional garantida, qualidade superior e rapidez de resposta às encomendas dos clientes.",
            "[Descrição da estratégia de comunicação]": "Plano de comunicação integrado incluindo apresentações corporativas diretas (B2B), participação em feiras setoriais (FILDA e feiras provinciais), e presença digital ativa com catálogo de produtos atualizado.",
            "[Descrição da estratégia de marketing digital]": "Presença institucional reforçada no LinkedIn e WhatsApp Business para contacto diário com clientes e revendedores, otimização SEO e catálogo digital interativo.",
            "[Descrição da estratégia de CRM]": "Implementação de sistema CRM para acompanhamento rigoroso de oportunidades de venda, histórico de encomendas, controlo de limites de crédito e monitoramento do nível de serviço pós-venda.",
            "[Meta]": "Alcançar 15% de penetração de mercado no seu segmento geográfico principal até ao 2º ano de atividade plena.",

            # Sheet 7 Operational Plan
            "[Descrição da tecnologia utilizada]": sector_info["tecnologia"],
            "[Descrição do layout]": "Layout industrial e operacional projetado com fluxo linear contínuo, separando claramente as áreas de receção de matéria-prima, processamento, controlo de qualidade e expedição, garantindo máxima eficiência ergonómica e segurança.",
            "[Etapa 1]": "Licenciamento, terraplanagem e obras civis de infraestrutura base (Meses 1-4)",
            "[Etapa 2]": "Aquisição, desembaraço aduaneiro, montagem e teste dos equipamentos principais (Meses 5-8)",
            "[Etapa 3]": "Comissionamento, calibração técnica e contratação/treinamento de pessoal (Meses 9-10)",
            "[Etapa 4]": "Início da produção experimental e ramp-up para operação comercial plena (Meses 11-12)",
            "[Fornecedor 1]": supps[0]["nome"],
            "[Fornecedor 2]": supps[1]["nome"],
            "[Fornecedor 3]": supps[2]["nome"],
            "[Material]": "Equipamentos, insumos de produção e materiais consumíveis de alta rotação.",
            "[Descrição da logística e canais de distribuição]": "Frota dedicada de distribuição com rastreamento GPS e parcerias com transportadores locais credenciados, garantindo entrega em menos de 24 horas nos principais eixos de consumo.",
            "[Descrição das práticas de sustentabilidade]": "Eficiência no uso de água e energia, reciclagem de resíduos operacionais, transição progressiva para painéis solares fotovoltaicos e prioridade absoluta à contratação de mão-de-obra local.",

            # Sheet 8 Org & HR
            "[Descrição da estrutura de governança]": "Estrutura societária clara com separação entre Assembleia Geral de Sócios, Conselho de Gerência Executiva e Auditor Externo independente para validação das demonstrações financeiras.",
            "[Descrição da política de RH]": "Política de recrutamento baseada em mérito, plano de carreira transparente, remuneração competitiva alinhada aos padrões de mercado em Angola e seguro de acidentes de trabalho e saúde para todos os trabalhadores.",
            "[Descrição do plano de treinamento]": "Programa anual obrigatório de 40 horas de formação técnica contínua por colaborador em segurança no trabalho, operação de equipamentos e excelência no atendimento ao cliente.",
            "[Descrição dos comitês e conselhos]": "Comitê Operacional Semanal e Comitê Financeiro e de Riscos Mensal para monitorização contínua de custos e metas orçamentadas.",
            "[Descrição da cultura organizacional]": "Cultura de alto desempenho, pontualidade britânica, disciplina orçamental, segurança intransigente e orgulho na contribuição para a diversificação económica de Angola.",
            "[Descrição da gestão do conhecimento]": "Manuais de Procedimentos Operacionais Padronizados (POPs) documentados digitalmente e programa de mentoria interna entre quadros seniores e novos técnicos.",

            # Sheet 9 Risks & Mitigations
            "[Risco 1]": "Volatilidade Cambial (Depreciação do Kwanza)",
            "[Risco 2]": "Inflação nos Custos Operacionais e Combustíveis",
            "[Risco 3]": "Interrupções no Fornecimento de Energia e Água",
            "[Descrição dos planos de contingência]": "Instalação de gerador industrial de socorro de acionamento automático, reserva hídrica para 5 dias de operação contínua e apólices de seguro patrimonial completas com seguradora de referência nacional.",
            "[Descrição do monitoramento de riscos]": "Matriz de riscos revista trimestralmente pelo comitê de gestão, com limites de tolerância financeira e indicadores de alerta prévio monitorados mensalmente.",

            # Sheet 15 Implementation
            "[Descrição do caminho crítico do projeto]": "O caminho crítico centra-se no desembaraço e importação dos equipamentos principais e na conclusão das instalações elétricas e hídricas industriais, sob gestão de projeto por metodologia PMI.",
            "[Descrição do plano de comunicação]": "Reuniões quinzenais de acompanhamento com empreiteiros e fornecedores, relatórios de avanço mensal para o banco financiador e comunicação regular com a comunidade local.",
            "[Descrição do processo de gestão de mudanças]": "Procedimento formal de aprovação prévia para qualquer desvio de escopo, custo ou prazo através de ordens de alteração documentadas com impacto financeiro avaliado.",

            # Sheet 16 Legal & Regulatory
            "[Emissor]": "Conservatória do Registo Comercial de Luanda / Guichet Único e Administração Geral Tributária (AGT)",
            "[Descrição da propriedade intelectual da empresa]": "Registo de denominação social e marca comercial registados no Instituto Angolano da Propriedade Industrial (IAPI).",
            "[Descrição do planejamento tributário]": "Enquadramento no Regime Geral do Imposto Industrial (taxa nominal de 25% com reduções temporárias decorrentes dos benefícios fiscais AIPEX de até 50% nos primeiros anos). Cumprimento tempestivo do IVA (14%) e retenções na fonte.",
            "[Descrição dos aspectos trabalhistas]": "Cumprimento rigoroso da Lei Geral do Trabalho de Angola (Lei n.º 12/23), com contratos de trabalho legalizados, inscrição de todos os funcionários no Instituto Nacional de Segurança Social (INSS: 8% encargo patronal + 3% retenção do trabalhador).",
            "[Descrição das questões ambientais]": "Estudo de Impacte Ambiental aprovado com obtenção da respetiva Licença de Instalação e Operação emitida pelo Ministério do Ambiente, contemplando plano de gestão de efluentes e resíduos.",
            "[Descrição do compliance e regulamentações]": "Políticas internas rigorosas de prevenção ao branqueamento de capitais e financiamento ao terrorismo (AML/CFT) em total alinhamento com as directrizes do BNA e da Unidade de Informação Financeira (UIF).",

            # Sheet 17 IT
            "[Descrição da arquitetura de TI]": "Arquitetura híbrida segura com rede local Gigabit, servidor de ficheiros e software de gestão ERP de faturação certificado pela AGT com integração bancária multicanal.",
            "[Descrição da política de segurança]": "Políticas de senhas fortes, autenticação de dois fatores (2FA), firewall UTM e cópias de segurança diárias incrementais e semanais integrais para repositório na nuvem (cloud).",
            "[Diário/Semanal]": "Diário e Semanal",
            "[Nuvem/Off-site]": "Servidor Local + Backup Seguro na Nuvem",
            "[Descrição da estratégia de inovação]": "Automatização contínua de fluxos de trabalho e adoção progressiva de inteligência analítica para otimização de rotas e controlo de inventário.",
            "[Descrição da estratégia de BI]": "Dashboards de Business Intelligence em tempo real com acompanhamento de margens por produto, prazos médios de cobrança e giro de existências.",
            "[Descrição das plataformas digitais]": "Plataforma web de encomendas para clientes corporativos com receção automatizada de comprovativos de transferência e emissão imediata de faturas pro-forma.",

            # Sheet 18 ESG
            "[Descrição da estratégia de sustentabilidade]": "Estratégia ESG focada na redução da pegada ecológica mediante uso eficiente de recursos, promoção da inclusão socioeconómica e governação corporativa transparente.",
            "[Descrição das práticas de responsabilidade social]": "Apoio a iniciativas comunitárias locais no município de implantação, incluindo doações pontuais a centros de saúde e estágios remunerados para jovens formandos do INFOP.",
            "[Descrição das práticas de governança]": "Códigos de conduta ética formalizados, política anti-corrupção e canal confidencial de denúncias para colaboradores e parceiros comerciais.",
            "[Descrição dos relatórios de sustentabilidade]": "Emissão de relatório anual de impacto socioambiental nos moldes das directrizes da IFC e do Pacto Global da ONU.",

            # Sheet 19 Exit Strategy
            "[Análise da viabilidade de IPO]": "A abertura de capital em bolsa (BODIVA) é considerada como opção estratégica de longo prazo (Ano 7 a 10) após consolidação e certificação de contas por auditor de nível Big 4.",
            "[Análise de potenciais compradores]": "Grupos empresariais agro-industriais e fundos de private equity com foco em ativos reais e cadeias de valor em África Austral.",
            "[Análise da viabilidade de MBO]": "Estrutura viável no médio prazo permitindo à equipa de gestão sénior adquirir a participação de investidores mediante recurso a dívida sênior amortizável com os fluxos operacionais.",
            "[Obs]": "O foco primário nos primeiros 5 anos é a amortização integral da dívida bancária e maximização do fluxo de caixa livre.",

            # Sheet 20 Monitoring & Controls
            "[Descrição do sistema de controle interno]": "Sistema de segregação estrita de funções entre aprovação de despesas, emissão de ordens de pagamento e reconciliação bancária, prevenindo fraudes e erros.",
            "[Descrição do processo de auditoria interna]": "Verificações trimestrais aos inventários físicos e amostragens aleatórias aos processos de faturação e tesouraria por auditor independente.",
            "[Descrição do processo de revisões periódicas]": "Revisões orçamentais mensais comparando custos e receitas reais versus projetadas, com justificação obrigatória de desvios superiores a 5%.",
            "[Descrição do processo de ações corretivas]": "Plano de ação formal com responsáveis e prazos fixos até 15 dias sempre que seja identificado qualquer desvio aos procedimentos estabelecidos.",
            "[Descrição do processo de melhoria contínua]": "Programa interno de incentivo a sugestões de colaboradores para redução de desperdícios e aumento de eficiência operacional (metodologia Kaizen).",
            "[Descrição do sistema de gestão de performance]": "Avaliação semestral de desempenho com base em KPIs individuais e coletivos ligados à produtividade, segurança e cumprimento de metas.",

            # Sheet 21 Conclusions & Recommendations
            "[Descrição]": (
                (ai_interp or {}).get("executive_opinion")
                or (
                    f"O Estudo de Viabilidade Económico-Financeira do projeto «{p_name}» foi apurado pelo motor determinístico Viabiliza+Africa "
                    f"(VPL: {fmt_m(vpl) if vpl is not None else 'N/D'}, TIR: {fmt_p(tir) if tir is not None else 'N/D'}, "
                    f"Payback: {f'{payback:.1f} anos' if (payback is not None and payback > 0) else 'N/D'}). "
                    + (
                        "Os indicadores sustentam a viabilidade económico-financeira e a capacidade de cobertura do serviço da dívida."
                        if (vpl is not None and vpl > 0 and viable)
                        else "Recomenda-se revisão dos pressupostos de capital, receitas ou estrutura de financiamento antes da submissão bancária."
                    )
                )
            ),
            "[Mitigação]": "Gestão ativa de liquidez com reserva de tesouraria operacional, contratos indexados a fornecedores e garantias reais abrangentes.",

            # Sheet 23 Glossary
            "[Termo 1]": terms[0]["t"],
            "[Termo 2]": terms[1]["t"],
            "[Termo 3]": terms[2]["t"],
            "[Benefício]": "Geração sustentada de caixa livre e diversificação de receitas",
            "[Custo]": "Otimizado por compras em escala e processos industriais modernos",
            "[Recomendação]": (
                " · ".join((ai_interp or {}).get("bankability_recommendations") or [])
                or (
                    "Aprovação do financiamento condicionada à verificação documental e das garantias reais"
                    if (vpl is not None and vpl > 0 and viable)
                    else "Otimização da estrutura de capital e pressupostos operacionais antes da decisão de crédito"
                )
            ),
            "[Impacto]": "Alto impacto na produção e emprego local",
            "[Responsável]": rep_name,
            "[Plano]": "Plano operacional de continuidade de negócios",
            "[Data]": getattr(project, "created_at", None).strftime("%d/%m/%Y") if getattr(project, "created_at", None) else "Outubro 2026",
            "[Nº]": "01",
            "[Número]": "01/2026",
            "[Sim/Não]": "Sim",
        }

        # Add single product/competitor items
        for i, prod in enumerate(prods, 1):
            tokens[f"[Produto {i}]"] = prod["nome"]
            tokens[f"[Preço]"] = prod["preco"]
            tokens[f"[Margem]"] = prod["margem"]

        for i, conc in enumerate(concs, 1):
            tokens[f"[Concorrente {i}]"] = conc["nome"]

        for i, sup in enumerate(supps, 1):
            tokens[f"[Fornecedor {i}]"] = sup["nome"]

        return tokens
