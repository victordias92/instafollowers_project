"""Política de preço de venda: conversão USD → BRL + margem por nível de qualidade.

Os preços da API Five SEMPRE vêm em USD. A conversão acontece antes de qualquer margem.

COMO O PREÇO É FORMADO (sempre no backend):

    1. custo em USD   = (rate / 1000) × quantidade                  rate = preço da API Five por 1000
    2. custo em BRL   = custo em USD × cotação USD/BRL               (services/exchange_rate.py)
    3. preço final    = custo em BRL × (1 + markup% / 100)           margem aplicada SÓ após a conversão
    4. arredondamento = 2 casas decimais (meio para cima), uma única vez, no final
    5. opcionais      = preço mínimo (min_order_price) e final psicológico (price_ending),
                        ambos DESLIGADOS por padrão; quando ligados, só aumentam o preço.

    Exemplo: API US$ 7,00 / 1000, pacote de 1000, cotação 5,65
        custo BRL = 7,00 × 5,65 = R$ 39,55
        padrão (75%):  39,55 × 1,75 = R$ 69,21
        premium (100%): 39,55 × 2,00 = R$ 79,10

NÍVEIS DE QUALIDADE (settings.API_FIVE_PRICING["tiers"]):

    Avaliados em ordem; vale o primeiro que casar. Um nível casa quando:
      - alguma das `keywords` aparece no nome ou na categoria do serviço, OU
      - `match_refill` é True e o serviço tem reposição (refill) na API Five.
    Se nenhum casar, usa `default_tier`.

COMO MANTER: ver docs/precificacao.md.
"""

import re
from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, ROUND_UP, Decimal

from django.conf import settings

from ..dtos import FiveServiceDTO
from .exchange_rate import get_usd_brl

CENT = Decimal("0.01")


@dataclass(frozen=True)
class PricingTier:
    key: str
    label: str
    markup_percent: Decimal
    keywords: tuple[str, ...] = ()
    match_refill: bool = False

    def matches(self, service: FiveServiceDTO) -> bool:
        if self.match_refill and service.refill:
            return True
        text = f"{service.name} {service.category}".lower()
        return any(re.search(rf"(?<![a-z0-9]){re.escape(k.lower())}(?![a-z0-9])", text) for k in self.keywords)


@dataclass(frozen=True)
class PriceBreakdown:
    """Composição do preço. Guardada no pedido para auditoria (nunca enviada ao cliente)."""

    tier: str
    markup_percent: Decimal
    fx_rate: Decimal         # cotação USD/BRL usada
    provider_cost: Decimal   # USD, consome o saldo da API Five
    cost_brl: Decimal        # custo convertido para reais
    price: Decimal           # valor final cobrado do cliente, em reais

    @property
    def profit(self) -> Decimal:
        return self.price - self.cost_brl


class PricingPolicy:
    """Calcula preços em BRL. Use `PricingPolicy.from_settings()`."""

    def __init__(self, tiers, default_tier: str, fx_rate, min_order_price=None, price_ending=None):
        if not tiers:
            raise ValueError("API_FIVE_PRICING precisa de ao menos um nível em 'tiers'.")
        self.tiers = tiers
        self.default = next((t for t in tiers if t.key == default_tier), tiers[-1])
        self.fx_rate = Decimal(str(fx_rate))
        self.min_order_price = Decimal(str(min_order_price)) if min_order_price not in (None, "") else None
        self.price_ending = Decimal(str(price_ending)) if price_ending not in (None, "") else None
        if self.fx_rate <= 0:
            raise ValueError("A cotação USD/BRL deve ser maior que zero.")
        if any(t.markup_percent < 0 for t in tiers):
            raise ValueError("markup_percent não pode ser negativo (venderia abaixo do custo).")
        if self.price_ending is not None and not (0 <= self.price_ending < 1):
            raise ValueError("price_ending deve estar entre 0 e 0.99 (ex.: 0.90).")

    @classmethod
    def from_settings(cls, fx_rate=None) -> "PricingPolicy":
        """`fx_rate` só é passado em testes; em produção vem de exchange_rate.get_usd_brl()."""
        config = getattr(settings, "API_FIVE_PRICING", {})
        tiers = [
            PricingTier(
                key=t["key"],
                label=t.get("label", t["key"]),
                markup_percent=Decimal(str(t["markup_percent"])),
                keywords=tuple(t.get("keywords", ())),
                match_refill=bool(t.get("match_refill", False)),
            )
            for t in config.get("tiers", [])
        ]
        return cls(
            tiers=tiers,
            default_tier=config.get("default_tier", "standard"),
            fx_rate=fx_rate if fx_rate is not None else get_usd_brl().rate,
            min_order_price=config.get("min_order_price"),
            price_ending=config.get("price_ending"),
        )

    def tier_for(self, service: FiveServiceDTO) -> PricingTier:
        return next((t for t in self.tiers if t.matches(service)), self.default)

    def _apply_ending(self, price: Decimal) -> Decimal:
        """Menor valor >= price que termina em price_ending. Ex.: 13,42 -> 13,90; 13,95 -> 14,90."""
        if self.price_ending is None:
            return price
        candidate = price.to_integral_value(rounding=ROUND_FLOOR) + self.price_ending
        return candidate if candidate >= price else candidate + 1

    def price(self, service: FiveServiceDTO, quantity: int) -> PriceBreakdown:
        tier = self.tier_for(service)
        usd_cost = service.rate / Decimal(1000) * quantity          # sem arredondar
        brl_cost = usd_cost * self.fx_rate                           # conversão ANTES da margem
        price = brl_cost * (1 + tier.markup_percent / Decimal(100))  # margem DEPOIS da conversão
        price = price.quantize(CENT, rounding=ROUND_HALF_UP)         # 2 casas, uma única vez

        if self.min_order_price is not None:
            price = max(price, self.min_order_price)
        price = max(self._apply_ending(price), CENT).quantize(CENT)

        return PriceBreakdown(
            tier=tier.key,
            markup_percent=tier.markup_percent,
            fx_rate=self.fx_rate,
            provider_cost=usd_cost.quantize(Decimal("0.0001"), rounding=ROUND_UP),
            cost_brl=brl_cost.quantize(CENT, rounding=ROUND_HALF_UP),
            price=price,
        )
