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

    def list_portfolios(self, user_id: Any) -> dict[str, Any]:
        """Lista carteiras Markowitz guardadas do utilizador."""
        return {"items": [], "migration_required": False}

    def upsert_portfolio(self, user_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        """Cria ou actualiza uma carteira guardada."""
        return dict(payload)

    def delete_portfolio(self, user_id: Any, portfolio_id: str) -> None:
        """Remove uma carteira guardada do utilizador."""
        return None

    def list_research_notes(self, user_id: Any, *, ticker: str | None = None) -> dict[str, Any]:
        """Lista teses e notas de research analítico do utilizador."""
        return {"items": [], "migration_required": False}

    def upsert_research_note(self, user_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        """Guarda nota ou tese de research do utilizador."""
        return {"item": dict(payload), "migration_required": False}

    def delete_research_note(self, user_id: Any, note_id: str) -> dict[str, Any]:
        """Remove nota de research do utilizador."""
        return {"deleted": False, "migration_required": False}

    def list_ohlcv_history(
        self,
        ticker: str,
        *,
        start_date: str | None = None,
        limit: int = 1600,
    ) -> list[dict[str, Any]]:
        """Lista séries históricas diárias OHLCV de um emitente por ordem cronológica."""
        return []

    def list_ohlcv_history_bulk(
        self,
        tickers: list[str],
        *,
        start_date: str | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        """Lista séries históricas OHLCV para múltiplos emitentes agrupadas por ticker."""
        return {}

    def upsert_ohlcv_history(self, rows: list[dict[str, Any]]) -> int:
        """Persiste barras diárias OHLCV (por ticker + session_date) e retorna total guardado."""
        return 0
