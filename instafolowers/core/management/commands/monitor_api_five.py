from django.core.management.base import BaseCommand

from core.services import monitor


class Command(BaseCommand):
    help = "Verifica o saldo da API Five, avisa no Telegram e reenvia pedidos pagos que falharam."

    def handle(self, *args, **options):
        summary = monitor.run()
        self.stdout.write(
            f"saldo={summary['balance']} reenviados={summary['sent']} ainda_com_falha={summary['failed']}"
        )
