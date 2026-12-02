"""Camada de serviço da API Five: única porta de entrada do sistema para serviços, saldo e pedidos.

- `services` da API é a ÚNICA fonte de serviços (sem IDs fixos, sem listas manuais).
- Preço e consumo de saldo são calculados aqui, nunca no frontend:
      custo  = (rate / 1000) * quantidade                 -> consumo de saldo no fornecedor
      valor  = custo * API_FIVE_PRICE_MULTIPLIER          -> valor cobrado do cliente
- Respostas são cacheadas por pouco tempo para não sobrecarregar o fornecedor.
"""

import logging
from decimal import ROUND_HALF_UP, ROUND_UP, Decimal

from django.conf import settings
from django.core.cache import cache

from ..api_five import ApiFiveClient
from ..dtos import FiveBalanceDTO, FiveOrderResultDTO, FiveServiceDTO, QuoteDTO
from ..exceptions import (
    ApiFiveError,
    BalanceUnavailableError,
    InsufficientBalanceError,
    OrderValidationError,
    ServiceNotFoundError,
)
from .platform_catalog import detect_platform, get_platforms
from .service_naming import KIND_ORDER, humanize

logger = logging.getLogger("core.api_five")

SERVICES_CACHE_KEY = "api_five:services:v1"
BALANCE_CACHE_KEY = "api_five:balance:v1"


def _setting(name, default):
    return getattr(settings, name, default)


