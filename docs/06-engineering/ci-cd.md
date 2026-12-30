# CI/CD

## Workflows

| Workflow | Responsabilidade |
| --- | --- |
| `ci.yml` | matriz Python, qualidade, cobertura, frontend e pacote da extensão |
| `docs.yml` | build estrito e publicação da documentação no GitHub Pages |
| `codeql.yml` | análise estática Python e JavaScript/TypeScript |
| Dependabot | atualizações semanais de pip, npm e GitHub Actions |

## Matriz Python

A suíte pytest com mocks/fixtures roda em:

- Ubuntu + Python 3.11;
- Ubuntu + Python 3.12;
- Windows + Python 3.11;
- Windows + Python 3.12.

Um job Ubuntu/Python 3.12 executa adicionalmente Ruff, format check, compileall, Pyright,
validators, dry-run da migração, data health, clean install, cobertura, `pip-audit`, secret scan
amplo e SBOM CycloneDX. O relatório de cobertura é publicado como artefato.

## Frontend

O job frontend executa:

```bash
npm ci
npm run test:unit
npm run lint
npm run typecheck
npm run build
npx playwright test --project=chromium
python scripts/run_real_api_e2e.py
npm audit --audit-level=high
```

Vitest/Testing Library/MSW cobrem contratos rápidos; Playwright valida o navegador. A maior parte do
E2E usa os dados de exemplo da própria página. `run_real_api_e2e.py` roda as jornadas `real-api-*`: para
cada uma, inicia a API sobre um diretório temporário vazio, grava, recarrega a página e lê de novo. Foi esse
caminho que mostrou os defeitos que os dados de exemplo escondiam. Nenhum usa provider externo.

## Extensão

`scripts/package_extension.py` valida Manifest V3, arquivos obrigatórios e padrões de segredo
antes de criar o ZIP. `scripts/verify_extension_package.py` reabre o artefato, rejeita path
traversal/entradas extras e confere o manifest da extensão. O workflow apenas publica o artefato de CI;
a GitHub Release é criada manualmente depois dos gates verdes.

## Segurança e supply chain

- secret scan falha se uma credencial com padrão conhecido estiver rastreada;
- CodeQL analisa Python e JavaScript/TypeScript;
- Dependabot propõe atualizações pequenas e revisáveis;
- `pip-audit` bloqueia vulnerabilidade Python não triada e `npm audit` exige triagem contextual;
- o SBOM CycloneDX inventaria todas as dependências resolvidas no `package-lock.json` e o fechamento transitivo Python do ambiente instalado (travado em `uv.lock`), é verificado por `scripts/verify_sbom.py` e o upload falha se o arquivo faltar;
- chamadas reais de IA e scraping de sites reais não rodam no CI;
- nenhum secret é necessário no workflow padrão.

## Política de publicação

1. validar a árvore local e os artefatos;
2. enviar commits à `main` sem force-push;
3. aguardar todos os checks remotos obrigatórios;
4. criar a tag anotada somente no commit verde;
5. criar GitHub Release com notas reais;
6. anexar somente ZIPs já escaneados e sem dados pessoais.

Falha de audit, CodeQL ou dependência deve ser analisada; falso positivo documentado não deve ser ocultado nem tratado automaticamente como vulnerabilidade explorável.

Application Lab, Resume Studio, export JSON, migration/health e taxonomia de providers entram nas suites determinísticas. O E2E Chromium cobre a jornada e o job cross-browser percorre Chromium, Firefox e WebKit. Captura visual é opt-in e não altera o gate padrão.
