from uuid import UUID

from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.services.shared_project_capability_policy import SharedProjectCapabilityPolicy
from app.application.use_cases.projects.project_mapper import to_share_output
from app.application.use_cases.projects.share_project import ShareProjectUseCase
from app.domain.enums.project_capability import ProjectCapability
from app.domain.enums.share_permission import SharePermission
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import (
    AuthorizationError,
    ConflictError,
    EntityNotFoundError,
    ValidationError,
)
from app.domain.repositories.analyst_office_repository import IAnalystOfficeRepository
from app.domain.repositories.office_client_company_repository import IOfficeClientCompanyRepository
from app.domain.repositories.project_repository import IProjectRepository, ProjectFilters
from app.domain.repositories.project_share_repository import IProjectShareRepository
from app.domain.repositories.user_repository import IUserRepository
from app.domain.services.share_capabilities import capability_labels_pt, merge_capabilities


class OfficeAccessPolicy:
    def resolve_owner_id(self, actor, requested_owner_id: UUID | None) -> UUID:
        if actor.role == UserRole.ADMIN:
            return requested_owner_id or actor.id
        if actor.role != UserRole.FINANCIAL:
            raise AuthorizationError("Apenas analistas gerem o escritório.")
        return actor.id

    def can_manage_office(self, actor, owner_id: UUID) -> bool:
        if not actor.is_active:
            return False
        if actor.role == UserRole.ADMIN:
            return True
        return actor.role == UserRole.FINANCIAL and actor.id == owner_id


def _member_output(member, *, project_ids: list[str] | None = None) -> dict:
    return {
        "id": str(member.id),
        "owner_id": str(member.owner_id),
        "user_id": str(member.user_id) if member.user_id else None,
        "email": member.email,
        "full_name": member.full_name,
        "job_title": member.job_title,
        "status": member.status,
        "notes": member.notes,
        "project_ids": project_ids or [],
        "created_at": member.created_at.isoformat(),
        "updated_at": member.updated_at.isoformat(),
    }


def _client_matches_project(client, project) -> bool:
    pid_link = getattr(project, "client_company_id", None)
    if pid_link is not None:
        return pid_link == client.id
    c_nif = (client.company_tax_id or "").strip().lower()
    p_nif = (getattr(project, "company_tax_id", None) or "").strip().lower()
    if c_nif and p_nif and c_nif == p_nif:
        return True
    c_name = (client.company_name or "").strip().lower()
    p_name = (getattr(project, "company_name", None) or "").strip().lower()
    return bool(c_name and p_name and c_name == p_name)


def _client_output(client, *, projects: list | None = None) -> dict:
    linked = projects or []
    currencies: dict[str, float] = {}
    for p in linked:
        cur = p.currency.value if hasattr(p.currency, "value") else str(p.currency or "AOA")
        currencies[cur] = currencies.get(cur, 0.0) + float(p.investment_amount or 0)
    primary_cur = max(currencies.items(), key=lambda kv: kv[1])[0] if currencies else client.currency
    return {
        "id": str(client.id),
        "owner_id": str(client.owner_id),
        "company_name": client.company_name,
        "company_tax_id": client.company_tax_id,
        "promoter_type": client.promoter_type,
        "sector": client.sector,
        "country": client.country,
        "currency": client.currency,
        "company_province": client.company_province,
        "company_municipality": client.company_municipality,
        "company_address": client.company_address,
        "company_activity": client.company_activity,
        "company_phone": client.company_phone,
        "company_email": client.company_email,
        "company_website": client.company_website,
        "rep_full_name": client.rep_full_name,
        "rep_email": client.rep_email,
        "rep_id_number": client.rep_id_number,
        "rep_phone": client.rep_phone,
        "rep_role": client.rep_role,
        "notes": client.notes,
        "status": client.status,
        "projects_count": len(linked),
        "total_investment": round(currencies.get(primary_cur, 0.0), 2),
        "investment_currency": primary_cur,
        "projects": [
            {
                "id": str(p.id),
                "name": p.name,
                "status": p.status.value,
                "sector": p.sector.value,
                "currency": p.currency.value,
                "investment_amount": str(p.investment_amount),
            }
            for p in linked[:8]
        ],
        "created_at": client.created_at.isoformat(),
        "updated_at": client.updated_at.isoformat(),
    }


