"""Política de preço de venda (markup sobre o custo do fornecedor).

COMO O PREÇO É FORMADO (sempre no backend):

    1. custo no fornecedor = (rate / 1000) × quantidade             (moeda do saldo da API Five)
    2. custo em reais      = custo no fornecedor × fx_rate           (câmbio; 1 se já for BRL)
    3. preço com margem    = custo em reais × (1 + markup% / 100)    (markup do nível de qualidade)
    4. preço mínimo        = max(preço, min_order_price)
    5. final psicológico   = arredonda PARA CIMA até terminar em price_ending (ex.: ,90)

Os passos 4 e 5 só aumentam o preço, então a margem do passo 3 é sempre garantida.

NÍVEIS DE QUALIDADE (settings.API_FIVE_PRICING["tiers"]):

    Avaliados em ordem; vale o primeiro que casar. Um nível casa quando:
      - alguma das `keywords` aparece no nome ou na categoria do serviço, OU
      - `match_refill` é True e o serviço tem reposição (refill) na API Five.
    Se nenhum casar, usa `default_tier`.

COMO MANTER:
    - Mudar margens: variáveis de ambiente API_FIVE_MARKUP_PREMIUM / API_FIVE_MARKUP_STANDARD.
    - Novo nível (ex.: "economico" com 50%): acrescente um item em "tiers" no settings,
      na posição de prioridade desejada. Nenhum código muda.
    - Nova palavra que indica qualidade: acrescente em "keywords" do nível.
    Não use Service IDs aqui: o nível é deduzido dos dados que a própria API retorna.
"""

import re
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_UP, Decimal

from django.conf import settings

from ..dtos import FiveServiceDTO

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
    provider_cost: Decimal   # moeda do fornecedor, consome o saldo da API Five
    cost_brl: Decimal        # custo convertido para reais
    price: Decimal           # valor final cobrado do cliente, em reais

    @property
    def profit(self) -> Decimal:
        return self.price - self.cost_brl


class PricingPolicy:
    """Lê a configuração uma vez e calcula preços. Use `PricingPolicy.from_settings()`."""

    def __init__(self, tiers, default_tier: str, fx_rate, min_order_price, price_ending):
        if not tiers:
            raise ValueError("API_FIVE_PRICING precisa de ao menos um nível em 'tiers'.")
        self.tiers = tiers
        self.default = next((t for t in tiers if t.key == default_tier), tiers[-1])
        self.fx_rate = Decimal(str(fx_rate))
        self.min_order_price = Decimal(str(min_order_price or "0"))
        self.price_ending = Decimal(str(price_ending)) if price_ending not in (None, "") else None
        if self.fx_rate <= 0:
            raise ValueError("fx_rate deve ser maior que zero.")
        if any(t.markup_percent < 0 for t in tiers):
            raise ValueError("markup_percent não pode ser negativo (venderia abaixo do custo).")
        if self.price_ending is not None and not (0 <= self.price_ending < 1):
            raise ValueError("price_ending deve estar entre 0 e 0.99 (ex.: 0.90).")

    @classmethod
    def from_settings(cls) -> "PricingPolicy":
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
            fx_rate=config.get("fx_rate", "1"),
            min_order_price=config.get("min_order_price", "0"),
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
        provider_cost = (service.rate / Decimal(1000) * quantity).quantize(Decimal("0.0001"), rounding=ROUND_UP)
        cost_brl = (provider_cost * self.fx_rate).quantize(CENT, rounding=ROUND_CEILING)

        price = (cost_brl * (1 + tier.markup_percent / Decimal(100))).quantize(CENT, rounding=ROUND_CEILING)
        price = max(price, self.min_order_price, CENT)
        price = self._apply_ending(price).quantize(CENT)

        return PriceBreakdown(
            tier=tier.key,
            markup_percent=tier.markup_percent,
            provider_cost=provider_cost,
            cost_brl=cost_brl,
            price=price,
        )
