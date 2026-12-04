# Manual de Emergência e Mapa da Arquitetura — Controle de Patrimônio

Guia rápido de consulta para manutenção, diagnóstico de falhas e entendimento completo de onde está cada configuração do sistema.

---

## 1. Visão Geral dos Ambientes (PROD vs DEV)

O sistema roda em **dois ambientes Docker completamente isolados** na mesma máquina (`RBCOGER-071247`):

| Característica | Produção (Oficial - Setor) | Desenvolvimento (Testes - Local) |
| :--- | :--- | :--- |
| **URL Local** | `http://localhost:8000` | `http://localhost:8001` |
| **URL na Rede** | `http://rbcoger-071247:8000` ou `http://172.19.24.7:8000` | Apenas local (`localhost:8001`) |
| **Identificação Visual** | Título limpo + Ícone monitor escuro | Prefixo `[DEV]` no título + Ícone `</>` laranja |
| **Arquivo Docker** | `docker-compose.prod.yml` | `docker-compose.dev.yml` |
| **Arquivo de Senhas/Vars** | `.env` (`DEBUG=False`) | `.env.dev` (`DEBUG=True`) |
| **Container Web** | `controle_patrimonio_prod` (Gunicorn) | `controle_patrimonio_dev` (Django `runserver`) |
| **Container Banco** | `controle_patrimonio_db` | `patrimonio_db_dev` |
| **Banco PostgreSQL** | `patrimonio_prod` (usuário: `patrimonio_user`) | `patrimonio_dev` (usuário: `patrimonio_dev_user`) |
| **Volume de Dados** | `pgdata_prod` (DADOS OFICIAIS) | `pgdata_dev` (Dados descartáveis de teste) |

**Credenciais padrão configuradas nos dois ambientes:**
* **Administrador:** `admin.gabriel` / `B@ndeir@2003`
* **Operador / Equipe:** `user01` / `user159753`

---

## 2. Mapa do Código: Onde Está Cada Informação e Para Que Serve

### A. Raiz do Projeto (Infraestrutura e Containers)
* **`docker-compose.prod.yml`**: Orquestra a produção (porta `8000`). Liga o banco `controle_patrimonio_db` ao servidor web `controle_patrimonio_prod` usando Gunicorn e monta o volume permanente `pgdata_prod`.
* **`docker-compose.dev.yml`**: Orquestra o ambiente de testes (porta `8001`) sob o projeto isolado `name: patrimonio_dev`. Mapeia a pasta local `.:/app` para que qualquer edição salva no VS Code atualize na hora sem precisar reconstruir a imagem.
* **`Dockerfile`**: Receita de construção da imagem Python 3.12 do sistema. Instala dependências do `requirements.txt`, coleta os arquivos estáticos (`collectstatic`) e prepara o ambiente Linux do container.
* **`.env` e `.env.dev`** *(ignorados pelo Git)*: Guardam senhas do PostgreSQL, `SECRET_KEY`, modo `DEBUG`, hosts permitidos (`ALLOWED_HOSTS`) e origens confiáveis para formulários (`CSRF_TRUSTED_ORIGINS`).
* **`.env.example`**: Modelo público das variáveis de ambiente (sem senhas reais) salvo no GitHub para referência futura.
* **`.gitignore`**: Impede que `.env`, `.env.dev`, `db.sqlite3` e pastas temporárias (`__pycache__`) vazem para o GitHub.
* **`requirements.txt`**: Lista das bibliotecas Python instaladas (Django, Gunicorn, Psycopg para PostgreSQL, WhiteNoise para arquivos estáticos).
* **`manage.py`**: Utilitário de linha de comando do Django para rodar migrações (`migrate`), criar usuários (`shell`) e tarefas administrativas.

