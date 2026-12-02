"""Cliente HTTP de baixo nível da API Five (https://app.fivebbc.com/api/v2).

Responsabilidade única: falar o protocolo da API e transformar falhas em exceções tipadas.
Regras de negócio (filtro de plataforma, preço, saldo) ficam em services/api_five_service.py.

A chave NUNCA fica no código: vem de settings.API_FIVE_KEY (variável de ambiente API_FIVE_KEY).
"""

import logging
from typing import Iterable

import requests
from django.conf import settings

from .exceptions import (
    ApiFiveAuthError,
    ApiFiveError,
    ApiFiveNotConfiguredError,
    ApiFiveTimeoutError,
)

logger = logging.getLogger("core.api_five")

# Trechos de mensagens da API que indicam problema de credencial.
_AUTH_ERROR_HINTS = ("key", "api key", "unauthorized", "invalid key", "not authorized")


class ApiFiveClient:
    def __init__(self, api_key: str | None = None, api_url: str | None = None, timeout: float | None = None):
        self.api_key = api_key if api_key is not None else getattr(settings, "API_FIVE_KEY", "")
        self.api_url = api_url or getattr(settings, "API_FIVE_URL", "https://app.fivebbc.com/api/v2")
        self.timeout = timeout or getattr(settings, "API_FIVE_TIMEOUT", 15)

    def _connect(self, data: dict):
        action = data.get("action")
        if not self.api_key:
            logger.error("api_five.not_configured", extra={"action": action})
            raise ApiFiveNotConfiguredError("API_FIVE_KEY não configurada")

        payload = {"key": self.api_key, **data}
        try:
            response = requests.post(self.api_url, data=payload, timeout=self.timeout)
        except requests.Timeout as exc:
            logger.warning("api_five.timeout", extra={"action": action})
            raise ApiFiveTimeoutError(f"timeout em {action}") from exc
        except requests.RequestException as exc:
            # Não logamos o payload: ele contém a chave.
            logger.error("api_five.request_failed", extra={"action": action, "error": type(exc).__name__})
            raise ApiFiveError(f"falha de rede em {action}: {type(exc).__name__}") from exc

        if response.status_code in (401, 403):
            logger.error("api_five.auth_failed", extra={"action": action, "status": response.status_code})
            raise ApiFiveAuthError(f"HTTP {response.status_code} em {action}")
        if response.status_code >= 400:
            logger.error("api_five.http_error", extra={"action": action, "status": response.status_code})
            raise ApiFiveError(f"HTTP {response.status_code} em {action}")

        try:
            body = response.json()
        except ValueError as exc:
            logger.error("api_five.invalid_json", extra={"action": action})
            raise ApiFiveError(f"resposta inválida em {action}") from exc

        if isinstance(body, dict) and body.get("error"):
            message = str(body["error"])
            if any(hint in message.lower() for hint in _AUTH_ERROR_HINTS):
                logger.error("api_five.auth_failed", extra={"action": action, "error": message})
                raise ApiFiveAuthError(message)
            logger.warning("api_five.api_error", extra={"action": action, "error": message})
            raise ApiFiveError(message)

        return body

    def order(self, data: dict):
        return self._connect({"action": "add", **data})

    def status(self, order_id):
        return self._connect({"action": "status", "order": order_id})

    def multi_status(self, order_ids: Iterable):
        return self._connect({"action": "status", "orders": ",".join(map(str, order_ids))})

    def services(self):
        return self._connect({"action": "services"})

    def refill(self, order_id):
        return self._connect({"action": "refill", "order": order_id})

    def multi_refill(self, order_ids: Iterable):
        return self._connect({"action": "refill", "orders": ",".join(map(str, order_ids))})

    def refill_status(self, refill_id):
        return self._connect({"action": "refill_status", "refill": refill_id})

    def multi_refill_status(self, refill_ids: Iterable):
        return self._connect({"action": "refill_status", "refills": ",".join(map(str, refill_ids))})

    def cancel(self, order_ids: Iterable):
        return self._connect({"action": "cancel", "orders": ",".join(map(str, order_ids))})

    def balance(self):
        return self._connect({"action": "balance"})


# Compatibilidade com o nome antigo usado no projeto.
Api = ApiFiveClient
