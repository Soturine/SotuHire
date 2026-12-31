# SotuHire Companion

Extensão para Chrome e outros navegadores baseados em Chromium. Você abre a página de uma vaga e
clica em **Salvar vaga**: ela vai para o SotuHire no seu computador, com cargo, empresa, local e
descrição.

Ela não se candidata, não faz login e não lê nada enquanto você não clicar.

![Do anúncio ao SotuHire: guardar, parear, enviar e comparar](../docs/assets/media/extension-flow.gif)

[Ver em vídeo](../docs/assets/media/extension-flow.webm)

## Instalar

1. Baixe e extraia o ZIP da extensão, ou use a pasta `browser-extension/` deste repositório.
2. No navegador, abra `chrome://extensions`.
3. Ligue o **Modo do desenvolvedor**, no canto superior direito.
4. Clique em **Carregar sem compactação** e escolha a pasta.
5. Clique no ícone de quebra-cabeça ao lado do endereço e fixe o SotuHire.

A extensão ainda não está na Chrome Web Store. Precisa do Chromium 111 ou mais novo e foi
testada no Chromium 161 e no Edge 159; Firefox e Safari não são compatíveis, e o Brave não foi testado.

## Usar

### Com o SotuHire fechado

A extensão já serve para três coisas:

- **Salvar uma vaga.** Ela fica guardada no navegador e é enviada quando você abrir o SotuHire.
- **Copiar o texto da página.**
- **Analisar um projeto público do GitHub**, com regras simples ou com a sua chave do Gemini ou da
  OpenAI.

![Vaga guardada com o SotuHire fechado](../docs/assets/screenshots/extension/capture-offline.png)

### Com o SotuHire aberto

Na pasta do projeto:

```bash
python start.py
```

Depois clique no ícone da extensão e em **Parear**. É um clique, e vale até você fechar o navegador.
O que estava guardado é enviado na hora.

| Ação | O que acontece |
| --- | --- |
| **Salvar vaga** | A vaga entra em Fontes e Captura. |
| **Preparar candidatura** | Salva a vaga e abre o Application Lab com ela. |
| **Comparar com o meu Perfil** | Mostra Match e ATS, calculados só com fatos que você confirmou. Sem Perfil, avisa em vez de dar nota. |
| **Adicionar ao Tracker** | Cria o cartão da candidatura. Repetir não duplica. |
| **Abrir no Estúdio de Currículo** | Abre uma versão do currículo para essa vaga. |
| **Salvar como edital de concurso** | Guarda o edital para você revisar antes de importar. |
| **Trazer candidaturas que já enviei** | Lê a lista de candidaturas aberta na tela, uma página por vez. |

### O que ela leu da página

Antes de salvar, a extensão mostra de onde veio cada campo:

- **do site**: o próprio site publica o dado da vaga;
- **a conferir**: ela leu o texto da tela e pode ter errado;
- **não achei**: complete depois, no SotuHire.

![Campos lidos do texto da tela, a conferir](../docs/assets/screenshots/extension/capture-visible-text.png)

### Projetos do GitHub

Em perfis e repositórios públicos aparece o botão **SotuHire Insight**. O relatório mostra pontos
fortes, lacunas e o que pode ir para o currículo, e diz quem fez a análise e o que foi lido.
Analisar não salva nada. Se você salvar, o projeto espera sua confirmação antes de contar como
prova, porque o repositório pode ser de outra pessoa.

![Relatório de um repositório público](../docs/assets/screenshots/extension/github-analysis-modal.png)

## Escolher quem analisa os projetos

Em **Configurações**:

| Opção | Precisa de | O que sai do computador |
| --- | --- | --- |
| IA configurada no SotuHire | SotuHire aberto e pareado | O que você permitiu nas configurações do SotuHire |
| Regras no navegador, sem IA | Nada | Só consultas públicas ao GitHub |
| Google Gemini, com a minha chave | Chave sua | Dados públicos do projeto, para o Google |
| OpenAI, com a minha chave | Chave sua | Dados públicos do projeto, para a OpenAI |

