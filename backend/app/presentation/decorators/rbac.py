from functools import wraps
from typing import Callable

from flask import current_app, g, jsonify, request

from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthenticationError, AuthorizationError


def require_auth(fn: Callable):
    """Decorator que exige utilizador autenticado."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not getattr(g, "current_user", None):
            return _error_response(AuthenticationError("Token de autenticação em falta"), 401)
        return fn(*args, **kwargs)

    return wrapper


def require_roles(*roles: UserRole):
    """Decorator RBAC — exige um dos perfis indicados."""

    def decorator(fn: Callable):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            current = g.current_user
            if current.role not in roles:
                return _error_response(
                    AuthorizationError("Não tem permissão para esta operação"),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def require_admin_scope(department: str, min_level: str = "viewer"):
    """Decorator RBAC multi-direcção e multi-país (ADMIN global ou gestor delegado no departamento/país)."""

    def decorator(fn: Callable):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            current = g.current_user
            if current.role == UserRole.ADMIN:
                return fn(*args, **kwargs)
            container = current_app.extensions.get("container")
            scope_svc = getattr(container, "admin_scope_service", None) if container else None
            if scope_svc is None:
                return _error_response(
                    AuthorizationError("Sem permissão para esta operação administrativa"),
                    403,
                )
            country = request.args.get("country")
            if country is None and request.is_json:
                body = request.get_json(silent=True)
                if isinstance(body, dict):
                    country = body.get("country")
            if not scope_svc.has_department_access(
                current,
                department,
                min_level=min_level,
                country=str(country) if country else None,
            ):
                return _error_response(
                    AuthorizationError("Sem permissão administrativa para esta Direcção ou País"),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def _error_response(exc: Exception, status: int):
    code = getattr(exc, "code", "error")
    message = getattr(exc, "message", str(exc))
    return jsonify({"error": {"code": code, "message": message}}), status
