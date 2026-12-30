# Evolução integral — ledger 2026-12

Registro único do trabalho iniciado em 2026-12-29 sobre `main` `4ec99e3` (v2.1.0). Achados:
`VERIFIED` (reproduzido e corrigido), `REFUTED`, `PARTIAL`, `BLOCKED`. Capacidades:
`VERIFIED_REAL` (serviços, banco e navegador de verdade, com dados fictícios), `VERIFIED_FIXTURE`
(respostas gravadas), `PARTIAL`, `NOT_RUN`. Cada linha aponta o teste ou o commit. O vínculo
requisito → teste está em [`2026-12-traceability.json`](2026-12-traceability.json).

## Ponto de partida

| Medida | v2.1.0 | Agora | Como repetir |
| --- | --- | --- | --- |
| Vulnerabilidades no `npm audit` | 11 (1 crítica, 2 altas) | 0 | `npm audit` em `apps/web` |
| Ordem de leitura de currículos em colunas e tabelas (0 a 1) | 0,62 | 1,00 | `tests/test_document_fidelity.py` |
| Respostas de aderência certas, casos usados no desenvolvimento | 4 de 22 | 22 de 22 | `tests/test_requirement_adherence.py` |
| Respostas de aderência certas, casos guardados até o fim | 4 de 19 | 17 de 19 na primeira execução; 19 de 19 depois de corrigir os dois | idem |
| Requisitos inventados a partir dos anúncios de teste | 34 | 0 | idem |
| Busca local, mediana com 10 mil e 50 mil registros | 359 ms e 1.709 ms | 233 ms e 1.112 ms | máquina de desenvolvimento, Windows |
| Coleta do Radar com 12 fontes | 3,61 s | 0,90 s | servidor local de teste |
| Etapas para preparar uma candidatura | 10 | 5 | `application-lab.spec.ts` |
| Requisitos com prova usando um Perfil real de teste no Lab | 0 de 4 | 4 de 4 | `tests/test_application_lab_with_real_profile.py` |
| Altura das páginas Radar, Fontes e Configurações | 3.742, 5.219 e 2.771 px | 1.056, 1.911 e 991 px | 1440 px de largura, dados de exemplo |
| Instalação nova até o aplicativo aberto | cinco comandos em três terminais | `python start.py`: 93 s no Windows, 57 s no Debian | clone novo, sem cache |

Tempos medem uma máquina só; servem para comparar antes e depois, não como promessa.

## Capacidades

| Capacidade | Estado | Limite conhecido |
| --- | --- | --- |
| Perfil, evidências e portfólio | `VERIFIED_REAL` | até 1.000 fatos entram no estado da carreira; a mesma pessoa editando em duas abas não recebe aviso |
| Leitura de PDF, DOCX, HTML e texto | `VERIFIED_REAL` | PDF só com imagem é informado como ilegível; não há OCR |
| Currículo Mestre, variantes e exportação | `VERIFIED_REAL` | letras fora das fontes do PDF são trocadas e o aviso diz quais |
| ATS em três respostas separadas (leitura, estrutura, aderência) | `VERIFIED_REAL` | verifica o arquivo e o texto; não simula nenhum ATS comercial |
| Preparar candidatura | `VERIFIED_REAL` | regras de linguagem, não compreensão: "minha mãe é enfermeira" ainda prova "Enfermeira" |
| Comparar vagas | `VERIFIED_REAL` | de duas a quatro, sem nota nem ranking, de propósito |
| Radar e Fontes | `VERIFIED_FIXTURE` | os sites de vagas não foram consultados nos testes |
| Tracker, tarefas e entrevistas | `VERIFIED_REAL` | um lembrete não pode ser dispensado |
| Copilot com aprovação e desfazer | `VERIFIED_REAL` | o plano por objetivo segue regras; cancelar um plano só pela API |
| Extensão nos três modos | `VERIFIED_REAL` em Chromium | GitHub e provedores de IA em fixtures; Edge e Firefox não testados; textos do relatório chegam em português |
| Provedores de IA | `VERIFIED_FIXTURE` | `NOT_RUN_REAL_PROVIDER`: nenhuma chave autorizada para teste |
| Português e inglês, claro e escuro, 320 a 1440 px | `VERIFIED_REAL` | textos que a pessoa escreveu não são traduzidos |
| Leitor de tela | `NOT_RUN` | axe e teclado sim; NVDA e VoiceOver, não |

