# BLOCO 1: Imports
import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from django.conf import settings
from django.core.management import call_command
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Q
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from fpdf import FPDF
from .models import Equipamento

_COLUNAS_VERIFICADAS = False


def _garantir_colunas_equipamento():
    global _COLUNAS_VERIFICADAS
    if _COLUNAS_VERIFICADAS:
        return

    try:
        vendor = connection.vendor
        with connection.cursor() as cursor:
            if vendor == 'postgresql':
                cursor.execute(
                    "ALTER TABLE patrimonio_equipamento "
                    "ADD COLUMN IF NOT EXISTS tipo_movimentacao varchar(15) NOT NULL DEFAULT 'entrada', "
                    "ADD COLUMN IF NOT EXISTS setor_origem varchar(80) NOT NULL DEFAULT '', "
                    "ADD COLUMN IF NOT EXISTS setor_destino varchar(80) NOT NULL DEFAULT '';"
                )
            elif vendor == 'sqlite':
                cursor.execute("PRAGMA table_info(patrimonio_equipamento)")
                colunas = {row[1] for row in cursor.fetchall()}
                if 'tipo_movimentacao' not in colunas:
                    cursor.execute(
                        "ALTER TABLE patrimonio_equipamento "
                        "ADD COLUMN tipo_movimentacao varchar(15) NOT NULL DEFAULT 'entrada'"
                    )
                if 'setor_origem' not in colunas:
                    cursor.execute(
                        "ALTER TABLE patrimonio_equipamento "
                        "ADD COLUMN setor_origem varchar(80) NOT NULL DEFAULT ''"
                    )
                if 'setor_destino' not in colunas:
                    cursor.execute(
                        "ALTER TABLE patrimonio_equipamento "
                        "ADD COLUMN setor_destino varchar(80) NOT NULL DEFAULT ''"
                    )
        _COLUNAS_VERIFICADAS = True
    except Exception:
        pass


# BLOCO 2: Abre o seu index.html
@login_required
def pagina_teste(request):
    _garantir_colunas_equipamento()
    return render(request, 'index.html')


def _normalizar_movimentacao(valor, status_fallback='disponivel'):
    texto = str(valor or '').strip().lower()
    if texto.startswith('sa'):
        return 'saida'
    if texto.startswith('en'):
        return 'entrada'
    return 'saida' if status_fallback == 'em_uso' else 'entrada'


def _extrair_origem_destino(origem_bruta, destino_bruto, setor_bruto=''):
    origem = str(origem_bruta or '').strip()[:80]
    destino = str(destino_bruto or '').strip()[:80]
    setor = str(setor_bruto or '').strip()

    if not origem and not destino and setor:
        if ' > ' in setor:
            partes = [p.strip() for p in setor.split(' > ', 1)]
            origem, destino = partes[0][:80], partes[1][:80]
        else:
            destino = setor[:80]

    setor_combinado = (
        f'{origem} > {destino}'[:160]
        if origem and destino
        else (destino or origem or setor)[:160]
    )
    return origem, destino, setor_combinado


