"""Motor determinístico de classificação de erros e sugestão automática de correcção."""

from __future__ import annotations

import re
from typing import Any

_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


def infer_module_from_path(path: str, explicit_module: str | None = None) -> str:
    if explicit_module and explicit_module.strip():
        return explicit_module.strip().lower()[:48]
    p = (path or "").lower()
    if "/reports" in p or "/verify/report" in p:
        return "reports"
    if "/ingestion" in p or "/budget" in p or "/costs" in p:
        return "ingestion"
    if "/analysis" in p or "/monte-carlo" in p or "/sensitivity" in p or "/scenarios" in p:
        return "analysis"
    if "/ipo" in p:
        return "ipo"
    if "/connect" in p or "/prices" in p or "/project/costing" in p:
        return "connect"
    if "/markets" in p or "/aeo" in p:
        return "markets"
    if "/academia" in p:
        return "academia"
    if "/subscriptions" in p or "/plans" in p or "/webhooks/appypay" in p or "/erp-billing" in p:
        return "subscriptions"
    if "/imports" in p:
        return "imports"
    if "/financier" in p or "/office" in p:
        return "office"
    if "/auth" in p:
        return "auth"
    if "/projects" in p:
        return "projects"
    return "system"


def infer_project_id_from_path(path: str) -> str | None:
    m = re.search(r"/projects/(" + _UUID_RE.pattern + ")", path or "")
    if m:
        return m.group(1)
    return None


