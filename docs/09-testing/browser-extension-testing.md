# Testes da extensão assistiva

## Cobertura automatizada

Os testes da extensão cobrem contratos estáticos e runtimes JavaScript executados pelo Node:

- Manifest V3, versão e permissões mínimas;
- pacote contendo somente arquivos de runtime;
- secret scan para padrões Gemini, OpenAI, GitHub e chave privada;
- payload Pydantic compatível com o content script;
- Local Companion restrita a localhost;
- handshake compatível para a extensão atual e warning para versão antiga;
- JSON-LD `JobPosting` aninhado, inclusive `@type` em URL completa;
- precedência de título, organização, localização e descrição estruturados;
- fila deduplicada por URL sem parâmetros de tracking;
- fila que não gasta tentativa com o SotuHire fechado e dá nova chance a itens recusados;
- todo texto da interface com tradução em inglês (`tests/test_extension_english.py`);
- export/import da fila sem campos ou valores com formato de segredo;
- rejeição de paths importados fora de `/capture/`;
- catálogo real e modelo selecionado exercitados no harness do service worker;
- chaves Gemini/OpenAI fora de content script, página e payload conectado;
- sessão como padrão e IndexedDB somente após consentimento;
- fallback local com provider/modelo/motivo explícitos;
- análise pública de GitHub em modos independente e conectado;
- snapshots de captura/análise e vínculo com Tracker;
- candidatos para Perfil sempre revisáveis.

As fixtures em `tests/fixtures/extension/` são fictícias, não contêm chaves e não dependem de
portais reais. Os harnesses principais são:

```txt
background_harness.js
queue_runtime_harness.js
content_jobposting_harness.js
```

## Executar

```bash
pytest -q -k "extension or browser"
```

Para o conjunto funcional de confiabilidade:

```bash
pytest -q tests/test_extension_reliability_runtime.py
```

## Sintaxe JavaScript

Valide sem executar rede:

```bash
node --check browser-extension/i18n.js
node --check browser-extension/queue_runtime.js
node --check browser-extension/popup.js
node --check browser-extension/background.js
node --check browser-extension/content.js
node --check browser-extension/project_analysis.js
node --check browser-extension/github_injected.js
```

## Validação manual

1. Inicie `python -m modules.local_api.server`.
2. Carregue `browser-extension/` como extensão sem compactação.
3. Abra o diagnóstico e confirme versões, capabilities e ausência de warnings.
4. Capture uma vaga fictícia com JSON-LD e confirme `schema_org_jobposting` no payload.
5. Capture novamente com parâmetros de tracking diferentes e confirme dedupe.
6. Desligue a Companion, capture uma vaga e confira a pendência offline.
7. Abra a Companion, pareie e confira que a pendência foi enviada sozinha.
8. Exporte e importe a fila; confirme que não há chave, token ou identidade duplicada.
9. Capture um edital e confira o snapshot e a revisão no site.
10. Analise um repositório público nos modos local, Gemini/OpenAI próprios e IA do SotuHire.
11. Confirme no trace o provider/modelo realmente usados e qualquer fallback.
12. Gere candidatos para o Perfil e confirme que começam não confirmados.
13. Remova uma chave própria e confirme ausência em sessão e IndexedDB.

Nunca use chave real em fixture, screenshot ou gravação Playwright. Testes externos são opt-in e
devem usar exclusivamente variáveis temporárias de ambiente.

## No navegador, com a extensão real

```bash
cd apps/web && npx vite build && cd ../..
python scripts/verify_extension_modes.py --out report.json --screenshots shots/
```

O script carrega o ZIP num Chromium, abre o popup com `chrome.action.openPopup()` e percorre quatro
modos: fechado (A), chaves próprias com respostas simuladas (AI), Companion sem o site (B) e tudo
junto (C). Rode um modo por vez: todos usam a porta 8765. `--modes A,B` escolhe quais.

Com `--channel msedge` ele usa o Edge instalado, com um perfil temporário; `--headed` mostra a janela. Ao
abrir com uma extensão sem compactação, o Edge mostra depois de uns 5 segundos o aviso "Desabilitar
extensões no modo do desenvolvedor", e o navegador fecha o popup que estiver aberto quando outra janela é
ativada. Acontece com qualquer extensão, até uma sem código. Por isso, no Edge, o script espera o aviso
fechar um popup que é só uma imagem antes da primeira conferência, e anota isso no relatório
(`edge_developer_mode_notice`). Um popup que feche depois disso é falha.

Ele também confere acessibilidade (axe, regras WCAG A e AA) no popup em claro e escuro e no painel
do GitHub, e se sobra português na tela em inglês. Um leitor de tela real não foi usado.

`openPopup()` não concede `activeTab` como o clique no ícone, então as páginas de vaga são servidas
sob `github.com`, host que a extensão já pode ler.

## Imagens e vídeo

`scripts/capture_extension_screenshots.py` fotografa a mesma extensão real com dados fictícios e
monta `docs/assets/media/extension-flow.gif` e `.webm` quando há `ffmpeg`.

## Empacotamento

```bash
python scripts/package_extension.py
```

O comando valida Manifest, permissões, ícones, `queue_runtime.js` e padrões de segredo antes de
gerar o ZIP. Confirme também o conteúdo do arquivo:

```bash
pytest -q tests/test_extension_store_package.py tests/test_extension_no_secrets_in_package.py
```
