"""Scraper genérico HTML com extracção de preço/nome/URL."""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal
from urllib.parse import quote_plus

from app.application.interfaces.market_scraper import IMarketScraper, ScrapedProduct
from app.infrastructure.scraping.http_utils import (
    absolute_url,
    convert_scraped_price,
    detect_currency_from_text,
    fetch_html_first,
    parse_price,
    strip_tags,
)

_STOPWORDS = frozenset(
    {
        # PT
        "de",
        "da",
        "do",
        "dos",
        "das",
        "para",
        "com",
        "sem",
        "em",
        "na",
        "no",
        "nas",
        "nos",
        "um",
        "uma",
        "uns",
        "umas",
        "por",
        "lote",
        "kit",
        "unidade",
        "angola",
        "luanda",
        # EN
        "the",
        "for",
        "and",
        "with",
        "without",
        "per",
        "unit",
        "lot",
        "new",
        "price",
        # FR
        "les",
        "des",
        "une",
        "pour",
        "avec",
        "sans",
        "sur",
        "dans",
        "par",
        "prix",
        "neuf",
        "unite",
        "afrique",
    }
)
_OFFTOPIC_NOISE = frozenset(
    {
        "relogio",
        "smartwatch",
        "airpods",
        "auricular",
        "perfume",
        "tenis",
        "sapato",
        "vestido",
        "batom",
        "watch",
        "perfum",
        "dress",
        "shoes",
        "lipstick",
        "earphones",
        "montre",
        "parfum",
        "robe",
        "chaussures",
        "ecouteurs",
    }
)
_ACCESSORY_NOISE = frozenset(
    {
        "carregador",
        "pelicula",
        "mochila",
        "adaptador",
        "sucata",
        "aluguer",
        "aluguel",
        "usado",
        "recondicionado",
        "teclado avulso",
        "capa protetora",
        "charger",
        "screen protector",
        "backpack",
        "adapter",
        "scrap",
        "used",
        "refurbished",
        "rental",
        "chargeur",
        "coque",
        "sac a dos",
        "adaptateur",
        "occasion",
        "reconditionne",
        "location",
    }
)
_SHORT_TECH_TOKENS = frozenset({"tv", "pc", "pa", "dj", "ac", "hp", "kv", "kw", "mw", "gb", "kg"})
_MIN_VALID_PRICE = Decimal("1")
_MAX_VALID_PRICE = Decimal("500000000")


def _normalize_tokens(text: str) -> list[str]:
    norm = unicodedata.normalize("NFKD", (text or "").lower())
    ascii_txt = "".join(ch for ch in norm if not unicodedata.combining(ch))
    raw_tokens = re.findall(r"[a-z0-9]{2,}", ascii_txt)
    return [
        t
        for t in raw_tokens
        if t not in _STOPWORDS and (len(t) >= 3 or t in _SHORT_TECH_TOKENS)
    ]


def relevance_score(query: str, product_name: str, price: Decimal | None) -> int:
    """Pontua relevância do produto extraído face à query; retorna 0 para ruído de barra lateral."""
    if price is None or price < _MIN_VALID_PRICE or price > _MAX_VALID_PRICE:
        return 0
    q_tokens = _normalize_tokens(query)
    p_tokens = _normalize_tokens(product_name)
    if not p_tokens:
        return 0
    if not q_tokens:
        return 1

    p_joined = " ".join(p_tokens)
    q_joined = " ".join(q_tokens)
    # Descarta banners/sidebar de electrónicos ou moda se não estiverem na query
    if any(w in p_joined and w not in q_joined for w in _OFFTOPIC_NOISE):
        return 0
    # Descarta acessórios baratos / usados / aluguer se o utilizador pesquisou equipamento principal
    if any(w in p_joined and w not in q_joined for w in _ACCESSORY_NOISE):
        return 0

    score = 0
    for qt in q_tokens:
        stem = qt[:4] if len(qt) >= 5 else qt
        if any(pt == qt or pt.startswith(stem) or qt.startswith(pt[:4]) for pt in p_tokens if len(pt) >= 3):
            score += 2 if qt in p_tokens else 1
    return score


def filter_relevant_products(
    products: list[ScrapedProduct], query: str, limit: int = 10
) -> list[ScrapedProduct]:
    """Filtra resultados irrelevantes e ordena por maior aderência à pesquisa."""
    scored: list[tuple[int, ScrapedProduct]] = []
    for p in products:
        sc = relevance_score(query, p.product_name, p.price)
        if sc > 0:
            scored.append((sc, p))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in scored[:limit]]