def diagnose_error(
    *,
    module: str,
    http_status: int | None,
    error_code: str | None,
    error_message: str,
    endpoint: str | None = None,
    exc_type: str | None = None,
) -> dict[str, str]:
    """Devolve categoria, severidade, causa raiz, acção sugerida ao Admin e mensagem pronta p/ cliente."""
    msg = (error_message or "").strip()
    low = msg.lower()
    code = (error_code or "").lower()
    status = int(http_status or 500)

    # 1. Falha de infra / base de dados
    if code in ("database_unavailable", "database_error") or status == 503 or "pgrst" in low:
        return {
            "error_category": "database_unavailable",
            "severity": "critical",
            "root_cause_pt": "Interrupção momentânea na comunicação com o Supabase PostgreSQL ou schema desactualizado.",
            "suggested_fix_pt": (
                "Verificar o estado do Supabase, confirmar migrations pendentes (se código PGRST) e validar "
                "variáveis SUPABASE_URL / DATABASE_URL no Vercel."
            ),
            "client_message_pt": (
                "Detectámos uma instabilidade temporária no servidor de dados e já estamos a estabilizar. "
                "Por favor, aguarde 1 minuto e volte a tentar."
            ),
        }

    # 2. Erro interno 500 inesperado (Relatórios vs Geral)
    if status >= 500 or code == "internal_error":
        if module == "reports":
            return {
                "error_category": "pdf_render_failure",
                "severity": "critical",
                "root_cause_pt": (
                    f"Falha inesperada durante a renderização/compilação do relatório bancário ({exc_type or '500'}): {msg[:180]}"
                ),
                "suggested_fix_pt": (
                    "1) Abrir o projecto indicado em modo Administrador; 2) Verificar se existe análise financeira recente "
                    "e dados de empresa completos; 3) Inspecionar o traceback abaixo (ReportLab/WeasyPrint/DOCX/Storage)."
                ),
                "client_message_pt": (
                    "Identificámos uma falha técnica ao gerar o seu dossier bancário e a nossa equipa já está a analisar o ficheiro do projecto. "
                    "Entraremos em contacto em breve com o documento validado."
                ),
            }
        return {
            "error_category": "server_500_unexpected",
            "severity": "critical",
            "root_cause_pt": f"Excepção não tratada no backend ({exc_type or 'InternalError'}): {msg[:180]}",
            "suggested_fix_pt": (
                "Analisar o traceback capturado no cartão do incidente e reproduzir o pedido com o mesmo utilizador/projecto."
            ),
            "client_message_pt": (
                "Notámos um erro inesperado no processamento do seu pedido. A nossa equipa técnica já recebeu o alerta automático e está a corrigir."
            ),
        }

    # 3. Erros de Relatórios & Dossier (4xx)
    if module == "reports":
        if "análise" in low or "analysis" in low or "indicador" in low or "calcule" in low:
            return {
                "error_category": "missing_prerequisites",
                "severity": "medium",
                "root_cause_pt": "O cliente tentou gerar relatório bancário antes de executar o cálculo da Análise Financeira (VPL/TIR).",
                "suggested_fix_pt": (
                    "Confirmar no projecto se os custos já foram lançados e orientar o utilizador para o Passo 3 (Análise Financeira → Calcular Viabilidade)."
                ),
                "client_message_pt": (
                    "Para gerar o relatório bancário, aceda primeiro ao separador «Análise Financeira» do seu projecto e clique em «Calcular Viabilidade»."
                ),
            }
        if "orçamento" in low or "budget" in low or "custo" in low or "item" in low:
            return {
                "error_category": "stale_budget_or_zero_items",
                "severity": "medium",
                "root_cause_pt": "Faltam itens de custo, orçamento aprovado ou existe divergência entre custos vivos e orçamento.",
                "suggested_fix_pt": (
                    "Verificar se o cliente concluiu o Passo 2 (Ingestão Automática de Custos / Orçamento) ou clicar em 'Regenerar Ingestão'."
                ),
                "client_message_pt": (
                    "Antes de emitir o documento final, verifique se já adicionou ou importou os custos no Passo 2 («Custos & Orçamento») e aprovou o orçamento."
                ),
            }
        if "plano" in low or "assinatura" in low or "/planos" in low or status == 403:
            return {
                "error_category": "plan_limit_or_entitlement",
                "severity": "low",
                "root_cause_pt": "O cliente tentou exportar um formato/template bancário não incluído no seu plano actual.",
                "suggested_fix_pt": (
                    "Confirmar o plano activo em Gestão de Utilizadores e oferecer activação/upgrade para Starter ou Business conforme necessidade."
                ),
                "client_message_pt": (
                    "Este modelo de relatório institucional requer o plano Starter ou superior. Pode activar directamente em /planos."
                ),
            }

    # 4. Ingestão Automática / Scraping
    if module == "ingestion":
        if "replace_existing" in low or "já tem itens" in low:
            return {
                "error_category": "stale_budget_or_zero_items",
                "severity": "low",
                "root_cause_pt": "O utilizador executou a Ingestão Automática num projecto que já possuía itens sem confirmar substituição.",
                "suggested_fix_pt": "Sem erro de sistema: o cliente apenas precisa de marcar a opção 'Substituir itens existentes'.",
                "client_message_pt": (
                    "O seu projecto já tinha custos gravados. Se desejar recalcular os preços do zero, assinale a opção «Substituir itens existentes»."
                ),
            }
        if "sem preço" in low or "timeout" in low or "quota" in low or "scraping" in low:
            return {
                "error_category": "external_feed_timeout",
                "severity": "high",
                "root_cause_pt": f"Falha/limite na pesquisa de preços para um insumo do sector ({msg[:140]}).",
                "suggested_fix_pt": (
                    "Verificar se o insumo existe em `cost_market_prices` (Africa Cost DB) ou se o utilizador atingiu o limite mensal de scraping do plano."
                ),
                "client_message_pt": (
                    "Um dos itens não devolveu cotação automática neste instante. Pode usar os valores de referência setoriais ou introduzir o preço manualmente."
                ),
            }

    # 5. Limites de Plano / Quotas API / Gating (Qualquer módulo)
    if (
        "limite" in low
        or "quota" in low
        or "/planos" in low
        or "plano" in low
        or status == 403
        or code == "authorization_error"
    ):
        return {
            "error_category": "plan_limit_or_entitlement",
            "severity": "medium",
            "root_cause_pt": f"Bloqueio por regra de plano, quota API mensal ou permissão ({module}): {msg[:150]}",
            "suggested_fix_pt": (
                "Rever o plano actual do cliente em Gestão → Utilizadores/Assinaturas. Oportunidade comercial proactiva de upgrade."
            ),
            "client_message_pt": (
                "Verificámos que atingiu o limite do seu plano actual nesta funcionalidade. A nossa equipa comercial pode ajudá-lo a desbloquear em /planos."
            ),
        }

    # 6. Pagamentos & AppyPay
    if module == "subscriptions":
        return {
            "error_category": "validation_input",
            "severity": "high",
            "root_cause_pt": f"Erro no fluxo de checkout/pagamento AppyPay: {msg[:180]}",
            "suggested_fix_pt": (
                "Conferir o estado do pagamento em Gestão → Pagamentos e verificar credenciais/ambiente AppyPay (TST vs Produção)."
            ),
            "client_message_pt": (
                "Houve um impedimento ao processar o seu pagamento. A nossa equipa já verificou o pedido e pode enviar uma nova referência ou activar assim que confirmar."
            ),
        }

    # 7. Erros Frontend Runtime
    if module == "frontend":
        return {
            "error_category": "client_runtime_error",
            "severity": "high",
            "root_cause_pt": f"Erro de execução no navegador do cliente em `{endpoint or 'UI'}`: {msg[:180]}",
            "suggested_fix_pt": (
                "Inspecionar a stack trace do navegador abaixo para identificar componente afectado e corrigir no próximo release do frontend."
            ),
            "client_message_pt": (
                "Detectámos uma falha visual no seu ecrã e já estamos a corrigi-la. Experimente actualizar a página (F5) enquanto aplicamos a melhoria."
            ),
        }

    # 8. Autenticação / Validação genérica
    if status == 401 or code == "authentication_error":
        return {
            "error_category": "auth_error",
            "severity": "low",
            "root_cause_pt": f"Sessão expirada, chave API inválida ou credenciais rejeitadas: {msg[:150]}",
            "suggested_fix_pt": "Apenas monitorizar se houver picos repetidos para o mesmo email (pode indicar bloqueio de conta ou senha esquecida).",
            "client_message_pt": "A sua sessão expirou ou as credenciais precisam ser renovadas. Utilize «Recuperar palavra-passe» se necessário.",
        }

    return {
        "error_category": "validation_input",
        "severity": "medium" if status >= 400 else "low",
        "root_cause_pt": f"Erro de validação ou pré-requisito no módulo «{module}»: {msg[:180]}",
        "suggested_fix_pt": (
            "Verificar os dados submetidos pelo utilizador nos detalhes do incidente e orientar o preenchimento correcto."
        ),
        "client_message_pt": (
            f"O sistema assinalou uma validação pendente: «{msg[:140]}». Ajuste esse dado e tente novamente."
        ),
    }
