# Controle de Patrimônio

Sistema web desenvolvido em Django e PostgreSQL, containerizado com Docker, para controle de inventário, movimentações, relatórios gerenciais e cópias de segurança automatizadas de equipamentos de TI.

## Funcionalidades

- **Gestão de Equipamentos (CRUD):** Cadastro, edição, exclusão e alteração rápida de status (`Disponível`, `Em uso` e `Manutenção`) com registro do usuário responsável.
- **Identificação Completa:** Controle por número de patrimônio (`PAT` único), `Número de Série (S/N)` opcional, descrição, setor/movimentação e número de chamado.
- **Busca e Filtros:** Pesquisa instantânea por PAT, S/N, descrição, setor, chamado ou usuário, combinada com filtro por status.
- **Relatórios Gerenciais:** Exportação filtrada em **Excel (`.xlsx`)** e **PDF (`.pdf`)** com identidade visual institucional, resumo de filtros aplicados e paginação automática.
- **Backup e Restauração Manual:** Exportação completa da base em `.json` e importação inteligente com suporte a:
  - Backups `.json` gerados pelo próprio sistema;
  - Backups `.json` no formato legado (`{"movs": [...]}`);
  - Planilhas `.csv` exportadas diretamente do sistema SONDA (`movimentacoes.csv`), consolidando automaticamente a última movimentação válida de cada equipamento.
- **Backup Automático Diário:** Geração automática de cópia `.json` todos os dias às **15h00 (America/Rio_Branco)** na pasta `backups_automaticos/`, com retenção dos últimos 30 arquivos e painel visual para download ou restauração com um clique.

## Arquitetura de Containers

Tanto o ambiente de **Produção** (`docker-compose.prod.yml`) quanto o de **Desenvolvimento** (`docker-compose.dev.yml`) operam com três serviços:

| Serviço | Container (Prod) | Container (Dev) | Função |
| :--- | :--- | :--- | :--- |
| `db` | `controle_patrimonio_db` | `patrimonio_db_dev` | Banco de dados PostgreSQL 16 (`pgdata_prod` / `pgdata_dev`) |
| `web` | `controle_patrimonio_prod` | `controle_patrimonio_dev` | Aplicação Django (Gunicorn na porta `8000` em prod / `runserver` na porta `8001` em dev) |
| `backup_scheduler` | `patrimonio_backup_prod` | `patrimonio_backup_dev` | Agendador contínuo que executa `backup_automatico` diariamente às 15h00 |

## Como Executar

### Ambiente de Produção (Porta `8000`)

1. Certifique-se de que o arquivo `.env` esteja configurado na raiz do projeto.
2. Suba os containers:
   ```powershell
   docker compose -f docker-compose.prod.yml up --build -d
   ```
3. Aplique as migrações do banco de dados:
   ```powershell
   docker exec controle_patrimonio_prod python manage.py migrate
   ```
4. Acesse pelo navegador: `http://rbcoger-071247:8000/` (ou `http://localhost:8000/`).

### Ambiente de Desenvolvimento (Porta `8001`)

1. Certifique-se de que o arquivo `.env.dev` esteja configurado na raiz do projeto.
2. Suba os containers de teste:
   ```powershell
   docker compose -f docker-compose.dev.yml up --build -d
   ```
3. Aplique as migrações:
   ```powershell
   docker exec controle_patrimonio_dev python manage.py migrate
   ```
4. Acesse pelo navegador: `http://localhost:8001/`.

## Estrutura do Projeto

```text
controle-patrimonio/
├── core/                         # Configurações globais do Django e rotas (urls.py)
├── patrimonio/                   # Aplicação principal
│   ├── management/commands/      # Comandos backup_automatico e rodar_agendador_backup
│   ├── migrations/               # Histórico de alterações do banco de dados
│   ├── static/                   # JavaScript (app.js), CSS (style.css) e favicons
│   ├── templates/                # Páginas HTML (index.html e login.html)
│   ├── models.py                 # Modelo Equipamento (pat, numero_serie, descricao, setor, chamado, status)
│   └── views.py                  # APIs REST, importador JSON/CSV, relatórios Excel/PDF e backups
├── backups_automaticos/          # Cópias diárias em JSON (ignorada pelo Git)
├── docker-compose.prod.yml       # Orquestração de produção (porta 8000)
├── docker-compose.dev.yml        # Orquestração de desenvolvimento (porta 8001)
├── Dockerfile                    # Imagem Python + dependências do projeto
├── MANUAL_EMERGENCIA.md          # Procedimentos de contingência e restauração
└── requirements.txt              # Dependências Python
```