"""Classificação automática de qualidade dos serviços da API Five (nota 0 a 100).

A API Five devolve apenas: nome, categoria, tipo, rate, min, max, refill e cancel.
Ela NÃO informa avaliações, tempo real de entrega nem suporte. Por isso cada critério
é calculado a partir de sinais objetivos, e a origem de cada um está documentada abaixo.
A nota é uma classificação interna da InstaBoost, não uma avaliação de clientes.

CRITÉRIOS (cada um vale 0–100; a nota final é a média ponderada por `weights`):

  qualidade        palavras de qualidade no nome/categoria (premium, hq, real, brazil...)
                   menos palavras de baixa qualidade (bot, cheap, fake...)
  performance      palavras de velocidade (instant, fast...) menos lentidão (slow)
  estabilidade     reposição (refill) + "non drop"/"lifetime"; "no refill" derruba
  recursos         reposição + cancelamento + capacidade máxima do serviço
  suporte          pós-venda oferecido pelo fornecedor: reposição e cancelamento
  seguranca        perfis reais/estáveis reduzem risco à conta; bots aumentam
  avaliacoes       histórico REAL dos nossos pedidos: % enviados com sucesso ao fornecedor
                   (neutro até haver pedidos suficientes)
  custo_beneficio  qualidade relativa ao preço, comparando com os serviços do mesmo grupo

Todos os pesos, palavras e planos ficam em settings.API_FIVE_QUALITY.
Ver docs/classificacao.md.
"""

import math
import re
from dataclasses import dataclass, field, replace
from decimal import Decimal

from django.conf import settings

from ..dtos import FiveServiceDTO

CRITERIA = (
    "qualidade", "performance", "estabilidade", "recursos",
    "suporte", "seguranca", "avaliacoes", "custo_beneficio",
)


@dataclass(frozen=True)
class QualityPlan:
    key: str
    label: str
    emoji: str
    min_score: int
    price_per_1000: Decimal   # preço de venda (R$) por 1.000 unidades
    badges: str
    stars: int
    description: str


@dataclass(frozen=True)
class QualityResult:
    score: int
    criteria: dict
    plan: QualityPlan
    advantages: list = field(default_factory=list)


def _config() -> dict:
    return getattr(settings, "API_FIVE_QUALITY", {})


def _clamp(value: float) -> int:
    return int(round(max(0, min(100, value))))


def _count(text: str, words) -> int:
    return sum(
        1 for w in words if re.search(rf"(?<![a-z0-9]){re.escape(w.lower())}(?![a-z0-9])", text)
    )


def get_plans() -> list[QualityPlan]:
    plans = [
        QualityPlan(
            key=p["key"],
            label=p["label"],
            emoji=p.get("emoji", ""),
            min_score=int(p["min_score"]),
            price_per_1000=Decimal(str(p["price_per_1000"])),
            badges=p.get("badges", ""),
            stars=int(p.get("stars", 0)),
            description=p.get("description", ""),
        )
        for p in _config().get("plans", [])
    ]
    if not plans:
        raise ValueError("API_FIVE_QUALITY precisa de ao menos um plano em 'plans'.")
    return sorted(plans, key=lambda p: p.min_score, reverse=True)


def plan_for(score: int, plans: list[QualityPlan] | None = None) -> QualityPlan:
    plans = plans or get_plans()
    return next((p for p in plans if score >= p.min_score), plans[-1])


def plan_for_kind(plan: QualityPlan, kind: str) -> QualityPlan:
    """Aplica o preço por 1.000 específico do tipo (API_FIVE_QUALITY["kind_prices"]), se houver."""
    price = (_config().get("kind_prices", {}).get(kind) or {}).get(plan.key)
    return replace(plan, price_per_1000=Decimal(str(price))) if price is not None else plan


