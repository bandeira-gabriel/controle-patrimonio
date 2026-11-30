#BLOCO 1: Imports
import json 
from django.http import JsonResponse    
from django.shortcuts import render, get_object_or_404  
from django.contrib.auth.decorators import login_required
from .models import Equipamento 

#BLOCO 2: Abre o seu index.html
@login_required
def pagina_teste(request):
    return render(request, 'index.html')

#BLOCO 3: Ler (GET) e Criar (POST)
@login_required
def equipamentos_api(request):
    if request.method == 'GET':
        itens = equipamentos = list(Equipamento.objects.values(
    'id', 'pat', 'descricao', 'setor', 'chamado', 'status', 'cadastrado_por__username'
))
        return JsonResponse(list(itens), safe=False)

    if request.method == 'POST':
        try:
            dados = json.loads(request.body)
            novo = Equipamento.objects.create(
                        pat=dados['pat'].strip(),
                        descricao=dados['descricao'].strip(),
                        setor=dados['setor'].strip(),
                        chamado=dados.get('chamado', '').strip(),
                        cadastrado_por=request.user                    
                   )
                   
            return JsonResponse({'id': novo.id, 'mensagem': 'Criado!'}, status=201)
        except Exception as erro:
            return JsonResponse({'erro': str(erro)}, status=400)

#BLOCO 4: Atualizar (PUT) e Apagar (DELETE)
@login_required
def equipamento_detalhe(request, id):
    item = get_object_or_404(Equipamento, id=id)

    if request.method == 'PUT':
        try:
            dados = json.loads(request.body)
            item.pat = dados.get('pat', item.pat)
            item.descricao = dados.get('descricao', item.descricao)
            item.setor = dados.get('setor', item.setor)
            item.chamado = dados.get('chamado', item.chamado)
            item.status = dados.get('status', item.status)
            item.save()
            return JsonResponse({'mensagem': 'Atualizado!'})
        except Exception as erro:
            return JsonResponse({'erro': str(erro)}, status=400)

    if request.method == 'DELETE':
        item.delete()
        return JsonResponse({'mensagem': 'Excluído!'})
