"""Interface universal de conectores ERP/CRM (VFTA-DQ-001 & anti-SSRF fail-closed)."""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
from typing import Any
import urllib.error
import urllib.request

from app.infrastructure.security.url_validator import (
    UnsafeOutboundUrlError,
    validate_public_http_url,
)

MAX_RESPONSE_BYTES = 10 * 1024 * 1024  # 10 MB


class ErpConnectorError(Exception):
    """Erro operacional ou de segurança na comunicação com ERP/CRM externo."""


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Bloqueia redirects HTTP para impedir bypass de SSRF via 301/302 (V-SEC-20)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ErpConnectorError(f"Redirect HTTP ({code}) bloqueado por política anti-SSRF.")


_SAFE_OPENER = urllib.request.build_opener(_NoRedirectHandler())


def safe_erp_get_json(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Executa GET JSON read-only com validação anti-SSRF, sem redirects e tecto de resposta."""
    try:
        safe_url = validate_public_http_url(url)
    except UnsafeOutboundUrlError as exc:
        raise ErpConnectorError(str(exc)) from exc

    hdrs = {"Accept": "application/json", "User-Agent": "ViabilizaAfrica-Connect/1.0", **(headers or {})}
    req = urllib.request.Request(safe_url, headers=hdrs, method="GET")
    try:
        with _SAFE_OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ErpConnectorError("Resposta do ERP excede o limite máximo de 10 MB.")
            text = raw.decode("utf-8", errors="replace").strip()
            if not text:
                return {}
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else {"items": parsed}
    except ErpConnectorError:
        raise
    except urllib.error.HTTPError as exc:
        # Não vaza credenciais nem corpos gigantes em erros
        detail = exc.read(512).decode("utf-8", errors="replace")
        raise ErpConnectorError(f"ERP HTTP {exc.code}: {detail[:240]}") from exc
    except urllib.error.URLError as exc:
        raise ErpConnectorError(f"Falha de rede ao contactar ERP: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise ErpConnectorError("Resposta inválida (JSON malformado) recebida do ERP.") from exc


class BaseErpCrmConnector(ABC):
    """Contrato comum para conectores ERP/CRM (Contabiliza, Odoo, Primavera, SAP, CRM)."""

    provider_code: str = "generic"

    @abstractmethod
    def fetch_manifest(self) -> dict[str, Any]:
        ...

    @abstractmethod
    def list_companies(self) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    def fetch_financial_pack(self, company_id: str, year: int) -> dict[str, Any]:
        ...

    @abstractmethod
    def fetch_valuation_inputs(self, company_id: str, year: int) -> dict[str, Any]:
        ...

    @abstractmethod
    def fetch_sales_pack(self, company_id: str, year: int) -> dict[str, Any]:
        ...

    @abstractmethod
    def fetch_hr_pack(self, company_id: str, year: int) -> dict[str, Any]:
        ...
