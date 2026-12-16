import smtplib
from uuid import UUID

import requests

from app.application.services.admin_access_policy import AdminAccessPolicy
from app.application.services.integration_config_service import IntegrationConfigService
from app.application.use_cases.admin.mappers import to_integration_output
from app.domain.enums.access_action import AccessAction
from app.domain.enums.integration_key import IntegrationKey
from app.domain.exceptions.domain_exceptions import EntityNotFoundError, ValidationError
from app.domain.repositories.access_log_repository import IAccessLogRepository
from app.domain.repositories.admin_config_repository import IIntegrationSettingsRepository
from app.infrastructure.security.url_validator import UnsafeOutboundUrlError, validate_public_http_url


class ListIntegrationsUseCase:
    """UC36 — Listar integrações configuradas."""

    def __init__(
        self,
        admin_policy: AdminAccessPolicy,
        repository: IIntegrationSettingsRepository,
    ) -> None:
        self._policy = admin_policy
        self._repo = repository

    def execute(self, *, actor_id: UUID) -> dict:
        self._policy.require_admin(actor_id)
        items = self._repo.find_all()
        return {
            "items": [to_integration_output(i, masked=True) for i in items],
            "total": len(items),
        }


class GetIntegrationUseCase:
    def __init__(
        self,
        admin_policy: AdminAccessPolicy,
        repository: IIntegrationSettingsRepository,
    ) -> None:
        self._policy = admin_policy
        self._repo = repository

    def execute(self, *, actor_id: UUID, integration_key: str) -> dict:
        self._policy.require_admin(actor_id)
        if not IntegrationKey.is_valid(integration_key):
            raise ValidationError(f"Integração inválida: {integration_key}")
        row = self._repo.find_by_key(IntegrationKey(integration_key))
        if row is None:
            raise EntityNotFoundError("Integração", integration_key)
        return to_integration_output(row, masked=True)


class UpdateIntegrationUseCase:
    def __init__(
        self,
        admin_policy: AdminAccessPolicy,
        repository: IIntegrationSettingsRepository,
        config_service: IntegrationConfigService,
        access_log_repository: IAccessLogRepository,
    ) -> None:
        self._policy = admin_policy
        self._repo = repository
        self._config = config_service
        self._logs = access_log_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        integration_key: str,
        settings: dict,
        is_active: bool = True,
    ) -> dict:
        self._policy.require_admin(actor_id)
        if not IntegrationKey.is_valid(integration_key):
            raise ValidationError(f"Integração inválida: {integration_key}")

        key = IntegrationKey(integration_key)
        existing = self._repo.find_by_key(key)
        merged = dict(existing.settings) if existing else {}
        for k, v in settings.items():
            if v is not None and v != "":
                merged[k] = v

        # Normaliza sinónimos entre os campos da UI Admin e os consumidores backend
        if key == IntegrationKey.SMTP:
            if "from_email" in settings and settings["from_email"]:
                merged["from"] = settings["from_email"]
            elif "from" in settings and settings["from"]:
                merged.setdefault("from_email", settings["from"])
        elif key == IntegrationKey.TRELLO:
            if "token" in settings and settings["token"]:
                merged["api_token"] = settings["token"]
            elif "api_token" in settings and settings["api_token"]:
                merged.setdefault("token", settings["api_token"])

        encrypted = self._config.encrypt_settings(merged)
        row = self._repo.upsert(key, settings=encrypted, is_active=is_active, updated_by=actor_id)
        self._config.invalidate_cache()

        self._logs.create(
            user_id=actor_id,
            action=AccessAction.CONFIG_UPDATED,
            metadata={"type": "integration", "key": integration_key},
        )
        return to_integration_output(row, masked=True)


class TestIntegrationUseCase:
    """Testa ligação às integrações configuradas (BFA, BDA, SMTP, Trello)."""

    def __init__(
        self,
        admin_policy: AdminAccessPolicy,
        config_service: IntegrationConfigService,
    ) -> None:
        self._policy = admin_policy
        self._config = config_service

    def execute(self, *, actor_id: UUID, integration_key: str) -> dict:
        self._policy.require_admin(actor_id)
        if not IntegrationKey.is_valid(integration_key):
            raise ValidationError(f"Integração inválida: {integration_key}")

        key = IntegrationKey(integration_key)
        if key == IntegrationKey.SMTP:
            return self._test_smtp()
        if key == IntegrationKey.TRELLO:
            return self._test_trello()

        if key == IntegrationKey.BFA:
            url, api_key = self._config.get_bfa_config()
        else:
            url, api_key = self._config.get_bda_config()

        if not url:
            return {
                "success": False,
                "message": f"API {integration_key.upper()} não configurada — usando modo simulação",
            }

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        try:
            target_url = validate_public_http_url(url.rstrip("/") + "/health")
        except UnsafeOutboundUrlError as exc:
            return {"success": False, "message": f"URL bloqueada por segurança: {exc}"}

        try:
            response = requests.get(target_url, headers=headers, timeout=10, allow_redirects=False)
            ok = response.status_code < 500
            return {
                "success": ok,
                "status_code": response.status_code,
                "message": "Ligação OK" if ok else f"Resposta inesperada: {response.status_code}",
            }
        except requests.RequestException as exc:
            return {"success": False, "message": f"Falha na ligação: {exc}"}

    def _test_smtp(self) -> dict:
        cfg = self._config.get_smtp_config()
        host = (cfg.get("host") or "").strip()
        port = int(cfg.get("port") or 587)
        user = (cfg.get("user") or "").strip()
        password = cfg.get("password") or ""
        use_tls = cfg.get("use_tls", True)
        if not host:
            return {
                "success": False,
                "message": "SMTP não configurado — defina host, porta, utilizador e senha.",
            }
        try:
            with smtplib.SMTP(host, port, timeout=6) as server:
                server.ehlo()
                if use_tls and server.has_extn("starttls"):
                    server.starttls()
                    server.ehlo()
                if user and password:
                    server.login(user, password)
            return {
                "success": True,
                "message": f"Ligação SMTP autenticada em {host}:{port}",
            }
        except Exception as exc:
            return {"success": False, "message": f"Falha SMTP: {exc}"}

    def _test_trello(self) -> dict:
        api_key, api_token = self._config.get_trello_config()
        if not api_key or not api_token:
            return {
                "success": False,
                "message": "Trello não configurado — defina API Key e Token.",
            }
        try:
            resp = requests.get(
                "https://api.trello.com/1/members/me",
                params={"key": api_key, "token": api_token, "fields": "username"},
                timeout=6,
            )
            ok = resp.status_code == 200
            return {
                "success": ok,
                "status_code": resp.status_code,
                "message": "Ligação Trello OK" if ok else f"Credenciais Trello inválidas (HTTP {resp.status_code})",
            }
        except requests.RequestException as exc:
            return {"success": False, "message": f"Falha na ligação Trello: {exc}"}