# BLOCO 3: Ler (GET) e Criar (POST)
@login_required
def equipamentos_api(request):
    _garantir_colunas_equipamento()

    if request.method == 'GET':
        equipamentos = list(Equipamento.objects.order_by('-id').values(
            'id',
            'pat',
            'numero_serie',
            'descricao',
            'tipo_movimentacao',
            'setor_origem',
            'setor_destino',
            'setor',
            'chamado',
            'obs',
            'status',
            'cadastrado_por__username',
        ))
        return JsonResponse(equipamentos, safe=False)

    if request.method == 'POST':
        try:
            dados = json.loads(request.body)
            pat = str(dados.get('pat', '')).strip()[:30]
            descricao = str(dados.get('descricao', '')).strip()[:120]
            origem, destino, setor_combinado = _extrair_origem_destino(
                dados.get('setor_origem', ''),
                dados.get('setor_destino', ''),
                dados.get('setor', ''),
            )

            if not pat or not descricao:
                return JsonResponse(
                    {'erro': 'Preencha ao menos PAT e Descrição.'},
                    status=400,
                )

            tipo_mov = _normalizar_movimentacao(dados.get('tipo_movimentacao', 'entrada'))
            status_padrao = 'em_uso' if tipo_mov == 'saida' else 'disponivel'
            status_escolhido = str(dados.get('status', '')).strip() or status_padrao

            novo = Equipamento.objects.create(
                pat=pat,
                numero_serie=str(dados.get('numero_serie', '')).strip()[:60],
                descricao=descricao,
                tipo_movimentacao=tipo_mov,
                setor_origem=origem,
                setor_destino=destino,
                setor=setor_combinado,
                chamado=str(dados.get('chamado', '')).strip()[:50],
                obs=str(dados.get('obs', '')).strip()[:255],
                status=status_escolhido,
                cadastrado_por=request.user,
            )
            return JsonResponse({'id': novo.id, 'mensagem': 'Criado!'}, status=201)
        except Exception as erro:
            return JsonResponse({'erro': str(erro)}, status=400)


# BLOCO 4: Atualizar (PUT) e Apagar (DELETE)
@login_required
def equipamento_detalhe(request, id):
    _garantir_colunas_equipamento()
    item = get_object_or_404(Equipamento, id=id)

    if request.method == 'PUT':
        try:
            dados = json.loads(request.body)
            item.pat = str(dados.get('pat', item.pat)).strip()[:30]
            item.numero_serie = str(dados.get('numero_serie', item.numero_serie)).strip()[:60]
            item.descricao = str(dados.get('descricao', item.descricao)).strip()[:120]

            if 'tipo_movimentacao' in dados:
                item.tipo_movimentacao = _normalizar_movimentacao(
                    dados.get('tipo_movimentacao'),
                    item.status,
                )

            if 'setor_origem' in dados or 'setor_destino' in dados or 'setor' in dados:
                origem, destino, setor_combinado = _extrair_origem_destino(
                    dados.get('setor_origem', item.setor_origem),
                    dados.get('setor_destino', item.setor_destino),
                    dados.get('setor', item.setor),
                )
                item.setor_origem = origem
                item.setor_destino = destino
                item.setor = setor_combinado

            item.chamado = str(dados.get('chamado', item.chamado)).strip()[:50]
            item.obs = str(dados.get('obs', item.obs)).strip()[:255]
            item.status = dados.get('status', item.status)
            item.save()
            return JsonResponse({'mensagem': 'Atualizado!'})
        except Exception as erro:
            return JsonResponse({'erro': str(erro)}, status=400)

    if request.method == 'DELETE':
        item.delete()
        return JsonResponse({'mensagem': 'Excluído!'})


# BLOCO 5: Backup e Restauração em JSON/CSV (Manual e Automático)
PADRAO_BACKUP_AUTO = re.compile(r'^backup_auto_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}\.json$')


def _pasta_backups_auto():
    pasta = Path(settings.BASE_DIR) / 'backups_automaticos'
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _limpar_celula_csv(valor):
    texto = str(valor or '').strip()
    if texto.startswith('="') and texto.endswith('"'):
        texto = texto[2:-1]
    elif texto.startswith('='):
        texto = texto[1:].strip('"')
    return texto.strip()