def _criteria(service: FiveServiceDTO, history: dict, cost_percentile: float) -> dict:
    kw = _config().get("keywords", {})
    text = f"{service.name} {service.category}".lower()

    q_pos = min(_count(text, kw.get("quality_positive", [])), 3)
    q_neg = _count(text, kw.get("quality_negative", []))
    fast = min(_count(text, kw.get("speed_positive", [])), 2)
    slow = _count(text, kw.get("speed_negative", []))
    stable = min(_count(text, kw.get("stability_positive", [])), 2)
    unstable = _count(text, kw.get("stability_negative", []))

    capacity = min(math.log10(max(service.max, 1)) / 6, 1)  # 1.000.000 un. = máximo

    c = {
        "qualidade": _clamp(50 + 20 * q_pos - 25 * q_neg),
        "performance": _clamp(60 + 25 * fast - 25 * slow),
        "estabilidade": _clamp(40 + (35 if service.refill else 0) + 15 * stable - 30 * unstable),
        "recursos": _clamp(30 + (25 if service.refill else 0) + (20 if service.cancel else 0) + 25 * capacity),
        "suporte": _clamp(40 + (30 if service.refill else 0) + (30 if service.cancel else 0)),
        "seguranca": _clamp(70 + 10 * q_pos + 10 * stable - 30 * q_neg),
    }

    # Histórico real de pedidos deste serviço (enviados x falhas). Neutro até ter amostra.
    stats = history.get(service.service_id)
    min_orders = int(_config().get("min_orders_for_rating", 5))
    if stats and stats["total"] >= min_orders:
        c["avaliacoes"] = _clamp(100 * stats["sent"] / stats["total"])
    else:
        c["avaliacoes"] = int(_config().get("neutral_rating", 80))

    # Custo-benefício: qualidade média, ajustada em até ±10 pontos pelo preço relativo no grupo
    # (mais barato do grupo = +10, mais caro = -10).
    quality_avg = (c["qualidade"] + c["estabilidade"] + c["performance"]) / 3
    c["custo_beneficio"] = _clamp(quality_avg + 20 * (0.5 - cost_percentile))
    return c


def _advantages(service: FiveServiceDTO, criteria: dict) -> list[str]:
    kw = _config().get("keywords", {})
    text = f"{service.name} {service.category}".lower()
    items = []
    if service.refill:
        items.append("Reposição automática")
    if _count(text, ["brazil", "brazilian", "brasil", "br"]):
        items.append("Perfis brasileiros")
    elif _count(text, ["real", "real users", "real accounts", "active"]):
        items.append("Perfis reais")
    if _count(text, kw.get("speed_positive", [])):
        items.append("Entrega rápida")
    if _count(text, kw.get("stability_positive", [])):
        items.append("Sem quedas")
    if service.cancel:
        items.append("Cancelamento disponível")
    if service.max >= 100000:
        items.append("Alta capacidade")
    return items[:3] or ["Entrega gradual", "Sem pedir senha"]


def score_group(services: list[FiveServiceDTO], history: dict | None = None) -> dict[int, QualityResult]:
    """Calcula a nota de cada serviço de um mesmo grupo (mesma plataforma e tipo)."""
    history = history or {}
    weights = _config().get("weights") or {k: 1 for k in CRITERIA}
    total_weight = sum(float(weights.get(k, 0)) for k in CRITERIA) or 1
    plans = get_plans()

    rates = sorted(s.rate for s in services)
    def percentile(rate):
        if len(rates) <= 1:
            return 0.5
        return rates.index(rate) / (len(rates) - 1)

    results = {}
    for service in services:
        criteria = _criteria(service, history, percentile(service.rate))
        score = _clamp(sum(criteria[k] * float(weights.get(k, 0)) for k in CRITERIA) / total_weight)
        results[service.service_id] = QualityResult(
            score=score,
            criteria=criteria,
            plan=plan_for(score, plans),
            advantages=_advantages(service, criteria),
        )
    return results


def order_history() -> dict:
    """Pedidos já enviados por service_id: {id: {"sent": n, "total": n}} (base para 'avaliacoes')."""
    from django.db.models import Count, Q

    from ..models import Order

    rows = (
        Order.objects.filter(payment_status="paid", service_id__isnull=False)
        .exclude(fulfillment_status="pending")
        .values("service_id")
        .annotate(total=Count("id"), sent=Count("id", filter=Q(fulfillment_status="sent")))
    )
    return {r["service_id"]: {"sent": r["sent"], "total": r["total"]} for r in rows}