Se a opção escolhida falhar, o relatório é feito pelas regras e diz por quê.

De uma página do GitHub, a IA recebe só o que a API pública responde sem login. Num repositório
privado aberto na sua conta, essa consulta falha e nada é enviado: a análise fica nas regras, no seu
navegador. De outra página, vai o texto que está na tela, e só quando você clica em analisar. Salvar
um projeto não chama IA.

A sua chave some quando o navegador fecha, a menos que você marque **Guardar neste navegador**. Ela
nunca vai para a página aberta nem para o SotuHire. **Remover chave** apaga tudo. Guardar no
navegador isola a chave das páginas, mas não a protege de quem usa a sua conta no computador.

## Resolver problemas

| O que aparece | O que fazer |
| --- | --- |
| **Modo independente** | O SotuHire está fechado. Abra-o e clique em **Verificar**. Nada se perde enquanto isso. |
| **SotuHire aberto, falta o pareamento** | Clique em **Parear**. É preciso repetir quando o navegador é reaberto. |
| Capturas esperando envio | Pareie, ou clique em **Enviar agora**. Você também pode baixar uma cópia ou descartar. |
| A página não pode ser lida | O navegador protege páginas como `chrome://` e a loja de extensões. Abra a página da vaga. |
| O botão SotuHire Insight não aparece | Recarregue a página do GitHub. |
| Cargo ou empresa errados | O site não publica esses dados. Corrija no SotuHire, em Fontes e Captura. |
| As versões não combinam | Em **Configurações**, abra **Conexão e versões**. |

## Privacidade

A extensão não captura senha, cookie, sessão nem dados ocultos da página, não resolve CAPTCHA, não
percorre listas sozinha e não envia candidatura, documento ou mensagem.

| Permissão | Para quê |
| --- | --- |
| Página atual (`activeTab`, `scripting`) | Ler a página depois do seu clique |
| Armazenamento (`storage`) | Preferências e capturas à espera |
| `127.0.0.1:8765` | Falar com o SotuHire no seu computador |
| `github.com`, `api.github.com` | Botão Insight e dados públicos, sem usar o seu login |
| APIs do Gemini e da OpenAI | Só quando você escolhe usar a sua chave |

Remover a extensão apaga o que está no navegador. O que já foi enviado continua no SotuHire. O texto
completo está na [política de privacidade](store/privacy-policy.md).

## Para quem desenvolve

```bash
python scripts/package_extension.py                       # gera e confere o ZIP
pytest -q -k "extension or browser"                       # contratos e runtimes em Node
cd apps/web && npx vite build && cd ../..
python scripts/verify_extension_modes.py --out report.json --screenshots shots/
python scripts/capture_extension_screenshots.py           # imagens e vídeo desta página
```

`verify_extension_modes.py` carrega o ZIP num Chromium real, abre o popup de verdade e usa um
diretório de dados descartável. Resultado na 0.12.1
([relatório](../docs/00-audit/2026-12-extension-modes-report.json)):

| Modo | Verificações |
| --- | --- |
| A: SotuHire fechado | 29 de 29 |
| Gemini e OpenAI, com respostas simuladas | 11 de 11 |
| B: SotuHire aberto, site fechado | 19 de 19 |
| C: site, API e extensão juntos | 10 de 10 |

As páginas de vaga e as respostas do GitHub, do Gemini e da OpenAI são simuladas. Nenhuma chamada
real a provider de IA foi feita.

- [Como a extensão conversa com o SotuHire](../docs/02-architecture/local-companion-api.md)
- [Regras de captura](../docs/03-business-rules/browser-assisted-capture-rules.md)
- [Testes da extensão](../docs/09-testing/browser-extension-testing.md)
- [Publicação na Chrome Web Store](../docs/07-development/chrome-web-store-extension.md)
