# Manual de Emergência — Controle de Patrimônio

Este guia reúne os procedimentos rápidos para diagnóstico, reinicialização e restauração de dados do sistema **Controle de Patrimônio** em produção (`http://rbcoger-071247:8000/`).

> **Aviso Crítico:** Nunca execute `docker compose down -v` no ambiente de produção. O parâmetro `-v` remove o volume `pgdata_prod` e apaga todos os registros do banco de dados PostgreSQL.

---

## 1. Diagnóstico Rápido

Abra o terminal (PowerShell) na pasta oficial `controle-patrimonio` e verifique se os 3 containers de produção estão ativos (`Up`):

```powershell
docker ps -a
```

Containers esperados em execução:
- `controle_patrimonio_db` (status `healthy`)
- `controle_patrimonio_prod` (porta `0.0.0.0:8000->8000/tcp`)
- `patrimonio_backup_prod` (agendador diário das 15h00)

### Verificar logs de erro
Se o site apresentar erro `500` ou não carregar:
```powershell
docker logs --tail 50 controle_patrimonio_prod
```

Se o backup automático das 15h00 não tiver sido gerado:
```powershell
docker logs --tail 50 patrimonio_backup_prod
```

---

## 2. Reiniciar o Sistema sem Perder Dados

Caso algum container tenha parado após reinicialização do Windows ou queda de energia:

```powershell
docker compose -f docker-compose.prod.yml up -d
```

Se houver atualização recente de código ou alteração de estrutura de banco:

```powershell
docker compose -f docker-compose.prod.yml up --build -d
docker exec controle_patrimonio_prod python manage.py migrate
```

---

## 3. Gerar Backup Manualmente via Terminal

Para forçar a criação imediata de um arquivo `.json` na pasta `backups_automaticos/` sem precisar acessar o navegador:

```powershell
docker exec controle_patrimonio_prod python manage.py backup_automatico
```

Os arquivos ficam salvos localmente no computador em:
`controle-patrimonio\backups_automaticos\backup_auto_AAAA-MM-DD_HH-MM-SS.json`

---

## 4. Restaurar Dados em Caso de Falha ou Perda do Banco

### Cenário A: O site está abrindo, mas registros foram apagados ou alterados por engano
1. Acesse `http://rbcoger-071247:8000/` e faça login.
2. Abra a aba **Backup**.
3. Na tabela **Backups Automáticos (Diários às 15h00)**, localize a cópia mais recente antes do incidente e clique em **Restaurar**.
4. Caso prefira restaurar a partir de um arquivo externo, clique em **Selecionar Arquivo (.json ou .csv)** na seção superior e escolha um backup `.json` ou a planilha `movimentacoes.csv` exportada do SONDA.

### Cenário B: O banco de dados foi recriado do zero (banco vazio)
1. Suba os containers e crie as tabelas do banco:
   ```powershell
   docker compose -f docker-compose.prod.yml up -d
   docker exec controle_patrimonio_prod python manage.py migrate
   ```
2. Crie um usuário administrador para acessar o painel:
   ```powershell
   docker exec -it controle_patrimonio_prod python manage.py createsuperuser
   ```
3. Acesse `http://rbcoger-071247:8000/`, entre com o usuário criado, abra a aba **Backup** e restaure a cópia mais recente disponível em `backups_automaticos/`.

---

## 5. Redefinir Senha de Usuário Bloqueado

Caso algum administrador esqueça a senha de acesso:

```powershell
docker exec -it controle_patrimonio_prod python manage.py changepassword admin.gabriel
```

Ou para criar um novo usuário com permissão total:

```powershell
docker exec -it controle_patrimonio_prod python manage.py createsuperuser
```

---

## 6. Conflito de Porta (`8000` já em uso)

Se o Docker acusar que a porta `8000` está ocupada por outro processo:

```powershell
netstat -ano | findstr :8000
```

Encerre o processo antigo pelo PID informado (substitua `<PID>` pelo número exibido) e suba novamente a produção:

```powershell
taskkill /PID <PID> /F
docker compose -f docker-compose.prod.yml up -d
```