class GetOfficeDashboardUseCase:
    def __init__(
        self,
        users: IUserRepository,
        projects: IProjectRepository,
        shares: IProjectShareRepository,
        office: IAnalystOfficeRepository,
        policy: OfficeAccessPolicy,
        clients: IOfficeClientCompanyRepository | None = None,
    ) -> None:
        self._users = users
        self._projects = projects
        self._shares = shares
        self._office = office
        self._policy = policy
        self._clients = clients

    def execute(self, *, actor_id: UUID, owner_id: UUID | None = None) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        resolved_owner = self._policy.resolve_owner_id(actor, owner_id)
        if not self._policy.can_manage_office(actor, resolved_owner):
            raise AuthorizationError("Sem acesso")

        owner = self._users.find_by_id(resolved_owner)
        project_rows = self._projects.find_all(
            ProjectFilters(owner_id=resolved_owner), limit=200, offset=0
        )
        project_ids = [p.id for p in project_rows]
        share_counts = self._shares.count_by_projects(project_ids)
        members = self._office.find_by_owner(resolved_owner)
        client_rows = self._clients.find_by_owner(resolved_owner) if self._clients else []

        client_outputs = [
            _client_output(c, projects=[p for p in project_rows if _client_matches_project(c, p)])
            for c in client_rows
        ]
        client_by_id = {c.id: c.company_name for c in client_rows}

        unlinked_companies: list[str] = []
        seen_names = {c.company_name.strip().lower() for c in client_rows}
        for p in project_rows:
            if getattr(p, "client_company_id", None) is None and (p.company_name or "").strip():
                low = p.company_name.strip().lower()
                if low not in seen_names:
                    seen_names.add(low)
                    unlinked_companies.append(p.company_name.strip())

        return {
            "owner": {
                "id": str(resolved_owner),
                "full_name": owner.full_name if owner else "",
                "email": owner.email if owner else "",
            },
            "stats": {
                "clients_count": len(client_rows),
                "unlinked_companies_count": len(unlinked_companies),
                "projects_count": len(project_rows),
                "active_projects_count": sum(1 for p in project_rows if p.status.value in ("in_progress", "under_review", "approved")),
                "members_count": len(members),
                "shared_slots": sum(share_counts.values()),
            },
            "capability_catalog": [
                {"key": k, "label_pt": capability_labels_pt()[k]}
                for k in ProjectCapability.keys()
            ],
            "client_companies": client_outputs,
            "projects": [
                {
                    "id": str(p.id),
                    "name": p.name,
                    "company_name": p.company_name,
                    "company_tax_id": p.company_tax_id,
                    "client_company_id": str(p.client_company_id) if getattr(p, "client_company_id", None) else None,
                    "client_company_name": client_by_id.get(getattr(p, "client_company_id", None)) or p.company_name,
                    "sector": p.sector.value,
                    "sector_label": p.sector.label_pt,
                    "country": p.country.value,
                    "currency": p.currency.value,
                    "investment_amount": str(p.investment_amount),
                    "promoter_type": getattr(p, "promoter_type", None) or "private_corporate",
                    "status": p.status.value,
                    "status_label": p.status.label_pt,
                    "shares_count": share_counts.get(p.id, 0),
                    "updated_at": p.updated_at.isoformat(),
                }
                for p in project_rows
            ],
        }