## Dependências

| Item | Estado | Evidência |
| --- | --- | --- |
| SH-DEC-01 / #63, zod 3 | `VERIFIED` | nenhum arquivo alcançável importava `zod`, `@hookform/resolvers` ou `date-fns`; removidos em vez de migrados. `npm audit` de 11 (1 crítica, 2 altas) para 0, sem `--force` |
| #62, lock Python | `VERIFIED` | `uv.lock` com hashes é o que o CI instala; `pip-audit` lê o lock com os extras `dev`, `ai` e `docs` |
| #69, Ruff 0.17.5 | integrado | pin e pre-commit juntos |
| #70, pypdf 7 | integrado | limites novos de imagem, XFA e object streams; suíte inteira passa |
| #72, globals 17 | integrado | ESLint sem erro |
| #75, Actions | integrado | os quatro SHAs conferidos contra as tags oficiais |
| #71, google-genai 3 | `BLOCKED` | a major troca o cliente HTTP e a API padrão de `v1beta` para `v1`, sem os aliases `-latest`. Precisa de uma chamada real, e não há chave autorizada para teste |

### Exceção: Pillow, GHSA-rr9w-vmjp-9cg9

Moderada, publicada em 2026-12-22, atinge todas as versões e não tem correção lançada. Exige
`ImageMath` com divisão ou módulo sobre um TIFF hostil. O Pillow entra pelo reportlab, que o SotuHire
usa só para texto. A API e os módulos não importam `PIL`; quatro scripts de captura de mídia importam
`PIL.Image` para tratar PNGs gerados por eles mesmos, e nenhum usa `ImageMath`. Um teste falha se isso
mudar. Rever quando sair uma versão posterior à 13.0.0.

## Dados locais

| Item | Estado | Evidência |
| --- | --- | --- |
| SH-DEC-05, 06, 07, 08, 10, 11 | `VERIFIED` | `044e85b`; `tests/test_store_concurrency.py` (9 de 9 falhavam antes), `test_store_failure_is_not_empty.py`, `test_store_cross_process.py` |
| SH-DEC-09, busca em histórico grande | `VERIFIED` | `920ae7b`; `tests/test_universal_search.py` |
| #64, retirada do `LocalStore` | `VERIFIED` | `4eb4981`; cópia antes de importar, importação única e volta testadas em `tests/test_legacy_tracker_cards.py`. Perfil, fontes, Radar e concursos continuam em JSON com trava e escrita atômica, por decisão (ver "Pesquisa") |
| Editar um cartão antigo escondia os outros | `VERIFIED` | mesma correção, achado novo |
| Cinco stores liam arquivo danificado ou bloqueado como vazio e o próximo salvamento o apagava | `VERIFIED` | mesma correção, achado novo |

## Compatibilidade e ATS

| Item | Estado | Evidência |
| --- | --- | --- |
| SH-DEC-02, 03, 04 | `VERIFIED` | `9c71258`; `tests/test_term_matching.py`. O mesmo erro existia no Match, no Radar e no Tracker |
| PDF e DOCX lidos fora de ordem ou com partes omitidas | `VERIFIED` | `c58300b`; o que não pôde ser lido passou a ser informado |
| Uma nota só misturava leitura, estrutura e aderência | `VERIFIED` | `9ab348a`, `f3d85f5`; cada requisito mostra a linha do anúncio e a linha da pessoa |
| Um pedido ou uma vaga salva servia de prova de si mesmo | `VERIFIED` | `fed614f`; `tests/test_evidence_is_about_the_person.py` |
| Número de anos, nível, idioma, negação e curso não concluído eram ignorados | `VERIFIED` | `1c16bfd`, `19d4a66`; `tests/test_requirement_claims.py` |