def _extrair_pat_e_sn(pat_bruto, desc_bruta=''):
    pat = pat_bruto[:30]
    sn_extraido = ''
    desc_limpa = str(desc_bruta or '').strip()

    if ' - ' in pat_bruto:
        partes = [p.strip() for p in pat_bruto.split(' - ', 1)]
        pat = partes[0][:30]
        sn_extraido = partes[1][:60]
    elif pat_bruto.upper().startswith('S/N'):
        sn_extraido = pat_bruto[3:].strip(' :.-')[:60]
    elif not pat_bruto.isdigit() and len(pat_bruto) >= 6:
        sn_extraido = pat_bruto[:60]

    m_desc_sn = re.match(r'^S/N\s+([A-Za-z0-9_-]+)\s+(.+)$', desc_limpa, flags=re.IGNORECASE)
    if m_desc_sn:
        if not sn_extraido:
            sn_extraido = m_desc_sn.group(1)[:60]
        desc_limpa = m_desc_sn.group(2).strip()

    return pat, sn_extraido, desc_limpa[:120]


@login_required
def exportar_backup(request):
    _garantir_colunas_equipamento()
    equipamentos = list(Equipamento.objects.order_by('-id').values(
        'pat',
        'numero_serie',
        'descricao',
        'tipo_movimentacao',
        'setor_origem',
        'setor_destino',
        'setor',
        'chamado',
        'obs',
        'status',
    ))
    conteudo_json = json.dumps(equipamentos, indent=4, ensure_ascii=False)

    resposta = HttpResponse(conteudo_json, content_type='application/json; charset=utf-8')
    resposta['Content-Disposition'] = 'attachment; filename="backup_patrimonio.json"'
    return resposta


