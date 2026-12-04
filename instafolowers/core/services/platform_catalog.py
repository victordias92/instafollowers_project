"""Identificação de plataforma (Instagram, TikTok, YouTube, LinkedIn) a partir dos dados da API Five.

A configuração vem de settings.API_FIVE_PLATFORMS, então para incluir uma nova rede
basta adicionar uma entrada lá (palavras-chave + domínios aceitos para o link).
Não há nenhum Service ID aqui: a plataforma é deduzida do nome/categoria do serviço.
"""

import re
from urllib.parse import urlparse

from django.conf import settings


def get_platforms() -> dict:
    return getattr(settings, "API_FIVE_PLATFORMS", {})


def is_platform_enabled(platform: str | None) -> bool:
    """Plataforma configurada e com vendas liberadas ("enabled"). Desligadas aparecem como "Em breve"."""
    config = get_platforms().get(platform or "")
    return bool(config) and config.get("enabled", True)


def _matches(text: str, keywords) -> bool:
    text = text.lower()
    return any(re.search(rf"(?<![a-z0-9]){re.escape(k.lower())}(?![a-z0-9])", text) for k in keywords)


def detect_platform(category: str, name: str) -> str | None:
    """Retorna a chave da plataforma (ex.: 'instagram') ou None se não for suportada.

    A categoria tem prioridade sobre o nome, porque é o agrupamento oficial do fornecedor.
    """
    platforms = get_platforms()
    for text in (category or "", name or ""):
        for key, config in platforms.items():
            if _matches(text, config.get("keywords", [])):
                return key
    return None


def is_link_allowed(platform: str, link: str) -> bool:
    """Confere se o link é https/http e pertence a um domínio da plataforma escolhida."""
    config = get_platforms().get(platform)
    if not config:
        return False
    try:
        parsed = urlparse(link)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    return any(host == d or host.endswith("." + d) for d in config.get("domains", []))