## Extensão

Verificada com `scripts/verify_extension_modes.py`: o ZIP num Chromium real, nos três modos, com 67
verificações ([relatório](2026-12-extension-modes-report.json)). O mesmo script roda no CI.

| Item | Estado | Evidência |
| --- | --- | --- |
| #58, parear pelo cartão de status | `VERIFIED` | Modo B; a sessão expirada também oferece parear, em vez de dizer "offline" |
| #59, o Lab nomeia a vaga | `VERIFIED` | Modo C e `application-lab.spec.ts`; a vaga passou a ser escolhida numa lista |
| #60 / SH-DEC-12, IA e feedback pelo Companion | `VERIFIED` | Modo C grava o feedback; `tests/test_companion_app_bridge.py`. A permissão de host da porta 8787 saiu do manifesto |
| #61, título sem o botão injetado | `VERIFIED` | Modo A, página do GitHub sem JSON-LD |
| SH-DEC-16, JSON-LD sem limites | `VERIFIED` | `tests/test_extension_reliability_runtime.py`: profundidade, tamanho e várias vagas na página |
| Retomar o Lab e avançar a etapa 4 apagava a vaga da sessão | `VERIFIED` | achado novo; `application-lab.spec.ts` |

## Produto

| Item | Estado | Evidência |
| --- | --- | --- |
| Falha de leitura mostrada como lista vazia | `VERIFIED` | `tests/test_store_failure_is_not_empty.py`; `data-reliability.spec.ts` |
| #65, inglês em todas as telas e na API | `VERIFIED` | 26 de 26 páginas sem português solto; `catalog.test.ts` e `tests/test_api_english.py` falham com texto novo sem tradução |
| #66, acessibilidade | `PARTIAL` | ver "Interface"; falta leitor de tela real |
| UX-07, comparar vagas lado a lado | `VERIFIED` | `d3ce55f`; `tests/test_vacancy_comparison.py` |
| #73 / SH-DEC-13, checksums com fim de linha do Windows | `VERIFIED` | `tests/test_release_tooling.py` |
| SH-DEC-14, Copilot igual para qualquer objetivo | `VERIFIED` | `920ae7b` |
| Cockpit e Evidências não liam o Perfil | `VERIFIED` | `1c28be1`; `tests/test_profile_facts_in_career_state.py` |
| Vaga colada no Lab nunca era salva | `VERIFIED` | `9265bce`; jornada na API real |
| Rascunhos com afirmação que ninguém fez | `VERIFIED` | `769734b`; seis pessoas de áreas não usadas no desenvolvimento, 0 afirmações inventadas; `tests/test_draft_evaluation.py` |
| Portfólio sem editar nem remover | `VERIFIED` | `e74f4dd` |

### Destino dos itens `PARTIAL` de novembro (#67)

Códigos da [matriz de novembro](2026-11-completion-matrix.md).

| Item | Destino |
| --- | --- |
| C01, C02 (SH-AUD-018 e 019), Radar, GitHub e JSON sem leitura completa | lidos e corrigidos: `044e85b`, `4eb4981`, `6ab2957` e a auditoria abaixo |
| C04, código web inalcançável | `4d06ccd`: componentes e 26 pacotes removidos |
| C06, C08, legado JSON e transições do Tracker | `4eb4981`, `49fb5a0` |
| C07, `modules.matching` ↔ `modules.ai` | aceito: `matching` usa só os esquemas de `ai`, e a verificação de afirmações de `ai` usa as regras de `matching`; não há ciclo na importação. Mover os esquemas não mudaria nada para quem usa |
| C10, `plan(intent)` | `920ae7b` |
| C11, telas só em português | `a74c5a4`, `ae96ef4`; leitor de tela segue em #66 |
| C16, C17, C27, pesquisa e várias áreas | "Pesquisa" abaixo; casos de saúde, ofícios, ensino, direito e tecnologia nos testes de aderência |
| C22, documentos antigos | site e README refeitos em `f264631`; históricos ficam no arquivo, marcados como tal |
| UX-07, UX-08, UX-11 | `d3ce55f`, `c749415`, `1a1eb62` (11 jornadas contra a API e o SQLite reais, no CI) |

