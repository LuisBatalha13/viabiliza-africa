"""Use cases do Plano de Implementação PIP (WBS, CPM/PERT & Matriz RACI)."""

from __future__ import annotations

from uuid import UUID

from app.application.services.collaboration_access_policy import CollaborationAccessPolicy
from app.application.services.kanban_task_service import KanbanTaskService
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.task_dependency_validator import TaskDependencyValidator
from app.domain.catalog.pip_cpm_engine import (
    build_default_pip_wbs_template,
    compute_pip_cpm_schedule,
)
from app.domain.enums.task_status import TaskStatus
from app.domain.exceptions.domain_exceptions import AuthorizationError
from app.domain.repositories.collaboration_repository import (
    IKanbanTaskRepository,
    ITaskDependencyRepository,
)


class GetProjectPipScheduleUseCase:
    """Calcula WBS, Matriz RACI e Caminho Crítico CPM/PERT sobre kanban_tasks."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        collaboration_policy: CollaborationAccessPolicy,
        task_repository: IKanbanTaskRepository,
        dependency_repository: ITaskDependencyRepository,
    ) -> None:
        self._ctx = context_resolver
        self._policy = collaboration_policy
        self._tasks = task_repository
        self._deps = dependency_repository

    def execute(self, *, actor_id: UUID, project_id: UUID, language: str = "pt") -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_collaborate(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para consultar o PIP do projeto")

        tasks = self._tasks.find_by_project(project_id)
        deps = self._deps.find_by_project(project_id)
        schedule = compute_pip_cpm_schedule(tasks, deps, language=language)
        return {
            "project_id": str(project_id),
            "currency": ctx.project.currency.value if hasattr(ctx.project.currency, "value") else str(ctx.project.currency),
            **schedule,
        }


class SeedDefaultPipWbsUseCase:
    """Popula 8 pacotes WBS padrão UNIDO IPPA com PERT + RACI + dependências DAG."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        collaboration_policy: CollaborationAccessPolicy,
        task_repository: IKanbanTaskRepository,
        dependency_repository: ITaskDependencyRepository,
        kanban_task_service: KanbanTaskService,
        dependency_validator: TaskDependencyValidator,
    ) -> None:
        self._ctx = context_resolver
        self._policy = collaboration_policy
        self._tasks = task_repository
        self._deps = dependency_repository
        self._kanban = kanban_task_service
        self._dep_validator = dependency_validator

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        language: str = "pt",
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_collaborate(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para estruturar o WBS do projeto")

        existing = self._tasks.find_by_project(project_id)
        existing_by_wbs = {getattr(t, "wbs_code", None): t for t in existing if getattr(t, "wbs_code", None)}
        packages, edges = build_default_pip_wbs_template(
            total_investment=float(ctx.project.investment_amount or 0),
            language=language,
        )

        pos = self._tasks.max_position(project_id, TaskStatus.TODO) + 1
        created_tasks = []
        for pkg in packages:
            if pkg["wbs_code"] in existing_by_wbs:
                created_tasks.append(existing_by_wbs[pkg["wbs_code"]])
                continue
            task = self._kanban.create(
                ctx.project,
                title=pkg["title"],
                description=pkg["description"],
                assignee_id=None,
                due_date=None,
                status=TaskStatus.TODO,
                position=pos,
                created_by=actor_id,
                wbs_code=pkg["wbs_code"],
                duration_days=pkg["duration_days"],
                optimistic_days=pkg["optimistic_days"],
                most_likely_days=pkg["most_likely_days"],
                pessimistic_days=pkg["pessimistic_days"],
                raci_responsible=pkg["raci_responsible"],
                raci_accountable=pkg["raci_accountable"],
                raci_consulted=pkg["raci_consulted"],
                raci_informed=pkg["raci_informed"],
                phase_gate=pkg["phase_gate"],
                budget_allocation=pkg["budget_allocation"],
            )
            created_tasks.append(task)
            pos += 1

        for pred_idx, succ_idx in edges:
            pred_t = created_tasks[pred_idx]
            succ_t = created_tasks[succ_idx]
            if not self._deps.exists(pred_t.id, succ_t.id):
                self._dep_validator.validate_create(project_id, pred_t.id, succ_t.id)
                self._deps.create(
                    project_id=project_id,
                    predecessor_task_id=pred_t.id,
                    successor_task_id=succ_t.id,
                    created_by=actor_id,
                )

        all_tasks = self._tasks.find_by_project(project_id)
        all_deps = self._deps.find_by_project(project_id)
        return {
            "project_id": str(project_id),
            **compute_pip_cpm_schedule(all_tasks, all_deps, language=language),
        }
