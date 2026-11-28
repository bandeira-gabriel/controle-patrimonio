const API = '/api/equipamentos/';
        const CSRF = document.querySelector('[name=csrfmiddlewaretoken]').value;

        // READ (GET)
        async function carregar() {
            const resp = await fetch(API);
            const lista = await resp.json();
            const tbody = document.getElementById('tabela');
            tbody.innerHTML = '';

            lista.forEach(item => {
                tbody.innerHTML += `
                    <tr>
                        <td>${item.pat}</td>
                        <td>${item.descricao}</td>
                        <td>${item.setor}</td>
                        <td>
                            <select onchange="mudarStatus(${item.id}, this.value)">
                                <option value="disponivel" ${item.status === 'disponivel' ? 'selected' : ''}>Disponível</option>
                                <option value="em_uso" ${item.status === 'em_uso' ? 'selected' : ''}>Em uso</option>
                                <option value="manutencao" ${item.status === 'manutencao' ? 'selected' : ''}>Manutenção</option>
                            </select>
                        </td>
                        <td>${item.cadastrado_por__username || '-'}</td>
                        <td>
                            <button onclick="apagar(${item.id})">Excluir</button>
                        </td>
                    </tr>
                `;
            });
        }

        // CREATE (POST)
        async function criar() {
            const dados = {
                pat: document.getElementById('pat').value,
                descricao: document.getElementById('descricao').value,
                setor: document.getElementById('setor').value
            };
            const resp = await fetch(API, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json',
                    'X-CSRFToken': CSRF
                 },
                body: JSON.stringify(dados)
            });
            const resultado = await resp.json();
            if (!resp.ok) alert('Erro: ' + resultado.erro);
            carregar();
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

        // DELETE (DELETE)
        async function apagar(id) {
            await fetch(API + id + '/', { method: 'DELETE',
                headers: {
                    'X-CSRFToken': CSRF
    }
             });
            carregar();
        }
        function filtrar() {
            const termo = document.getElementById('busca').value.toLowerCase();
            const linhas = document.querySelectorAll('#tabela tr');

            linhas.forEach(linha => {
            const texto = linha.innerText.toLowerCase();
            linha.style.display = texto.includes(termo) ? '' : 'none';
        });
    }
        carregar();