## Auditoria independente

Duas revisões separadas leram o código em `1a1eb62` num clone limpo, sem ver as conclusões de quem o
escreveu. Reproduziram 24 defeitos; outros 3 apareceram durante a correção. Todos têm teste que falhava
antes.

| Grupo | O que estava errado | Correção |
| --- | --- | --- |
| Prova de requisitos | número, nível, idioma, negação e desejo aceitos como prova; benefício do anúncio lido como exigência | `1c16bfd` |
| Identidade da vaga | vagas diferentes da mesma página viravam uma só; o Radar apagava anotações; edição simultânea se perdia | `49fb5a0` |
| Perfil → currículo | curso, licença e registro profissional sumiam; tarefa de um emprego ia para o seguinte; reimportar desfazia a edição; letras sumiam no PDF | `eb7f3af` |
| O que sai para IA | página privada do GitHub podia ir para o provedor; salvar um projeto ignorava a permissão | `6ab2957` |
| Local e instalação | cópia dos dados respondia 401; código de pareamento valia mais de uma vez; versões instaladas diferentes das testadas; fila da extensão perdia capturas | `6ab2957`, `f62ced8` |

`REFUTED` pelos revisores: DNS rebinding, pareamento por origem estranha, injeção de HTML no popup,
chave ao alcance da página, chave em URL ou erro, serviço aberto na rede, reenvio duplicado, Actions
sem SHA fixo, desfazer do Copilot sobre estado antigo.

### Segunda revisão

Um terceiro revisor, também num clone limpo, avaliou só as correções acima e escreveu as próprias frases
de teste com a resposta fixada antes de executar.

| Medida | Antes | Depois |
| --- | --- | --- |
| 100 frases de saúde, ofícios, ensino, administração e tecnologia | 77 certas | 100; hoje são `tests/test_adherence_review_set.py` |
| 60 frases inéditas, escritas depois das correções | 47 certas | 52 na primeira execução; 58 depois de corrigir o que elas mostraram |
| 6 anúncios inéditos com 50 requisitos | 10 perdidos, 2 inventados | nenhum perdido, nenhum inventado |

As 60 frases deixaram de ser inéditas na segunda medição: 52 de 60 é a estimativa para textos novos, sem
nenhum "atende" falso entre elas. O que foi corrigido (`3b87e8c`, `736271c`, `5e21d4a`, `0c1f480`, `181cfa8`):

- um título como "Documentos" ou "Certificações" encerrava a lista e escondia os requisitos seguintes;
- LinkedIn, Gupy e Indeed mudam o endereço a cada visita, e a mesma vaga virava dois cartões;
- "CNH A e B", "NR-06", "Habilitação D" e um nível dito para a lista inteira não eram entendidos;
- um JSON Resume importado colocava o próprio JSON no texto do currículo (defeito anterior à 2.2);
- no Word, o cargo escrito acima da empresa ia para o emprego anterior;
- fechar o terminal no Linux e no macOS deixava os serviços abertos;
- duas anotações feitas ao mesmo tempo: uma se perdia.

Limites que ficam, com exemplos: "Técnico agrícola" não prova "Técnico em Agropecuária"; "Camareira" não
prova "hotelaria"; "NR-35 a fazer" e "Pouco conhecimento de SAP" ainda contam como prova; o mesmo anúncio
aberto por um link do Glassdoor pode virar um segundo cartão. Um título desconhecido no meio dos
requisitos encerra a lista: é melhor deixar de ler um item do que cobrar um benefício como exigência.
## Uso das ferramentas Derivanta e Assertiva

