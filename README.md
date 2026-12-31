<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
  <img src="docs/assets/logo.svg" alt="SotuHire" width="260">
</picture>

# Candidate-se com o que você pode provar

O SotuHire compara uma vaga com a sua experiência e mostra três coisas: o que você já prova, o que
falta confirmar e o que você ainda não tem. Depois ajuda a preparar o currículo. É grátis, roda no
seu computador e não cria conta.

**[Experimentar no navegador](https://soturine.github.io/SotuHire/demo/dashboard/)** · **[Instalar](#instalar)** ·
**[Site e guias](https://soturine.github.io/SotuHire/)** ·
**[Para recrutadores](#para-recrutadores)** · **[English](https://soturine.github.io/SotuHire/en/)**

<p>
<a href="https://soturine.github.io/SotuHire/tour/"><img src="docs/assets/tour/tour.pt-BR.jpg" alt="Assista em português: o tour narrado do SotuHire, com legendas" width="49%"></a>
<a href="https://soturine.github.io/SotuHire/en/tour/"><img src="docs/assets/tour/tour.en.jpg" alt="Watch in English: the narrated tour of SotuHire, with captions" width="49%"></a>
</p>

**[Assista em português](https://soturine.github.io/SotuHire/tour/)** · **[Watch in English](https://soturine.github.io/SotuHire/en/tour/)** ·
2 minutos: [em português](https://soturine.github.io/SotuHire/tour/#short), [in English](https://soturine.github.io/SotuHire/en/tour/#short)

<sub>Gravado no aplicativo real, com uma pessoa fictícia. A voz é gerada por computador.</sub>

**Está recrutando?** Projeto completo em React, TypeScript, Python e FastAPI:
[resumo de um minuto](#para-recrutadores) e
[estudo de caso](docs/09-portfolio/portfolio-case-study.md).

[![CI](https://github.com/Soturine/SotuHire/actions/workflows/ci.yml/badge.svg)](https://github.com/Soturine/SotuHire/actions/workflows/ci.yml)
[![Versão](https://img.shields.io/github/v/release/Soturine/SotuHire?label=vers%C3%A3o)](https://github.com/Soturine/SotuHire/releases/latest)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-Apache--2.0-00645f)](LICENSE)

## Como funciona

1. **Traga o que você já tem.** Currículo, Lattes, projetos ou texto colado.
2. **Confirme o que é verdade.** Só o que você confirma entra na conta.
3. **Cole uma vaga.** O SotuHire lista o que ela pede e o que você prova.
4. **Prepare o currículo.** Aceite ou recuse cada mudança e baixe em PDF ou DOCX.
5. **Acompanhe a candidatura** até a resposta. Quem envia é sempre você.

Serve para qualquer área: saúde, direito, educação, indústria, serviços, tecnologia, concursos,
primeiro emprego ou transição.

## O tour, por capítulos

Um caso do começo ao fim: a Marina traz o currículo, confirma o que é verdade, compara com uma vaga e
acompanha a candidatura.

| Parte | O que mostra |
| --- | --- |
| Começo | Para que serve, como experimentar sem instalar e onde fica cada coisa |
| Perfil e vagas | Colar o currículo, confirmar os fatos, salvar e comparar vagas |
| O currículo atende à vaga? | A linha que prova cada requisito, o que é parcial, o que falta e o que a IA sugere |
| Candidatura | Ajustar o currículo, baixar em PDF, acompanhar e capturar vagas pelo navegador |
| Controle | Aprovar cada mudança, desfazer, copiar os dados e escolher a IA |
| Bastidores | Arquitetura, medição, testes e limites |

Em português: [capítulos e vídeo](https://soturine.github.io/SotuHire/tour/) · [transcrição](https://soturine.github.io/SotuHire/tour/#transcricao) ·
[legendas](docs/assets/tour/tour.pt-BR.srt). In English: [chapters and video](https://soturine.github.io/SotuHire/en/tour/) ·
[transcript](https://soturine.github.io/SotuHire/en/tour/#transcript) · [captions](docs/assets/tour/tour.en.srt).
Quer refazer ou editar? O [projeto do vídeo](tools/media/README.md) está aqui.

## Veja por dentro

![Passeio pelo SotuHire: início, Cockpit, Perfil, Estúdio de Currículo, Análise ATS, Radar, Candidaturas, Copilot e Aprovações](docs/assets/demo/sotuhire-demo.gif)

<sub>Gravado do aplicativo real, com uma pessoa fictícia. [Em vídeo](docs/assets/demo/sotuhire-demo.webm).</sub>

**Comparar com a vaga.** Cada resposta mostra a linha do currículo que a sustenta.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/screenshots/app/mobile-ats.png">
  <img src="docs/assets/screenshots/app/ats.png" alt="Análise ATS: cinco requisitos obrigatórios no currículo, cada um com a linha que o mostra, e um que está só no Perfil">
</picture>
</p>

**Preparar candidatura.** Uma frase sem prova no seu Perfil não pode ser aceita.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/screenshots/app/mobile-application-lab.png">
  <img src="docs/assets/screenshots/app/application-lab.png" alt="Preparar candidatura: uma mudança com prova pode ser aceita; outra, sem prova, fica bloqueada">
</picture>
</p>

**Cockpit de carreira.** O que você já prova e o que fazer agora.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/screenshots/app/mobile-cockpit.png">
  <img src="docs/assets/screenshots/app/cockpit.png" alt="Cockpit: nove fatos com prova, três a confirmar e os próximos passos">
</picture>
</p>

**Estúdio de Currículo.** Você edita e vê a página como ela vai sair.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/screenshots/app/mobile-resume-studio.png">
  <img src="docs/assets/screenshots/app/resume-studio.png" alt="Estúdio de Currículo: a página do currículo como ela sai no arquivo">
</picture>
</p>

<details>
<summary><b>Ver mais telas</b>: candidaturas, aprovações, tema escuro e extensão</summary>

**Candidaturas**, em quadro ou em lista

![Quadro de candidaturas por etapa](docs/assets/screenshots/app/tracker.png)

**Aprovações**: o que muda, antes e depois

![Uma proposta com o que muda, hoje e depois](docs/assets/screenshots/app/approvals.png)

**Tema escuro**

![Cockpit no tema escuro](docs/assets/screenshots/app/cockpit-dark.png)

**Extensão do navegador**, com a vaga lida

<img src="docs/assets/screenshots/extension/popup-main.png" alt="Popup da extensão com cargo, empresa e local lidos do site" width="430">

**Análise de um repositório público do GitHub**

![SotuHire Insight num repositório público](docs/assets/screenshots/extension/github-analysis-modal.png)

</details>

## O que mais ele faz

- **Compara vagas** lado a lado, sem inventar um ranking.
- **Procura oportunidades** em fontes públicas que você escolhe, inclusive editais.
- **Salva vagas pelo navegador** com a [extensão](browser-extension/README.md).
- **Sugere próximos passos**, que só valem depois da sua aprovação.
- **Usa IA se você quiser**, inclusive uma que roda no seu computador (Ollama ou LM Studio). Ela aponta
  linhas que parecem atender à vaga, e você confirma. Tudo funciona sem ela.

Está em português e inglês, com tema claro e escuro, e a tela se ajusta ao celular.

## Instalar

Não precisa saber programar. São dois programas gratuitos e um comando.

1. Instale o [Python](https://www.python.org/downloads/) (3.11 ou mais novo) e o
   [Node.js](https://nodejs.org/) (22 ou mais novo). No Windows, marque **Add python.exe to PATH**
   ao instalar o Python.
2. **[Baixe o SotuHire em ZIP](https://github.com/Soturine/SotuHire/releases/latest/download/SotuHire.zip)** e
   extraia.
3. Abra a pasta que contém o arquivo `start.py`. No Windows, clique na barra de endereço da pasta,
   digite `cmd` e tecle Enter. No Linux ou no macOS, abra um terminal nela.
4. Digite o comando abaixo e tecle Enter:

```bash
python start.py
```

No Linux e no macOS, se `python` não existir, use `python3 start.py`.

Na primeira vez ele baixa o que falta, leva alguns minutos e abre o navegador já conectado. Deixe a
janela aberta enquanto usa; Ctrl+C fecha.

**Para atualizar pelo ZIP**, feche o SotuHire e copie a pasta `data` da versão antiga para dentro da
nova: seus dados ficam nela. [Passo a passo](docs/05-user-guide/getting-started.md#atualizar) ·
[Algo não funcionou?](docs/05-user-guide/troubleshooting.md)

<details>
<summary>Prefere usar Git?</summary>

```bash
git clone https://github.com/Soturine/SotuHire.git
cd SotuHire
python start.py
```

Para atualizar, `git pull` e `python start.py`. Os dados continuam no lugar.

</details>

## Seus dados e seus limites

Perfil, currículos e candidaturas ficam no seu computador, sem nuvem e sem telemetria. Se você ligar
uma IA externa, ela recebe só o trecho necessário, e a tela mostra antes para que é
e quantos itens vão.

O SotuHire **não**:

- se candidata, paga ou envia mensagens por você;
- faz login ou guarda senhas de outros sites;
- inventa experiência, formação ou resultado;
- prevê a decisão de uma empresa.

O que ainda falta: a comparação pode errar, por isso confira a linha ao lado de cada resposta; a extensão
foi testada no Chromium e no Edge e não está na Chrome Web Store; PDF digitalizado (imagem) pede um
comando a mais, `python start.py --ocr`; o uso com leitor de tela ainda não foi avaliado.

## Para recrutadores

Projeto completo, do problema ao produto publicado: aplicativo web, API, extensão de navegador,
documentação em dois idiomas e versões com notas.

**Tem 2 minutos?** Veja a [versão curta do tour](https://soturine.github.io/SotuHire/tour/#short). **Tem 10?** Leia o
[estudo de caso](docs/09-portfolio/portfolio-case-study.md): problema, decisões, concessões e
aprendizados.

| | Tecnologias |
| --- | --- |
| Páginas | React 19, TypeScript, Vite, Tailwind CSS 4 |
| Núcleo | Python, FastAPI, Pydantic, SQLite |
| Extensão | Chrome Manifest V3 |
| Qualidade | pytest, Playwright, axe, Pyright, CodeQL |

O que foi verificado na versão 2.4.1:

- **2.584 testes** de Python, repetidos a cada mudança no Windows e no Linux;
- **277 execuções no navegador**, somando Chromium, Firefox e WebKit, e 14 jornadas com a API e o
  banco reais;
- **69 verificações** da extensão empacotada, num Chromium de verdade;
- **240 casos fechados**, escritos por quem não viu o código: de 144 requisitos que a pessoa não atendia,
  as regras da 2.4 erraram 6, contra 8 na 2.3. A meta era 5
  ([como foi medido](docs/00-audit/2026-12-v2.4.0-ledger.md));
- IA local testada com um modelo de verdade; Gemini, OpenAI e Claude, **só com respostas simuladas**.

Três decisões que mostram o raciocínio:

- **[Um fato tem origem e revisão](docs/02-architecture/evidence-graph.md).** Uma vaga salva nunca
  serve de prova para ela mesma.
- **[Nada importante acontece sem aprovação](docs/02-architecture/human-approved-copilot.md).** Há
  prévia, registro e desfazer.
- **[Sem candidatura automática](docs/02-architecture/adrs/005-no-auto-apply.md).** É uma escolha de
  produto.

```mermaid
flowchart TB
  W[Páginas em React] --> A[API em FastAPI e ponte da extensão, só neste computador]
  E[Extensão do navegador] --> A
  A --> X[Regras do produto e IA opcional]
  X --> DB[(SQLite)]
```

Mais fundo: [modelo de ameaças](docs/06-engineering/v2-security-threat-model.md) ·
[auditoria, com defeitos e medições](docs/00-audit/2026-12-v2.4.0-ledger.md) ·
[índice da documentação](docs/documentation-index.md)

## Contribuir

[Como rodar os testes e abrir um PR](docs/07-development/contributing.md) ·
[Roadmap](docs/01-product/roadmap.md) · [Issues](https://github.com/Soturine/SotuHire/issues) ·
[Mudanças por versão](CHANGELOG.md) ·
[Dados de versões antigas](docs/06-engineering/v2-migration-and-recovery.md)

## Licença

[Apache License 2.0](LICENSE). As fontes Atkinson Hyperlegible Next e Source Serif 4 são distribuídas
sob a SIL Open Font License.
