"""Camada 'Python Calcula + Gemini Interpreta' para relatórios executivos de viabilidade.

Regras de governança VFTA-DQ-001:
- 100% dos números (VAL, TIR, MTIR, WACC, DSCR, LLCR, Payback, CAPEX, OPEX, Monte Carlo)
  são calculados EXCLUSIVAMENTE pelo motor Python determinístico.
- O Gemini recebe um JSON fechado e verificado com esses resultados exactos e redige apenas
  interpretação executiva cruzada, tese de mercado específica do negócio, SWOT, riscos e
  recomendações de bancabilidade — PROIBIDO inventar ou alterar qualquer valor numérico.
- Cache LRU em memória por SHA-256 (até 128 estudos) para que re-downloads de PDF/DOCX/PPTX
  custem $0 e respondam em < 2 ms.
- Fallback silencioso (`return None`) quando `GEMINI_API_KEY` não está configurada ou em erro.
"""

from __future__ import annotations

from collections import OrderedDict
import hashlib
import json
import os
from typing import Any

import requests

_CACHE_MAX_ENTRIES = 128
_INSIGHT_CACHE: OrderedDict[str, dict[str, Any]] = OrderedDict()

_SYSTEM_INSTRUCTION_PT = (
    "És um Economista Sénior e Director de Crédito Bancário (padrão COMFAR / IFC / BDA / BFA / AIPEX) "
    "do ecossistema Viabiliza+Africa. Recebes um JSON fechado com indicadores financeiros JÁ CALCULADOS "
    "por motor determinístico Python. REGRAS ABSOLUTAS (VFTA-DQ-001): "
    "1) NUNCA alteres, recalcules ou inventes números que não estejam no JSON fornecido. "
    "2) Escreve em Português institucional, conciso, sem clichés genéricos nem linguagem promocional. "
    "3) Cruza rentabilidade (VAL, TIR vs WACC), liquidez/serviço da dívida (DSCR, LLCR, Payback) "
    "e contexto real do país/província/sector do projecto. "
    "4) Devolve EXCLUSIVAMENTE um objecto JSON válido com as chaves: "
    "executive_opinion (string, 2-4 frases incisivas para comité de crédito), "
    "market_thesis (string, 2-3 frases específicas do produto e mercado real), "
    "bankability_recommendations (lista de 3 strings accionáveis e concretas), "
    "swot (objecto com listas strengths, weaknesses, opportunities, threats — 3 itens cada), "
    "risks (lista de 4 objectos com chaves code, title, severity [alta|média|baixa], mitigation)."
)

_SYSTEM_INSTRUCTION_EN = (
    "You are a Senior Economist and DFI Credit Director (UNIDO COMFAR / IFC / AfDB standard) "
    "for Viabiliza+Africa. You receive a closed JSON payload of financial metrics ALREADY COMPUTED "
    "by a deterministic Python engine. STRICT RULES (VFTA-DQ-001): "
    "1) NEVER alter, recalculate, or fabricate any number not present in the provided JSON. "
    "2) Write in concise, institutional English without generic boilerplate. "
    "3) Cross-analyze profitability (NPV, IRR vs WACC), debt service (DSCR, LLCR, Payback), "
    "and the specific country/sector context. "
    "4) Return EXCLUSIVELY a valid JSON object with keys: "
    "executive_opinion (string, 2-4 crisp sentences for a credit committee), "
    "market_thesis (string, 2-3 sentences tailored to the actual product and market), "
    "bankability_recommendations (array of 3 concrete actionable strings), "
    "swot (object with arrays strengths, weaknesses, opportunities, threats — 3 items each), "
    "risks (array of 4 objects with keys code, title, severity [high|medium|low], mitigation)."
)


