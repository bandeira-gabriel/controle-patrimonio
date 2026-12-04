import time
from datetime import datetime
from zoneinfo import ZoneInfo
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Executa o backup automático diariamente às 15h00 (America/Rio_Branco)."

    def handle(self, *args, **options):
        fuso_acre = ZoneInfo("America/Rio_Branco")
        ultimo_dia_executado = None
        self.stdout.write(
            self.style.SUCCESS("Agendador iniciado: backup diário configurado para 15:00 (America/Rio_Branco).")
        )

        while True:
            agora = datetime.now(fuso_acre)
            if agora.hour == 15 and agora.minute == 0 and ultimo_dia_executado != agora.date():
                try:
                    call_command("backup_automatico")
                    ultimo_dia_executado = agora.date()
                except Exception as erro:
                    self.stderr.write(f"Erro ao executar backup automático: {erro}")
            time.sleep(20)