"""Contrato de repositório para taxas de câmbio dinâmicas (fx_rates)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class IFxRateRepository(ABC):
    @abstractmethod
    def list_all(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def upsert_many(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        raise NotImplementedError