class ApiFiveService:
    client_class = ApiFiveClient

    # ------------------------------------------------------------------ serviços
    @classmethod
    def _fetch_supported_services(cls) -> list[FiveServiceDTO]:
        raw = cls.client_class().services()
        if not isinstance(raw, list):
            logger.error("api_five.services.invalid_payload", extra={"payload_type": type(raw).__name__})
            raise ApiFiveError("resposta de services não é uma lista")

        supported_types = {t.lower() for t in _setting("API_FIVE_SUPPORTED_TYPES", ["default"])}
        services, skipped = [], 0
        for item in raw:
            dto = FiveServiceDTO.from_api(item)
            if dto is None or dto.type.lower() not in supported_types:
                skipped += 1
                continue
            platform = detect_platform(dto.category, dto.name)
            if platform is None:
                skipped += 1
                continue
            services.append(dto.with_platform(platform))

        logger.info(
            "api_five.services.fetched",
            extra={"total": len(raw), "supported": len(services), "skipped": skipped},
        )
        return services

    @classmethod
    def list_services(cls, platform: str | None = None, search: str | None = None) -> list[FiveServiceDTO]:
        services = cache.get(SERVICES_CACHE_KEY)
        if services is None:
            services = cls._fetch_supported_services()
            cache.set(SERVICES_CACHE_KEY, services, _setting("API_FIVE_SERVICES_CACHE_SECONDS", 300))

        if platform:
            services = [s for s in services if s.platform == platform]
        if search:
            term = search.lower()
            services = [s for s in services if term in s.name.lower() or term in s.category.lower()]
        return services

    @classmethod
    def get_service(cls, service_id: int) -> FiveServiceDTO:
        for service in cls.list_services():
            if service.service_id == service_id:
                return service
        logger.warning("api_five.service_not_found", extra={"service_id": service_id})
        raise ServiceNotFoundError(f"service {service_id} não encontrado")

    # ------------------------------------------------------------------ saldo
    @classmethod
    def get_balance(cls, fresh: bool = False) -> FiveBalanceDTO:
        if not fresh:
            cached = cache.get(BALANCE_CACHE_KEY)
            if cached is not None:
                return cached

        balance = FiveBalanceDTO.from_api(cls.client_class().balance())
        if balance is None:
            logger.error("api_five.balance.unavailable")
            raise BalanceUnavailableError("resposta de balance inválida")

        cache.set(BALANCE_CACHE_KEY, balance, _setting("API_FIVE_BALANCE_CACHE_SECONDS", 15))
        logger.info("api_five.balance.fetched", extra={"fresh": fresh})
        return balance

    @staticmethod
    def invalidate_balance() -> None:
        cache.delete(BALANCE_CACHE_KEY)

    # ------------------------------------------------------------------ preço
    @staticmethod
    def sale_rate(service: FiveServiceDTO) -> Decimal:
        """Preço exibido por 1000 unidades (já com o multiplicador de venda)."""
        multiplier = Decimal(str(_setting("API_FIVE_PRICE_MULTIPLIER", "1")))
        return (service.rate * multiplier).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def calculate_cost(service: FiveServiceDTO, quantity: int) -> Decimal:
        return (service.rate / Decimal(1000) * quantity).quantize(Decimal("0.0001"), rounding=ROUND_UP)

    @classmethod
    def calculate_amount(cls, service: FiveServiceDTO, quantity: int) -> Decimal:
        multiplier = Decimal(str(_setting("API_FIVE_PRICE_MULTIPLIER", "1")))
        amount = (service.rate / Decimal(1000) * quantity * multiplier).quantize(Decimal("0.01"), rounding=ROUND_UP)
        return max(amount, Decimal("0.01"))

    @staticmethod
    def validate_quantity(service: FiveServiceDTO, quantity) -> int:
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            raise OrderValidationError({"quantity": "Informe uma quantidade válida."})
        if quantity < service.min or quantity > service.max:
            raise OrderValidationError(
                {"quantity": f"A quantidade deve estar entre {service.min} e {service.max}."}
            )
        return quantity

    @staticmethod
    def package_quantities(service: FiveServiceDTO) -> list[int]:
        """Pacotes oferecidos na loja: as faixas configuradas que cabem no min/max do serviço."""
        tiers = sorted(int(t) for t in _setting("API_FIVE_PACKAGE_TIERS", [100, 500, 1000, 2500, 5000, 10000]))
        quantities = [t for t in tiers if service.min <= t <= service.max]
        return quantities or [service.min]

    @classmethod
    def validate_package_quantity(cls, service: FiveServiceDTO, quantity) -> int:
        """Na loja só se compra um dos pacotes exibidos (regra de negócio)."""
        quantity = cls.validate_quantity(service, quantity)
        if quantity not in cls.package_quantities(service):
            raise OrderValidationError({"quantity": "Escolha um dos pacotes disponíveis."})
        return quantity

    @classmethod
    def quote(cls, service_id: int, quantity, fresh_balance: bool = False) -> QuoteDTO:
        service = cls.get_service(service_id)
        quantity = cls.validate_quantity(service, quantity)
        cost = cls.calculate_cost(service, quantity)
        amount = cls.calculate_amount(service, quantity)

        try:
            balance = cls.get_balance(fresh=fresh_balance).balance
        except ApiFiveError:
            # Na cotação o saldo é informativo; a checagem definitiva acontece ao criar o pedido.
            balance = None

        return QuoteDTO(
            service=service,
            quantity=quantity,
            amount=amount,
            cost=cost,
            balance=balance,
            balance_after=(balance - cost) if balance is not None else None,
            sufficient=(balance >= cost) if balance is not None else None,
        )

    @classmethod
    def ensure_balance(cls, cost: Decimal) -> Decimal:
        """Consulta o saldo em tempo real (sem cache) e bloqueia se não cobrir o custo."""
        balance = cls.get_balance(fresh=True).balance
        if balance < cost:
            logger.warning(
                "api_five.balance.insufficient",
                extra={"cost": str(cost), "balance": str(balance)},
            )
            raise InsufficientBalanceError()
        return balance

    # ------------------------------------------------------------------ pedidos
    @classmethod
    def send_order(cls, order) -> FiveOrderResultDTO:
        """Envia ao fornecedor um pedido já pago, usando o Service ID salvo a partir da API."""
        if not order.service_id or not order.quantity or not order.link:
            raise OrderValidationError({"order": "Pedido sem serviço, quantidade ou link."})

        # Revalida contra a lista atual: o serviço pode ter sido desativado depois da compra.
        service = cls.get_service(order.service_id)
        cls.validate_quantity(service, order.quantity)
        cls.ensure_balance(cls.calculate_cost(service, order.quantity))

        response = cls.client_class().order(
            {"service": service.service_id, "link": order.link, "quantity": order.quantity}
        )
        provider_order_id = str((response or {}).get("order", "")).strip()
        if not provider_order_id:
            logger.error("api_five.order.no_id", extra={"order_id": order.id})
            raise ApiFiveError("API Five não retornou o id do pedido")

        cls.invalidate_balance()
        logger.info(
            "api_five.order.created",
            extra={
                "order_id": order.id,
                "provider_order_id": provider_order_id,
                "service_id": service.service_id,
                "quantity": order.quantity,
            },
        )
        return FiveOrderResultDTO(provider_order_id=provider_order_id, raw=response)


def serialize_service(service: FiveServiceDTO) -> dict:
    """Formato público, pensado para a loja: nome comercial, pacotes e valor final.

    Não expõe rate, custo, min/max, categoria nem tipo técnico. O `service_id` vai no
    payload só para identificar a compra; a interface não o exibe.
    """
    platform_name = get_platforms().get(service.platform, {}).get("name", service.platform or "")
    naming = humanize(service.name, platform_name, service.category)
    return {
        "service_id": service.service_id,
        "platform": service.platform,
        **naming,
        "packages": [
            {"quantity": q, "price": str(ApiFiveService.calculate_amount(service, q))}
            for q in ApiFiveService.package_quantities(service)
        ],
    }


def sort_for_store(items: list[dict]) -> list[dict]:
    """Agrupa por tipo (seguidores, curtidas...) e, dentro do tipo, do menor para o maior preço."""
    def key(item):
        kind_index = KIND_ORDER.index(item["kind"]) if item["kind"] in KIND_ORDER else len(KIND_ORDER)
        return (kind_index, float(item["packages"][0]["price"]), item["display_name"])

    return sorted(items, key=key)
