# Abrir o SotuHire e scripts do projeto

## Abrir

Na raiz, em Windows, Linux ou macOS:

```bash
python start.py
```

[`start.py`](../start.py) usa só a biblioteca padrão do Python. Ele:

1. confere Python 3.11+ e Node.js 22+ e se as portas estão livres;
2. na primeira vez, cria `.venv`, instala as dependências e prepara as páginas;
3. inicia a API, a ponte da extensão e as páginas, todas em `127.0.0.1`;
4. abre o navegador já conectado, com um código de uso único.

Ctrl+C, ou fechar a janela, encerra tudo o que ele iniciou.

| Opção | Efeito |
| --- | --- |
| `--no-browser` | Mostra o endereço em vez de abrir o navegador |
| `--no-companion` | Sem a ponte da extensão |
| `--skip-install` | Não instala nem atualiza nada |
| `--dev` | Páginas em modo de desenvolvimento |
| `--api-only`, `--web-only` | Só uma das partes |

No Windows, `.\start-sotuhire.ps1` faz o mesmo com os nomes antigos: `-NoBrowser`, `-SkipInstall`,
`-ApiOnly`, `-WebOnly`, `-Production` e `-WithCompanion`. Sem `-Production` ele usa o modo de
desenvolvimento, e sem `-WithCompanion` a ponte da extensão fica desligada.

| Serviço | Endereço |
| --- | --- |
| Páginas | `http://127.0.0.1:5173` |
| API e sua documentação | `http://127.0.0.1:8787/docs` |
| Ponte da extensão | `http://127.0.0.1:8765` |

Registros ficam em `.sotuhire/logs/`. Mensagens de erro e o que fazer estão em
[Resolver problemas](../docs/05-user-guide/troubleshooting.md).

## Abrir cada parte à mão

```bash
python scripts/run_api.py              # API; imprime o endereço que conecta o navegador
python -m modules.local_api.server     # ponte da extensão
cd apps/web && npm run dev             # páginas
```

Para aceitar páginas em outro endereço, defina `SOTUHIRE_API_ALLOWED_ORIGINS`.

A interface Streamlit antiga é opcional: `pip install -e ".[legacy-ui]"` e `streamlit run app.py`.

## Verificar e gerar

| Script | Para quê |
| --- | --- |
| `verify_extension_modes.py` | Extensão empacotada num Chromium real, nos quatro modos |
| `run_real_api_e2e.py` | Jornadas no navegador contra uma API real, sobre dados temporários |
| `release.py 2.3.0` | Confere commit, CI, versões, notas e arquivos; só publica com `--publish` e tudo aprovado |
| `dast_local_api.py` | Ataques de teste contra a API local rodando |
| `capture_readme_media.py` | Imagens e vídeo do aplicativo |
| `capture_extension_screenshots.py` | Imagens e vídeo da extensão |
| `package_extension.py` | ZIP da extensão |
| `export_openapi.py` | Contrato usado pelos testes das páginas |
| `generate_integration_matrix.py`, `generate_prompt_catalog.py` | Páginas de documentação geradas |