class ListOfficeMembersUseCase:
    def __init__(
        self,
        users: IUserRepository,
        office: IAnalystOfficeRepository,
        shares: IProjectShareRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._office = office
        self._shares = shares
        self._policy = policy

    def execute(self, *, actor_id: UUID, owner_id: UUID | None = None) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        resolved_owner = self._policy.resolve_owner_id(actor, owner_id)
        if not self._policy.can_manage_office(actor, resolved_owner):
            raise AuthorizationError("Sem acesso")

        members = self._office.find_by_owner(resolved_owner)
        member_ids = [m.id for m in members]
        projects_by_member = self._shares.project_ids_by_office_members(member_ids)
        items = []
        for member in members:
            project_ids = [str(pid) for pid in projects_by_member.get(member.id, [])]
            items.append(_member_output(member, project_ids=project_ids))
        return {"items": items, "total": len(items)}


class CreateOfficeMemberUseCase:
    def __init__(
        self,
        users: IUserRepository,
        office: IAnalystOfficeRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._office = office
        self._policy = policy

    def execute(
        self,
        *,
        actor_id: UUID,
        owner_id: UUID | None,
        email: str,
        full_name: str,
        job_title: str,
        notes: str | None = None,
    ) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        resolved_owner = self._policy.resolve_owner_id(actor, owner_id)
        if not self._policy.can_manage_office(actor, resolved_owner):
            raise AuthorizationError("Sem acesso")

        normalized_email = email.strip().lower()
        if not normalized_email or "@" not in normalized_email:
            raise ValidationError("Email inválido")
        if self._office.find_by_owner_and_email(resolved_owner, normalized_email):
            raise ConflictError("Já existe um profissional activo com este email no escritório.")

        linked_user = self._users.find_by_email(normalized_email)
        if linked_user and linked_user.role == UserRole.ADMIN:
            raise ValidationError("Não é possível adicionar administradores ao escritório.")

        created = self._office.create(
            owner_id=resolved_owner,
            email=normalized_email,
            full_name=full_name,
            job_title=job_title,
            user_id=linked_user.id if linked_user else None,
            notes=notes,
        )
        return _member_output(created)


class UpdateOfficeMemberUseCase:
    def __init__(
        self,
        users: IUserRepository,
        office: IAnalystOfficeRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._office = office
        self._policy = policy

    def execute(
        self,
        *,
        actor_id: UUID,
        member_id: UUID,
        full_name: str | None = None,
        job_title: str | None = None,
        notes: str | None = None,
    ) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        member = self._office.find_by_id(member_id)
        if member is None:
            raise EntityNotFoundError("Profissional", str(member_id))
        if not self._policy.can_manage_office(actor, member.owner_id):
            raise AuthorizationError("Sem acesso")

        updated = self._office.update(
            member_id,
            full_name=full_name,
            job_title=job_title,
            notes=notes,
        )
        return _member_output(updated)


class ArchiveOfficeMemberUseCase:
    def __init__(
        self,
        users: IUserRepository,
        office: IAnalystOfficeRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._office = office
        self._policy = policy

    def execute(self, *, actor_id: UUID, member_id: UUID) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        member = self._office.find_by_id(member_id)
        if member is None:
            raise EntityNotFoundError("Profissional", str(member_id))
        if not self._policy.can_manage_office(actor, member.owner_id):
            raise AuthorizationError("Sem acesso")
        updated = self._office.update(member_id, status="archived")
        return _member_output(updated)


class AssignOfficeMemberProjectsUseCase:
    def __init__(
        self,
        users: IUserRepository,
        projects: IProjectRepository,
        office: IAnalystOfficeRepository,
        shares: IProjectShareRepository,
        policy: OfficeAccessPolicy,
        project_policy: ProjectAccessPolicy,
        share_project: ShareProjectUseCase,
    ) -> None:
        self._users = users
        self._projects = projects
        self._office = office
        self._shares = shares
        self._policy = policy
        self._project_policy = project_policy
        self._share_project = share_project

    def execute(
        self,
        *,
        actor_id: UUID,
        member_id: UUID,
        project_ids: list[UUID] | None = None,
        permission: str = "collaborate",
        capabilities: dict[str, bool] | None = None,
        assignments: list[dict] | None = None,
    ) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        member = self._office.find_by_id(member_id)
        if member is None or not member.is_active:
            raise EntityNotFoundError("Profissional", str(member_id))
        if not self._policy.can_manage_office(actor, member.owner_id):
            raise AuthorizationError("Sem acesso")
        work_items: list[dict] = []
        if assignments:
            for row in assignments:
                pid = row.get("project_id")
                if pid is None:
                    raise ValidationError("project_id em falta na atribuição.")
                perm_str = row.get("permission") or permission
                if not SharePermission.is_valid(perm_str):
                    raise ValidationError("Permissão inválida")
                work_items.append(
                    {
                        "project_id": UUID(str(pid)) if not isinstance(pid, UUID) else pid,
                        "permission": SharePermission(perm_str),
                        "capabilities": merge_capabilities(
                            SharePermission(perm_str),
                            row.get("capabilities"),
                        ),
                    }
                )
        elif project_ids:
            if not SharePermission.is_valid(permission):
                raise ValidationError("Permissão inválida")
            perm = SharePermission(permission)
            merged_caps = merge_capabilities(perm, capabilities)
            work_items = [
                {"project_id": pid, "permission": perm, "capabilities": merged_caps}
                for pid in project_ids
            ]
        else:
            raise ValidationError("Seleccione pelo menos um projecto.")

        if not work_items:
            raise ValidationError("Seleccione pelo menos um projecto.")

        results: list[dict] = []
        for item in work_items:
            pid = item["project_id"]
            perm = item["permission"]
            merged_caps = item["capabilities"]
            project = self._projects.find_by_id(pid)
            if project is None or project.owner_id != member.owner_id:
                raise ValidationError(f"Projecto inválido ou não pertence ao analista: {pid}")

            if member.user_id is None:
                from app.application.dto.project_dto import ShareProjectInput

                invite_result = self._share_project.execute(
                    ShareProjectInput(
                        actor_id=actor_id,
                        project_id=pid,
                        user_email=member.email,
                        permission=perm.value,
                        capabilities=merged_caps,
                        office_member_id=member.id,
                        job_title=member.job_title,
                    )
                )
                pending = getattr(invite_result, "pending_invite", False)
                results.append(
                    {
                        "project_id": str(pid),
                        "status": "invite_pending" if pending else "shared",
                        "message": getattr(invite_result, "message", None),
                    }
                )
                continue

            existing = self._shares.find_by_project_and_user(pid, member.user_id)
            if existing:
                share = self._shares.update(
                    pid,
                    member.user_id,
                    permission=perm,
                    office_member_id=member.id,
                    job_title=member.job_title,
                    capabilities=merged_caps,
                )
            else:
                share = self._shares.create(
                    project_id=pid,
                    user_id=member.user_id,
                    shared_by=actor_id,
                    permission=perm,
                    office_member_id=member.id,
                    job_title=member.job_title,
                    capabilities=merged_caps,
                )
            user = self._users.find_by_id(member.user_id)
            shared_by = self._users.find_by_id(share.shared_by)
            if user and shared_by:
                results.append(
                    {
                        "project_id": str(pid),
                        "status": "shared",
                        "share": to_share_output(share, user=user, shared_by_user=shared_by),
                    }
                )

        return {"results": results, "member_id": str(member_id)}


class ListOfficeMemberAccessUseCase:
    def __init__(
        self,
        users: IUserRepository,
        projects: IProjectRepository,
        office: IAnalystOfficeRepository,
        shares: IProjectShareRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._projects = projects
        self._office = office
        self._shares = shares
        self._policy = policy

    def execute(self, *, actor_id: UUID, member_id: UUID) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        member = self._office.find_by_id(member_id)
        if member is None:
            raise EntityNotFoundError("Profissional", str(member_id))
        if not self._policy.can_manage_office(actor, member.owner_id):
            raise AuthorizationError("Sem acesso")

        items: list[dict] = []
        for share in self._shares.find_by_office_member(member.id):
            project = self._projects.find_by_id(share.project_id)
            if project is None:
                continue
            items.append(
                {
                    "project_id": str(share.project_id),
                    "project_name": project.name,
                    "permission": share.permission.value,
                    "job_title": share.job_title,
                    "capabilities": share.capabilities,
                    "effective_capabilities": share.effective_capabilities(),
                }
            )
        if member.user_id:
            owned = self._projects.find_all(
                ProjectFilters(owner_id=member.owner_id), limit=200, offset=0
            )
            seen = {i["project_id"] for i in items}
            for project in owned:
                share = self._shares.find_by_project_and_user(project.id, member.user_id)
                if share is None or str(project.id) in seen:
                    continue
                items.append(
                    {
                        "project_id": str(share.project_id),
                        "project_name": project.name,
                        "permission": share.permission.value,
                        "job_title": share.job_title,
                        "capabilities": share.capabilities,
                        "effective_capabilities": share.effective_capabilities(),
                    }
                )
        return {"member_id": str(member_id), "items": items, "total": len(items)}


class AdminListOfficesUseCase:
    def __init__(
        self,
        users: IUserRepository,
        office: IAnalystOfficeRepository,
        projects: IProjectRepository,
    ) -> None:
        self._users = users
        self._office = office
        self._projects = projects

    def execute(self, *, actor_id: UUID) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None or actor.role != UserRole.ADMIN:
            raise AuthorizationError("Apenas administradores")

        summaries = self._office.list_all_summaries(limit=500)
        summary_by_owner: dict[str, int] = {
            str(row["owner_id"]): int(row.get("active_members") or 0)
            for row in summaries
            if row.get("owner_id")
        }

        analysts = self._users.find_all(role=UserRole.FINANCIAL, limit=500, offset=0)
        admins = self._users.find_all(role=UserRole.ADMIN, limit=200, offset=0)
        users_by_id = {str(u.id): u for u in analysts + admins}

        # Batch único de contagem de projectos por proprietário (elimina N+1 de 500–1.000+ queries)
        projects_by_owner: dict[str, int] = {}
        offset = 0
        while offset < 5000:
            batch = self._projects.find_all(ProjectFilters(), limit=500, offset=offset)
            if not batch:
                break
            for proj in batch:
                pid = str(getattr(proj, "owner_id", "") or "")
                if pid:
                    projects_by_owner[pid] = projects_by_owner.get(pid, 0) + 1
            if len(batch) < 500:
                break
            offset += 500

        items = []
        seen_owners: set[str] = set()
        for owner_id_str, active_members in summary_by_owner.items():
            owner = users_by_id.get(owner_id_str)
            if owner is None:
                try:
                    owner = self._users.find_by_id(UUID(owner_id_str))
                except ValueError:
                    continue
            if owner is None or owner.role not in (UserRole.FINANCIAL, UserRole.ADMIN):
                continue
            seen_owners.add(owner_id_str)
            items.append(
                {
                    "owner_id": owner_id_str,
                    "owner_name": owner.full_name,
                    "owner_email": owner.email,
                    "active_members": active_members,
                    "projects_count": projects_by_owner.get(owner_id_str, 0),
                }
            )

        for fin in analysts + admins:
            fin_id = str(fin.id)
            if fin_id in seen_owners:
                continue
            p_cnt = projects_by_owner.get(fin_id, 0)
            members_cnt = summary_by_owner.get(fin_id, 0)
            if fin.role == UserRole.ADMIN and p_cnt == 0 and members_cnt == 0:
                continue
            seen_owners.add(fin_id)
            items.append(
                {
                    "owner_id": fin_id,
                    "owner_name": fin.full_name,
                    "owner_email": fin.email,
                    "active_members": members_cnt,
                    "projects_count": p_cnt,
                }
            )

        items.sort(key=lambda x: x["owner_name"].lower())
        return {"items": items, "total": len(items)}


class ListOfficeClientsUseCase:
    def __init__(
        self,
        users: IUserRepository,
        clients: IOfficeClientCompanyRepository,
        projects: IProjectRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._clients = clients
        self._projects = projects
        self._policy = policy

    def execute(self, *, actor_id: UUID, owner_id: UUID | None = None) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        resolved_owner = self._policy.resolve_owner_id(actor, owner_id)
        if not self._policy.can_manage_office(actor, resolved_owner):
            raise AuthorizationError("Sem acesso")

        client_rows = self._clients.find_by_owner(resolved_owner)
        project_rows = self._projects.find_all(ProjectFilters(owner_id=resolved_owner), limit=500, offset=0)
        items = [
            _client_output(c, projects=[p for p in project_rows if _client_matches_project(c, p)])
            for c in client_rows
        ]
        return {"items": items, "total": len(items)}


class GetOfficeClientUseCase:
    def __init__(
        self,
        users: IUserRepository,
        clients: IOfficeClientCompanyRepository,
        projects: IProjectRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._clients = clients
        self._projects = projects
        self._policy = policy

    def execute(self, *, actor_id: UUID, client_id: UUID) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        client = self._clients.find_by_id(client_id)
        if client is None or not client.is_active:
            raise EntityNotFoundError("Empresa Promotora", str(client_id))
        if not self._policy.can_manage_office(actor, client.owner_id):
            raise AuthorizationError("Sem acesso")
        project_rows = self._projects.find_all(ProjectFilters(owner_id=client.owner_id), limit=500, offset=0)
        linked = [p for p in project_rows if _client_matches_project(client, p)]
        return _client_output(client, projects=linked)


class CreateOfficeClientUseCase:
    def __init__(
        self,
        users: IUserRepository,
        clients: IOfficeClientCompanyRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._clients = clients
        self._policy = policy

    def execute(self, *, actor_id: UUID, owner_id: UUID | None = None, **fields) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        resolved_owner = self._policy.resolve_owner_id(actor, owner_id)
        if not self._policy.can_manage_office(actor, resolved_owner):
            raise AuthorizationError("Sem acesso")

        name = (fields.get("company_name") or "").strip()
        if len(name) < 2:
            raise ValidationError("Nome da empresa promotora deve ter pelo menos 2 caracteres.")

        nif = (fields.get("company_tax_id") or "").strip()
        if nif and self._clients.find_by_owner_and_tax_id(resolved_owner, nif):
            raise ConflictError("Já existe uma empresa activa com este NIF na carteira do escritório.")

        created = self._clients.create(owner_id=resolved_owner, **fields)
        return _client_output(created)


class UpdateOfficeClientUseCase:
    def __init__(
        self,
        users: IUserRepository,
        clients: IOfficeClientCompanyRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._clients = clients
        self._policy = policy

    def execute(self, *, actor_id: UUID, client_id: UUID, **fields) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        client = self._clients.find_by_id(client_id)
        if client is None:
            raise EntityNotFoundError("Empresa Promotora", str(client_id))
        if not self._policy.can_manage_office(actor, client.owner_id):
            raise AuthorizationError("Sem acesso")

        nif = (fields.get("company_tax_id") or "").strip() if "company_tax_id" in fields else ""
        if nif:
            existing = self._clients.find_by_owner_and_tax_id(client.owner_id, nif)
            if existing and existing.id != client.id:
                raise ConflictError("Já existe outra empresa activa com este NIF no escritório.")

        updated = self._clients.update(client_id, **fields)
        return _client_output(updated)


class ArchiveOfficeClientUseCase:
    def __init__(
        self,
        users: IUserRepository,
        clients: IOfficeClientCompanyRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._clients = clients
        self._policy = policy

    def execute(self, *, actor_id: UUID, client_id: UUID) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        client = self._clients.find_by_id(client_id)
        if client is None:
            raise EntityNotFoundError("Empresa Promotora", str(client_id))
        if not self._policy.can_manage_office(actor, client.owner_id):
            raise AuthorizationError("Sem acesso")

        updated = self._clients.update(client_id, status="archived")
        return _client_output(updated)


class SyncOfficeClientsFromProjectsUseCase:
    """Importa e associa automaticamente empresas promotoras a partir dos projectos existentes."""

    def __init__(
        self,
        users: IUserRepository,
        clients: IOfficeClientCompanyRepository,
        projects: IProjectRepository,
        policy: OfficeAccessPolicy,
    ) -> None:
        self._users = users
        self._clients = clients
        self._projects = projects
        self._policy = policy

    def execute(self, *, actor_id: UUID, owner_id: UUID | None = None) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        resolved_owner = self._policy.resolve_owner_id(actor, owner_id)
        if not self._policy.can_manage_office(actor, resolved_owner):
            raise AuthorizationError("Sem acesso")

        existing = self._clients.find_by_owner(resolved_owner)
        by_nif = {(c.company_tax_id or "").strip().lower(): c for c in existing if (c.company_tax_id or "").strip()}
        by_name = {c.company_name.strip().lower(): c for c in existing if c.company_name.strip()}
        project_rows = self._projects.find_all(ProjectFilters(owner_id=resolved_owner), limit=500, offset=0)

        created_count = 0
        linked_count = 0
        for p in project_rows:
            c_name = (p.company_name or "").strip()
            if not c_name:
                continue
            p_nif = (p.company_tax_id or "").strip().lower()
            matched = by_nif.get(p_nif) if p_nif else None
            if matched is None:
                matched = by_name.get(c_name.lower())
            if matched is None:
                matched = self._clients.create(
                    owner_id=resolved_owner,
                    company_name=c_name,
                    company_tax_id=p.company_tax_id,
                    promoter_type=getattr(p, "promoter_type", None) or "private_corporate",
                    sector=p.sector.value,
                    country=p.country.value,
                    currency=p.currency.value,
                    company_province=p.company_province,
                    company_municipality=p.company_municipality,
                    company_address=p.company_address,
                    company_activity=p.company_activity,
                    company_phone=p.company_phone,
                    company_email=p.company_email,
                    company_website=p.company_website,
                    rep_full_name=p.rep_full_name,
                    rep_email=p.rep_email,
                    rep_id_number=p.rep_id_number,
                    rep_phone=p.rep_phone,
                    rep_role=p.rep_role,
                )
                created_count += 1
                if p_nif:
                    by_nif[p_nif] = matched
                by_name[c_name.lower()] = matched

            if getattr(p, "client_company_id", None) != matched.id:
                try:
                    self._projects.update(p.id, client_company_id=matched.id)
                    linked_count += 1
                except Exception:
                    pass

        return {"created": created_count, "linked_projects": linked_count}
