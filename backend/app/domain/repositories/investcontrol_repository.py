"""Interface do repositório do módulo InvestControl 360 / PIPM."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
from uuid import UUID

from app.domain.entities.investcontrol import (
    ExecutionBaseline,
    ExecutionChangeRequest,
    ExecutionCovenantRule,
    ExecutionProgressLog,
)


class IInvestControlRepository(ABC):
    @abstractmethod
    def get_active_baseline(self, project_id: UUID) -> ExecutionBaseline | None:
        """Obtém a linha de base congelada activa do projecto."""

    @abstractmethod
    def list_baselines(self, project_id: UUID) -> list[ExecutionBaseline]:
        """Lista todas as versões de linha de base congelada do projecto."""

    @abstractmethod
    def create_baseline(
        self,
        *,
        project_id: UUID,
        approval_source: str,
        approved_by: UUID | None,
        currency: str,
        baseline_capex_total: Decimal,
        baseline_opex_annual: Decimal,
        baseline_revenue_y1: Decimal,
        target_npv: Decimal,
        target_irr_pct: Decimal,
        target_payback_years: Decimal,
        target_dscr: Decimal,
        capex_items_json: list[dict],
        opex_items_json: list[dict],
        revenue_items_json: list[dict],
        wbs_tasks_json: list[dict],
        cashflow_forecast_json: dict,
        baseline_hash: str,
        notes: str | None = None,
    ) -> ExecutionBaseline:
        """Cria uma nova versão de linha de base congelada e desactiva anteriores."""

    @abstractmethod
    def list_progress_logs(self, project_id: UUID, *, limit: int = 200) -> list[ExecutionProgressLog]:
        """Lista autos de medição físicos/financeiros do projecto."""

    @abstractmethod
    def create_progress_log(
        self,
        *,
        project_id: UUID,
        baseline_id: UUID,
        task_id: UUID | None,
        wbs_code: str,
        cost_code: str | None,
        cost_group: str,
        period_label: str,
        physical_pct: Decimal,
        planned_value: Decimal,
        earned_value: Decimal,
        committed_amount: Decimal,
        actual_cost: Decimal,
        revenue_actual: Decimal,
        evidence_ref: str | None,
        notes: str | None,
        logged_by: UUID | None,
    ) -> ExecutionProgressLog:
        """Regista um lançamento ou auto de medição."""

    @abstractmethod
    def list_change_requests(self, project_id: UUID) -> list[ExecutionChangeRequest]:
        """Lista pedidos de alteração (Change Orders)."""

    @abstractmethod
    def get_change_request(self, change_id: UUID) -> ExecutionChangeRequest | None:
        """Obtém um Change Order pelo ID."""

    @abstractmethod
    def create_change_request(
        self,
        *,
        project_id: UUID,
        baseline_id: UUID,
        request_type: str,
        title: str,
        justification: str | None,
        wbs_code: str | None,
        cost_code: str | None,
        delta_capex: Decimal,
        delta_opex_annual: Decimal,
        delta_days: int,
        simulated_npv: Decimal | None,
        simulated_irr_pct: Decimal | None,
        simulated_dscr: Decimal | None,
        requested_by: UUID | None,
    ) -> ExecutionChangeRequest:
        """Regista um novo pedido de alteração com simulação prévia."""

    @abstractmethod
    def decide_change_request(
        self,
        change_id: UUID,
        *,
        status: str,
        decided_by: UUID,
        decision_notes: str | None = None,
    ) -> ExecutionChangeRequest:
        """Aprova ou rejeita um Change Order."""

    @abstractmethod
    def list_covenants(self, project_id: UUID) -> list[ExecutionCovenantRule]:
        """Lista regras de covenants do projecto."""

    @abstractmethod
    def upsert_default_covenants(
        self,
        project_id: UUID,
        rules: list[dict],
    ) -> list[ExecutionCovenantRule]:
        """Inicializa ou actualiza covenants contratuais do projecto."""

    @abstractmethod
    def update_covenant_status(
        self,
        covenant_id: UUID,
        *,
        status: str,
        last_evaluated_value: Decimal | None,
    ) -> ExecutionCovenantRule:
        """Actualiza resultado da última avaliação do covenant."""

    @abstractmethod
    def list_projects_with_active_baseline(self) -> list[ExecutionBaseline]:
        """Lista linhas de base activas para vista consolidada de carteira InvestControl 360."""
