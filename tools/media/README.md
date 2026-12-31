# Como o tour foi feito

Dois filmes narrados do SotuHire, um em português e um em inglês, e uma versão curta de cada. Nada aqui é
necessário para usar o aplicativo, e o CI não gera vídeo: ele só confere se legendas, capítulos,
transcrição, página e manifesto combinam (`tests/test_guided_tour.py`).

## O que é cada coisa

| Pasta | O que faz |
| --- | --- |
| `script/tour.json` | O roteiro: 14 capítulos e 40 falas, nos dois idiomas, com a cena de cada uma |
| `script/persona.json` | Marina, o currículo e as vagas. Tudo fictício |
| `script/say.json` | Como a voz deve ler "SotuHire", "ATS", "SQLite" e outros nomes |
| `voice/` | `say.py` gera a voz. `hear.py` a transcreve de volta, compara com o roteiro e marca o tempo de cada palavra |
| `capture/` | Abre o aplicativo compilado com um banco vazio e filma cada cena no ritmo da voz |
| `src/` | A montagem em Remotion: tela, cursor, aproximação, diagramas e capa |
| `build.mjs` | Junta voz e imagens, acerta o volume e escreve legendas, capítulos e transcrição |
| `finish.mjs` | Gera os vídeos, as capas, os checksums e o manifesto |

## Refazer

Precisa de Node 22, Python 3.12, FFmpeg 8 e do Chromium do Playwright. Para a cena da IA, um servidor
compatível com OpenAI em `127.0.0.1:8099` (foi usado o llama.cpp com o Qwen3-4B).

```bash
npm ci --prefix tools/media
python -m venv voz && voz/Scripts/pip install -r tools/media/voice/requirements.txt

# 1. Voz e tempos, por idioma
voz/Scripts/python tools/media/voice/say.py pt trabalho/voz/pt
voz/Scripts/python tools/media/voice/hear.py pt trabalho/voz/pt

# 2. Filmagem, com o aplicativo compilado
(cd apps/web && npm ci && npm run build)
cd tools/media
node capture/tour.mjs pt trabalho/voz/pt trabalho/cenas/pt
python capture/extension.py pt trabalho/voz/pt trabalho/cenas/pt
node capture/site.mjs pt trabalho/voz/pt trabalho/cenas/pt <site gerado pelo mkdocs, com a demonstração em demo/>

# 3. Os quatro filmes, depois de repetir 1 e 2 com "en"
node finish.mjs trabalho/voz trabalho/cenas trabalho/filmes <commit filmado>
```

Use caminhos absolutos em `trabalho`. Para mexer num filme com prévia:
`npx remotion studio src/index.ts --public-dir=trabalho/filmes/tour-pt/public`.

Se só um texto mudou, refaça a voz dele (`say.py pt pasta a1,b2`) e filme de novo as cenas dele e as
seguintes: cada cena usa os dados que a anterior deixou.

## Storyboard

| Capítulo | O que aparece | De onde vem a imagem |
| --- | --- | --- |
| Abertura | Dez vagas, três currículos e as datas, até o logo | Ilustração |
| O que é | A primeira tela | Aplicativo |
| Como começar | Site com a demonstração, instalação e boas-vindas | Site, ilustração do comando e aplicativo |
| Encontrar as coisas | Cockpit vazio, menu e Control K | Aplicativo |
| Perfil e provas | Colar o currículo e confirmar os fatos | Aplicativo |
| Oportunidades | Salvar a vaga, comparar duas e o Radar | Aplicativo. No Radar, com o selo "Dados de exemplo" |
| O currículo atende à vaga? | Arquivo PDF, três respostas, provas, dúvidas, o que falta e IA | Aplicativo. A IA é um modelo de verdade, no mesmo computador |
| Preparar a candidatura | Sugestões, Estúdio e o PDF baixado | Aplicativo e o próprio arquivo |
| Acompanhar | Quadro e entrevistas | Aplicativo |
| Extensão do navegador | Captura de uma vaga e a fila com o SotuHire fechado | Extensão real, numa página de vaga fictícia |
| Copilot e aprovações | Objetivo, plano, proposta e desfazer | Aplicativo |
| Privacidade e ajustes | Cópia dos dados, IA, idioma, tema e celular | Aplicativo |
| Bastidores de engenharia | Arquitetura, regras, medição, testes e limites | Diagramas e números do repositório |
| Para continuar | Cockpit com dados e onde ir | Aplicativo e cartão final |

A imagem é uma sequência de capturas reais do Chromium em 2560 × 1440, e o cursor é desenhado por cima no
ponto exato de cada clique. As esperas foram encurtadas: o vídeo não mostra a velocidade do aplicativo. A
resposta do modelo de IA, por exemplo, leva vários segundos.

## Licenças

| Item | Versão | Licença |
| --- | --- | --- |
| [Remotion](https://www.remotion.dev/docs/license) | 4.0.553 | Própria. Grátis para pessoas e empresas de até três funcionários. Empresas maiores precisam comprar |
| [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | 0.9.4, vozes `pm_alex` e `af_heart` | Apache 2.0 |
| faster-whisper, modelo medium | 1.2.1 | MIT |
| Qwen3-4B, na cena da IA | GGUF | Apache 2.0 |
| Atkinson Hyperlegible Next e Mono, Source Serif 4 | as do aplicativo | SIL OFL 1.1 |
| Logo, telas, roteiro e diagramas | deste repositório | Apache 2.0 |

Não há música, efeito sonoro, banco de imagens nem voz de pessoa real imitada.

## O que foi conferido e o que não foi

- Medido em cada arquivo: codec, tamanho, quadros por segundo, duração, volume (alvo de −16 LUFS, pico até
  −1 dBTP) e quadros pretos. Está em `docs/assets/tour/manifest.json`.
- A narração foi transcrita por outro modelo e comparada com o roteiro, palavra por palavra. Isso mostra que
  dá para entender o que é dito. **Nenhuma pessoa ouviu a narração inteira antes da publicação.**
- As imagens foram revistas por amostras de quadros, não quadro a quadro.
