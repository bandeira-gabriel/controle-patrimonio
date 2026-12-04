from django.db import models
from django.contrib.auth.models import User


class Equipamento(models.Model):
    STATUS_OPCOES = [
        ('estoque', 'Em Estoque'),
        ('disponivel', 'Disponível'),
        ('em_uso', 'Em Uso'),
        ('manutencao', 'Em Manutenção'),
    ]

    MOVIMENTACAO_OPCOES = [
        ('entrada', 'Entrada'),
        ('saida', 'Saída'),
    ]

    pat = models.CharField("Número PAT", max_length=30, unique=True)
    numero_serie = models.CharField("Número de Série (S/N)", max_length=60, blank=True, default='')
    descricao = models.CharField("Descrição", max_length=120)
    tipo_movimentacao = models.CharField(
        "Tipo de Movimentação",
        max_length=15,
        choices=MOVIMENTACAO_OPCOES,
        default='entrada',
        blank=True,
    )
    setor_origem = models.CharField("Setor de Origem", max_length=80, blank=True, default='')
    setor_destino = models.CharField("Setor de Destino", max_length=80, blank=True, default='')
    setor = models.CharField("Setor / Unidade", max_length=160, blank=True, default='')
    chamado = models.CharField(max_length=50, blank=True, default='')
    obs = models.CharField("Observações", max_length=255, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_OPCOES, default='disponivel')
    cadastrado_por = models.ForeignKey(User, on_delete=models.PROTECT)
    criado_em = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        origem = (self.setor_origem or '').strip()
        destino = (self.setor_destino or '').strip()

        if not origem and not destino and self.setor and ' > ' in self.setor:
            partes = [p.strip() for p in self.setor.split(' > ', 1)]
            origem, destino = partes[0][:80], partes[1][:80]
            self.setor_origem = origem
            self.setor_destino = destino

        if origem and destino:
            self.setor = f"{origem} > {destino}"[:160]
        elif destino:
            self.setor = destino[:160]
        elif origem:
            self.setor = origem[:160]

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.pat} - {self.descricao}"