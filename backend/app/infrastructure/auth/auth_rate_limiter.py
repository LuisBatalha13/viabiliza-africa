"""Rate limiting persistente (Supabase com fallback em memória) para endpoints de autenticação."""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from app.domain.exceptions.domain_exceptions import ValidationError

logger = logging.getLogger(__name__)


class AuthRateLimiter:
    def __init__(
        self,
        *,
        max_attempts: int = 12,
        window_seconds: int = 900,
        supabase_client: Any = None,
    ) -> None:
        self._max = max_attempts
        self._window = window_seconds
        self._supabase = supabase_client
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def _key(self, scope: str, identifier: str) -> str:
        return f"{scope}:{identifier.strip().lower()}"

    def check(self, scope: str, identifier: str) -> None:
        if not identifier:
            return
        now = time.time()
        key = self._key(scope, identifier)

        if self._supabase is not None:
            try:
                self._check_persistent(key, now)
                return
            except ValidationError:
                raise
            except Exception as exc:
                logger.warning("Rate limit persistente indisponível, usando fallback em memória: %s", exc)

        self._check_memory(key, now)

    def _check_memory(self, key: str, now: float) -> None:
        with self._lock:
            window_start = now - self._window
            self._hits[key] = [t for t in self._hits[key] if t >= window_start]
            if len(self._hits[key]) >= self._max:
                raise ValidationError(
                    "Demasiadas tentativas. Aguarde alguns minutos e tente novamente."
                )
            self._hits[key].append(now)

    def _check_persistent(self, key: str, now: float) -> None:
        # V-SEC-12: preferir RPC PostgreSQL atómico (migração 073); fallback seguro se ainda não aplicada
        rpc_fn = getattr(self._supabase, "rpc", None)
        if callable(rpc_fn):
            try:
                rpc_res = rpc_fn(
                    "check_and_increment_rate_limit",
                    {
                        "p_rate_key": key,
                        "p_max_attempts": self._max,
                        "p_window_seconds": self._window,
                    },
                ).execute()
                rows = rpc_res.data or []
                if rows and isinstance(rows[0], dict) and "allowed" in rows[0]:
                    if not bool(rows[0]["allowed"]):
                        raise ValidationError(
                            "Demasiadas tentativas. Aguarde alguns minutos e tente novamente."
                        )
                    return
            except ValidationError:
                raise
            except Exception as exc:
                logger.debug("RPC check_and_increment_rate_limit indisponível, fallback tabela: %s", exc)

        window_start = now - self._window
        res = (
            self._supabase.table("auth_rate_limits")
            .select("attempts")
            .eq("rate_key", key)
            .limit(1)
            .execute()
        )
        rows = res.data or []
        raw_attempts = rows[0].get("attempts", []) if rows else []
        valid_attempts = [
            float(ts) for ts in raw_attempts if isinstance(ts, (int, float)) and float(ts) >= window_start
        ]

        if len(valid_attempts) >= self._max:
            raise ValidationError(
                "Demasiadas tentativas. Aguarde alguns minutos e tente novamente."
            )

        valid_attempts.append(now)
        self._supabase.table("auth_rate_limits").upsert(
            {
                "rate_key": key,
                "attempts": valid_attempts,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
            on_conflict="rate_key",
        ).execute()
