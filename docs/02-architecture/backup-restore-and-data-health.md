# Backup, restauração, export e saúde dos dados

## Escopo

`modules/storage/backup.py` cria arquivos ZIP portáteis com manifesto e checksum. `modules/storage/health.py` executa verificações somente leitura. As mesmas capacidades são expostas por CLI e pela API local, com proteções adicionais no fluxo HTTP.

## Backup e export

Comandos:

```bash
python scripts/backup_data.py
python scripts/backup_data.py --export
python scripts/backup_data.py --data-dir data --output caminho/arquivo.zip
```

Sem `--output`, os nomes são:

```text
data/backups/sotuhire-data-backup-YYYYMMDD-HHMMSS.zip
data/backups/sotuhire-data-export-YYYYMMDD.zip
```

Backup e export usam o mesmo formato. O campo `kind` e o nome distinguem a finalidade.

### Manifesto

Cada ZIP inclui `manifest.json` com:

```text
format_version
kind
app_version
schema_version
max_supported_schema_version
created_at
files[]: path, size, sha256
excluded_categories
excluded_files
```

O banco SQLite é copiado pela API de backup do próprio SQLite antes de entrar no ZIP. Isso evita copiar um arquivo em estado intermediário enquanto WAL/transações estão ativos.

`schema_version` vem do histórico do banco copiado; vale `0` quando não existe banco. `max_supported_schema_version` registra a versão máxima entendida pelo aplicativo que gerou o arquivo.

### Arquivos elegíveis

Extensões aceitas:

```text
.json .jsonl .db .sqlite .sqlite3 .toml .yaml .yml
```

Diretórios/categorias excluídos incluem:

```text
secrets, secret, security, credentials, tokens, cookies
scraping-cache, backups, __pycache__
```

Também são excluídos:

- nomes contendo `api-key`, `apikey`, `credential`, `secret`, `token` ou `cookie`;
- arquivos ocultos e nomes com `.local.`;
- arquivos `.env` e de configuração escritos à mão com uma linha de credencial;
- arquivos fora da lista de extensões permitidas.

Nos arquivos de dados, só a chave é trocada por `[REDACTED]`, e a cópia diz em quais
(`redacted_files` no manifesto). Tudo o que fica de fora também é listado.

`chrome.storage`, IndexedDB e storage de terceiros não ficam no diretório de dados e não são coletados.

### Limite importante

O filtro não altera bancos SQLite: o banco entra inteiro, e a cópia avisa quando um texto salvo nele parece ter uma chave. Por isso o schema e os serviços não devem persistir chaves. `AiRunStore` rejeita metadados com aparência de segredo, mas essa defesa não substitui a regra de nunca gravar credenciais em entidades genéricas.

## Restauração por CLI

Validação sem alterar dados:

```bash
python scripts/restore_data.py data/backups/sotuhire-data-backup-YYYYMMDD-HHMMSS.zip
```

Aplicação explícita:

```bash
python scripts/restore_data.py data/backups/sotuhire-data-backup-YYYYMMDD-HHMMSS.zip --apply
```

Antes de aplicar, o restore verifica:

1. existência e validade do `manifest.json`;
2. compatibilidade: o schema do arquivo não pode ser mais novo que o suportado;
3. caminhos relativos sem `..` ou raiz absoluta;
4. categoria/extensão permitida;
5. presença de cada arquivo declarado;
6. SHA-256 de cada conteúdo.

No modo padrão, retorna apenas `files_validated`; `files_restored` permanece zero. Com `--apply`, cria backup preventivo quando o destino já contém dados, extrai os arquivos em `<data-dir>/.restore` e só depois substitui cada um.

Ou entram todos os arquivos, ou nenhum: se um falhar, os anteriores voltam. A mensagem de erro diz se tudo voltou e o nome da cópia feita antes (`pre_restore_backup`).

### Se o programa for encerrado no meio

Antes da primeira troca, `<data-dir>/.restore` guarda uma cópia de cada arquivo que vai mudar e um
`journal.json` com os nomes deles (nunca conteúdo nem chaves). Apagar esse arquivo é o último passo:
enquanto ele existe, a restauração não terminou.

No próximo acesso, a API, a ponte da extensão, o backup e a restauração veem o `journal.json` e
**desfazem tudo** antes de ler qualquer dado (`recover_interrupted_restore`). Se esse passo também for
encerrado, ele recomeça do início. Um bloqueio do sistema operacional diferencia uma restauração em
andamento, que os outros acessos esperam, de uma interrompida.

A saúde dos dados avisa por 7 dias que a restauração foi desfeita. Se ainda não der para desfazer
(outro programa usa o banco, disco cheio), a API responde 503 com o motivo e tenta de novo a cada
acesso. Se uma cópia sumiu, nada é apagado por suposição: o aviso pede a cópia de segurança.

