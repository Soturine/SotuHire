# Storage, histórico e privacidade

## Objetivo

Guardar as candidaturas da pessoa no computador dela, sem banco externo e sem salvar o texto bruto do currículo.

## Componentes

```text
modules/storage/
├── models.py
└── applications.py

modules/tracker/
├── status.py
├── job_tracker.py
├── legacy_cards.py
└── dashboard.py
```

## Registro salvo

`StoredAnalysis` mantém:

- id local;
- timestamps;
- cargo e empresa;
- status;
- scores e recomendação;
- sugestões do Resume Tailor;
- notas;
- confirmação de privacidade.

Não mantém:

- texto bruto do currículo;
- descrição integral da vaga;
- chaves de API;
- arquivos enviados.

## Persistência

As candidaturas moram na tabela `applications` do SQLite (`data/sotuhire.db`). A pasta `data/` é ignorada pelo Git.

As primeiras versões usavam um arquivo JSON, `data/sotuhire-history.json`. Se ele existir, os cartões entram no SQLite no
primeiro uso do Tracker (`modules/tracker/legacy_cards.py`):

- um backup completo é criado antes, em `data/backups/`; restaurá-lo desfaz a importação;
- tudo entra numa transação: uma falha no meio não importa nada;
- cartões que já estão no SQLite são mais novos e ficam como estão;
- o arquivo original não é alterado nem apagado, e não é importado duas vezes;
- um arquivo danificado é informado, nunca mostrado como "nenhuma candidatura".

## Tracker

Status disponíveis:

```text
found, analyzed, good_fit, applied, message_sent, follow_up,
interview, technical_test, rejected, offer, archived
```

O usuário controla alterações. Não existe candidatura ou mensagem automática.

## Dashboard

As métricas são funções puras:

- total analisado;
- médias de Match, ATS e Opportunity Fit;
- recomendadas para aplicar;
- alto risco;
- últimas análises.

## Privacidade

Salvar exige confirmação explícita na interface. Arquivos locais devem continuar fora do versionamento e podem ser removidos pelo usuário a qualquer momento.
