#BLOCO 1: Imports
import json 
from django.http import JsonResponse, HttpResponse    
from django.shortcuts import render, get_object_or_404  
from django.contrib.auth.decorators import login_required
from .models import Equipamento
from datetime import datetime
from django.db.models import Q
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from fpdf import FPDF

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

    STATUS_NOMES = {
    'disponivel': 'Disponível',
    'em_uso': 'Em uso',
    'manutencao': 'Manutenção',
}


def _filtrar_equipamentos(request):
    busca = request.GET.get('busca', '').strip()
    status = request.GET.get('status', '').strip()

    qs = Equipamento.objects.select_related('cadastrado_por').all().order_by('pat')

    if status:
        qs = qs.filter(status=status)

    if busca:
        qs = qs.filter(
            Q(pat__icontains=busca) |
            Q(descricao__icontains=busca) |
            Q(setor__icontains=busca) |
            Q(chamado__icontains=busca) |
            Q(cadastrado_por__username__icontains=busca)
        )

    return qs


@login_required
def exportar_excel(request):
    equipamentos = _filtrar_equipamentos(request)

    wb = Workbook()
    ws = wb.active
    ws.title = 'Patrimônio'

    data_emissao = datetime.now().strftime('%d/%m/%Y %H:%M')
    ws.append([f'Relatório de Controle de Patrimônio — Emitido em {data_emissao}'])
    ws['A1'].font = Font(bold=True, size=12)
    ws.append([])

    cabecalhos = ['PAT', 'Descrição', 'Setor', 'Nº do Chamado', 'Status', 'Cadastrado por']
    ws.append(cabecalhos)

    estilo_cabecalho = Font(bold=True, color='FFFFFF')
    fundo_cabecalho = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')

    for cell in ws[3]:
        cell.font = estilo_cabecalho
        cell.fill = fundo_cabecalho
        cell.alignment = Alignment(horizontal='left', vertical='center')

    for eq in equipamentos:
        ws.append([
            eq.pat,
            eq.descricao,
            eq.setor,
            eq.chamado or '-',
            STATUS_NOMES.get(eq.status, eq.status),
            eq.cadastrado_por.username if eq.cadastrado_por else '-',
        ])

    larguras = {'A': 16, 'B': 38, 'C': 22, 'D': 18, 'E': 16, 'F': 20}
    for coluna, largura in larguras.items():
        ws.column_dimensions[coluna].width = largura

    resposta = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    resposta['Content-Disposition'] = 'attachment; filename="relatorio_patrimonio.xlsx"'
    wb.save(resposta)
    return resposta


@login_required
def exportar_pdf(request):
    equipamentos = _filtrar_equipamentos(request)

    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    data_emissao = datetime.now().strftime('%d/%m/%Y %H:%M')
    pdf.set_font('Helvetica', 'B', 14)
    pdf.cell(0, 8, 'Relatório de Controle de Patrimônio', new_x='LMARGIN', new_y='NEXT')

    pdf.set_font('Helvetica', '', 9)
    pdf.cell(0, 6, f'Emitido em: {data_emissao} | Total de registros: {equipamentos.count()}', new_x='LMARGIN', new_y='NEXT')
    pdf.ln(4)

    pdf.set_font('Helvetica', '', 9)
    with pdf.table(
        col_widths=(30, 85, 45, 37, 40, 40),
        text_align=('LEFT', 'LEFT', 'LEFT', 'LEFT', 'CENTER', 'LEFT'),
        borders_layout='HORIZONTAL_LINES',
    ) as tabela:
        linha_topo = tabela.row()
        for titulo in ['PAT', 'Descrição', 'Setor', 'Nº do Chamado', 'Status', 'Cadastrado por']:
            linha_topo.cell(titulo)

        for eq in equipamentos:
            linha = tabela.row()
            linha.cell(eq.pat)
            linha.cell(eq.descricao)
            linha.cell(eq.setor)
            linha.cell(eq.chamado or '-')
            linha.cell(STATUS_NOMES.get(eq.status, eq.status))
            linha.cell(eq.cadastrado_por.username if eq.cadastrado_por else '-')

    resposta = HttpResponse(bytes(pdf.output()), content_type='application/pdf')
    resposta['Content-Disposition'] = 'attachment; filename="relatorio_patrimonio.pdf"'
    return resposta


@login_required
def exportar_pdf(request):
    equipamentos = _filtrar_equipamentos(request)

    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    data_emissao = datetime.now().strftime('%d/%m/%Y %H:%M')
    pdf.set_font('Helvetica', 'B', 14)
    pdf.cell(0, 8, 'Relatório de Controle de Patrimônio', new_x='LMARGIN', new_y='NEXT')

    pdf.set_font('Helvetica', '', 9)
    pdf.cell(0, 6, f'Emitido em: {data_emissao} | Total de registros: {equipamentos.count()}', new_x='LMARGIN', new_y='NEXT')
    pdf.ln(4)

    pdf.set_font('Helvetica', '', 9)
    with pdf.table(
        col_widths=(30, 85, 45, 37, 40, 40),
        text_align=('LEFT', 'LEFT', 'LEFT', 'LEFT', 'CENTER', 'LEFT'),
        borders_layout='HORIZONTAL_LINES',
    ) as tabela:
        linha_topo = tabela.row()
        for titulo in ['PAT', 'Descrição', 'Setor', 'Nº do Chamado', 'Status', 'Cadastrado por']:
            linha_topo.cell(titulo)

        for eq in equipamentos:
            linha = tabela.row()
            linha.cell(eq.pat)
            linha.cell(eq.descricao)
            linha.cell(eq.setor)
            linha.cell(eq.chamado or '-')
            linha.cell(STATUS_NOMES.get(eq.status, eq.status))
            linha.cell(eq.cadastrado_por.username if eq.cadastrado_por else '-')

    resposta = HttpResponse(bytes(pdf.output()), content_type='application/pdf')
    resposta['Content-Disposition'] = 'attachment; filename="relatorio_patrimonio.pdf"'
    return resposta

        
