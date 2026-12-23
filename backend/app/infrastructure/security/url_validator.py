"""Validação defensiva de URLs externas para prevenir SSRF (CWE-918)."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

_BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "ip6-localhost",
        "ip6-loopback",
        "metadata",
        "metadata.google.internal",
        "metadata.goog",
    }
)


class UnsafeOutboundUrlError(ValueError):
    """Levantada quando uma URL externa viola políticas anti-SSRF."""


def _assert_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        raise UnsafeOutboundUrlError(f"Endereço IP interno/reservado bloqueado por segurança: {ip}")


def validate_public_http_url(raw_url: str, *, require_https: bool = False) -> str:
    """Garante que a URL usa http/https público e não aponta para localhost, metadados cloud ou IPs privados."""
    cleaned = (raw_url or "").strip()
    if not cleaned:
        raise UnsafeOutboundUrlError("URL externa vazia.")

    parsed = urlparse(cleaned)
    scheme = (parsed.scheme or "").lower()
    allowed_schemes = ("https",) if require_https else ("http", "https")
    if scheme not in allowed_schemes:
        raise UnsafeOutboundUrlError(f"Esquema de URL não permitido: {scheme or 'nenhum'}")

    if parsed.username or parsed.password:
        raise UnsafeOutboundUrlError("Credenciais embutidas na URL não são permitidas.")

    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise UnsafeOutboundUrlError("Anfitrião da URL inválido.")

    if host in _BLOCKED_HOSTNAMES or host.endswith((".local", ".internal", ".localhost")):
        raise UnsafeOutboundUrlError(f"Anfitrião local/interno bloqueado: {host}")

    # Se for IP literal (IPv4/IPv6 ou inteiro convertido), valida directamente
    try:
        ip_literal = ipaddress.ip_address(host)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        _assert_public_ip(ip_literal)
        return cleaned

    # Tenta resolver DNS para mitigar DNS rebinding / IPs decimais
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if scheme == "https" else 80), type=socket.SOCK_STREAM)
        for family, _, _, _, sockaddr in infos:
            addr_str = sockaddr[0]
            try:
                resolved_ip = ipaddress.ip_address(addr_str.split("%")[0])
                _assert_public_ip(resolved_ip)
            except ValueError:
                continue
    except OSError as exc:
        # V-SEC-21: fail-closed em falha de resolução DNS (evita bypass / DNS rebinding)
        raise UnsafeOutboundUrlError(
            f"Não foi possível resolver o anfitrião externo com segurança: {host}"
        ) from exc

    return cleaned
