"""Negociação de idioma HTTP (`Accept-Language`) e localização trilingue (PT/EN/FR) de respostas de erro."""

from __future__ import annotations

import re
from typing import Literal

from flask import request

LangCode = Literal["pt", "en", "fr"]

_HTTP_MESSAGES: dict[str, tuple[str, str, str]] = {
    "database_unavailable": (
        "Falha temporária na ligação à base de dados. Tente novamente.",
        "Temporary database connection failure. Please try again.",
        "Panne temporaire de connexion à la base de données. Veuillez réessayer.",
    ),
    "database_error": (
        "Erro na base de dados",
        "Database error",
        "Erreur de base de données",
    ),
    "pgrst205": (
        "Tabela não encontrada no Supabase. Execute as migrations em migrations/supabase/ no SQL Editor.",
        "Table not found in Supabase. Run the migrations in migrations/supabase/ via SQL Editor.",
        "Table introuvable dans Supabase. Exécutez les migrations de migrations/supabase/ dans le SQL Editor.",
    ),
    "validation_error": (
        "Dados inválidos",
        "Invalid data",
        "Données invalides",
    ),
    "not_found": (
        "Recurso não encontrado",
        "Resource not found",
        "Ressource introuvable",
    ),
    "internal_error": (
        "Erro interno do servidor",
        "Internal server error",
        "Erreur interne du serveur",
    ),
}

_EXACT_TRANSLATIONS: dict[str, tuple[str, str]] = {
    "Credenciais inválidas": ("Invalid credentials", "Identifiants invalides"),
    "Email inválido": ("Invalid email address", "Adresse e-mail invalide"),
    "Logout efetuado com sucesso": ("Signed out successfully", "Déconnexion réussie"),
    "Refresh token inválido ou expirado": ("Invalid or expired refresh token", "Jeton de rafraîchissement invalide ou expiré"),
    "Token inválido ou expirado": ("Invalid or expired token", "Jeton invalide ou expiré"),
    "Não autenticado": ("Authentication required", "Authentification requise"),
    "Acesso negado": ("Access denied", "Accès refusé"),
    "Acesso não autorizado": ("Unauthorized access", "Accès non autorisé"),
    "Conta criada com sucesso. Aguarde aprovação de um administrador antes de entrar.": (
        "Account created successfully. Please wait for administrator approval before signing in.",
        "Compte créé avec succès. Veuillez attendre l'approbation d'un administrateur avant de vous connecter.",
    ),
    "Sem permissão": ("Permission denied", "Autorisation refusée"),
    "Montante inválido": ("Invalid amount", "Montant invalide"),
    "Estado inválido": ("Invalid status", "Statut invalide"),
    "Ficheiro vazio.": ("Empty file.", "Fichier vide."),
    "Ficheiro em falta": ("Missing file", "Fichier manquant"),
    "Anexo não encontrado.": ("Attachment not found.", "Pièce jointe introuvable."),
    "Conta pendente de aprovação": ("Account pending approval", "Compte en attente d'approbation"),
    "Não tem acesso a este projeto": ("You do not have access to this project", "Vous n'avez pas accès à ce projet"),
    "Não tem acesso a este projecto": ("You do not have access to this project", "Vous n'avez pas accès à ce projet"),
    "Não tem permissão para editar este projeto": ("You do not have permission to edit this project", "Vous n'avez pas l'autorisation de modifier ce projet"),
    "Projeto só pode ser editado quando o status é Rascunho": ("Project can only be edited while in Draft status", "Le projet ne peut être modifié qu'au statut Brouillon"),
    "Indique o ticker da cotada.": ("Please provide the listed equity ticker.", "Veuillez indiquer le ticker de la valeur cotée."),
    "Indique target_code e alert_type válido.": ("Provide a valid target_code and alert_type.", "Veuillez fournir un target_code et un alert_type valides."),
    "O montante do desembolso excede o limite aprovado do financiamento.": ("Disbursement amount exceeds approved financing limit.", "Le montant du décaissement dépasse le plafond approuvé."),
    "Funcionalidade exclusiva do Terminal ViabilizA+ Markets. Active um Passe 24h–7d ou subscrição em /planos.": (
        "Exclusive to ViabilizA+ Markets Terminal. Activate a 24h–7d Pass or subscription at /planos.",
        "Réservé au Terminal ViabilizA+ Markets. Activez un Pass 24h–7j ou un abonnement sur /planos.",
    ),
    "Simulador de choques macro-fiscais AEO disponível a partir dos planos Markets Institucional / Business. Actualize em /planos.": (
        "AEO macro-fiscal shock simulator is available from Markets Institutional / Business plans. Upgrade at /planos.",
        "Simulateur de chocs macro-fiscaux AEO disponible à partir des plans Markets Institutionnel / Business. Mettez à niveau sur /planos.",
    ),
}

_PREFIX_TRANSLATIONS: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r"^(.+) não encontrado:\s*(.+)$", re.IGNORECASE),
        r"\1 not found: \2",
        r"\1 introuvable : \2",
    ),
    (
        re.compile(r"^(.+) não encontrado(?:\((.+)\))?$", re.IGNORECASE),
        r"\1 not found",
        r"\1 introuvable",
    ),
    (
        re.compile(r"^Sem permissão para (.+)$", re.IGNORECASE),
        r"Permission denied to \1",
        r"Autorisation refusée pour \1",
    ),
    (
        re.compile(r"^Limite de (\d+) (.+) atingido", re.IGNORECASE),
        r"Limit of \1 \2 reached",
        r"Limite de \1 \2 atteinte",
    ),
]


def get_request_lang() -> LangCode:
    """Resolve PT/EN/FR a partir de query param `?lang=` ou header `Accept-Language`."""
    try:
        q_lang = (request.args.get("lang") or request.args.get("language") or "").strip().lower()
        header_lang = (request.headers.get("Accept-Language") or "").strip().lower()
    except RuntimeError:
        return "pt"
    raw = q_lang or header_lang
    if raw.startswith("fr") or ",fr" in raw or ";fr" in raw:
        return "fr"
    if raw.startswith("en") or ",en" in raw or ";en" in raw:
        return "en"
    return "pt"


def http_msg(key: str, lang: LangCode) -> str:
    triple = _HTTP_MESSAGES.get(key)
    if not triple:
        return key
    idx = 0 if lang == "pt" else (1 if lang == "en" else 2)
    return triple[idx]


def localize_api_error_message(message: str, lang: LangCode) -> str:
    if lang == "pt" or not message:
        return message
    if message in _EXACT_TRANSLATIONS:
        en_txt, fr_txt = _EXACT_TRANSLATIONS[message]
        return en_txt if lang == "en" else fr_txt
    for pat, en_tmpl, fr_tmpl in _PREFIX_TRANSLATIONS:
        if pat.match(message):
            return pat.sub(en_tmpl if lang == "en" else fr_tmpl, message)
    return message