class GenericHtmlMarketplaceScraper(IMarketScraper):
    """Base para marketplaces com listagens HTML."""

    def __init__(
        self,
        *,
        code: str,
        name: str,
        base_url: str,
        search_urls: list[str],
        max_results: int = 10,
        default_currency: str = "AOA",
        timeout_seconds: int = 6,
    ) -> None:
        self._code = code
        self._name = name
        self._base = base_url.rstrip("/")
        self._search_urls = search_urls
        self._max = max_results
        self._default_currency = default_currency
        self._timeout = timeout_seconds

    @property
    def source_code(self) -> str:
        return self._code

    def search(self, query: str, *, currency: str = "AOA") -> list[ScrapedProduct]:
        urls = [tpl.format(q=quote_plus(query)) for tpl in self._search_urls]
        try:
            html, used = fetch_html_first(urls, timeout=self._timeout)
        except Exception:
            return []
        products = self._extract(html, query, currency, used)
        return products[: self._max]

    def _extract(
        self, html: str, query: str, currency: str, page_url: str
    ) -> list[ScrapedProduct]:
        products: list[ScrapedProduct] = []
        seen: set[str] = set()

        # JSON-LD Product
        for match in re.finditer(
            r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            html,
            flags=re.I | re.DOTALL,
        ):
            try:
                import json

                data = json.loads(match.group(1).strip())
            except Exception:
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if not isinstance(item, dict):
                    continue
                types = item.get("@type")
                type_ok = types in ("Product", "ProductGroup") or (
                    isinstance(types, list) and "Product" in types
                )
                if not type_ok:
                    continue
                name = str(item.get("name") or "").strip()
                offers = item.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                price_raw = offers.get("price") if isinstance(offers, dict) else None
                price = parse_price(str(price_raw)) if price_raw is not None else None
                raw_ccy = str(offers.get("priceCurrency") or self._default_currency) if isinstance(offers, dict) else self._default_currency
                converted = convert_scraped_price(price, raw_ccy, currency)
                if name and converted and price and price >= Decimal("5"):
                    key = name.lower()[:80]
                    if key not in seen:
                        seen.add(key)
                        href = None
                        if isinstance(offers, dict):
                            href = offers.get("url")
                        products.append(
                            ScrapedProduct(
                                source=self._code,
                                supplier_name=self._name,
                                product_name=name[:200],
                                price=converted,
                                currency=currency,
                                product_url=absolute_url(self._base, href) or page_url,
                            )
                        )

        if len(products) >= self._max * 2:
            return filter_relevant_products(products, query, self._max)

        # data-price / content price attrs
        for m in re.finditer(
            r'data-price=["\']([\d.,]+)["\'][^>]{0,200}?(?:aria-label|title|alt)=["\']([^"\']{5,120})["\']',
            html,
            flags=re.I,
        ):
            price = convert_scraped_price(parse_price(m.group(1)), self._default_currency, currency)
            name = m.group(2).strip()
            if price and name.lower() not in seen:
                seen.add(name.lower())
                products.append(
                    ScrapedProduct(
                        source=self._code,
                        supplier_name=self._name,
                        product_name=name[:200],
                        price=price,
                        currency=currency,
                        product_url=page_url,
                    )
                )

        # Padrão 1: cartões com preço em Kz/AOA/USD/ZAR/MZN/EUR perto de um link
        card_re = re.compile(
            r'<a[^>]+href="([^"]+)"[^>]*>([\s\S]{20,1200}?)</a>',
            flags=re.IGNORECASE,
        )
        price_re = re.compile(
            r"(?:AOA|Kz|KZ|Kwanzas?|US\$|USD|EUR|€|ZAR|MZN|MTn?|NAD|N\$|BWP|ZMW|KES|KSh|NGN|₦)\s*([\d.,]+)|([\d.,]+)\s*(?:AOA|Kz|KZ|USD|EUR|€|ZAR|MZN|BWP|ZMW|KES|NGN)",
            flags=re.IGNORECASE,
        )

        for href, block in card_re.findall(html):
            if href.startswith("#") or "javascript:" in href.lower():
                continue
            text = strip_tags(block)
            if len(text) < 8:
                continue
            pm = price_re.search(block) or price_re.search(text)
            if not pm:
                continue
            raw_price = pm.group(1) or pm.group(2)
            raw_val = parse_price(raw_price)
            if raw_val is None or raw_val < Decimal("5"):
                continue
            detected_ccy = detect_currency_from_text(pm.group(0), default=self._default_currency)
            price = convert_scraped_price(raw_val, detected_ccy, currency)
            if price is None:
                continue
            name = text[:180].strip()
            name = re.sub(r"[\d.,]+\s*(?:AOA|Kz|KZ|USD|EUR|ZAR|MZN|BWP|ZMW|KES|NGN)", "", name, flags=re.I).strip(" -|·•")
            if len(name) < 5:
                continue
            key = name.lower()[:80]
            if key in seen:
                continue
            seen.add(key)
            url = absolute_url(self._base, href) or page_url
            products.append(
                ScrapedProduct(
                    source=self._code,
                    supplier_name=self._name,
                    product_name=name[:200],
                    price=price,
                    currency=currency,
                    product_url=url,
                )
            )
            if len(products) >= self._max:
                break

        if products:
            return filter_relevant_products(products, query, self._max)

        # Padrão 2: pares genéricos título + preço no texto limpo
        plain = strip_tags(html)
        for m in re.finditer(
            r"([A-Za-zÀ-ú0-9][^.]{8,80})\s+(?:AOA|Kz|KZ|USD|US\$|ZAR|MZN)\s*([\d.,]+)",
            plain,
            flags=re.IGNORECASE,
        ):
            name = m.group(1).strip()
            raw_val = parse_price(m.group(2))
            if raw_val is None or raw_val < Decimal("5"):
                continue
            detected_ccy = detect_currency_from_text(m.group(0), default=self._default_currency)
            price = convert_scraped_price(raw_val, detected_ccy, currency)
            if price is None:
                continue
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            products.append(
                ScrapedProduct(
                    source=self._code,
                    supplier_name=self._name,
                    product_name=name[:200],
                    price=price,
                    currency=currency,
                    product_url=f"{self._base}/?s={quote_plus(query)}",
                )
            )
            if len(products) >= self._max * 3:
                break
        return filter_relevant_products(products, query, self._max)