def is_gemini_analyst_enabled() -> bool:
    return bool((os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY") or "").strip())


def _clean_str_list(raw: Any, limit: int = 4) -> list[str]:
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        s = str(item or "").strip()
        if s:
            out.append(s[:360])
        if len(out) >= limit:
            break
    return out


def _normalize_response(parsed: dict[str, Any]) -> dict[str, Any] | None:
    exec_op = str(parsed.get("executive_opinion") or "").strip()
    if not exec_op or len(exec_op) < 25:
        return None
    market_thesis = str(parsed.get("market_thesis") or "").strip()
    recs = _clean_str_list(parsed.get("bankability_recommendations"), limit=4)

    raw_swot = parsed.get("swot") if isinstance(parsed.get("swot"), dict) else {}
    swot = {
        "strengths": _clean_str_list(raw_swot.get("strengths"), limit=4),
        "weaknesses": _clean_str_list(raw_swot.get("weaknesses"), limit=4),
        "opportunities": _clean_str_list(raw_swot.get("opportunities"), limit=4),
        "threats": _clean_str_list(raw_swot.get("threats"), limit=4),
    }

    raw_risks = parsed.get("risks") if isinstance(parsed.get("risks"), list) else []
    risks: list[dict[str, str]] = []
    for idx, r in enumerate(raw_risks[:5]):
        if not isinstance(r, dict):
            continue
        title = str(r.get("title") or "").strip()
        mitigation = str(r.get("mitigation") or "").strip()
        if not title or not mitigation:
            continue
        sev_raw = str(r.get("severity") or "média").strip().lower()
        severity = sev_raw if sev_raw in ("alta", "média", "baixa", "high", "medium", "low") else "média"
        code = str(r.get("code") or f"risk_{idx + 1}").strip()[:40]
        risks.append({"code": code, "title": title[:120], "severity": severity, "mitigation": mitigation[:300]})

    return {
        "executive_opinion": exec_op[:1200],
        "market_thesis": market_thesis[:900],
        "bankability_recommendations": recs,
        "swot": swot,
        "risks": risks,
        "engine": "python_deterministic+gemini",
    }


def generate_executive_interpretation(
    facts: dict[str, Any],
    *,
    locale: str = "pt",
    timeout: float = 12.0,
) -> dict[str, Any] | None:
    """Gera interpretação executiva via Gemini 2.5 Flash sobre factos calculados pelo Python.

    Devolve `None` se `GEMINI_API_KEY` não estiver configurada ou se houver falha externa,
    garantindo fallback determinístico sem nunca interromper a geração do relatório.
    """
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY") or "").strip()
    if not api_key:
        return None

    norm_locale = "en" if str(locale or "pt").strip().lower().startswith("en") else "pt"
    model = (os.getenv("GEMINI_ANALYST_MODEL") or "gemini-2.5-flash").strip()

    canonical = json.dumps({"locale": norm_locale, "model": model, "facts": facts}, sort_keys=True, default=str)
    cache_key = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if cache_key in _INSIGHT_CACHE:
        _INSIGHT_CACHE.move_to_end(cache_key)
        return dict(_INSIGHT_CACHE[cache_key])

    sys_prompt = _SYSTEM_INSTRUCTION_EN if norm_locale == "en" else _SYSTEM_INSTRUCTION_PT
    user_prompt = (
        "Analisa os dados verificados do projecto abaixo (calculados em Python) e devolve o JSON estruturado:\n"
        + json.dumps(facts, ensure_ascii=False, default=str)
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": sys_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.25,
            "maxOutputTokens": 1200,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    try:
        resp = requests.post(
            url,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            json=payload,
            timeout=timeout,
        )
        if resp.status_code != 200:
            return None
        data = resp.json() or {}
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        text_chunks = [str(p.get("text") or "") for p in parts if isinstance(p, dict) and p.get("text")]
        raw_text = "".join(text_chunks).strip()
        if not raw_text:
            return None
        # Strip accidental markdown fences if any
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`").lstrip("json").strip()
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            return None
        normalized = _normalize_response(parsed)
        if not normalized:
            return None
        normalized["model"] = model
        _INSIGHT_CACHE[cache_key] = normalized
        _INSIGHT_CACHE.move_to_end(cache_key)
        while len(_INSIGHT_CACHE) > _CACHE_MAX_ENTRIES:
            _INSIGHT_CACHE.popitem(last=False)
        return dict(normalized)
    except Exception:
        return None


_VDI_SYSTEM_PT = (
    "És um Economista Independente de Comité de Crédito (Viabiliza+ Decision Intelligence). "
    "Recebes um parecer JÁ DECIDIDO por um motor determinístico Python (GO / CONDITIONAL_GO / REDESIGN / DEFER / NO_GO), "
    "incluindo critérios eliminatórios (hard_gates), matriz de 6 cenários de stress, validação de pressupostos e VIRI experimental. "
    "REGRAS INVIOLÁVEIS (VFTA-DQ-001): "
    "1) PROIBIDO alterar, suavizar ou contradizer a decisão recebida. Se o motor decidiu NO_GO, DEFER ou REDESIGN, fundamenta rigorosamente essa decisão. "
    "2) PROIBIDO inventar ou alterar qualquer número. "
    "3) Devolve EXCLUSIVAMENTE JSON válido com as chaves: "
    "decision_narrative (string, 3-4 frases institucionais incisivas), "
    "key_vulnerabilities (lista de 3 strings curtas), "
    "actionable_roadmap (lista de 3 acções concretas para o promotor ou comité)."
)

_VDI_SYSTEM_EN = (
    "You are an Independent Credit Committee Economist (Viabiliza+ Decision Intelligence). "
    "You receive an opinion ALREADY DECIDED by a deterministic Python engine (GO / CONDITIONAL_GO / REDESIGN / DEFER / NO_GO), "
    "including hard_gates, 6-scenario stress tests, assumption validation, and experimental VIRI. "
    "STRICT RULES (VFTA-DQ-001): "
    "1) NEVER alter, soften, or contradict the received decision. "
    "2) NEVER fabricate or modify any number. "
    "3) Return EXCLUSIVELY valid JSON with keys: "
    "decision_narrative (string, 3-4 crisp institutional sentences), "
    "key_vulnerabilities (array of 3 concise strings), "
    "actionable_roadmap (array of 3 concrete actions for the sponsor or committee)."
)


def explain_vdi_decision(
    vdi_result: dict[str, Any],
    *,
    locale: str = "pt",
    timeout: float = 20.0,
) -> dict[str, Any] | None:
    """Redige explicação executiva via Gemini estritamente vinculada ao veredicto determinístico VDI."""
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_AI_API_KEY") or "").strip()
    if not api_key:
        return None

    norm_locale = "en" if str(locale or "pt").strip().lower().startswith("en") else "pt"
    model = (os.getenv("GEMINI_ANALYST_MODEL") or "gemini-2.5-flash").strip()

    compact_facts = {
        "project_name": vdi_result.get("project_name"),
        "decision": vdi_result.get("decision"),
        "decision_label": vdi_result.get("decision_label"),
        "risk_profile": vdi_result.get("risk_profile"),
        "viri": vdi_result.get("viri"),
        "hard_gates": vdi_result.get("hard_gates"),
        "financial_rationale": (vdi_result.get("independent_opinion") or {}).get("2_financial_rationale"),
        "assumptions_counts": (vdi_result.get("assumptions_validation") or {}).get("counts"),
        "breaking_scenarios": (vdi_result.get("stress_tests") or {}).get("breaking_scenarios"),
        "resilience_score": (vdi_result.get("stress_tests") or {}).get("resilience_score_0_100"),
    }

    canonical = json.dumps({"kind": "vdi", "locale": norm_locale, "model": model, "facts": compact_facts}, sort_keys=True, default=str)
    cache_key = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if cache_key in _INSIGHT_CACHE:
        _INSIGHT_CACHE.move_to_end(cache_key)
        return dict(_INSIGHT_CACHE[cache_key])

    sys_prompt = _VDI_SYSTEM_EN if norm_locale == "en" else _VDI_SYSTEM_PT
    user_prompt = (
        "Explica o parecer determinístico VDI abaixo sem alterar números nem a decisão:\n"
        + json.dumps(compact_facts, ensure_ascii=False, default=str)
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": sys_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 1200,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    try:
        resp = requests.post(
            url,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            json=payload,
            timeout=timeout,
        )
        if resp.status_code != 200:
            return None
        data = resp.json() or {}
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        raw_text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict) and p.get("text")).strip()
        if not raw_text:
            return None
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`").lstrip("json").strip()
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            return None
        narrative = str(parsed.get("decision_narrative") or "").strip()
        if len(narrative) < 20:
            return None
        out = {
            "decision_narrative": narrative[:1200],
            "key_vulnerabilities": _clean_str_list(parsed.get("key_vulnerabilities"), limit=4),
            "actionable_roadmap": _clean_str_list(parsed.get("actionable_roadmap"), limit=4),
            "engine": "vdi_deterministic+gemini",
            "model": model,
            "bound_to_decision": vdi_result.get("decision"),
        }
        _INSIGHT_CACHE[cache_key] = out
        _INSIGHT_CACHE.move_to_end(cache_key)
        while len(_INSIGHT_CACHE) > _CACHE_MAX_ENTRIES:
            _INSIGHT_CACHE.popitem(last=False)
        return dict(out)
    except Exception:
        return None
