import time

from app.config import Config
from app.domain.enums.integration_key import IntegrationKey
from app.domain.repositories.admin_config_repository import IIntegrationSettingsRepository
from app.infrastructure.security.secret_cipher import (
    decrypt_secret,
    encrypt_secret,
    is_encrypted_secret,
)


SECRET_KEYS = {"api_key", "password", "api_token", "token", "webhook_secret"}


def mask_settings(settings: dict) -> dict:
    """Oculta segredos nas respostas da API (sem expor sufixo de texto cifrado)."""
    masked = {}
    for key, value in settings.items():
        if key in SECRET_KEYS and value:
            if is_encrypted_secret(value):
                masked[key] = "****"
            else:
                masked[key] = f"****{str(value)[-4:]}" if len(str(value)) > 4 else "****"
        else:
            masked[key] = value
    return masked


class IntegrationConfigService:
    """Lê e encripta segredos de integrações da BD com fallback para variáveis de ambiente."""

    _CACHE_TTL_SECONDS = 60.0

    def __init__(
        self,
        repository: IIntegrationSettingsRepository,
        config: Config,
    ) -> None:
        self._repo = repository
        self._config = config
        self._cache: dict[str, tuple[float, dict]] = {}

    def _master_key(self) -> str:
        return self._config.INTEGRATION_ENCRYPTION_KEY or self._config.SECRET_KEY

    def encrypt_settings(self, settings: dict) -> dict:
        master_key = self._master_key()
        encrypted = dict(settings)
        for key in SECRET_KEYS:
            val = encrypted.get(key)
            if isinstance(val, str) and val and not is_encrypted_secret(val):
                encrypted[key] = encrypt_secret(val, master_key)
        return encrypted

    def decrypt_settings(self, settings: dict) -> dict:
        master_key = self._master_key()
        decrypted = dict(settings)
        for key in SECRET_KEYS:
            val = decrypted.get(key)
            if isinstance(val, str) and is_encrypted_secret(val):
                try:
                    decrypted[key] = decrypt_secret(val, master_key)
                except ValueError:
                    decrypted[key] = ""
        return decrypted

    def invalidate_cache(self) -> None:
        self._cache.clear()

    def get_settings(self, key: IntegrationKey, *, masked: bool = False) -> dict:
        now = time.monotonic()
        cached = self._cache.get(key.value)
        if cached is not None and not masked and (now - cached[0]) < self._CACHE_TTL_SECONDS:
            settings = cached[1]
        else:
            settings = self._resolve(key)
            if not masked:
                self._cache[key.value] = (now, settings)
        return mask_settings(settings) if masked else settings

    def get_bfa_config(self) -> tuple[str, str]:
        s = self.get_settings(IntegrationKey.BFA)
        return s.get("api_url") or self._config.BFA_API_URL, s.get("api_key") or self._config.BFA_API_KEY

    def get_bda_config(self) -> tuple[str, str]:
        s = self.get_settings(IntegrationKey.BDA)
        return s.get("api_url") or self._config.BDA_API_URL, s.get("api_key") or self._config.BDA_API_KEY

    def get_smtp_config(self) -> dict:
        s = self.get_settings(IntegrationKey.SMTP)
        raw_port = s.get("port") or self._config.SMTP_PORT
        try:
            port = int(str(raw_port).strip())
        except (TypeError, ValueError):
            port = int(self._config.SMTP_PORT)
        return {
            "host": s.get("host") or self._config.SMTP_HOST,
            "port": port,
            "user": s.get("user") or self._config.SMTP_USER,
            "password": s.get("password") or self._config.SMTP_PASSWORD,
            "from": s.get("from") or s.get("from_email") or self._config.SMTP_FROM,
            "from_email": s.get("from_email") or s.get("from") or self._config.SMTP_FROM,
            "from_name": s.get("from_name") or "",
            "use_tls": s.get("use_tls", self._config.SMTP_USE_TLS),
        }

    def get_trello_config(self) -> tuple[str, str]:
        s = self.get_settings(IntegrationKey.TRELLO)
        api_key = s.get("api_key") or self._config.TRELLO_API_KEY
        api_token = s.get("api_token") or s.get("token") or self._config.TRELLO_API_TOKEN
        return api_key, api_token

    def get_contabiliza_config(self) -> dict[str, str]:
        s = self.get_settings(IntegrationKey.CONTABILIZA)
        raw_base = str(s.get("base_url") or self._config.CONTABILIZA_BASE_URL or "https://www.contabiliza.website").strip().rstrip("/")
        if raw_base.lower() == "https://contabiliza.website":
            raw_base = "https://www.contabiliza.website"
        return {
            "base_url": raw_base,
            "api_key": str(s.get("api_key") or self._config.CONTABILIZA_API_KEY or "").strip(),
            "webhook_secret": str(s.get("webhook_secret") or self._config.CONTABILIZA_WEBHOOK_SECRET or "").strip(),
        }

    def is_active(self, key: IntegrationKey) -> bool:
        row = self._repo.find_by_key(key)
        return row.is_active if row else True

    def _resolve(self, key: IntegrationKey) -> dict:
        row = self._repo.find_by_key(key)
        if row and row.is_active:
            return self.decrypt_settings(dict(row.settings))
        return self._env_defaults(key)

    def _env_defaults(self, key: IntegrationKey) -> dict:
        if key == IntegrationKey.BFA:
            return {"api_url": self._config.BFA_API_URL, "api_key": self._config.BFA_API_KEY}
        if key == IntegrationKey.BDA:
            return {"api_url": self._config.BDA_API_URL, "api_key": self._config.BDA_API_KEY}
        if key == IntegrationKey.SMTP:
            return {
                "host": self._config.SMTP_HOST,
                "port": self._config.SMTP_PORT,
                "user": self._config.SMTP_USER,
                "password": self._config.SMTP_PASSWORD,
                "from": self._config.SMTP_FROM,
                "use_tls": self._config.SMTP_USE_TLS,
            }
        if key == IntegrationKey.CONTABILIZA:
            return {
                "base_url": self._config.CONTABILIZA_BASE_URL,
                "api_key": self._config.CONTABILIZA_API_KEY,
                "webhook_secret": self._config.CONTABILIZA_WEBHOOK_SECRET,
            }
        return {
            "api_key": self._config.TRELLO_API_KEY,
            "api_token": self._config.TRELLO_API_TOKEN,
        }
