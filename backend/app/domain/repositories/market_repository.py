"""Interface de repositório para ViabilizA+ Markets (Empresas Cotadas & Renda Fixa Soberana)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IMarketRepository(ABC):
    @abstractmethod
    def list_companies(
        self,
        *,
        exchange_code: str | None = None,
        sector: str | None = None,
        query: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista empresas cotadas com filtros opcionais."""

    @abstractmethod
    def get_company_by_ticker(self, ticker: str) -> dict[str, Any] | None:
        """Obtém o perfil completo e múltiplos de uma cotada pelo ticker."""

    @abstractmethod
    def upsert_companies(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Insere ou actualiza em lote empresas cotadas por ticker."""

    @abstractmethod
    def list_sovereign_yields(self, *, country: str | None = None) -> list[dict[str, Any]]:
        """Lista títulos soberanos / taxas de juro de referência (BODIVA, BNA, SADC)."""

    @abstractmethod
    def upsert_sovereign_yields(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Insere ou actualiza rendimentos soberanos por instrument_code."""
