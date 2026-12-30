# SotuHire — Copiloto de Carreira Local-First com IA, Evidências e Aprovação Humana

[![CI](https://github.com/Soturine/SotuHire/actions/workflows/ci.yml/badge.svg)](https://github.com/Soturine/SotuHire/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Soturine/SotuHire?label=release)](https://github.com/Soturine/SotuHire/releases/latest)
[![License](https://img.shields.io/badge/license-Apache--2.0-00645f)](LICENSE)

O SotuHire roda no seu computador, compara cada vaga com fatos que você confirmou sobre a sua
carreira e mostra o que tem prova, o que falta confirmar e o que você ainda não tem. Ele prepara; a
decisão e o envio são seus.

**[Site e guias](https://soturine.github.io/SotuHire/)** ·
**[English](https://soturine.github.io/SotuHire/en/)** ·
**[Instalar](#instalação)** ·
**[Extensão do navegador](browser-extension/README.md)** ·
**[Versões](https://github.com/Soturine/SotuHire/releases)**

![Passeio pelo SotuHire: Cockpit, Perfil, Estúdio de Currículo, Radar, Candidaturas, Copilot e Aprovações](docs/assets/demo/sotuhire-demo.gif)

<sub>Gravado do aplicativo real, com uma pessoa fictícia. [Em vídeo](docs/assets/demo/sotuhire-demo.webm).</sub>

## Por que existe

Quem procura trabalho repete o próprio histórico em dezenas de formulários e recebe notas que não
explicam nada. No SotuHire você informa um fato uma vez, com a origem. Ele passa a valer no
currículo, na comparação de vagas e no plano, e nenhuma sugestão de IA vira fato sem a sua
confirmação.

Serve para qualquer área: tecnologia, saúde, direito, educação, pesquisa, indústria, serviços,
concursos, primeiro emprego ou transição. GitHub é uma fonte possível, não uma exigência.

## A jornada em cinco minutos

1. **Traga o que você já tem.** Currículo, Lattes, projetos ou texto colado entram como sugestão.
2. **Confirme o que é verdade.** Só fatos confirmados contam.
3. **Cole uma vaga**, ou salve pela extensão. O SotuHire lista o que ela pede e o que você prova.
4. **Prepare a candidatura.** Veja cada mudança do currículo antes de aceitar e exporte em PDF ou
   DOCX.
5. **Acompanhe no Tracker** até a resposta. O envio é sempre seu.

## Capacidades principais

| | O que faz | Limite |
| --- | --- | --- |
| Perfil | Guarda fatos com origem e confirmação; importa texto, Lattes e JSON Resume | O que foi lido espera a sua confirmação |
| Comparação de vagas | Match, cobertura ATS e legibilidade do arquivo, separados | A nota não prevê a decisão da empresa |
| Comparar vagas | Duas ou mais vagas lado a lado | |
| Estúdio de Currículo | Currículo Mestre, versões por vaga, PDF, DOCX e JSON Resume | Trocar o Mestre pede confirmação |
| Preparar candidatura | Vaga, análise, sugestões, versão, kit e Tracker num só caminho | Texto sem prova não é aceito |
| Radar e Fontes | Vagas e editais de fontes públicas que você ativa | Sem coleta em massa |
| Candidaturas | Quadro por etapa, lista, tarefas e entrevistas | |
| Portfólio | Projetos de qualquer área como evidência | |
| Copilot | Explica o momento e propõe próximos passos | Cada proposta passa pela sua aprovação |
| Extensão | Salva a vaga aberta, mesmo com o SotuHire fechado | Só lê a página depois do seu clique |

## Screenshots

| Cockpit de carreira | Preparar candidatura |
| --- | --- |
| ![Cockpit: nove fatos com prova, três a confirmar e os próximos passos](docs/assets/screenshots/app/cockpit.png) | ![Preparar candidatura: cinco etapas e as mudanças para aceitar ou recusar](docs/assets/screenshots/app/application-lab.png) |

| Estúdio de Currículo | Candidaturas |
| --- | --- |
| ![Estúdio: editor e prévia da página lado a lado](docs/assets/screenshots/app/resume-studio.png) | ![Quadro de candidaturas por etapa](docs/assets/screenshots/app/tracker.png) |

| Aprovações | Tema escuro |
| --- | --- |
| ![Uma proposta com o que muda, hoje e depois](docs/assets/screenshots/app/approvals.png) | ![Cockpit no tema escuro](docs/assets/screenshots/app/cockpit-dark.png) |

| Extensão com a vaga lida | Análise de um repositório público |
| --- | --- |
| ![Popup da extensão](docs/assets/screenshots/extension/popup-main.png) | ![SotuHire Insight num repositório público](docs/assets/screenshots/extension/github-analysis-modal.png) |

As telas existem em português e inglês, em tema claro e escuro, e funcionam no celular.

## Instalação

Você precisa de [Python 3.11 ou mais novo](https://www.python.org/downloads/),
[Node.js 22 ou mais novo](https://nodejs.org/) e [Git](https://git-scm.com/downloads). Depois, em
Windows, Linux ou macOS:

```bash
git clone https://github.com/Soturine/SotuHire.git
cd SotuHire
python start.py
```

O último comando instala o que falta e abre o navegador já conectado. Na primeira vez leva alguns
minutos. Ctrl+C fecha o SotuHire; os dados ficam na pasta `data/`.

Algo não funcionou? [Resolver problemas](docs/05-user-guide/troubleshooting.md). Para salvar vagas
pelo navegador, instale a [extensão](browser-extension/README.md).

## IA e providers

Tudo funciona sem IA. Se quiser ajuda para redigir ou explicar, escolha em **Configurações**
Anthropic, Gemini, OpenAI ou um modelo no próprio computador (Ollama, LM Studio ou compatível).

Antes de enviar algo, o SotuHire mostra a finalidade, quantos itens vão e quais dados sensíveis
ficaram de fora. Se o provedor falhar, a resposta vem das regras locais, e a tela diz isso.
[Como o contexto é limitado](docs/04-ai/copilot-context-and-privacy.md).

## Privacidade e segurança

Perfil, currículos e candidaturas ficam num banco local. Não há conta, nuvem nem telemetria. A API
só escuta neste computador, exige uma sessão pareada e recusa pedidos de outros sites. Texto de
vagas, PDFs e páginas é tratado como não confiável: não comanda a IA nem aprova nada.

O SotuHire **não**:

- se candidata, se inscreve, paga ou envia mensagens por você;
- faz login, resolve CAPTCHA ou guarda senhas e cookies de outros sites;
- muda o Perfil ou o Currículo Mestre sem você ver;
- inventa experiência, formação ou resultado.

[Modelo de ameaças](docs/06-engineering/v2-security-threat-model.md).

## Migração e recuperação

Faça cópias em **Privacidade**. Chaves de IA não entram nelas, e restaurar guarda antes o estado
atual. Bases de versões antigas são convertidas com cópia, ensaio e verificação:

```bash
python scripts/migrate_local_data.py --dry-run
python scripts/migrate_local_data.py --apply
python scripts/migrate_local_data.py --verify
```

[Guia de migração](docs/06-engineering/v2-migration-and-recovery.md).

## Como tudo se conecta

```mermaid
flowchart LR
  D[Currículo, Lattes, projetos, vagas] --> C[Sugestões com origem]
  C --> H{Você confirma}
  H --> F[Fatos do Perfil]
  F --> M[Match e ATS]
  F --> R[Currículo Mestre e versões]
  F --> P[Próximos passos]
  P --> Q[Propostas do Copilot]
  Q --> A{Você aprova}
  A --> S[(SQLite, registro e desfazer)]
```

```mermaid
flowchart TB
  W[Páginas em React] --> F[API FastAPI em 127.0.0.1]
  E[Extensão 0.11.0] --> L[Local Companion em 127.0.0.1]
  L --> X
  F --> X[Serviços e regras de domínio]
  X --> DB[(SQLite, schema 8)]
  X --> R[Escolha de IA]
  R --> LP[Regras locais]
  R --> GP[Anthropic, Gemini, OpenAI]
  R --> OP[Ollama, LM Studio]
```

| Camada | Tecnologias |
| --- | --- |
| Páginas | React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Router e Query |
| Núcleo | Python 3.11+, FastAPI, Pydantic, SQLite |
| Extensão | Chrome MV3 |
| Qualidade | Ruff, Pyright, pytest, Vitest, Playwright, axe, CodeQL, SBOM CycloneDX |

Três decisões que valem a leitura:

- **[Um fato tem origem e revisão](docs/02-architecture/evidence-graph.md).** Uma vaga salva nunca
  serve de prova para ela mesma.
- **[Nada importante acontece sem aprovação](docs/02-architecture/human-approved-copilot.md).**
  Prévia, impacto, execução, registro e desfazer; uma aprovação vale só para o que foi mostrado.
- **[Sem candidatura automática](docs/02-architecture/adrs/005-no-auto-apply.md).** É uma escolha de
  produto.

## Desenvolvimento, testes e documentação

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && pyright && pytest
mkdocs build --strict
cd apps/web && npm run lint && npm run typecheck && npm run test:unit && npm run build && npm run test:e2e
```

Com tudo rodando de verdade: `python scripts/verify_extension_modes.py --out report.json` abre a
extensão empacotada num Chromium e `python scripts/dast_local_api.py --bootstrap <x>` ataca a API
local. Os testes de IA usam respostas gravadas; chamadas reais dependem da sua chave.

- [Índice da documentação](docs/documentation-index.md)
- [Última auditoria, com defeitos e medições](docs/00-audit/2026-12-evolution-ledger.md)
- [Case study](docs/09-portfolio/portfolio-case-study.md)
- [Mudanças por versão](CHANGELOG.md) · [v2.2.1](docs/releases/v2.2.1.md) · [v2.2](docs/releases/v2.2.md) · [v2.1](docs/releases/v2.1.md) · [v2.0](docs/releases/v2.0.md)

### Limitações conhecidas

- A documentação técnica está em português.
- A extensão foi testada só no Chromium e não está na Chrome Web Store.
- Acessibilidade é conferida por ferramenta e por teclado; um leitor de tela real não foi usado.
- PDF digitalizado não é lido: não há reconhecimento de imagem.

## Próximos passos

Estão no [roadmap](docs/01-product/roadmap.md) e nas
[issues](https://github.com/Soturine/SotuHire/issues).

## Licença

[Apache License 2.0](LICENSE). Para contribuir, veja [CONTRIBUTING.md](CONTRIBUTING.md). As fontes
Atkinson Hyperlegible Next e Source Serif 4 são distribuídas sob a SIL Open Font License.
