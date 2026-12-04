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