### B. Pasta `core/` (Configuração Central do Django)
* **`core/settings.py`**: O cérebro das configurações. Lê as variáveis do `.env` / `.env.dev`, define a conexão com o PostgreSQL (`DATABASES`), configura o WhiteNoise para servir CSS/JS na produção, registra o app `patrimonio` e ativa os `context_processors`.
* **`core/urls.py`**: Porta de entrada das rotas URL. Direciona os endereços acessados no navegador (`/`, `/login/`, `/logout/`, `/admin/`, etc.) para as funções correspondentes em `patrimonio/views.py`.
* **`core/context_processors.py`**: Injeta automaticamente em todas as páginas HTML as variáveis `TITULO_PREFIXO` (`"[DEV] "` quando `DEBUG=True`) e `FAVICON_FILE` (`favicon-dev.svg` ou `favicon-prod.svg`).
* **`core/wsgi.py`**: Ponto de entrada usado pelo servidor **Gunicorn** no ambiente de produção (`8000`).

### C. Pasta `patrimonio/` (Regras de Negócio, Telas e Visual)
* **`patrimonio/models.py`**: Define a estrutura das tabelas do banco de dados (campos de cada equipamento: PAT, descrição, setor, número do chamado, status, usuário que cadastrou, datas). *Qualquer alteração aqui exige rodar `makemigrations` e `migrate`.*
* **`patrimonio/views.py`**: Contém toda a lógica do sistema: processamento do login, listagem e filtros da tabela, cadastro de novos equipamentos, alteração de status, geração de relatórios e importação/exportação de backups.
* **`patrimonio/admin.py`**: Registra os modelos na interface administrativa nativa do Django (`/admin/`).
* **`patrimonio/migrations/`**: Histórico de alterações estruturais do banco de dados (`0001_initial.py`, `0002_...`). Permite recriar as tabelas do zero em qualquer banco novo.
* **`patrimonio/templates/login.html`**: Tela de autenticação exibida antes de entrar no sistema.
* **`patrimonio/templates/index.html`**: Painel principal com os cards de resumo (Total, Disponíveis, Em uso, Em Manutenção), formulário de cadastro, abas (Patrimônio, Relatórios, Backup) e tabela de listagem.
* **`patrimonio/static/style.css`**: Toda a estilização visual, cores, layout dos cards, tabelas e responsividade.
* **`patrimonio/static/app.js`**: Comportamentos dinâmicos no navegador (troca de abas, filtros de busca em tempo real, modais/ações rápidas).
* **`patrimonio/static/favicon-prod.svg` e `favicon-dev.svg`**: Ícones vetoriais exibidos nas abas e na barra de favoritos do navegador para diferenciar produção e testes.

---

## 3. Fluxo de Execução (O Que Acontece Quando Alguém Acessa o Sistema)

1. **Inicialização do Docker:**
   * O Docker sobe primeiro o container do banco PostgreSQL (`controle_patrimonio_db` ou `patrimonio_db_dev`) e aguarda o `healthcheck` (`pg_isready`) confirmar que o banco está pronto.
   * Em seguida, sobe o container web: na **8000** inicia o **Gunicorn** (alta estabilidade para vários usuários simultâneos); na **8001** inicia o **`runserver`** (recarregamento automático ao editar código).
2. **Requisição HTTP (Navegador -> Sistema):**
   * O usuário acessa `http://rbcoger-071247:8000/`.
   * O Django valida em `core/settings.py` se o endereço está em `ALLOWED_HOSTS` (e em `CSRF_TRUSTED_ORIGINS` caso seja envio de formulário/login).
   * `core/urls.py` encaminha a rota para a função correspondente em `patrimonio/views.py`.
3. **Processamento e Resposta:**
   * `views.py` consulta ou grava os dados no PostgreSQL através das classes de `patrimonio/models.py`.
   * O Django renderiza `index.html` ou `login.html`, injeta o título e favicon via `core/context_processors.py`, anexa `style.css` e `app.js` (servidos pelo WhiteNoise) e devolve a página pronta ao navegador.

---

## 4. Guia de Emergência (Diagnóstico e Solução Rápida)

> **REGRA DE OURO:** **NUNCA** execute `docker compose -f docker-compose.prod.yml down -v` na produção. A flag `-v` apaga o volume `pgdata_prod` e destrói todos os equipamentos cadastrados.

### Emergência 1: O sistema caiu ou não abre (`ERR_CONNECTION_REFUSED`)
1. Verifique quais containers estão rodando:
   ```powershell
   docker ps -a
   ```
2. Suba novamente o ambiente que estiver parado (sem apagar dados):
   ```powershell
   # Para subir a Produção (8000):
   docker compose -f