Os testes encerram o processo antes de cada mudança na pasta e no meio da cópia do banco. Isso **não
prova** o que acontece numa queda de energia: os arquivos são gravados com `fsync`, mas a ordem final
depende do disco e do sistema.

Arquivos criados depois da cópia **não são apagados**. Eles continuam na pasta, e o aviso da restauração diz quais são.

## API local

Endpoints:

```text
GET  /api/v1/data/health
GET  /api/v1/data/backups
POST /api/v1/data/backups
GET  /api/v1/data/backups/{archive_name}
POST /api/v1/data/restore
```

Criação:

```json
{ "kind": "backup" }
```

ou:

```json
{ "kind": "export" }
```

A API não aceita destino arbitrário. Ela cria e lista apenas arquivos em `<data-dir>/backups`. As respostas expõem `archive_name`, tamanho, versão, schema, quantidade de arquivos e URL de download — nunca o caminho absoluto local. O download usa `Cache-Control: no-store`.

A listagem aceita somente nomes SotuHire cujo manifesto possa ser lido. O checksum completo é validado na etapa de restore.

### Restore HTTP em duas etapas

Dry-run padrão:

```json
{
  "archive_name": "sotuhire-data-backup-YYYYMMDD-HHMMSS.zip"
}
```

Aplicação:

```json
{
  "archive_name": "sotuhire-data-backup-YYYYMMDD-HHMMSS.zip",
  "apply": true,
  "confirmation": "RESTAURAR"
}
```

O nome precisa obedecer ao padrão SotuHire, ser apenas basename e resolver dentro do diretório gerenciado. A palavra de confirmação é exata. O frontend `/privacy` exige primeiro o dry-run e abre uma confirmação final antes de aplicar.

No modo Demo, a interface simula o fluxo sem criar, baixar ou restaurar arquivos reais.

## Data health

Comando:

```bash
python scripts/check_data_health.py
python scripts/check_data_health.py --data-dir data --database data/sotuhire.db
```

O relatório traz `checked_at`, caminhos locais no CLI, versão do schema, `healthy`, contagens e issues. A resposta HTTP remove caminhos absolutos.

### Verificações dos stores legados

- JSON/JSONL inválido;
- IDs duplicados no mesmo store;
- memória sem `source_ref`, `source_refs` ou `source_id`;
- datas inválidas em campos conhecidos;
- contagem por arquivo reconhecido.

### Verificações SQLite

- versão atual versus `LATEST_SCHEMA_VERSION` e consistência entre `migration_history` e `schema_metadata`;
- banco inválido ou ilegível, convertido em issue `database_unreadable` em vez de erro HTTP não tratado;
- histórico e validação de todas as migrações;
- `foreign_key_check` e `integrity_check`;
- contagem por tabela;
- datas inválidas em colunas terminadas em `_at`;
- candidatura sem `job_snapshot_id`;
- oportunidade sem origem;
- oportunidade ou edital sem snapshot;
- hashes de snapshot repetidos em registros distintos;
- AiRun sem provider/modo ou fallback sem motivo.

### Severidade

| Severidade | Efeito em `healthy` | Exemplo |
|---|---|---|
| `info` | não altera | banco ainda não criado |
| `warning` | não altera | candidatura legada sem snapshot |
| `error` | define `healthy=false` | JSON/banco ilegível, schema divergente, falha de integridade |

Um relatório saudável pode conter warnings. O health check não corrige, apaga ou mescla registros.

### Limitações do health check

- a inspeção legada é estrutural e não valida toda regra de negócio de cada módulo;
- o flatten de JSON cobre raiz e listas de primeiro nível, não qualquer objeto profundamente aninhado;
- alguns conjuntos de issues são limitados aos primeiros 20 exemplos;
- o hash armazenado não é recalculado para todo registro genérico;
- warnings precisam de revisão humana; não autorizam merge ou descarte automático.

## Ordem operacional recomendada

```text
health read-only
→ migration dry-run
→ revisar rejeições/duplicatas/warnings
→ backup explícito
→ apply autorizado
→ verify
→ health novamente
→ teste de restore em diretório temporário
```

Consulte também o [checklist de migração limpa](../07-development/v1.9.6-clean-migration-checklist.md).

## Testes

```bash
pytest tests/test_storage_backup_restore.py
pytest tests/test_restore_survives_a_crash.py
pytest tests/test_api_data_reliability.py
cd apps/web && npx playwright test tests/e2e/data-reliability.spec.ts --project=chromium
```

Esses testes usam dados temporários/fictícios. Eles não significam que um restore ou `--apply` tenha sido executado sobre dados reais.
