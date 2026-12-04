"""Interface de repositório para Africa Economic Observatory (AEO) & Policy Intelligence Engine."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IAeoRepository(ABC):
    @abstractmethod
    def list_countries(self, *, region: str | None = None) -> list[dict[str, Any]]:
        """Lista perfis económicos dos países africanos no AEO."""

    @abstractmethod
    def get_country(self, country_code: str) -> dict[str, Any] | None:
        """Obtém perfil detalhado de um país por código ISO-2."""

    @abstractmethod
    def upsert_countries(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Insere ou actualiza em lote perfis de países no AEO."""

    @abstractmethod
    def list_alerts(self, *, country_code: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        """Lista alertas regulatórios e de política económica."""

    @abstractmethod
    def create_alert(self, row: dict[str, Any]) -> dict[str, Any]:
        """Cria um novo alerta regulatório com fonte oficial."""
