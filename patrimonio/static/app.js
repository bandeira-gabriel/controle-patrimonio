const API = '/api/equipamentos/';
const CSRF = document.querySelector('[name=csrfmiddlewaretoken]').value;

let idEmEdicao = null;
let todosEquipamentos = [];
let paginaAtual = 1;
let itensPorPagina = 15;

function escJs(texto) {
    return String(texto || '').replace(/\\/g, '\\\\').replace(/'/g, "\\'");
}

function obterOrigemDestino(item) {
    let origem = (item.setor_origem || '').trim();
    let destino = (item.setor_destino || '').trim();
    const setor = (item.setor || '').trim();

    if (!origem && !destino && setor) {
        if (setor.includes(' > ')) {
            const partes = setor.split(' > ');
            origem = partes[0].trim();
            destino = partes.slice(1).join(' > ').trim();
        } else {
            destino = setor;
        }
    }

    return { origem, destino };
}

function obterTipoMovimentacao(item) {
    if (item.tipo_movimentacao === 'saida' || item.tipo_movimentacao === 'entrada') {
        return item.tipo_movimentacao;
    }
    return item.status === 'em_uso' ? 'saida' : 'entrada';
}

function aoMudarTipoMovimentacao() {
    const tipo = document.getElementById('tipo_movimentacao').value;
    const campoOrigem = document.getElementById('setor_origem');
    const campoDestino = document.getElementById('setor_destino');

    if (tipo === 'saida') {
        campoOrigem.placeholder = 'Ex: SETIC';
        campoDestino.placeholder = 'Ex: Vara Cível / Fórum';
    } else {
        campoOrigem.placeholder = 'Ex: Fórum Eleitoral';
        campoDestino.placeholder = 'Ex: SETIC';
    }
}

function configurarNavegacaoLeitor() {
    // Fluxo da pistola leitora de código de barras e teclado:
    // PAT (bipe/Enter) -> S/N (bipe/Enter) -> Descrição -> Origem -> Destino -> Chamado -> Obs -> Salva e volta ao PAT
    const sequencia = [
        { id: 'pat', proximo: 'numero_serie', exigirPreenchido: true },
        { id: 'numero_serie', proximo: 'descricao', exigirPreenchido: false },
        { id: 'descricao', proximo: 'setor_origem', exigirPreenchido: true },
        { id: 'setor_origem', proximo: 'setor_destino', exigirPreenchido: false },
        { id: 'setor_destino', proximo: 'chamado', exigirPreenchido: true },
        { id: 'chamado', proximo: 'obs', exigirPreenchido: false },
        { id: 'obs', proximo: null, exigirPreenchido: false }
    ];

    sequencia.forEach(passo => {
        const el = document.getElementById(passo.id);
        if (!el) return;

        el.addEventListener('keydown', function (e) {
            // Ctrl + Enter salva de qualquer campo imediatamente
            if (e.key === 'Enter' && e.ctrlKey) {
                e.preventDefault();
                salvar();
                return;
            }

            if (e.key === 'Enter') {
                e.preventDefault();
                if (passo.exigirPreenchido && el.value.trim() === '') {
                    el.focus();
                    return;
                }

                if (passo.proximo) {
                    const proxEl = document.getElementById(passo.proximo);
                    if (proxEl) {
                        proxEl.focus();
                        if (typeof proxEl.select === 'function') {
                            proxEl.select();
                        }
                    }
                } else {
                    salvar();
                }
            }
        });
    });
}

function prepararEdicao(id) {
    const item = todosEquipamentos.find(eq => eq.id === id);
    if (!item) return;

    idEmEdicao = id;
    const { origem, destino } = obterOrigemDestino(item);

    document.getElementById('pat').value = item.pat || '';
    document.getElementById('numero_serie').value = item.numero_serie || '';
    document.getElementById('descricao').value = item.descricao || '';
    document.getElementById('tipo_movimentacao').value = obterTipoMovimentacao(item);
    document.getElementById('setor_origem').value = origem;
    document.getElementById('setor_destino').value = destino;
    document.getElementById('chamado').value = item.chamado || '';
    document.getElementById('obs').value = item.obs || '';

    const grupoCadastrado = document.getElementById('grupo-cadastrado-por');
    const campoCadastrado = document.getElementById('cadastrado_por_info');
    if (grupoCadastrado && campoCadastrado) {
        campoCadastrado.value = item.cadastrado_por__username || 'Não identificado';
        grupoCadastrado.style.display = 'flex';
    }

    document.getElementById('titulo-form').innerText = 'Editando Equipamento';
    document.getElementById('btn-salvar').innerText = 'Salvar Alteração';
    document.getElementById('btn-cancelar').style.display = 'inline-block';

    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function cancelarEdicao(focarPat = false) {
    idEmEdicao = null;

    document.getElementById('pat').value = '';
    document.getElementById('numero_serie').value = '';
    document.getElementById('descricao').value = '';
    document.getElementById('tipo_movimentacao').value = 'entrada';
    document.getElementById('setor_origem').value = '';
    document.getElementById('setor_destino').value = '';
    document.getElementById('chamado').value = '';
    document.getElementById('obs').value = '';
    aoMudarTipoMovimentacao();

    const grupoCadastrado = document.getElementById('grupo-cadastrado-por');
    const campoCadastrado = document.getElementById('cadastrado_por_info');
    if (grupoCadastrado && campoCadastrado) {
        campoCadastrado.value = '';
        grupoCadastrado.style.display = 'none';
    }

    document.getElementById('titulo-form').innerText = 'Cadastro de Equipamento';
    document.getElementById('btn-salvar').innerText = 'Cadastrar';
    document.getElementById('btn-cancelar').style.display = 'none';

    if (focarPat) {
        const patInput = document.getElementById('pat');
        if (patInput) patInput.focus();
    }
}

// READ (GET)
async function carregar(resetarPagina = false) {
    const resp = await fetch(API);
    todosEquipamentos = await resp.json();

    let disp = 0;
    let uso = 0;
    let manut = 0;

    todosEquipamentos.forEach(item => {
        if (item.status === 'disponivel') disp++;
        else if (item.status === 'em_uso') uso++;
        else if (item.status === 'manutencao') manut++;
    });

    document.getElementById('qtd-total').innerText = todosEquipamentos.length;
    document.getElementById('qtd-disponivel').innerText = disp;
    document.getElementById('qtd-uso').innerText = uso;
    document.getElementById('qtd-manutencao').innerText = manut;

    if (resetarPagina) {
        paginaAtual = 1;
    }

    renderizarTabela();
}

function filtrar() {
    paginaAtual = 1;
    renderizarTabela();
}

function mudarTamanhoPagina() {
    const seletor = document.getElementById('itens-por-pagina');
    itensPorPagina = parseInt(seletor.value, 10) || 15;
    paginaAtual = 1;
    renderizarTabela();
}

function irParaPagina(pagina, rolarParaTabela = false) {
    paginaAtual = pagina;
    renderizarTabela();

    if (rolarParaTabela) {
        const card = document.getElementById('card-lista-banco');
        if (card) {
            card.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }
}

function renderizarTabela() {
    const termo = document.getElementById('busca').value.toLowerCase().trim();
    const statusEscolhido = document.getElementById('filtro-status').value;
    const movEscolhida = document.getElementById('filtro-movimentacao').value;
    const tbody = document.getElementById('tabela');

    const filtrados = todosEquipamentos.filter(item => {
        const bateStatus = statusEscolhido === '' || item.status === statusEscolhido;
        if (!bateStatus) return false;

        const tipoItem = obterTipoMovimentacao(item);
        const bateMov = movEscolhida === '' || tipoItem === movEscolhida;
        if (!bateMov) return false;

        if (termo === '') return true;

        const { origem, destino } = obterOrigemDestino(item);
        const textoItem = [
            tipoItem === 'saida' ? 'saída saida' : 'entrada',
            item.pat,
            item.numero_serie,
            item.descricao,
            origem,
            destino,
            item.chamado,
            item.obs
        ].join(' ').toLowerCase();

        return textoItem.includes(termo);
    });

    const totalFiltrados = filtrados.length;
    const totalPaginas = Math.max(1, Math.ceil(totalFiltrados / itensPorPagina));

    if (paginaAtual > totalPaginas) paginaAtual = totalPaginas;
    if (paginaAtual < 1) paginaAtual = 1;

    const inicio = (paginaAtual - 1) * itensPorPagina;
    const fim = inicio + itensPorPagina;
    const itensPagina = filtrados.slice(inicio, fim);

    tbody.innerHTML = '';

    if (itensPagina.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; padding: 20px; opacity: 0.75;">Nenhum equipamento encontrado para o filtro selecionado.</td></tr>';
        renderizarPaginacao(0, 1, 0, 0);
        return;
    }

    itensPagina.forEach(item => {
        const { origem, destino } = obterOrigemDestino(item);
        const tipoMov = obterTipoMovimentacao(item);
        const badgeMov = tipoMov === 'saida'
            ? '<span class="badge-mov badge-saida">Saída</span>'
            : '<span class="badge-mov badge-entrada">Entrada</span>';

        tbody.innerHTML += `
            <tr data-status="${item.status}">
                <td>${badgeMov}</td>
                <td>${item.pat}</td>
                <td>${item.numero_serie || '-'}</td>
                <td>${item.descricao}</td>
                <td>${origem || '-'}</td>
                <td>${destino || '-'}</td>
                <td>${item.chamado || '-'}</td>
                <td>${item.obs || '-'}</td>
                <td class="col-status">
                    <select class="status-select" onchange="mudarStatus(${item.id}, this.value)">
                        <option value="disponivel" ${item.status === 'disponivel' ? 'selected' : ''}>Disponível</option>
                        <option value="em_uso" ${item.status === 'em_uso' ? 'selected' : ''}>Em uso</option>
                        <option value="manutencao" ${item.status === 'manutencao' ? 'selected' : ''}>Manutenção</option>
                    </select>
                </td>
                <td class="acoes-cell">
                    <button type="button" class="btn-acao btn-editar" onclick="prepararEdicao(${item.id})">Editar</button>
                    <button type="button" class="btn-acao btn-excluir" onclick="apagar(${item.id}, '${escJs(item.pat)}')">Excluir</button>
                </td>
            </tr>
        `;
    });

    renderizarPaginacao(totalFiltrados, totalPaginas, inicio + 1, Math.min(fim, totalFiltrados));
}

function gerarSequenciaPaginas(atual, total) {
    if (total <= 7) {
        return Array.from({ length: total }, (_, i) => i + 1);
    }

    const paginas = [1];
    if (atual > 3) paginas.push('...');

    const inicio = Math.max(2, atual - 1);
    const fim = Math.min(total - 1, atual + 1);
    for (let p = inicio; p <= fim; p++) {
        paginas.push(p);
    }

    if (atual < total - 2) paginas.push('...');
    paginas.push(total);
    return paginas;
}

function renderizarPaginacao(totalFiltrados, totalPaginas, inicioExibido, fimExibido) {
    const container = document.getElementById('paginacao');
    if (!container) return;

    if (totalFiltrados === 0) {
        container.innerHTML = '<span class="pagination-info">0 equipamentos encontrados</span>';
        return;
    }

    const sequencia = gerarSequenciaPaginas(paginaAtual, totalPaginas);
    let botoesHtml = `
        <button type="button" class="page-btn" ${paginaAtual === 1 ? 'disabled' : ''} onclick="irParaPagina(${paginaAtual - 1}, true)">
            &laquo; Anterior
        </button>
    `;

    sequencia.forEach(p => {
        if (p === '...') {
            botoesHtml += '<span class="page-ellipsis">...</span>';
        } else {
            botoesHtml += `
                <button type="button" class="page-btn ${p === paginaAtual ? 'active' : ''}" onclick="irParaPagina(${p}, true)">
                    ${p}
                </button>
            `;
        }
    });

    botoesHtml += `
        <button type="button" class="page-btn" ${paginaAtual === totalPaginas ? 'disabled' : ''} onclick="irParaPagina(${paginaAtual + 1}, true)">
            Próxima &raquo;
        </button>
    `;

    container.innerHTML = `
        <span class="pagination-info">
            Mostrando <strong>${inicioExibido}</strong>&ndash;<strong>${fimExibido}</strong> de <strong>${totalFiltrados}</strong> equipamento(s)
        </span>
        <div class="pagination-controls">
            ${botoesHtml}
        </div>
    `;
}

// CREATE (POST) e UPDATE COMPLETO (PUT)
async function salvar() {
    const tipoMov = document.getElementById('tipo_movimentacao').value;
    const dados = {
        pat: document.getElementById('pat').value,
        numero_serie: document.getElementById('numero_serie').value,
        descricao: document.getElementById('descricao').value,
        tipo_movimentacao: tipoMov,
        setor_origem: document.getElementById('setor_origem').value,
        setor_destino: document.getElementById('setor_destino').value,
        chamado: document.getElementById('chamado').value,
        obs: document.getElementById('obs').value
    };

    const eraNovoCadastro = idEmEdicao === null;
    if (eraNovoCadastro) {
        dados.status = tipoMov === 'saida' ? 'em_uso' : 'disponivel';
    }

    const url = eraNovoCadastro ? API : API + idEmEdicao + '/';
    const metodo = eraNovoCadastro ? 'POST' : 'PUT';

    const resp = await fetch(url, {
        method: metodo,
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': CSRF
        },
        body: JSON.stringify(dados)
    });

    if (resp.ok) {
        cancelarEdicao(true);
        carregar(eraNovoCadastro);
    } else {
        const resultado = await resp.json();
        alert('Erro: ' + resultado.erro);
    }
}

// UPDATE (PUT)
async function mudarStatus(id, novoStatus) {
    await fetch(API + id + '/', {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': CSRF
        },
        body: JSON.stringify({ status: novoStatus })
    });
    carregar(false);
}

// DELETE (DELETE) com confirmação
async function apagar(id, pat) {
    if (!confirm(`Tem certeza que deseja excluir o equipamento PAT ${pat}?`)) {
        return;
    }

    await fetch(API + id + '/', {
        method: 'DELETE',
        headers: {
            'X-CSRFToken': CSRF
        }
    });
    carregar(false);
}

configurarNavegacaoLeitor();
carregar(true).then(() => {
    const patInput = document.getElementById('pat');
    if (patInput) patInput.focus();
});

async function restaurarBackup() {
    const input = document.getElementById('input-backup');
    const arquivo = input.files[0];

    if (!arquivo) return;

    if (!confirm(`Deseja restaurar os dados do arquivo "${arquivo.name}"? Registros com o mesmo PAT serão atualizados.`)) {
        input.value = '';
        return;
    }

    const formData = new FormData();
    formData.append('arquivo', arquivo);

    const resp = await fetch('/api/backup/importar/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': CSRF
        },
        body: formData
    });

    const resultado = await resp.json();
    input.value = '';

    if (resp.ok) {
        alert(resultado.mensagem);
        carregar(true);
    } else {
        alert('Erro: ' + resultado.erro);
    }
}