@login_required
def importar_backup(request):
    _garantir_colunas_equipamento()
    if request.method != 'POST':
        return JsonResponse({'erro': 'Método não permitido.'}, status=405)

    arquivo = request.FILES.get('arquivo')
    if not arquivo:
        return JsonResponse({'erro': 'Nenhum arquivo enviado.'}, status=400)

    nome_arquivo = arquivo.name.lower()

    try:
        if nome_arquivo.endswith('.csv'):
            conteudo = arquivo.read().decode('utf-8-sig', errors='replace')
            leitor = csv.DictReader(io.StringIO(conteudo), delimiter=';')
            linhas_ativas = []

            for idx, row in enumerate(leitor):
                situacao = _limpar_celula_csv(row.get('Situação', '')).lower()
                if situacao == 'cancelada':
                    continue

                dt_str = _limpar_celula_csv(row.get('Data', ''))
                try:
                    dt_obj = datetime.strptime(dt_str, '%d/%m/%Y, %H:%M')
                except ValueError:
                    dt_obj = datetime.min

                proto = _limpar_celula_csv(row.get('Protocolo', ''))
                m_proto = re.search(r'-(\d+)', proto)
                proto_num = int(m_proto.group(1)) if m_proto else 0
                linhas_ativas.append((dt_obj, proto_num, idx, row))

            linhas_ativas.sort(key=lambda x: (x[0], x[1], x[2]))
            consolidados = {}

            for _, _, _, row in linhas_ativas:
                pat_bruto = _limpar_celula_csv(row.get('Patrimônio', ''))
                desc_bruta = _limpar_celula_csv(row.get('Descrição', ''))
                if not pat_bruto:
                    continue

                pat, sn_extraido, desc = _extrair_pat_e_sn(pat_bruto, desc_bruta)
                tipo_csv = _limpar_celula_csv(row.get('Tipo', '')).lower()
                tipo_mov = 'saida' if tipo_csv.startswith('sa') else 'entrada'
                origem, destino, setor_combinado = _extrair_origem_destino(
                    _limpar_celula_csv(row.get('Origem', '')),
                    _limpar_celula_csv(row.get('Destino', '')),
                )

                chamado_bruto = _limpar_celula_csv(row.get('Chamado', ''))
                chamado = (
                    ''
                    if chamado_bruto.upper() in {'N/T', 'N\\T', 'NIT', 'NAO IDENTIFICADO', 'NÃO IDENTIFICADO', '?'}
                    else chamado_bruto[:50]
                )

                if 'DEFEITO' in desc.upper() or 'SEM FONTE' in desc.upper():
                    status = 'manutencao'
                elif tipo_mov == 'saida':
                    status = 'em_uso'
                else:
                    status = 'disponivel'

                consolidados[pat] = {
                    'numero_serie': sn_extraido,
                    'descricao': desc,
                    'tipo_movimentacao': tipo_mov,
                    'setor_origem': origem,
                    'setor_destino': destino,
                    'setor': setor_combinado,
                    'chamado': chamado,
                    'obs': '',
                    'status': status,
                }

            for pat, info in consolidados.items():
                Equipamento.objects.update_or_create(
                    pat=pat,
                    defaults={
                        'numero_serie': info['numero_serie'],
                        'descricao': info['descricao'],
                        'tipo_movimentacao': info['tipo_movimentacao'],
                        'setor_origem': info['setor_origem'],
                        'setor_destino': info['setor_destino'],
                        'setor': info['setor'],
                        'chamado': info['chamado'],
                        'obs': info['obs'],
                        'status': info['status'],
                        'cadastrado_por': request.user,
                    },
                )

            return JsonResponse({
                'mensagem': f'{len(consolidados)} equipamentos importados com sucesso do CSV ({len(linhas_ativas)} movimentações ativas)!'
            })

        dados = json.load(arquivo)

        if isinstance(dados, list):
            for item in dados:
                status_item = item.get('status', 'disponivel')
                tipo_mov = _normalizar_movimentacao(item.get('tipo_movimentacao'), status_item)
                origem, destino, setor_combinado = _extrair_origem_destino(
                    item.get('setor_origem', ''),
                    item.get('setor_destino', ''),
                    item.get('setor', ''),
                )
                Equipamento.objects.update_or_create(
                    pat=str(item['pat']).strip()[:30],
                    defaults={
                        'numero_serie': str(item.get('numero_serie', '')).strip()[:60],
                        'descricao': str(item['descricao']).strip()[:120],
                        'tipo_movimentacao': tipo_mov,
                        'setor_origem': origem,
                        'setor_destino': destino,
                        'setor': setor_combinado,
                        'chamado': str(item.get('chamado', '')).strip()[:50],
                        'obs': str(item.get('obs', '')).strip()[:255],
                        'status': status_item,
                        'cadastrado_por': request.user,
                    },
                )
            return JsonResponse({'mensagem': f'{len(dados)} equipamentos restaurados com sucesso!'})

        if isinstance(dados, dict) and isinstance(dados.get('movs'), list):
            movs_ordenadas = sorted(
                dados['movs'],
                key=lambda m: (m.get('seq', 0), m.get('criado', '')),
            )
            protocolos_vistos = set()
            consolidados = {}
            movs_validas = 0

            for mov in movs_ordenadas:
                if mov.get('cancelada'):
                    continue

                protocolo = str(mov.get('protocolo', '')).strip()
                if protocolo and protocolo in protocolos_vistos:
                    continue
                if protocolo:
                    protocolos_vistos.add(protocolo)

                movs_validas += 1
                tipo = str(mov.get('tipo', 'E')).strip().upper()
                tipo_mov = 'saida' if tipo == 'S' else 'entrada'
                origem, destino, setor_combinado = _extrair_origem_destino(
                    mov.get('origem', ''),
                    mov.get('destino', 'SETIC'),
                )

                chamado_bruto = str(mov.get('chamado', '')).strip()
                chamado = (
                    ''
                    if chamado_bruto.upper() in {'N/T', 'N\\T', 'NIT', 'NAO IDENTIFICADO', 'NÃO IDENTIFICADO', '?'}
                    else chamado_bruto[:50]
                )

                for item in mov.get('itens', []):
                    pat_bruto = str(item.get('pat', '')).strip()
                    desc_bruta = str(item.get('desc', '')).strip()
                    if not pat_bruto:
                        continue

                    pat, sn_extraido, desc = _extrair_pat_e_sn(pat_bruto, desc_bruta)
                    if not sn_extraido:
                        sn_extraido = str(item.get('sn', item.get('numero_serie', ''))).strip()[:60]

                    if 'DEFEITO' in desc.upper() or 'SEM FONTE' in desc.upper():
                        status = 'manutencao'
                    elif tipo_mov == 'saida':
                        status = 'em_uso'
                    else:
                        status = 'disponivel'

                    consolidados[pat] = {
                        'numero_serie': sn_extraido,
                        'descricao': desc,
                        'tipo_movimentacao': tipo_mov,
                        'setor_origem': origem,
                        'setor_destino': destino,
                        'setor': setor_combinado,
                        'chamado': chamado,
                        'obs': '',
                        'status': status,
                    }

            for pat, info in consolidados.items():
                Equipamento.objects.update_or_create(
                    pat=pat,
                    defaults={
                        'numero_serie': info['numero_serie'],
                        'descricao': info['descricao'],
                        'tipo_movimentacao': info['tipo_movimentacao'],
                        'setor_origem': info['setor_origem'],
                        'setor_destino': info['setor_destino'],
                        'setor': info['setor'],
                        'chamado': info['chamado'],
                        'obs': info['obs'],
                        'status': info['status'],
                        'cadastrado_por': request.user,
                    },
                )

            return JsonResponse({
                'mensagem': f'{len(consolidados)} equipamentos importados com sucesso (de {movs_validas} movimentações válidas)!'
            })

        return JsonResponse({'erro': 'Formato de backup inválido.'}, status=400)
    except Exception as erro:
        return JsonResponse({'erro': f'Falha ao ler o arquivo: {str(erro)}'}, status=400)


