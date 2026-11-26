from django.contrib import admin
from .models import Equipamento

@admin.register(Equipamento)
class EquipamentoAdmin(admin.ModelAdmin):
    list_display = ('pat', 'descricao', 'setor', 'status', 'cadastrado_por', 'criado_em')
    search_fields = ('pat', 'descricao', 'setor')
    list_filter = ('status', 'setor')