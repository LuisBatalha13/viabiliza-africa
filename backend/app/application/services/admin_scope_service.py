"""Serviço de controlo de acesso administrativo por Direcção & Escopo de País (Multi-País Pan-Africano)."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.admin_command_catalog import ACCESS_LEVEL_RANK, ADMIN_DEPARTMENTS, VALID_DEPARTMENT_IDS
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError


class AdminScopeService:
    """Resolve delegações de direcções (Finanças, RH, Parcerias, etc.) e escopo geográfico por utilizador."""

    def __init__(self, command_repo) -> None:
        self._repo = command_repo

    def resolve_scope(self, user: Any) -> dict[str, Any]:
        """Devolve o resumo de permissões administrativas do utilizador autenticado."""
        if user is None:
            return {
                "has_admin_access": False,
                "is_super_admin": False,
                "departments": [],
                "countries": [],
                "assignments": [],
            }

        if getattr(user, "role", None) == UserRole.ADMIN:
            return {
                "has_admin_access": True,
                "is_super_admin": True,
                "departments": [d["id"] for d in ADMIN_DEPARTMENTS],
                "countries": ["ALL"],
                "assignments": [
                    {
                        "department": "executive",
                        "access_level": "director",
                        "country_scope": ["ALL"],
                        "job_title": "Super Administrador Pan-Africano",
                    }
                ],
            }

        rows = self._repo.list_for_user(user.id)
        active_rows = [r for r in rows if r.get("is_active", True) and r.get("department") in VALID_DEPARTMENT_IDS]
        if not active_rows:
            return {
                "has_admin_access": False,
                "is_super_admin": False,
                "departments": [],
                "countries": [],
                "assignments": [],
            }

        dept_set: list[str] = []
        country_set: set[str] = set()
        for r in active_rows:
            d = str(r["department"])
            if d not in dept_set:
                dept_set.append(d)
            for c in r.get("country_scope") or ["ALL"]:
                country_set.add(str(c).strip().upper())

        if "ALL" in country_set:
            countries = ["ALL"]
        else:
            countries = sorted(country_set) or ["AO"]

        return {
            "has_admin_access": True,
            "is_super_admin": False,
            "departments": dept_set,
            "countries": countries,
            "assignments": active_rows,
        }

    def has_department_access(
        self,
        user: Any,
        department: str,
        *,
        min_level: str = "viewer",
        country: str | None = None,
    ) -> bool:
        if user is None:
            return False
        if getattr(user, "role", None) == UserRole.ADMIN:
            return True

        scope = self.resolve_scope(user)
        if not scope["has_admin_access"]:
            return False

        needed_rank = ACCESS_LEVEL_RANK.get(min_level, 1)
        req_cc = country.strip().upper() if (country and country.strip()) else None

        for assign in scope["assignments"]:
            a_dept = str(assign.get("department") or "")
            a_rank = ACCESS_LEVEL_RANK.get(str(assign.get("access_level") or "viewer"), 0)
            a_countries = {str(c).strip().upper() for c in (assign.get("country_scope") or ["ALL"])}

            # `executive` cobre supervisão transversal das demais direcções
            dept_ok = (department == "any") or (a_dept == department) or (a_dept == "executive")
            if not dept_ok or a_rank < needed_rank:
                continue

            if not req_cc or req_cc == "ALL":
                if req_cc == "ALL" and needed_rank > 1 and "ALL" not in a_countries:
                    continue
                return True
            if "ALL" in a_countries or req_cc in a_countries:
                return True

        return False

    def allowed_countries_for(self, user: Any, department: str) -> list[str]:
        if getattr(user, "role", None) == UserRole.ADMIN:
            return ["ALL"]
        scope = self.resolve_scope(user)
        countries: set[str] = set()
        for assign in scope["assignments"]:
            a_dept = str(assign.get("department") or "")
            if department == "any" or a_dept == department or a_dept == "executive":
                for c in assign.get("country_scope") or ["ALL"]:
                    countries.add(str(c).strip().upper())
        if "ALL" in countries:
            return ["ALL"]
        return sorted(countries)

    def ensure_access(
        self,
        user: Any,
        department: str,
        *,
        min_level: str = "viewer",
        country: str | None = None,
    ) -> dict[str, Any]:
        if not self.has_department_access(user, department, min_level=min_level, country=country):
            raise AuthorizationError(
                "Sem permissão administrativa para esta Direcção ou País."
            )
        return self.resolve_scope(user)
