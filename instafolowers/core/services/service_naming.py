"""Converte nomes técnicos da API Five em nomes comerciais em português.

Exemplos:
    "Instagram Followers [Fast] / 1000"   -> "Seguidores para Instagram - Entrega Rápida"
    "YouTube Subscribers | Premium"       -> "Inscritos para YouTube - Premium"
    "TikTok Followers / Real Users"       -> "Seguidores para TikTok - Usuários Reais"
    "LinkedIn Followers [HQ]"             -> "Seguidores para LinkedIn - Alta Qualidade"

Só entram no nome final os termos que estão nos dicionários abaixo. Qualquer outro trecho
(IDs, códigos, prefixos e sufixos internos) é descartado. Para traduzir um termo novo,
basta acrescentá-lo aqui.
"""

import re

# (padrão, chave do tipo). A ordem importa: os mais específicos vêm primeiro.
_KIND_PATTERNS = [
    (r"story\s*views?|stories\s*views?", "story_views"),
    (r"live\s*(stream\s*)?(viewers?|views?)", "live_viewers"),
    (r"watch\s*time|watch\s*hours?|hours?\s*watch", "watch_time"),
    (r"subscribers?|subs\b", "subscribers"),
    (r"followers?|seguidores", "followers"),
    (r"connections?", "connections"),
    (r"reactions?", "reactions"),
    (r"comments?|comentarios|comentários", "comments"),
    (r"shares?|reposts?", "shares"),
    (r"saves?", "saves"),
    (r"likes?|curtidas", "likes"),
    (r"views?|plays?|impressions?|visualiza", "views"),
]

KINDS = {
    "followers": ("Seguidores", "Seguidores"),
    "subscribers": ("Inscritos", "Inscritos"),
    "likes": ("Curtidas", "Curtidas"),
    "views": ("Visualizações", "Visualizações"),
    "story_views": ("Visualizações de Stories", "Visualizações"),
    "live_viewers": ("Espectadores ao Vivo", "Espectadores"),
    "comments": ("Comentários", "Comentários"),
    "shares": ("Compartilhamentos", "Compartilhamentos"),
    "saves": ("Salvamentos", "Salvamentos"),
    "watch_time": ("Horas Assistidas", "Horas"),
    "connections": ("Conexões", "Conexões"),
    "reactions": ("Reações", "Reações"),
    "engagement": ("Engajamento", "Unidades"),
}

# Ordem de exibição dos tipos na loja.
KIND_ORDER = list(KINDS)

# (padrão, qualificador em português). Também do mais específico para o mais genérico.
_QUALIFIER_PATTERNS = [
    (r"no\s*refill|sem\s*reposi", None),  # descartado: não ajuda a vender
    (r"real\s*(users?|accounts?|people)", "Usuários Reais"),
    (r"(30|60|90|365)\s*days?\s*refill|refill|auto\s*refill|lifetime", "Com Reposição"),
    (r"high\s*quality|\bhq\b", "Alta Qualidade"),
    (r"premium|vip", "Premium"),
    (r"instant|instantaneous", "Entrega Imediata"),
    (r"fast|speed|quick|super\s*fast", "Entrega Rápida"),
    (r"brazil(ian)?|brasil(eiros?)?|\bbr\b", "Brasileiros"),
    (r"female|women", "Perfis Femininos"),
    (r"male\b|\bmen\b", "Perfis Masculinos"),
    (r"\breal\b", "Reais"),
    (r"organic", "Orgânicos"),
    (r"targeted|segmentad", "Segmentados"),
    (r"cheap|budget|economic", "Econômico"),
    (r"non\s*drop|no\s*drop|stable", "Sem Quedas"),
    (r"worldwide|global|mixed", "Mundiais"),
    (r"usa|\bus\b|american", "Americanos"),
    (r"random", "Aleatórios"),
    (r"custom", "Personalizados"),
]

MAX_QUALIFIERS = 2


def detect_kind(text: str) -> str:
    lower = (text or "").lower()
    for pattern, kind in _KIND_PATTERNS:
        if re.search(pattern, lower):
            return kind
    return "engagement"


def _qualifiers(text: str) -> list[str]:
    """Qualificadores conhecidos, na ordem em que aparecem no nome original."""
    lower = (text or "").lower()
    found = []  # (posição, rótulo)
    consumed = lower
    for pattern, label in _QUALIFIER_PATTERNS:
        match = re.search(pattern, consumed)
        if not match:
            continue
        # Apaga o trecho usado (mantendo as posições) para "real users" não virar também "Reais".
        consumed = consumed[: match.start()] + " " * (match.end() - match.start()) + consumed[match.end():]
        if label and label not in (l for _, l in found):
            found.append((match.start(), label))
    return [label for _, label in sorted(found)][:MAX_QUALIFIERS]


def humanize(name: str, platform_name: str, category: str = "") -> dict:
    """Retorna o nome comercial e o tipo de serviço (seguidores, curtidas...)."""
    kind = detect_kind(name)
    if kind == "engagement":
        kind = detect_kind(category)
    label, unit = KINDS[kind]

    display = f"{label} para {platform_name}"
    quals = _qualifiers(name)
    if quals:
        display += " - " + " e ".join(quals)

    return {"display_name": display, "kind": kind, "kind_label": label, "unit_label": unit}