| Ferramenta | Alvo | Resultado | Efeito |
| --- | --- | --- | --- |
| Derivanta Engine 0.1.0 | `d3ce55f`, 28 s, duas execuções iguais | 237 candidatos informativos | métrica sem uso e função duplicada removidas em `97fec71` |
| Derivanta Engine | cópia renomeada e teste perdido não eram apontados | lacuna da ferramenta | corrigida no repositório dela (PR 34) e reusada aqui: três candidatos novos, um corrigido em `41a592f` |
| Assertiva 1.10.0 | `d3ce55f`, 320 s | 1.175 testes aprovados | testes fracos reforçados |
| Assertiva | falha ao construir o pacote aparecia com o motivo errado | defeito da ferramenta | [corrigido](https://github.com/Soturine/Assertiva/pull/113) e reusado aqui: 1.171 aprovados |
| Assertiva, `apps/web` | `d3ce55f`, 146 s | Vitest e Playwright aprovados | esperas fixas trocadas por condições em specs do E2E |
| Derivanta Framework | `1a1eb62` | guia usado pelos revisores independentes | fez olhar resultado derivado antigo, jornada entre módulos e o ponto exato em que o dado sai |
| Derivanta Engine com a correção | versão 2.2.0 (`9387a08`), 23 s | 32 candidatos a mais que em `9265bce`, todos informativos: tabelas parecidas e funções de leitura de texto mais longas; o único "não referenciado" é chamado pelo MkDocs |
| Assertiva com a correção | versão 2.2.0 (`9387a08`), 668 s, com outras verificações ao mesmo tempo | 1.624 aprovados, 0 falhas. Dois testes que aceitavam qualquer exceção ficaram precisos. O alerta sobre o pacote instalado era da ferramenta: testes que leem arquivos do repositório ([issue 114](https://github.com/Soturine/Assertiva/issues/114)) |

As correções feitas nas ferramentas valem para qualquer projeto que as use: o Engine passou a apontar cópia
com nomes trocados e teste perdido, e a Assertiva a dizer por que um pacote não foi construído.

## Interface

Identidade, tokens e componentes: [ADR 006](../02-architecture/adrs/006-journey-navigation-and-editorial-design-system.md)
e [direção de design](../08-frontend/design-direction-2026-11.md). Mídia gerada do build de produção com
dados fictícios por `scripts/capture_readme_media.py` e `scripts/capture_extension_screenshots.py`.

Registro de acessibilidade (#66), no aplicativo real com dados fictícios: 26 rotas e suas abas em seis
combinações de idioma, tema e largura (320, 375, 768, 1024 e 1440 px); axe com as regras WCAG 2.2 A e AA sem
violações, nenhuma rolagem horizontal, nenhum erro de página. Teclado, foco, movimento reduzido e nomes
acessíveis têm testes no E2E. `NOT_RUN`: NVDA, VoiceOver e avaliação com pessoas.

## Pesquisa que mudou decisões

| Pergunta | Decisão |
| --- | --- |
| Um "score ATS" único é honesto? | Não: os sistemas diferem e não publicam a regra. O produto responde três perguntas separadas e cita a linha |
| IA para decidir aderência? | Não: a decisão é por regra, repetível e sem envio de dados; a IA só redige, e o texto é conferido contra os fatos |
| Trocar todos os JSON por SQLite? | Só onde havia escrita concorrente entre páginas e busca. Nos demais, trava e escrita atômica resolvem sem migração |
| Biblioteca de gráficos | Removida (414 kB); os gráficos são poucos e em HTML |
| google-genai 3 | Adiada: muda cliente HTTP e versão da API, e só uma chamada real prova que funciona |

## Prontidão da 2.2.0

Publicada em 2026-12-30: [release v2.2.0](https://github.com/Soturine/SotuHire/releases/tag/v2.2.0), no commit
`030774b`, com o CI, o CodeQL e o site verdes nesse commit. O ZIP do código da release foi instalado num Debian
limpo, sem Git, em 41 s, e os arquivos anexados foram baixados e conferidos com `SHA256SUMS`. O site foi aberto
página por página depois do deploy: 333 páginas e 480 links, sem erro. A tabela é da execução local.

A [2.2.1](https://github.com/Soturine/SotuHire/releases/tag/v2.2.1), do mesmo dia, no commit `9cfab39`, leva só a
correção de uma leitura atrasada que escondia na tela uma decisão salva. Ela foi publicada com o CI da `main`
vermelho nesse commit, por um erro no script de publicação, que devia ter parado. A falha era de um teste: ele
recarregava a página antes de a remoção de um projeto terminar. Com a remoção atrasada em 400 ms, o teste antigo
falha sempre e o corrigido passa.

| Verificação | Resultado |
| --- | --- |
| Testes Python no Windows 3.12 | 1.632 aprovados, 5 pulados (chave de provedor ou sinal de outro sistema) |
| Testes Python no Linux, 3.11 e 3.13 | aprovados; ver o CI para o commit final |
| Pyright, Ruff, ESLint, TypeScript | sem erro |
| Vitest | 70 aprovados |
| E2E em Chromium, Firefox e WebKit | aprovado; um teste do menu falhava 1 vez em 20 no Firefox por clicar durante a animação, corrigido e repetido 60 vezes; outro, que abre seis telas, estourava 30 s no Firefox com a máquina cheia e passou a ter 90 s, como o teste irmão |
| Jornadas contra a API e o SQLite reais | 11 de 11 |
| Extensão empacotada, num Chromium real | 67 de 67 |
| Sondas de segurança na API local em execução | 28 de 28 |
| `npm audit`, `pip-audit`, segredos, SBOM | limpos, com a exceção do Pillow descrita acima |
| Instalação limpa | Windows e Debian |
| Provedores de IA com chamada real | `NOT_RUN_REAL_PROVIDER` |
| Leitor de tela real | `NOT_RUN` |

**O que o primeiro CI do PR encontrou.** Três defeitos que a execução local não mostrava:

- o leitor de requisitos, novo nesta versão, travava com mil espaços seguidos numa linha (CodeQL). Passou a
  custo linear: vinte mil caracteres repetidos são lidos em segundos, com teste para sete caracteres;
- a verificação do pacote da extensão importava o app e falhava sem as bibliotecas instaladas;
- a verificação dos modos da extensão abria o painel em inglês no Linux, porque lá o navegador lê o idioma de
  uma variável do sistema, e lia o painel no instante em que ele se fechava. Era só a verificação; o
  painel estava certo.

**Risco que fica.** A aderência é feita por regras; frases fora do comum podem ser lidas errado, e por isso
cada resposta mostra a linha em que se apoia. O endereço único em `127.0.0.1` troca a sessão de quem usava
`localhost`.

**Voltar atrás.** Dados: Configurações, Dados, restaurar a cópia; os cartões JSON antigos não são apagados.
Código: a tag `v2.1.0` abre o mesmo banco, porque o schema continua 8. Site: reverter o merge publica de
novo a versão anterior.

## Para continuar

1. #66: NVDA nas jornadas principais, com pessoas.
2. #71: google-genai 3, com uma chave autorizada para uma chamada de teste.
3. Aviso quando duas abas editam o Perfil; lembretes que podem ser dispensados; relatório da extensão em
   inglês. A ordem e o motivo estão no [roadmap](../01-product/roadmap.md).

Para repetir: `pytest -n auto`, `npm run test:e2e:cross-browser` em `apps/web`,
`python scripts/run_real_api_e2e.py`, `python scripts/verify_extension_modes.py --out relatorio.json` e
`mkdocs build --strict`.