@login_required
def listar_backups_automaticos(request):
    pasta = _pasta_backups_auto()
    fuso_acre = ZoneInfo('America/Rio_Branco')
    arquivos = sorted(
        pasta.glob('backup_auto_*.json'),
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )

    lista = []
    for arq in arquivos:
        stat = arq.stat()
        dt_local = datetime.fromtimestamp(stat.st_mtime, tz=fuso_acre)
        try:
            dados = json.loads(arq.read_text(encoding='utf-8'))
            qtd_itens = len(dados) if isinstance(dados, list) else 0
        except Exception:
            qtd_itens = 0

        lista.append({
            'nome': arq.name,
            'data_hora': dt_local.strftime('%d/%m/%Y %H:%M:%S'),
            'tamanho_kb': round(stat.st_size / 1024, 1),
            'total_itens': qtd_itens,
        })

    return JsonResponse({
        'horario_agendado': '15:00 (Horário do Acre)',
        'ultimo_backup': lista[0]['data_hora'] if lista else 'Nenhum gerado ainda',
        'arquivos': lista,
    })


@login_required
def executar_backup_automatico_agora(request):
    if request.method != 'POST':
        return JsonResponse({'erro': 'Método não permitido.'}, status=405)

    call_command('backup_automatico')
    return JsonResponse({'mensagem': 'Cópia de segurança gerada com sucesso!'})


@login_required
def baixar_backup_automatico(request, nome_arquivo):
    if not PADRAO_BACKUP_AUTO.match(nome_arquivo):
        return JsonResponse({'erro': 'Nome de arquivo inválido.'}, status=400)

    caminho = _pasta_backups_auto() / nome_arquivo
    if not caminho.exists():
        return JsonResponse({'erro': 'Arquivo não encontrado.'}, status=404)

    resposta = HttpResponse(
        caminho.read_text(encoding='utf-8'),
        content_type='application/json; charset=utf-8',
    )
    resposta['Content-Disposition'] = f'attachment; filename="{nome_arquivo}"'
    return resposta


