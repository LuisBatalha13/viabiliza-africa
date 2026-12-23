from __future__ import annotations

import re
import threading
import time
import unicodedata
from decimal import Decimal, InvalidOperation
from urllib.parse import quote_plus, urljoin

import requests

from app.application.services.fx_service import convert_amount, normalize_currency
from app.infrastructure.security.url_validator import validate_public_http_url

_SCRAPE_CACHE: dict[tuple[str, str, str], tuple[float, list]] = {}
_CACHE_LOCK = threading.Lock()
_DEFAULT_CACHE_TTL_SEC = 1800  # 30 minutos
_MAX_CACHE_ENTRIES = 512

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8,fr;q=0.7",
}


def fetch_html(url: str, *, timeout: int = 6) -> str:
    safe_url = validate_public_http_url(url)
    response = requests.get(
        safe_url,
        headers=DEFAULT_HEADERS,
        timeout=timeout,
        allow_redirects=False,
    )
    response.raise_for_status()
    response.encoding = response.apparent_encoding or "utf-8"
    return response.text


def fetch_html_first(urls: list[str], *, timeout: int = 6) -> tuple[str, str]:
    """Tenta várias URLs; devolve (html, url_usada)."""
    last_error: Exception | None = None
    for url in urls:
        try:
            return fetch_html(url, timeout=timeout), url
        except Exception as exc:
            last_error = exc
    raise last_error or RuntimeError("Nenhuma URL disponível")


def parse_price(raw: str) -> Decimal | None:
    if not raw:
        return None
    cleaned = re.sub(r"[^\d,.\-]", "", raw.strip())
    if not cleaned:
        return None
    # Formatos AO: 12.500,00 ou 12500,00 ou 12,500.00
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        cleaned = cleaned.replace(",", ".") if len(parts[-1]) <= 2 else cleaned.replace(",", "")
    elif "." in cleaned:
        parts = cleaned.split(".")
        if len(parts) > 2 or (len(parts[-1]) == 3 and len(parts[0]) >= 1):
            cleaned = cleaned.replace(".", "")
    try:
        value = Decimal(cleaned)
        return value if value > 0 else None
    except InvalidOperation:
        return None


def absolute_url(base: str, href: str | None) -> str | None:
    if not href:
        return None
    return urljoin(base, href)


def search_url(base: str, path: str, query: str) -> str:
    return f"{base.rstrip('/')}{path}{quote_plus(query)}"


def strip_tags(html: str) -> str:
    text = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.IGNORECASE)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def detect_currency_from_text(raw: str, *, default: str = "AOA") -> str:
    """Identifica a moeda real num excerto HTML/texto antes da conversão FX."""
    txt = (raw or "").strip()
    if re.search(r"\b(?:AOA|Kz|KZ|Kwanzas?)\b", txt, flags=re.I):
        return "AOA"
    if re.search(r"(?:US\$|\bUSD\b)", txt, flags=re.I):
        return "USD"
    if re.search(r"(?:€|\bEUR\b)", txt, flags=re.I):
        return "EUR"
    if re.search(r"(?:\bZAR\b|\bR\s*\d)", txt):
        return "ZAR"
    if re.search(r"(?:\bMZN\b|\bMTn?\b)", txt):
        return "MZN"
    if re.search(r"(?:\bNAD\b|N\$)", txt):
        return "NAD"
    if re.search(r"\bBWP\b", txt):
        return "BWP"
    if re.search(r"\bZMW\b", txt):
        return "ZMW"
    if re.search(r"(?:\bKES\b|KSh)", txt, flags=re.I):
        return "KES"
    if re.search(r"(?:\bNGN\b|₦)", txt):
        return "NGN"
    if re.search(r"(?:\bGHS\b|GH₵|GH¢|\bGHc\b)", txt, flags=re.I):
        return "GHS"
    if re.search(r"(?:\bMAD\b|\bDH\b)", txt, flags=re.I):
        return "MAD"
    if re.search(r"(?:\bEGP\b|\bLE\b|E£)", txt, flags=re.I):
        return "EGP"
    if re.search(r"\b(?:RWF|FRw)\b", txt, flags=re.I):
        return "RWF"
    if re.search(r"\b(?:TZS|TSh)\b", txt, flags=re.I):
        return "TZS"
    if re.search(r"\b(?:UGX|USh)\b", txt, flags=re.I):
        return "UGX"
    if re.search(r"\b(?:ETB|Br)\b", txt):
        return "ETB"
    if re.search(r"(?:\bXOF\b|\bFCFA\b|\bCFA\b)", txt, flags=re.I):
        return "XOF"
    if re.search(r"\bXAF\b", txt, flags=re.I):
        return "XAF"
    return normalize_currency(default)


def convert_scraped_price(
    amount: Decimal | None,
    source_currency: str | None,
    target_currency: str,
) -> Decimal | None:
    """Converte um preço extraído da sua moeda de origem para a moeda do projecto."""
    if amount is None or amount <= 0:
        return None
    src = normalize_currency(source_currency)
    tgt = normalize_currency(target_currency)
    if src == tgt:
        return Decimal(amount).quantize(Decimal("0.01"))
    converted = convert_amount(amount, src, tgt)
    return Decimal(str(round(converted, 2))).quantize(Decimal("0.01"))


def _cache_key(source: str, query: str, currency: str) -> tuple[str, str, str]:
    norm = unicodedata.normalize("NFKD", (query or "").strip().lower())
    ascii_q = "".join(ch for ch in norm if not unicodedata.combining(ch))
    collapsed_q = re.sub(r"\s+", " ", ascii_q).strip()
    return (source.lower(), collapsed_q, normalize_currency(currency))


def ttl_cache_get(source: str, query: str, currency: str) -> list | None:
    key = _cache_key(source, query, currency)
    now = time.monotonic()
    with _CACHE_LOCK:
        entry = _SCRAPE_CACHE.get(key)
        if not entry:
            return None
        expires_at, payload = entry
        if expires_at <= now:
            _SCRAPE_CACHE.pop(key, None)
            return None
        return list(payload)


def ttl_cache_set(
    source: str,
    query: str,
    currency: str,
    payload: list,
    *,
    ttl_seconds: int = _DEFAULT_CACHE_TTL_SEC,
) -> None:
    key = _cache_key(source, query, currency)
    now = time.monotonic()
    with _CACHE_LOCK:
        if len(_SCRAPE_CACHE) >= _MAX_CACHE_ENTRIES:
            oldest = min(_SCRAPE_CACHE.items(), key=lambda kv: kv[1][0])[0]
            _SCRAPE_CACHE.pop(oldest, None)
        _SCRAPE_CACHE[key] = (now + ttl_seconds, list(payload))


def clear_scrape_cache() -> None:
    with _CACHE_LOCK:
        _SCRAPE_CACHE.clear()
