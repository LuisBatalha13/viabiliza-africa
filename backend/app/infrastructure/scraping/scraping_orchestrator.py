from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.application.interfaces.market_scraper import IMarketScraper, ScrapedProduct
from app.infrastructure.scraping.generic_html_scraper import GenericHtmlMarketplaceScraper
from app.infrastructure.scraping.http_utils import ttl_cache_get, ttl_cache_set

logger = logging.getLogger(__name__)

_COUNTRY_TO_CURRENCY: dict[str, str] = {
    # SADC (16 estados-membros)
    "AO": "AOA",
    "ZA": "ZAR",
    "MZ": "MZN",
    "NA": "NAD",
    "BW": "BWP",
    "ZM": "ZMW",
    "TZ": "TZS",
    "CD": "CDF",
    "ZW": "ZWG",
    "MG": "MGA",
    "MW": "MWK",
    "MU": "MUR",
    "SZ": "SZL",
    "LS": "LSL",
    "SC": "SCR",
    "KM": "KMF",
    # África Ocidental, Oriental, Central e do Norte (Expansão Pan-Africana)
    "NG": "NGN",
    "KE": "KES",
    "GH": "GHS",
    "EG": "EGP",
    "MA": "MAD",
    "TN": "TND",
    "DZ": "DZD",
    "RW": "RWF",
    "UG": "UGX",
    "ET": "ETB",
    "SN": "XOF",
    "CI": "XOF",
    "ML": "XOF",
    "BF": "XOF",
    "TG": "XOF",
    "BJ": "XOF",
    "CM": "XAF",
    "GA": "XAF",
    "CG": "XAF",
    "CV": "CVE",
    "ST": "STN",
}

# Marketplaces remotos frequentemente inacessíveis (DNS/timeout) nesta rede
SLOW_REMOTE_SOURCES = frozenset({"jumia", "jiji", "facebook_marketplace"})

# Fontes rápidas locais / regionais
FAST_SOURCES = (
    "kikolo",
    "socia",
    "ovarmat",
    "bricomat",
    "siluz",
    "maxi",
    "moviflor",
    "ncr",
    "sistec",
    "casa_pcs",
    "megatech",
    "gudesom",
)


class ScrapingOrchestrator:
    """Orquestra múltiplos scrapers em paralelo (ondas: lojas locais → remotas)."""

    def __init__(self, scrapers: list[IMarketScraper] | None = None) -> None:
        if scrapers is None:
            from app.infrastructure.scraping.angolan_market_scrapers import (
                build_default_market_scrapers,
            )

            scrapers = build_default_market_scrapers()
        self._scrapers = {s.source_code: s for s in scrapers}
        self._source_countries: dict[str, str] = {}

    def available_sources(self) -> list[str]:
        return list(self._scrapers.keys())

    def register_dynamic_sources(self, active_rows: list[dict]) -> list[str]:
        """Regista dinamicamente fontes configuradas na BD/Admin ainda sem scraper dedicado."""
        registered: list[str] = []
        for row in active_rows or []:
            code = str(row.get("code") or "").strip().lower()
            base_url = str(row.get("base_url") or "").strip()
            if not code or not base_url or not row.get("is_active", True):
                continue
            country = str(row.get("country") or "AO").strip().upper()
            self._source_countries[code] = country
            if code in self._scrapers:
                continue
            cfg = row.get("config") if isinstance(row.get("config"), dict) else {}
            search_urls = cfg.get("search_urls")
            if not isinstance(search_urls, list) or not search_urls:
                clean_base = base_url.rstrip("/")
                search_urls = [
                    f"{clean_base}/?s={{q}}",
                    f"{clean_base}/search?q={{q}}",
                ]
            def_ccy = str(cfg.get("currency") or _COUNTRY_TO_CURRENCY.get(country, "AOA")).upper()
            self._scrapers[code] = GenericHtmlMarketplaceScraper(
                code=code,
                name=str(row.get("name") or code.title()),
                base_url=base_url,
                search_urls=[str(u) for u in search_urls],
                default_currency=def_ccy,
                timeout_seconds=6,
            )
            registered.append(code)
        return registered

    def prioritize_for_country(self, sources: list[str], country: str | None) -> list[str]:
        """Ordena primeiro fontes alinhadas ao país do projecto."""
        cc = (country or "AO").strip().upper()
        if not self._source_countries:
            return sources
        return sorted(
            sources,
            key=lambda code: (
                0
                if self._source_countries.get(code) == cc
                else 1
                if self._source_countries.get(code) == "SADC"
                else 2
            ),
        )

    def search(
        self,
        query: str,
        sources: list[str],
        *,
        currency: str = "AOA",
        country: str | None = None,
        max_workers: int = 8,
        stop_after: int = 8,
        include_slow_remote: bool = True,
        use_market_board: bool = True,
    ) -> list[ScrapedProduct]:
        """
        Pesquisa em ondas com cache TTL (30 min):
        1) Lojas / marketplaces locais (priorizadas por país)
        2) Jumia/Jiji (opcional, lentos)
        3) Tabela de mercado AO convertida para moeda-alvo (fallback)
        """
        clean_query = " ".join((query or "").split())
        if not clean_query:
            return []

        active = self.prioritize_for_country(
            [s for s in sources if s in self._scrapers],
            country,
        )
        if not active and not use_market_board:
            return []

        local = [s for s in active if s not in SLOW_REMOTE_SOURCES]
        remote = [s for s in active if s in SLOW_REMOTE_SOURCES] if include_slow_remote else []

        results = self._run_wave(clean_query, local, currency=currency, max_workers=max_workers)
        if len(results) < max(2, stop_after // 2) and remote:
            results.extend(
                self._run_wave(
                    clean_query,
                    remote,
                    currency=currency,
                    max_workers=min(3, max_workers),
                )
            )

        if use_market_board and len(results) < 2:
            from app.domain.catalog.angolan_market_price_board import lookup_market_board

            board = lookup_market_board(clean_query, currency=currency)
            if board:
                logger.info(
                    "Fallback tabela mercado '%s' (%s): %s oferta(s)",
                    clean_query,
                    currency,
                    len(board),
                )
                results.extend(board)

        deduped: list[ScrapedProduct] = []
        seen: set[tuple[str, str]] = set()
        for item in results:
            key = (
                (item.source or "").strip().lower(),
                " ".join((item.product_name or "").strip().lower().split()),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)

        return deduped[: max(stop_after * 2, 12)]

    def _run_wave(
        self,
        query: str,
        sources: list[str],
        *,
        currency: str,
        max_workers: int,
    ) -> list[ScrapedProduct]:
        if not sources:
            return []

        results: list[ScrapedProduct] = []

        def _run(code: str) -> list[ScrapedProduct]:
            cached = ttl_cache_get(code, query, currency)
            if cached is not None:
                return cached
            try:
                found = self._scrapers[code].search(query, currency=currency)
                ttl_cache_set(code, query, currency, found)
                if found:
                    logger.info("Scraping %s '%s': %s resultado(s)", code, query, len(found))
                return found
            except Exception as exc:
                logger.info("Scraper %s sem resultados (%s)", code, type(exc).__name__)
                return []

        with ThreadPoolExecutor(max_workers=min(max_workers, len(sources))) as pool:
            futures = {pool.submit(_run, code): code for code in sources}
            for fut in as_completed(futures):
                results.extend(fut.result())

        return results