function baixarRelatorio(formato) {
    const busca = document.getElementById('busca').value.trim();
    const status = document.getElementById('filtro-status').value;
    const movimentacao = document.getElementById('filtro-movimentacao').value;

    const params = new URLSearchParams();
    if (busca) params.append('busca', busca);
    if (status) params.append('status', status);
    if (movimentacao) params.append('movimentacao', movimentacao);

    const queryString = params.toString();
    const url = `/api/relatorios/${formato}/` + (queryString ? `?${queryString}` : '');

    window.location.href = url;
}

async function carregarBackupsAutomaticos() {
    const tbody = document.getElementById('tabela-backups-auto');
    const infoUltimo = document.getElementById('info-ultimo-backup');
    if (!tbody) return;

    const resp = await fetch('/api/backup/automaticos/');
    if (!resp.ok) return;
    const dados = await resp.json();

    infoUltimo.innerText = dados.ultimo_backup;
    tbody.innerHTML = '';

    if (dados.arquivos.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5">Nenhum backup automático gerado ainda. Clique em "Gerar Cópia Automática Agora" ou aguarde às 15h00.</td></tr>';
        return;
    }

    dados.arquivos.forEach(arq => {
        tbody.innerHTML += `
            <tr>
                <td>${arq.data_hora}</td>
                <td><code>${arq.nome}</code></td>
                <td>${arq.total_itens} equipamento(s)</td>
                <td>${arq.tamanho_kb} KB</td>
                <td class="acoes-cell">
                    <a href="/api/backup/automaticos/baixar/${arq.nome}/" class="btn-acao btn-baixar">Baixar</a>
                    <button type="button" class="btn-acao btn-restaurar" onclick="restaurarBackupAuto('${arq.nome}')">Restaurar</button>
                </td>
            </tr>
        `;
    });
}

async function executarBackupAutoAgora() {
    const resp = await fetch('/api/backup/automaticos/executar/', {
        method: 'POST',
        headers: { 'X-CSRFToken': CSRF }
    });
    const resultado = await resp.json();
    if (resp.ok) {
        alert(resultado.mensagem);
        carregarBackupsAutomaticos();
    } else {
        alert('Erro: ' + (resultado.erro || 'Falha ao gerar backup.'));
    }
}

async function restaurarBackupAuto(nomeArquivo) {
    if (!confirm(`Deseja restaurar os equipamentos salvos em "${nomeArquivo}"?`)) {
        return;
    }
    const resp = await fetch(`/api/backup/automaticos/restaurar/${nomeArquivo}/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': CSRF }
    });
    const resultado = await resp.json();
    if (resp.ok) {
        alert(resultado.mensagem);
        carregar(true);
    } else {
        alert('Erro: ' + resultado.erro);
    }
}

carregarBackupsAutomaticos();