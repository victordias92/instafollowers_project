"""Política de preço de venda: conversão USD -> BRL + preço do plano de qualidade + piso de margem.

Os preços da API Five SEMPRE vêm em USD. A conversão acontece antes de qualquer outra regra.

COMO O PREÇO É FORMADO (sempre no backend):

    1. custo em USD    = (rate / 1000) x quantidade                 rate = preço da API Five por 1000
    2. custo em BRL    = custo em USD x cotação USD/BRL              (services/exchange_rate.py)
    3. preço do plano  = preço do plano por 1000 x quantidade / 1000 (plano vem da nota de qualidade,
                                                                       services/quality.py)
                         - desconto por volume (pacotes grandes; ver "volume_discounts")
    4. piso de margem  = custo em BRL x (1 + min_margin_percent/100) -> nunca vende no prejuízo
    5. preço           = o MAIOR entre 3 e 4, arredondado a 2 casas
    6. opcionais       = preço mínimo do pedido e final ",90" (só aumentam o preço)

    Exemplo: plano Premium Elite R$ 59,90/1000; serviço custa US$ 2,00/1000; cotação 5,65
        custo BRL = R$ 11,30  ->  piso (50%) = R$ 16,95  ->  preço = R$ 59,90

COMO MANTER: ver docs/precificacao.md e docs/classificacao.md.
"""

from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, ROUND_UP, Decimal

from django.conf import settings

from ..dtos import FiveServiceDTO
from .exchange_rate import get_usd_brl
from .quality import QualityPlan

CENT = Decimal("0.01")


@dataclass(frozen=True)
class PriceBreakdown:
    """Composição do preço. Guardada no pedido para auditoria (nunca enviada ao cliente)."""

    tier: str                # plano de qualidade aplicado (ex.: "premium_elite")
    markup_percent: Decimal  # margem efetiva sobre o custo em BRL
    fx_rate: Decimal         # cotação USD/BRL usada
    provider_cost: Decimal   # USD, consome o saldo da API Five
    cost_brl: Decimal        # custo convertido para reais
    price: Decimal           # valor final cobrado do cliente, em reais

    @property
    def profit(self) -> Decimal:
        return self.price - self.cost_brl


class PricingPolicy:
    """Calcula preços em BRL. Use `PricingPolicy.from_settings()`."""

    def __init__(self, fx_rate, min_margin_percent="50", min_order_price=None, price_ending=None, volume_discounts=None):
        self.fx_rate = Decimal(str(fx_rate))
        # [(quantidade mínima, % de desconto)], do maior para o menor
        self.volume_discounts = sorted(
            ((int(q), Decimal(str(pct))) for q, pct in (volume_discounts or [])), reverse=True
        )
        if any(not (0 <= pct < 100) for _, pct in self.volume_discounts):
            raise ValueError("Desconto por volume deve estar entre 0 e 99%.")
        self.min_margin = Decimal(str(min_margin_percent))
        self.min_order_price = Decimal(str(min_order_price)) if min_order_price not in (None, "") else None
        self.price_ending = Decimal(str(price_ending)) if price_ending not in (None, "") else None
        if self.fx_rate <= 0:
            raise ValueError("A cotação USD/BRL deve ser maior que zero.")
        if self.min_margin < 0:
            raise ValueError("min_margin_percent não pode ser negativo (venderia abaixo do custo).")
        if self.price_ending is not None and not (0 <= self.price_ending < 1):
            raise ValueError("price_ending deve estar entre 0 e 0.99 (ex.: 0.90).")

    @classmethod
    def from_settings(cls, fx_rate=None) -> "PricingPolicy":
        """`fx_rate` só é passado em testes; em produção vem de exchange_rate.get_usd_brl()."""
        config = getattr(settings, "API_FIVE_PRICING", {})
        return cls(
            fx_rate=fx_rate if fx_rate is not None else get_usd_brl().rate,
            min_margin_percent=config.get("min_margin_percent", "50"),
            min_order_price=config.get("min_order_price"),
            price_ending=config.get("price_ending"),
            volume_discounts=config.get("volume_discounts"),
        )

    def volume_discount(self, quantity: int) -> Decimal:
        return next((pct for min_qty, pct in self.volume_discounts if quantity >= min_qty), Decimal(0))

    def _apply_ending(self, price: Decimal) -> Decimal:
        """Menor valor >= price que termina em price_ending. Ex.: 13,42 -> 13,90; 13,95 -> 14,90."""
        if self.price_ending is None:
            return price
        candidate = price.to_integral_value(rounding=ROUND_FLOOR) + self.price_ending
        return candidate if candidate >= price else candidate + 1

    def price(self, service: FiveServiceDTO, quantity: int, plan: QualityPlan) -> PriceBreakdown:
        usd_cost = service.rate / Decimal(1000) * quantity
        brl_cost = usd_cost * self.fx_rate                                   # conversão primeiro
        plan_price = plan.price_per_1000 * quantity / Decimal(1000)
        plan_price *= 1 - self.volume_discount(quantity) / Decimal(100)        # desconto por volume
        floor = brl_cost * (1 + self.min_margin / Decimal(100))              # nunca no prejuízo
        price = max(plan_price, floor).quantize(CENT, rounding=ROUND_HALF_UP)

        if self.min_order_price is not None:
            price = max(price, self.min_order_price)
        price = max(self._apply_ending(price), CENT).quantize(CENT)

        cost_brl = brl_cost.quantize(CENT, rounding=ROUND_HALF_UP)
        effective_markup = ((price / brl_cost - 1) * 100) if brl_cost > 0 else Decimal(0)
        return PriceBreakdown(
            tier=plan.key,
            markup_percent=effective_markup.quantize(CENT, rounding=ROUND_HALF_UP),
            fx_rate=self.fx_rate,
            provider_cost=usd_cost.quantize(Decimal("0.0001"), rounding=ROUND_UP),
            cost_brl=cost_brl,
            price=price,
        )
