# ADR 006: navegação por jornada e design system editorial

- Estado: aceito (2026-11, CP-UX00)
- Contexto: [direção de design](../../08-frontend/design-direction-2026-11.md)

## Contexto

A interface tinha três listas de telas independentes: o menu lateral (`app-shell.tsx`), a busca
(`command-palette.tsx`, com 4 telas em inglês) e o metadado de rotas (`route-metadata.ts`, usado pela
ajuda). Uma tela nova precisava entrar nas três, e a busca já tinha ficado para trás. A navegação era
agrupada por módulo técnico, e o visual era o de um painel SaaS genérico.

## Decisão

1. `src/lib/navigation.ts` é o único registro de telas navegáveis, agrupadas por jornada (Hoje, Quem
   eu sou, Currículos, Oportunidades, Candidaturas, Sistema). Menu, barra mobile, cabeçalho e busca
   leem dele. Rotas e endereços não mudam.
2. Busca sem acento e com ranking explicável em `src/lib/search.ts`, usada pela paleta e pela ajuda.
3. Tokens de cor, tipografia e motion em `styles.css`, com variantes `-strong` para texto sobre
   superfícies nos dois temas.
4. Fontes OFL auto-hospedadas via `@fontsource` (Source Serif 4, IBM Plex Sans, IBM Plex Mono),
   versões exatas: o app continua local-first e funciona offline; nenhuma requisição a CDN de fontes.

## Alternativas

- Biblioteca de animação (Motion for React): não adicionada. CSS e `tw-animate-css` cobrem entrada,
  saída e abertura de grupo; reavaliar só se uma interação precisar de layout compartilhado ou gesto.
- Fontes do sistema: sem custo de bundle, mas sem identidade e com métricas diferentes por sistema
  operacional, o que muda quebras de linha entre máquinas.

## Consequências

- Cada fonte custa um arquivo `woff2` por faixa Unicode usada (latin e latin-ext); medido no
  CP-UX01.
- Testes: `search.test.ts` exige que toda tela do registro seja encontrável pelo próprio rótulo.

## Revisão (CP-UX01B, 2026-11)

A paleta "papel e tinta" do CP-UX01 foi substituída por uma híbrida (detalhes e comparação na
[direção de design](../../08-frontend/design-direction-2026-11.md#correcao-de-rumo-cp-ux01b-adendo-v52)):
barra marinho como ilha de tema escuro, superfícies em camadas (`canvas`, `surface`,
`surface-raised`, `surface-muted`, `surface-accent`, `surface-interactive`), petróleo como cor de
marca, gradiente reservado ao hero e a ações principais. Os itens 1 a 4 da decisão continuam
valendo; o nome "editorial" passa a valer só para a tipografia dos títulos.

## Revisão (2026-12, identidade em torno da prova)

- As fontes passam a ser Atkinson Hyperlegible Next (interface e títulos), Atkinson Hyperlegible
  Mono (código e identificadores) e Source Serif 4, reservada ao que vem dos documentos da pessoa ou do
  anúncio, nunca ao que o SotuHire diz. Todas variáveis, OFL e empacotadas. A Atkinson foi
  desenhada para distinguir letras parecidas, o que importa em nomes, registros e datas. IBM Plex saiu.
- A cor segue o estado da prova: confirmado, a confirmar, sem prova. Nenhuma tela usa só a cor para dizer
  isso; sempre há texto ou ícone.
- Páginas longas (Radar, Fontes, Configurações) viraram abas.
- Gráficos são HTML; a biblioteca de gráficos (414 kB) saiu.

Os itens 1 a 3 da decisão continuam valendo. Implementação em `1c93067`.
