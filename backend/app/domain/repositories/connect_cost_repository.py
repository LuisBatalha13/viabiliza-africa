"""Interface de repositório para ViabilizA+ Connect & Africa Cost Intelligence Platform."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class IConnectCostRepository(ABC):
    @abstractmethod
    def list_products(self, *, category: str | None = None) -> list[dict[str, Any]]:
        """Lista produtos catalogados na Africa Cost DB."""

    @abstractmethod
    def list_prices(
        self,
        *,
        country_code: str | None = None,
        product_code: str | None = None,
        province: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista preços de mercado por produto/país/província."""

    @abstractmethod
    def add_market_price(self, row: dict[str, Any]) -> dict[str, Any]:
        """Regista nova recolha de preço de mercado e actualiza histórico mensal."""

    @abstractmethod
    def list_price_history(
        self,
        *,
        product_code: str,
        country_code: str | None = None,
        province: str | None = None,
    ) -> list[dict[str, Any]]:
        """Devolve série temporal mensal de preços."""

    @abstractmethod
    def save_normalized_feed(self, row: dict[str, Any]) -> dict[str, Any]:
        """Persiste um feed normalizado ERP ou Bancário."""

    @abstractmethod
    def list_normalized_feeds(self, *, owner_id: UUID, feed_kind: str | None = None) -> list[dict[str, Any]]:
        """Lista feeds canónicos do utilizador."""

    @abstractmethod
    def create_api_key(self, row: dict[str, Any]) -> dict[str, Any]:
        """Cria nova chave API Gateway."""

    @abstractmethod
    def list_api_keys(self, *, owner_id: UUID) -> list[dict[str, Any]]:
        """Lista chaves API do utilizador (sem expor hash)."""

    @abstractmethod
    def revoke_api_key(self, *, owner_id: UUID, key_id: UUID) -> bool:
        """Desactiva uma chave API."""

    @abstractmethod
    def record_api_key_usage(self, *, key_hash: str) -> dict[str, Any] | None:
        """Valida chave activa pelo hash SHA-256 e incrementa requests_count."""

    # ── V-MICO (Sprint 1: Aliases, ERP Invoices & Price Benchmarks) ───────────

    @abstractmethod
    def list_product_aliases(self) -> list[dict[str, Any]]:
        """Lista aliases normalizados -> product_code mestre."""

    @abstractmethod
    def save_product_alias(self, row: dict[str, Any]) -> dict[str, Any]:
        """Regista ou actualiza alias de normalização de produto."""

    @abstractmethod
    def save_erp_invoice(
        self,
        *,
        header: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Persiste cabeçalho e linhas de uma fatura ERP do utilizador."""

    @abstractmethod
    def list_erp_invoices(self, *, owner_id: UUID, limit: int = 30) -> list[dict[str, Any]]:
        """Lista faturas ERP importadas pelo utilizador com as respectivas linhas."""

    @abstractmethod
    def upsert_price_benchmark(self, row: dict[str, Any]) -> dict[str, Any]:
        """Actualiza cache/snapshot do Price Benchmark (ERP vs Numbeo vs ICP)."""

    @abstractmethod
    def list_price_benchmarks(
        self,
        *,
        country_code: str | None = None,
        product_code: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista snapshots de benchmark persistidos."""

    # ── V-MICO Sprint 2: Composite Indices, PriceForecast & SalesForecast ─────

    @abstractmethod
    def upsert_sector_indices(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Grava/actualiza pontos dos índices compostos Construction/Industrial/Agriculture."""

    @abstractmethod
    def upsert_price_forecasts(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Grava/actualiza projecções PriceForecast."""

    @abstractmethod
    def upsert_sales_forecasts(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Grava/actualiza projecções SalesForecast."""

    # ── V-MICO Sprint 3: Dynamic Budget Templates ─────────────────────────────

    @abstractmethod
    def list_budget_templates(self) -> list[dict[str, Any]]:
        """Lista templates dinâmicos de orçamento com as respectivas linhas/fórmulas."""

    # ── Live External Benchmarks Cache (World Bank ICP & Optional Numbeo) ──────

    @abstractmethod
    def upsert_external_icp_cache(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Persiste cache vivo dos indicadores PPP/ICP do Banco Mundial."""

    @abstractmethod
    def list_external_icp_cache(self) -> list[dict[str, Any]]:
        """Lista cache vivo ICP por país."""

    @abstractmethod
    def upsert_external_numbeo_cache(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Persiste cotações Numbeo sincronizadas via API oficial."""

    @abstractmethod
    def list_external_numbeo_cache(
        self, *, country_code: str | None = None, city: str | None = None
    ) -> list[dict[str, Any]]:
        """Lista cache Numbeo filtrado por país/cidade."""

