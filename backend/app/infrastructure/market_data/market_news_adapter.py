"""Colector de notícias reais de Economia, Finanças e Política com impacto nos mercados
para o Viabiliza+Markets Morning Call Original (Angola, SADC, África e Mundo).

Governança VFTA-DQ-001:
- Apenas manchetes reais obtidas via feeds RSS públicos institucionais/jornalísticos.
- Nunca fabrica ou inventa notícias em caso de indisponibilidade de rede (devolve lista vazia).
- Cache em memória de 10 minutos para manter a latência do endpoint Morning Call abaixo de 500 ms.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import html
import re
import time
from typing import Any
import xml.etree.ElementTree as ET

import requests

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}

_NEWS_TTL_SECONDS = 600.0  # 10 minutos
_MAX_NEWS_AGE_DAYS = 30    # Apenas notícias tempestivas dos últimos 30 dias (zero notícias antigas)
_MAX_RSS_BYTES = 1_048_576 # Limite 1 MB por feed XML (protecção anti-DoS / memory exhaustion)
_NEWS_CACHE: dict[str, Any] = {"fetched_at": 0.0, "items": []}

_REGIONAL_RSS_FEEDS: tuple[dict[str, str], ...] = (
    {
        "region": "ANGOLA",
        "region_label": "Angola",
        "url": (
            "https://news.google.com/rss/search?"
            "q=Angola+economia+OR+BNA+OR+BODIVA+OR+petroleo+OR+financas+when:30d&hl=pt-PT&gl=AO&ceid=AO:pt-150"
        ),
    },
    {
        "region": "SADC",
        "region_label": "SADC",
        "url": (
            "https://news.google.com/rss/search?"
            "q=SADC+economy+OR+%22South+Africa%22+markets+OR+Namibia+economy+OR+Mozambique+economy+when:30d"
            "&hl=en-US&gl=ZA&ceid=ZA:en"
        ),
    },
    {
        "region": "AFRICA",
        "region_label": "África",
        "url": (
            "https://news.google.com/rss/search?"
            "q=Africa+economy+OR+%22central+bank%22+OR+Eurobond+OR+commodities+OR+mining+when:30d"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
    },
    {
        "region": "MUNDO",
        "region_label": "Mundo",
        "url": (
            "https://news.google.com/rss/search?"
            "q=%22Brent%22+OR+%22Fed%22+juros+OR+OPEP+OR+mercados+globais+economia+when:30d"
            "&hl=pt-PT&gl=PT&ceid=PT:pt-150"
        ),
    },
)

_POLITICS_KEYWORDS = (
    "governo", "presidente", "parlamento", "eleições", "eleicoes", "ministério", "ministerio",
    "sanções", "sancoes", "tarifa", "tarifas", "geopolític", "geopolitic", "decreto",
    "government", "president", "parliament", "election", "sanction", "tariff", "policy",
    "diploma", "ministro", "minister", "treaty", "acordo", "cimeira", "summit", "opec", "opep",
)
_FINANCE_KEYWORDS = (
    "bna", "bodiva", "banco", "juros", "taxa", "câmbio", "cambio", "kwanza", "dólar", "dolar",
    "eurobond", "dívida", "divida", "bolsa", "acções", "acoes", "títulos", "titulos", "crédito",
    "credito", "fed", "bce", "imf", "fmi", "bank", "rates", "bond", "yield", "stock", "market",
    "equity", "currency", "fx", "inflation", "inflação", "inflacao", "investimento", "investment",
)


def _classify_topic(title: str) -> str:
    low = title.lower()
    if any(k in low for k in _POLITICS_KEYWORDS):
        return "POLÍTICA"
    if any(k in low for k in _FINANCE_KEYWORDS):
        return "FINANÇAS"
    return "ECONOMIA"


_YEAR_RE = re.compile(r"\b(20\d{2})\b")


def _has_stale_year_in_title(title: str, current_year: int) -> bool:
    """Rejeita republicações antigas cujo título refere apenas anos anteriores ao ano transato
    (ex.: em 2026, rejeita títulos que falam de 2022/2023/2024 sem referência a 2025/2026/2027).
    """
    years = [int(y) for y in _YEAR_RE.findall(title)]
    if not years:
        return False
    min_allowed = current_year - 1
    return max(years) < min_allowed


def _sanitize_news_url(raw_url: str | None) -> str | None:
    u = (raw_url or "").strip()
    if u.startswith("https://") and len(u) <= 1024:
        return u
    return None


def _parse_pub_date(raw_date: str | None) -> tuple[datetime | None, str | None, str]:
    if not raw_date:
        return None, None, ""
    try:
        dt = parsedate_to_datetime(raw_date.strip())
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_utc = dt.astimezone(timezone.utc)
        return dt_utc, dt_utc.isoformat(), dt_utc.strftime("%d/%m/%y %H:%M")
    except Exception:
        return None, None, ""


def _parse_rss_xml(
    xml_bytes: bytes,
    region: str,
    region_label: str,
    limit: int = 4,
    *,
    max_age_days: int = _MAX_NEWS_AGE_DAYS,
    now_utc: datetime | None = None,
) -> list[dict[str, Any]]:
    if not xml_bytes or len(xml_bytes) > _MAX_RSS_BYTES:
        return []
    candidates: list[tuple[datetime, dict[str, Any]]] = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []

    ref_now = now_utc or datetime.now(timezone.utc)
    cutoff = ref_now - timedelta(days=max_age_days)

    for node in root.findall(".//item"):
        raw_title = html.unescape((node.findtext("title") or "").strip())
        if not raw_title:
            continue
        pub_dt, pub_iso, time_label = _parse_pub_date(node.findtext("pubDate"))
        # Rejeitar rigorosamente artigos sem data ou mais antigos do que a janela tempestiva (30 dias)
        if pub_dt is None or pub_dt < cutoff or pub_dt > ref_now + timedelta(days=1):
            continue

        source_el = node.find("source")
        source_name = html.unescape((source_el.text or "").strip()) if source_el is not None and source_el.text else ""
        # Google News RSS appends " - Source Name" to <title>
        clean_title = raw_title
        if " - " in raw_title:
            parts = raw_title.rsplit(" - ", 1)
            if len(parts) == 2 and len(parts[0].strip()) >= 12:
                clean_title = parts[0].strip()
                if not source_name:
                    source_name = parts[1].strip()
        clean_title = re.sub(r"\s+", " ", clean_title).strip()
        if _has_stale_year_in_title(clean_title, ref_now.year):
            continue
        if len(clean_title) > 150:
            clean_title = clean_title[:147].rstrip() + "…"

        url = _sanitize_news_url(node.findtext("link"))

        candidates.append(
            (
                pub_dt,
                {
                    "id": f"{region.lower()}-{abs(hash(clean_title)) % 1000000}",
                    "region": region,
                    "region_label": region_label,
                    "topic": _classify_topic(clean_title),
                    "title": clean_title,
                    "source": source_name or "Mercado Global",
                    "url": url,
                    "published_at": pub_iso,
                    "time_label": time_label,
                    "quality_class": "D6",
                },
            )
        )

    # Ordenar mais recentes primeiro (tempestividade máxima)
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _dt, item in candidates[:limit]]


def _fetch_single_regional_feed(spec: dict[str, str], timeout: float, per_region: int) -> list[dict[str, Any]]:
    try:
        with requests.get(spec["url"], headers=_HEADERS, timeout=timeout, stream=True) as resp:
            if resp.status_code != 200:
                return []
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                total += len(chunk)
                if total > _MAX_RSS_BYTES:
                    return []
                chunks.append(chunk)
            payload = b"".join(chunks)
            if not payload:
                return []
            return _parse_rss_xml(payload, spec["region"], spec["region_label"], limit=per_region)
    except Exception:
        return []


def fetch_morning_call_market_news(
    *,
    timeout: float = 3.5,
    per_region: int = 4,
    force_refresh: bool = False,
) -> list[dict[str, Any]]:
    """Devolve até 16 notícias reais de mercados (4 por região: Angola, SADC, África, Mundo)
    intercaladas em round-robin, com cache em memória de 10 minutos (VFTA-DQ-001).
    """
    now = time.monotonic()
    cached_items = _NEWS_CACHE.get("items") or []
    if not force_refresh and cached_items and (now - float(_NEWS_CACHE.get("fetched_at") or 0.0)) < _NEWS_TTL_SECONDS:
        return list(cached_items)

    try:
        with ThreadPoolExecutor(max_workers=len(_REGIONAL_RSS_FEEDS)) as pool:
            buckets = list(
                pool.map(lambda sp: _fetch_single_regional_feed(sp, timeout, per_region), _REGIONAL_RSS_FEEDS)
            )
    except Exception:
        buckets = []

    # Round-robin interleave across ANGOLA -> SADC -> AFRICA -> MUNDO with deduplication
    interleaved: list[dict[str, Any]] = []
    seen_titles: set[str] = set()
    max_len = max((len(b) for b in buckets), default=0)
    for idx in range(max_len):
        for bucket in buckets:
            if idx >= len(bucket):
                continue
            item = bucket[idx]
            norm = re.sub(r"[^a-z0-9]+", "", item["title"].lower())[:64]
            if norm in seen_titles:
                continue
            seen_titles.add(norm)
            interleaved.append(item)

    if interleaved:
        _NEWS_CACHE["fetched_at"] = now
        _NEWS_CACHE["items"] = interleaved
        return list(interleaved)

    # Se falhou temporariamente mas temos cache recente (< 1h), devolve cache; caso contrário, lista vazia (VFTA-DQ-001)
    if cached_items and (now - float(_NEWS_CACHE.get("fetched_at") or 0.0)) < 3600.0:
        return list(cached_items)
    return []