@login_required
def restaurar_backup_automatico(request, nome_arquivo):
    _garantir_colunas_equipamento()
    if request.method != 'POST':
        return JsonResponse({'erro': 'Método não permitido.'}, status=405)

    if not PADRAO_BACKUP_AUTO.match(nome_arquivo):
        return JsonResponse({'erro': 'Nome de arquivo inválido.'}, status=400)

    caminho = _pasta_backups_auto() / nome_arquivo
    if not caminho.exists():
        return JsonResponse({'erro': 'Arquivo não encontrado.'}, status=404)

    try:
        lista = json.loads(caminho.read_text(encoding='utf-8'))
        if not isinstance(lista, list):
            return JsonResponse({'erro': 'Formato de backup inválido.'}, status=400)

        for item in lista:
            status_item = item.get('status', 'disponivel')
            tipo_mov = _normalizar_movimentacao(item.get('tipo_movimentacao'), status_item)
            origem, destino, setor_combinado = _extrair_origem_destino(
                item.get('setor_origem', ''),
                item.get('setor_destino', ''),
                item.get('setor', ''),
            )
            Equipamento.objects.update_or_create(
                pat=str(item['pat']).strip()[:30],
                defaults={
                    'numero_serie': str(item.get('numero_serie', '')).strip()[:60],
                    'descricao': str(item['descricao']).strip()[:120],
                    'tipo_movimentacao': tipo_mov,
                    'setor_origem': origem,
                    'setor_destino': destino,
                    'setor': setor_combinado,
                    'chamado': str(item.get('chamado', '')).strip()[:50],
                    'obs': str(item.get('obs', '')).strip()[:255],
                    'status': status_item,
                    'cadastrado_por': request.user,
                },
            )

        return JsonResponse({
            'mensagem': f'{len(lista)} equipamentos restaurados do backup {nome_arquivo}!'
        })
    except Exception as erro:
        return JsonResponse({'erro': f'Falha ao restaurar: {str(erro)}'}, status=400)


# BLOCO 6: Relatórios em Excel e PDF com Filtros e Identidade Visual
STATUS_NOMES = {
    'estoque': 'Estoque',
    'disponivel': 'Disponível',
    'em_uso': 'Em uso',
    'manutencao': 'Manutenção',
}

MOVIMENTACAO_NOMES = {
    'entrada': 'Entrada',
    'saida': 'Saída',
}


def _texto_pdf(valor):
    texto = str(valor or '')
    substituicoes = [
        ('•', '-'),
        ('—', '-'),
        ('–', '-'),
        ('“', '"'),
        ('”', '"'),
        ('‘', "'"),
        ('’', "'"),
    ]
    for antigo, novo in substituicoes:
        texto = texto.replace(antigo, novo)
    return texto.encode('latin-1', errors='replace').decode('latin-1')


def _filtrar_equipamentos(request):
    _garantir_colunas_equipamento()
    busca = request.GET.get('busca', '').strip()
    status = request.GET.get('status', '').strip()
    movimentacao = request.GET.get('movimentacao', '').strip()

    qs = Equipamento.objects.select_related('cadastrado_por').all().order_by('-id')

    if status:
        qs = qs.filter(status=status)

    if movimentacao:
        qs = qs.filter(tipo_movimentacao=movimentacao)

    if busca:
        qs = qs.filter(
            Q(pat__icontains=busca) |
            Q(numero_serie__icontains=busca) |
            Q(descricao__icontains=busca) |
            Q(setor_origem__icontains=busca) |
            Q(setor_destino__icontains=busca) |
            Q(setor__icontains=busca) |
            Q(chamado__icontains=busca) |
            Q(obs__icontains=busca) |
            Q(cadastrado_por__username__icontains=busca)
        )

    return qs


