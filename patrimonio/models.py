from django.db import models
from django.contrib.auth.models import User


class Equipamento(models.Model):
    STATUS_OPCOES = [
        ('estoque', 'Em Estoque'),
        ('disponivel', 'Disponível'),
        ('em_uso', 'Em Uso'),
        ('manutencao', 'Em Manutenção'),
    ]

    pat = models.CharField("Número PAT", max_length=30, unique=True)
    numero_serie = models.CharField("Número de Série (S/N)", max_length=60, blank=True, default='')
    descricao = models.CharField("Descrição", max_length=120)
    setor = models.CharField("Setor / Unidade", max_length=80)
    chamado = models.CharField(max_length=50, blank=True, default='')
    obs = models.CharField("Observações", max_length=255, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_OPCOES, default='estoque')
    cadastrado_por = models.ForeignKey(User, on_delete=models.PROTECT)
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pat} - {self.descricao}"