"""Avisos para a equipe via Telegram (Bot API).

Configuração (variáveis de ambiente; passo a passo em docs/alertas.md):
    TELEGRAM_BOT_TOKEN   token do bot criado no @BotFather
    TELEGRAM_CHAT_ID     chat (pessoa ou grupo) que recebe os avisos

Regras:
- Um aviso NUNCA pode quebrar uma venda, um webhook ou o envio ao fornecedor:
  qualquer falha aqui é só registrada em log.
- O token nunca vai para o log (ele faz parte da URL da Bot API).
- `notify_once` evita repetir o mesmo aviso: guarda no banco (SystemAlert) quando cada
  aviso foi enviado, porque a tarefa agendada roda em outro processo.
"""

import html
import logging
from datetime import timedelta

import requests
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger("core.notifier")

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_LENGTH = 4000  # limite do Telegram é 4096


def escape(value) -> str:
    """Escapa texto vindo de fora (nomes, erros) antes de montar a mensagem em HTML."""
    return html.escape(str(value), quote=False)


def is_configured() -> bool:
    return bool(getattr(settings, "TELEGRAM_BOT_TOKEN", "") and getattr(settings, "TELEGRAM_CHAT_ID", ""))


def send(message: str) -> bool:
    """Envia `message` (HTML simples do Telegram). Retorna True se o Telegram confirmou."""
    if not is_configured():
        logger.warning("notifier.not_configured")
        return False
    try:
        response = requests.post(
            TELEGRAM_API.format(token=settings.TELEGRAM_BOT_TOKEN),
            data={
                "chat_id": settings.TELEGRAM_CHAT_ID,
                "text": message[:MAX_LENGTH],
                "parse_mode": "HTML",
                "disable_web_page_preview": "true",
            },
            timeout=10,
        )
        ok = response.status_code == 200 and response.json().get("ok") is True
    except (requests.RequestException, ValueError) as exc:
        logger.error("notifier.send_failed", extra={"error": type(exc).__name__})
        return False
    if not ok:
        logger.error("notifier.telegram_rejected", extra={"status": response.status_code})
    return ok


def notify_once(key: str, message: str, repeat_after: timedelta | None = None) -> bool:
    """Envia o aviso `key` só se ele não foi enviado antes (ou se já passou `repeat_after`).

    Retorna True se enviou agora. Use `clear(key)` quando a situação se resolver.
    """
    from ..models import SystemAlert

    try:
        alert = SystemAlert.objects.filter(key=key).first()
        now = timezone.now()
        if alert and alert.active and (repeat_after is None or now - alert.last_sent_at < repeat_after):
            return False
        if not send(message):
            return False
        SystemAlert.objects.update_or_create(key=key, defaults={"active": True, "last_sent_at": now})
        return True
    except Exception:  # banco fora do ar não pode derrubar quem chamou
        logger.exception("notifier.notify_once_failed")
        return False


def clear(key: str) -> bool:
    """Marca o aviso `key` como resolvido. Retorna True se ele estava ativo."""
    from ..models import SystemAlert

    try:
        return SystemAlert.objects.filter(key=key, active=True).update(active=False) > 0
    except Exception:
        logger.exception("notifier.clear_failed")
        return False
