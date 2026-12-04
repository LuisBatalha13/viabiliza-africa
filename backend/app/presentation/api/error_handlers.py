from __future__ import annotations

import traceback
from flask import Flask, g, jsonify, request
from httpx import HTTPError, RemoteProtocolError
from marshmallow import ValidationError as MarshmallowValidationError
from postgrest.exceptions import APIError as PostgrestAPIError
from werkzeug.exceptions import HTTPException

from app.domain.exceptions.domain_exceptions import (
    AccountPendingApprovalError,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    DomainException,
    EntityNotFoundError,
    ValidationError,
)
from app.domain.services.error_remediation_engine import (
    diagnose_error,
    infer_module_from_path,
    infer_project_id_from_path,
)


def _record_error_safely(
    app: Flask,
    *,
    http_status: int,
    error_code: str,
    error_message: str,
    details: dict | None = None,
    exc: Exception | None = None,
) -> None:
    """Regista erro estruturado com diagnóstico e sugestão de correcção sem jamais falhar o response."""
    try:
        path = request.path or ""
        if not path.startswith("/api/v1") or path == "/api/v1/telemetry/client-error":
            return
        if http_status == 401 and getattr(g, "current_user", None) is None and path != "/api/v1/auth/login":
            return
        container = app.extensions.get("container")
        repo = getattr(container, "error_telemetry_repository", None)
        if repo is None:
            return

        current_user = getattr(g, "current_user", None)
        module = infer_module_from_path(path)
        project_id = infer_project_id_from_path(path)
        exc_type = type(exc).__name__ if exc else None
        diagnosis = diagnose_error(
            module=module,
            http_status=http_status,
            error_code=error_code,
            error_message=error_message,
            endpoint=path,
            exc_type=exc_type,
        )
        stack_txt = None
        if http_status >= 500 and exc is not None:
            stack_txt = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))[-2500:]

        repo.record_event(
            {
                "user_id": current_user.id if current_user else None,
                "user_email": current_user.email if current_user else None,
                "user_name": current_user.full_name if current_user else None,
                "user_role": current_user.role.value if current_user else None,
                "project_id": project_id,
                "module": module,
                "error_category": diagnosis["error_category"],
                "severity": diagnosis["severity"],
                "http_status": http_status,
                "http_method": request.method,
                "endpoint": path,
                "error_code": error_code,
                "error_message": error_message,
                "error_details": details or {},
                "stack_excerpt": stack_txt,
                "root_cause_pt": diagnosis["root_cause_pt"],
                "suggested_fix_pt": diagnosis["suggested_fix_pt"],
                "client_message_pt": diagnosis["client_message_pt"],
            }
        )
    except Exception:
        pass


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(DomainException)
    def handle_domain_exception(exc: DomainException):
        status_map = {
            EntityNotFoundError: 404,
            AuthenticationError: 401,
            AuthorizationError: 403,
            AccountPendingApprovalError: 403,
            ValidationError: 400,
            ConflictError: 409,
        }
        status = status_map.get(type(exc), 400)
        payload: dict = {"code": exc.code, "message": exc.message}
        if isinstance(exc, AccountPendingApprovalError):
            payload["email"] = exc.email
        _record_error_safely(
            app,
            http_status=status,
            error_code=exc.code,
            error_message=exc.message,
            exc=exc,
        )
        return jsonify({"error": payload}), status

    @app.errorhandler(RemoteProtocolError)
    @app.errorhandler(HTTPError)
    def handle_http_transport_error(exc: Exception):
        msg = "Falha temporária na ligação à base de dados. Tente novamente."
        _record_error_safely(
            app,
            http_status=503,
            error_code="database_unavailable",
            error_message=f"{msg} ({type(exc).__name__})",
            exc=exc,
        )
        return jsonify({"error": {"code": "database_unavailable", "message": msg}}), 503

    @app.errorhandler(PostgrestAPIError)
    def handle_postgrest_error(exc: PostgrestAPIError):
        message = exc.message or "Erro na base de dados"
        if exc.code == "PGRST205":
            message = (
                "Tabela não encontrada no Supabase. "
                "Execute as migrations em migrations/supabase/ no SQL Editor."
            )
        _record_error_safely(
            app,
            http_status=500,
            error_code="database_error",
            error_message=message,
            details={"pg_code": exc.code, "details": exc.details},
            exc=exc,
        )
        return jsonify(
            {"error": {"code": "database_error", "message": message, "details": exc.details}}
        ), 500

    @app.errorhandler(MarshmallowValidationError)
    def handle_marshmallow_validation(exc: MarshmallowValidationError):
        _record_error_safely(
            app,
            http_status=400,
            error_code="validation_error",
            error_message="Dados inválidos",
            details=exc.messages if isinstance(exc.messages, dict) else {"messages": exc.messages},
            exc=exc,
        )
        return jsonify(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Dados inválidos",
                    "details": exc.messages,
                }
            }
        ), 400

    @app.errorhandler(404)
    def handle_not_found(_exc):
        return jsonify(
            {"error": {"code": "not_found", "message": "Recurso não encontrado"}}
        ), 404

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        if isinstance(exc, HTTPException):
            code = exc.code or 500
            if code >= 500:
                _record_error_safely(
                    app,
                    http_status=code,
                    error_code="http_error",
                    error_message=str(exc.description or exc),
                    exc=exc,
                )
            return jsonify({"error": {"code": "http_error", "message": str(exc.description or "Erro")}}), code

        _record_error_safely(
            app,
            http_status=500,
            error_code="internal_error",
            error_message=f"{type(exc).__name__}: {exc}",
            exc=exc,
        )
        return jsonify(
            {"error": {"code": "internal_error", "message": "Erro interno do servidor"}}
        ), 500
