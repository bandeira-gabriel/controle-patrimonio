# Sistema de Controle de Patrimônio

Aplicação web desenvolvida em Python e Django para gerenciamento de inventário e equipamentos, com controle de acesso por usuário, filtros dinâmicos, geração de relatórios gerenciais e rotina de backup.

## Funcionalidades

- **Gestão de Patrimônio (CRUD):** Cadastro, edição, listagem e exclusão de equipamentos com controle de número de patrimônio (PAT), descrição, setor, número de chamado, status e registro do usuário responsável.
- **Autenticação e Controle de Acesso:** Login obrigatório para operação do sistema e gerenciamento de contas de operadores via painel administrativo do Django.
- **Busca e Filtros Dinâmicos:** Filtragem instantânea por código, descrição, setor ou status do equipamento.
- **Relatórios Gerenciais:** Exportação dos registros (respeitando os filtros aplicados na tela) para planilhas **Excel (`.xlsx`)** e documentos **PDF (`.pdf`)**.
- **Backup e Restauração:** Exportação e importação completa da base de dados em formato **JSON** diretamente pela interface.
- **Containerização:** Ambiente isolado pronto para execução via Docker e Docker Compose com volume persistente para o banco de dados.

## Tecnologias Utilizadas

- **Back-end:** Python 3.12, Django
- **Banco de Dados:** SQLite
- **Front-end:** HTML5, CSS3, JavaScript
- **Geração de Documentos:** OpenPyXL (Excel) e FPDF2 (PDF)
- **Infraestrutura:** Docker e Docker Compose

## Estrutura do Projeto

```text
├── core/               # Configurações principais, URLs e WSGI do Django
├── patrimonio/         # Aplicação principal (models, views, templates, static e relatórios)
├── Dockerfile          # Instruções de construção da imagem Python
├── docker-compose.yml  # Orquestração do serviço web e volume persistente
├── requirements.txt    # Dependências do projeto
└── manage.py           # Utilitário de linha de comando do Django
```

## Como Executar o Projeto

### Opção 1: Via Docker (Recomendado)

1. Clone o repositório e acesse a pasta do projeto:
   ```bash
   git clone [https://github.com/seu-usuario/nome-do-repo.git](https://github.com/seu-usuario/nome-do-repo.git)
   ```
2. Construa a imagem e inicie o container em segundo plano:
   ```bash
   docker compose up --build -d
   ```
3. Crie o usuário administrador dentro do container:
   ```bash
   docker exec -it controle_patrimonio python manage.py createsuperuser
   ```
4. Acesse `http://127.0.0.1:8000/` no navegador.

### Opção 2: Ambiente Local (Python)

1. Crie e ative um ambiente virtual:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Aplique as migrações, crie o superusuário e inicie o servidor:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```