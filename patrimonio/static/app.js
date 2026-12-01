const API = '/api/equipamentos/';
        const CSRF = document.querySelector('[name=csrfmiddlewaretoken]').value;

        let idEmEdicao = null;

function prepararEdicao(id, pat, descricao, setor, chamado) {
            idEmEdicao = id;

            document.getElementById('pat').value = pat;
            document.getElementById('descricao').value = descricao;
            document.getElementById('setor').value = setor;
            document.getElementById('chamado').value = chamado || '';

            document.getElementById('titulo-form').innerText = 'Editando Equipamento';
            document.getElementById('btn-salvar').innerText = 'Salvar Alteração';
            document.getElementById('btn-cancelar').style.display = 'inline-block';

            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        function cancelarEdicao() {
            idEmEdicao = null;

            document.getElementById('pat').value = '';
            document.getElementById('descricao').value = '';
            document.getElementById('setor').value = '';
            document.getElementById('chamado').value = '';

            document.getElementById('titulo-form').innerText = 'Cadastro de Equipamento';
            document.getElementById('btn-salvar').innerText = 'Cadastrar';
            document.getElementById('btn-cancelar').style.display = 'none';
        }

        // READ (GET)
    async function carregar() {
        const resp = await fetch(API);
        const lista = await resp.json();

        const tbody = document.getElementById('tabela');
        tbody.innerHTML = '';

            let disp = 0;
            let uso = 0;
            let manut = 0;

            lista.forEach(item => {
                if (item.status === 'disponivel') disp++;
                else if (item.status === 'em_uso') uso++;
                else if (item.status === 'manutencao') manut++;

                tbody.innerHTML += `
                    <tr data-status="${item.status}">
                        <td>${item.pat}</td>
                        <td>${item.descricao}</td>
                        <td>${item.setor}</td>
                        <td>${item.chamado || '-'}</td>
                        <td>
                            <select onchange="mudarStatus(${item.id}, this.value)">
                                <option value="disponivel" ${item.status === 'disponivel' ? 'selected' : ''}>Disponível</option>
                                <option value="em_uso" ${item.status === 'em_uso' ? 'selected' : ''}>Em uso</option>
                                <option value="manutencao" ${item.status === 'manutencao' ? 'selected' : ''}>Manutenção</option>
                            </select>
                        </td>
                        <td>${item.cadastrado_por__username || '-'}</td>
                        <td>
                            <button onclick="apagar(${item.id}, '${item.pat}')">Excluir</button>
                            <button onclick="prepararEdicao(${item.id}, '${item.pat}', '${item.descricao}', '${item.setor}', '${item.chamado || ''}')">Editar</button>
                        </td>
                    </tr>
                `;
            });

            document.getElementById('qtd-total').innerText = lista.length;
            document.getElementById('qtd-disponivel').innerText = disp;
            document.getElementById('qtd-uso').innerText = uso;
            document.getElementById('qtd-manutencao').innerText = manut;

            filtrar();
            
        }

       // CREATE (POST) e UPDATE COMPLETO (PUT)
        async function salvar() {
           const dados = {
                pat: document.getElementById('pat').value,
                descricao: document.getElementById('descricao').value,
                setor: document.getElementById('setor').value,
                chamado: document.getElementById('chamado').value
            };

            const url = idEmEdicao === null ? API : API + idEmEdicao + '/';
            const metodo = idEmEdicao === null ? 'POST' : 'PUT';

            const resp = await fetch(url, {
                method: metodo,
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF
                },
                body: JSON.stringify(dados)
            });

            if (resp.ok) {
                cancelarEdicao();
                carregar();
            } else {
                const resultado = await resp.json();
                alert('Erro: ' + resultado.erro);
            }
        }

        // UPDATE (PUT)
        async function mudarStatus(id, novoStatus) {
            await fetch(API + id + '/', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF
                },
                body: JSON.stringify({ status: novoStatus })
            });
            carregar();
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
            carregar();
        }
        function filtrar() {
            const termo = document.getElementById('busca').value.toLowerCase();
            const statusEscolhido = document.getElementById('filtro-status').value;
            const linhas = document.querySelectorAll('#tabela tr');

            linhas.forEach(linha => {
                const texto = linha.innerText.toLowerCase();
                const statusLinha = linha.dataset.status;

                const bateTexto = texto.includes(termo);
                const bateStatus = statusEscolhido === '' || statusLinha === statusEscolhido;

                linha.style.display = (bateTexto && bateStatus) ? '' : 'none';
            });
        }
        carregar();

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
                carregar();
            } else {
                alert('Erro: ' + resultado.erro);
            }
        }
        function baixarRelatorio(formato) {
            const busca = document.getElementById('busca').value.trim();
            const status = document.getElementById('filtro-status').value;

            const params = new URLSearchParams();
            if (busca) params.append('busca', busca);
            if (status) params.append('status', status);

            const queryString = params.toString();
            const url = `/api/relatorios/${formato}/` + (queryString ? `?${queryString}` : '');

            window.location.href = url;
        }