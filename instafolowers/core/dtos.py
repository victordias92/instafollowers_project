"""DTOs (objetos de transferência) da integração com a API Five.

Isolam o formato cru da API (strings, chaves opcionais) do resto do sistema.
Valores monetários usam Decimal para evitar erro de arredondamento de float.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


def _to_decimal(value, default: str = "0") -> Decimal:
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _to_int(value, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (ValueError, TypeError):
        return default


def _to_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes"}


@dataclass(frozen=True)
class FiveServiceDTO:
    """Um serviço retornado por `action=services`. `rate` é o custo do fornecedor por 1000 unidades."""

    service_id: int
    name: str
    category: str
    type: str
    rate: Decimal
    min: int
    max: int
    refill: bool
    cancel: bool
    platform: str | None = None

    @classmethod
    def from_api(cls, raw: dict) -> "FiveServiceDTO | None":
        """Converte um item cru. Retorna None se o item for inválido (sem id, rate ou limites coerentes)."""
        if not isinstance(raw, dict):
            return None
        service_id = _to_int(raw.get("service"))
        rate = _to_decimal(raw.get("rate"), default="-1")
        min_qty = _to_int(raw.get("min"))
        max_qty = _to_int(raw.get("max"))
        if service_id <= 0 or rate <= 0 or min_qty <= 0 or max_qty < min_qty:
            return None
        return cls(
            service_id=service_id,
            name=str(raw.get("name", "")).strip(),
            category=str(raw.get("category", "")).strip(),
            type=str(raw.get("type", "Default")).strip() or "Default",
            rate=rate,
            min=min_qty,
            max=max_qty,
            refill=_to_bool(raw.get("refill")),
            cancel=_to_bool(raw.get("cancel")),
        )

    def with_platform(self, platform: str) -> "FiveServiceDTO":
        return FiveServiceDTO(**{**self.__dict__, "platform": platform})


@dataclass(frozen=True)
class FiveBalanceDTO:
    balance: Decimal
    currency: str

    @classmethod
    def from_api(cls, raw: dict) -> "FiveBalanceDTO | None":
        if not isinstance(raw, dict) or "balance" not in raw:
            return None
        balance = _to_decimal(raw.get("balance"), default="-1")
        if balance < 0:
            return None
        return cls(balance=balance, currency=str(raw.get("currency", "")).strip())


@dataclass(frozen=True)
class QuoteDTO:
    """Cotação calculada no backend. `amount` é o valor cobrado do cliente; `cost` é o consumo de saldo."""

    service: FiveServiceDTO
    quantity: int
    amount: Decimal
    cost: Decimal
    balance: Decimal | None
    balance_after: Decimal | None
    sufficient: bool | None  # None = saldo não pôde ser consultado agora


@dataclass(frozen=True)
class FiveOrderResultDTO:
    provider_order_id: str
    raw: dict