class RelatorioPatrimonioPDF(FPDF):
    def __init__(self, data_emissao, total_registros, resumo_filtro):
        super().__init__(orientation='L', unit='mm', format='A4')
        self.data_emissao = data_emissao
        self.total_registros = total_registros
        self.resumo_filtro = _texto_pdf(resumo_filtro)

    def _desenhar_logo(self):
        self.set_fill_color(15, 23, 42)
        self.rect(10, 10, 78, 17, style='F')

        self.set_fill_color(59, 130, 246)
        self.rect(10, 10, 2.2, 17, style='F')

        self.set_fill_color(30, 58, 138)
        self.rect(17.6, 14.8, 7.8, 4.8, style='F')

        self.set_draw_color(96, 165, 250)
        self.set_line_width(0.55)
        self.line(19.7, 17.3, 21.0, 18.5)
        self.line(21.0, 18.5, 23.4, 16.0)

        self.set_draw_color(255, 255, 255)
        self.set_line_width(0.65)
        self.rect(16.5, 13.8, 10.0, 6.8, style='D')
        self.line(21.5, 20.6, 21.5, 22.6)
        self.line(19.0, 22.6, 24.0, 22.6)

        self.set_xy(30.5, 13.2)
        self.set_font('Helvetica', 'B', 7.5)
        self.set_text_color(148, 163, 184)
        self.cell(45, 3.5, 'CONTROLE DE')

        self.set_xy(30.5, 17.5)
        self.set_font('Helvetica', 'B', 11.5)
        self.set_text_color(255, 255, 255)
        self.cell(45, 5.0, 'PATRIMÔNIO')

    def header(self):
        self._desenhar_logo()

        self.set_xy(92, 11.2)
        self.set_font('Helvetica', 'B', 13)
        self.set_text_color(15, 23, 42)
        self.cell(195, 6, 'Relatório de Controle de Patrimônio', align='R')

        self.set_xy(92, 17.5)
        self.set_font('Helvetica', '', 8.5)
        self.set_text_color(71, 85, 105)
        self.cell(
            195,
            4.5,
            f'Emitido em: {self.data_emissao} (Horário do Acre)  |  Total: {self.total_registros} registro(s)',
            align='R',
        )

        self.set_xy(92, 22.2)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(100, 116, 139)
        self.cell(195, 4, self.resumo_filtro, align='R')

        self.set_draw_color(203, 213, 225)
        self.set_line_width(0.4)
        self.line(10, 30, 287, 30)

        self.set_text_color(15, 23, 42)
        self.set_y(33.5)

    def footer(self):
        self.set_y(-12)
        self.set_draw_color(226, 232, 240)
        self.set_line_width(0.3)
        self.line(10, self.get_y() - 1.5, 287, self.get_y() - 1.5)

        self.set_font('Helvetica', '', 8)
        self.set_text_color(100, 116, 139)
        self.cell(140, 5, 'Controle de Patrimônio - Documento gerado automaticamente pelo sistema', align='L')
        self.cell(137, 5, f'Página {self.page_no()} de {{nb}}', align='R')


