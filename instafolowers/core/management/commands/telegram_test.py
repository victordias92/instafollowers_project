import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.services import notifier


class Command(BaseCommand):
    help = (
        "Envia uma mensagem de teste no Telegram. Sem TELEGRAM_CHAT_ID, lista os chats que "
        "falaram com o bot para você descobrir o ID."
    )

    def handle(self, *args, **options):
        token = settings.TELEGRAM_BOT_TOKEN
        if not token:
            raise CommandError("Defina TELEGRAM_BOT_TOKEN (token do @BotFather).")

        if not settings.TELEGRAM_CHAT_ID:
            try:
                data = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=10).json()
            except (requests.RequestException, ValueError) as exc:
                raise CommandError(f"Não consegui falar com o Telegram: {type(exc).__name__}")
            chats = {}
            for update in data.get("result", []):
                chat = (update.get("message") or update.get("channel_post") or {}).get("chat") or {}
                if chat:
                    chats[chat["id"]] = chat.get("title") or chat.get("first_name") or chat.get("username")
            if not chats:
                raise CommandError("Nenhuma conversa encontrada. Mande uma mensagem para o bot e rode de novo.")
            for chat_id, name in chats.items():
                self.stdout.write(f"TELEGRAM_CHAT_ID={chat_id}   ({name})")
            return

        if not notifier.send("🤖 <b>InstaBoost</b>: alertas do Telegram configurados com sucesso."):
            raise CommandError("O Telegram recusou a mensagem. Confira o token e o chat ID.")
        self.stdout.write(self.style.SUCCESS("Mensagem de teste enviada."))
