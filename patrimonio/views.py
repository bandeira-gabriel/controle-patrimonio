#BLOCO 1: Imports
import json 
from django.http import JsonResponse, HttpResponse    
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

@login_required
def exportar_backup(request):
    equipamentos = list(Equipamento.objects.values(
        'pat', 'descricao', 'setor', 'chamado', 'status'
    ))
    conteudo_json = json.dumps(equipamentos, indent=4, ensure_ascii=False)

    resposta = HttpResponse(conteudo_json, content_type='application/json; charset=utf-8')
    resposta['Content-Disposition'] = 'attachment; filename="backup_patrimonio.json"'
    return resposta


@login_required
def importar_backup(request):
    if request.method != 'POST':
        return JsonResponse({'erro': 'Método não permitido.'}, status=405)

    arquivo = request.FILES.get('arquivo')
    if not arquivo:
        return JsonResponse({'erro': 'Nenhum arquivo JSON enviado.'}, status=400)

    try:
        lista = json.load(arquivo)
        if not isinstance(lista, list):
            return JsonResponse({'erro': 'Formato de backup inválido.'}, status=400)

        for item in lista:
            Equipamento.objects.update_or_create(
                pat=str(item['pat']).strip(),
                defaults={
                    'descricao': str(item['descricao']).strip(),
                    'setor': str(item['setor']).strip(),
                    'chamado': str(item.get('chamado', '')).strip(),
                    'status': item.get('status', 'disponivel'),
                    'cadastrado_por': request.user
                }
            )

        return JsonResponse({'mensagem': f'{len(lista)} equipamentos restaurados com sucesso!'})
    except Exception as erro:
        return JsonResponse({'erro': f'Falha ao ler o backup: {str(erro)}'}, status=400)

        