@login_required
def exportar_excel(request):
    equipamentos = _filtrar_equipamentos(request)

    wb = Workbook()
    ws = wb.active
    ws.title = 'Patrimônio'

    data_emissao = datetime.now(ZoneInfo('America/Rio_Branco')).strftime('%d/%m/%Y %H:%M')
    ws.append([f'Relatório de Controle de Patrimônio - Emitido em {data_emissao}'])
    ws['A1'].font = Font(bold=True, size=12)
    ws.append([])

    cabecalhos = [
        'Movimentação',
        'PAT',
        'Nº de Série (S/N)',
        'Descrição',
        'Setor de Origem',
        'Setor de Destino',
        'Nº do Chamado',
        'Observações',
        'Status',
        'Cadastrado por',
    ]
    ws.append(cabecalhos)

    estilo_cabecalho = Font(bold=True, color='FFFFFF')
    fundo_cabecalho = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')

    for cell in ws[3]:
        cell.font = estilo_cabecalho
        cell.fill = fundo_cabecalho
        cell.alignment = Alignment(horizontal='left', vertical='center')

    for eq in equipamentos:
        origem, destino, _ = _extrair_origem_destino(eq.setor_origem, eq.setor_destino, eq.setor)
        ws.append([
            MOVIMENTACAO_NOMES.get(eq.tipo_movimentacao, 'Entrada'),
            eq.pat,
            eq.numero_serie or '-',
            eq.descricao,
            origem or '-',
            destino or '-',
            eq.chamado or '-',
            eq.obs or '-',
            STATUS_NOMES.get(eq.status, eq.status),
            eq.cadastrado_por.username if eq.cadastrado_por else '-',
        ])

    larguras = {
        'A': 15,
        'B': 15,
        'C': 22,
        'D': 30,
        'E': 26,
        'F': 26,
        'G': 16,
        'H': 32,
        'I': 15,
        'J': 18,
    }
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
    busca = request.GET.get('busca', '').strip()
    status = request.GET.get('status', '').strip()
    movimentacao = request.GET.get('movimentacao', '').strip()

    partes_filtro = []
    if movimentacao:
        partes_filtro.append(f"Movimentação: {MOVIMENTACAO_NOMES.get(movimentacao, movimentacao)}")
    if status:
        partes_filtro.append(f"Status: {STATUS_NOMES.get(status, status)}")
    if busca:
        partes_filtro.append(f'Busca: "{busca}"')
    resumo_filtro = 'Filtros aplicados: ' + ' | '.join(partes_filtro) if partes_filtro else 'Listagem geral de equipamentos'

    data_emissao = datetime.now(ZoneInfo('America/Rio_Branco')).strftime('%d/%m/%Y %H:%M')

    pdf = RelatorioPatrimonioPDF(
        data_emissao=data_emissao,
        total_registros=equipamentos.count(),
        resumo_filtro=resumo_filtro,
    )
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    pdf.set_font('Helvetica', '', 8)
    pdf.set_draw_color(203, 213, 225)

    opcoes_tabela = {
        'col_widths': (18, 22, 28, 46, 36, 36, 22, 43, 26),
        'text_align': ('CENTER', 'LEFT', 'LEFT', 'LEFT', 'LEFT', 'LEFT', 'LEFT', 'LEFT', 'CENTER'),
        'borders_layout': 'HORIZONTAL_LINES',
    }

    try:
        from fpdf.fonts import FontFace
        opcoes_tabela['headings_style'] = FontFace(
            emphasis='BOLD',
            color=(255, 255, 255),
            fill_color=(15, 23, 42),
        )
    except ImportError:
        pass

    with pdf.table(**opcoes_tabela) as tabela:
        linha_topo = tabela.row()
        for titulo in ['Tipo', 'PAT', 'S/N', 'Descrição', 'Origem', 'Destino', 'Chamado', 'Observações', 'Status']:
            linha_topo.cell(titulo)

        for eq in equipamentos:
            origem, destino, _ = _extrair_origem_destino(eq.setor_origem, eq.setor_destino, eq.setor)
            linha = tabela.row()
            linha.cell(_texto_pdf(MOVIMENTACAO_NOMES.get(eq.tipo_movimentacao, 'Entrada')))
            linha.cell(_texto_pdf(eq.pat))
            linha.cell(_texto_pdf(eq.numero_serie or '-'))
            linha.cell(_texto_pdf(eq.descricao))
            linha.cell(_texto_pdf(origem or '-'))
            linha.cell(_texto_pdf(destino or '-'))
            linha.cell(_texto_pdf(eq.chamado or '-'))
            linha.cell(_texto_pdf(eq.obs or '-'))
            linha.cell(_texto_pdf(STATUS_NOMES.get(eq.status, eq.status)))

    resposta = HttpResponse(bytes(pdf.output()), content_type='application/pdf')
    resposta['Content-Disposition'] = 'attachment; filename="relatorio_patrimonio.pdf"'
    return resposta