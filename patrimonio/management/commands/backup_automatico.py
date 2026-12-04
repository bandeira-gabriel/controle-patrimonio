import json
from pathlib import Path
from zoneinfo import ZoneInfo
from datetime import datetime
from django.conf import settings
from django.core.management.base import BaseCommand
from patrimonio.models import Equipamento


class Command(BaseCommand):
    help = "Gera um backup JSON automático dos equipamentos e mantém os últimos 30 arquivos."

    def handle(self, *args, **options):
        pasta = Path(settings.BASE_DIR) / "backups_automaticos"
        pasta.mkdir(parents=True, exist_ok=True)

        fuso_acre = ZoneInfo("America/Rio_Branco")
        agora = datetime.now(fuso_acre)
        nome_arquivo = f"backup_auto_{agora.strftime('%Y-%m-%d_%H-%M-%S')}.json"
        caminho = pasta / nome_arquivo

        equipamentos = list(
            Equipamento.objects.order_by("-id").values(
                "pat",
                "numero_serie",
                "descricao",
                "tipo_movimentacao",
                "setor_origem",
                "setor_destino",
                "setor",
                "chamado",
                "obs",
                "status",
            )
        )

        caminho.write_text(
            json.dumps(equipamentos, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

        arquivos = sorted(
            pasta.glob("backup_auto_*.json"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        for antigo in arquivos[30:]:
            antigo.unlink(missing_ok=True)

        self.stdout.write(
            self.style.SUCCESS(
                f"Backup automático gerado: {nome_arquivo} ({len(equipamentos)} registros)"
            )
        )