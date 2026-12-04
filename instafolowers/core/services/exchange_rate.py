"""Cotação USD → BRL usada para converter os preços da API Five (sempre em USD).

Modos (settings.API_FIVE_FX["mode"], variável API_FIVE_FX_MODE):

  - "fixed" (padrão): usa a cotação configurada em API_FIVE_USD_BRL_RATE.
  - "auto": busca a cotação atual em uma API pública de câmbio (AwesomeAPI) e guarda em
    cache. Se a busca falhar, usa a última cotação boa conhecida e, por fim, a cotação fixa.

Segurança de preço: se NENHUMA cotação válida estiver disponível, levanta
ExchangeRateUnavailableError. A loja deixa de exibir/vender em vez de tratar USD como BRL.
Cotações fora da faixa [min, max] também são rejeitadas (protege contra erro de digitação,
como "565" no lugar de "5.65").
"""

import logging
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings
from django.core.cache import cache

from ..exceptions import ExchangeRateUnavailableError

logger = logging.getLogger("core.exchange_rate")

CACHE_KEY = "fx:usd_brl:v1"
LAST_GOOD_KEY = "fx:usd_brl:last_good:v1"
DEFAULT_AUTO_URL = "https://economia.awesomeapi.com.br/json/last/USD-BRL"


@dataclass(frozen=True)
class ExchangeRate:
    rate: Decimal   # quantos reais vale 1 dólar
    source: str     # "fixed", "auto" ou "auto-fallback"


def _config() -> dict:
    return getattr(settings, "API_FIVE_FX", {})


def _parse(value) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        rate = Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    config = _config()
    low = Decimal(str(config.get("min", "1")))
    high = Decimal(str(config.get("max", "20")))
    if not (low <= rate <= high):
        logger.error("fx.out_of_range", extra={"rate": str(rate), "min": str(low), "max": str(high)})
        return None
    return rate


def _fixed_rate() -> Decimal | None:
    return _parse(_config().get("usd_brl"))


def _fetch_auto_rate() -> Decimal | None:
    config = _config()
    try:
        response = requests.get(
            config.get("auto_url", DEFAULT_AUTO_URL),
            timeout=float(config.get("timeout", 5)),
        )
        response.raise_for_status()
        data = response.json()
        # Formato AwesomeAPI: {"USDBRL": {"bid": "5.6512", ...}}
        bid = (data.get("USDBRL") or {}).get("bid")
    except (requests.RequestException, ValueError, AttributeError) as exc:
        logger.warning("fx.auto_fetch_failed", extra={"error": type(exc).__name__})
        return None
    return _parse(bid)


def get_usd_brl() -> ExchangeRate:
    """Cotação atual USD → BRL. Nunca retorna 1 por omissão."""
    mode = str(_config().get("mode", "fixed")).lower()

    if mode == "auto":
        cached = cache.get(CACHE_KEY)
        if cached is not None:
            return cached

        rate = _fetch_auto_rate()
        if rate is not None:
            result = ExchangeRate(rate=rate, source="auto")
            cache.set(CACHE_KEY, result, int(_config().get("cache_seconds", 3600)))
            cache.set(LAST_GOOD_KEY, result, None)  # sem expiração: fallback se a API cair
            logger.info("fx.auto_updated", extra={"rate": str(rate)})
            return result

        last_good = cache.get(LAST_GOOD_KEY)
        if last_good is not None:
            return ExchangeRate(rate=last_good.rate, source="auto-fallback")
        # Cai para a cotação fixa abaixo.

    rate = _fixed_rate()
    if rate is None:
        logger.error("fx.unavailable", extra={"mode": mode})
        raise ExchangeRateUnavailableError("cotação USD/BRL não configurada ou inválida")
    return ExchangeRate(rate=rate, source="fixed")
