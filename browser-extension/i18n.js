/* Languages of the extension. Portuguese is the source text everywhere, including what the service
   worker and SotuHire answer; EN holds the English one. `{0}`, `{1}` are values. */
globalThis.SotuHireI18n = (() => {
  const EN = {
    // popup
    "Conexão": "Connection",
    "Abrir o SotuHire": "Open SotuHire",
    "Parear": "Pair",
    "Verificar": "Check again",
    "Enviar agora": "Send now",
    "Ver": "View",
    "O que fazer": "What to do",
    "Vaga": "Job",
    "Projeto": "Project",
    "Configurações": "Settings",
    "Preparar candidatura": "Prepare application",
    "Salvar vaga": "Save job",
    "Outras ações com esta página": "Other actions with this page",
    "Comparar com o meu Perfil": "Compare with my Profile",
    "Mostra Match e ATS": "Shows Match and ATS",
    "Adicionar ao Tracker": "Add to the Tracker",
    "Acompanhar esta vaga": "Follow this job",
    "Abrir no Estúdio de Currículo": "Open in the Resume Studio",
    "Versão para esta vaga": "A version for this job",
    "Salvar como edital de concurso": "Save as a public exam notice",
    "Você revisa antes de importar": "You review it before importing",
    "Copiar o texto da página": "Copy the page text",
    "Funciona sem o SotuHire": "Works without SotuHire",
    "Trazer candidaturas que já enviei": "Bring in applications I already sent",
    "Abra a lista de candidaturas no site da vaga. A extensão lê só as que estão na tela.":
      "Open the list of applications on the job site. The extension reads only the ones on screen.",
    "Enviar as desta página": "Send the ones on this page",
    "Juntar esta página ao lote": "Add this page to the batch",
    "Enviar o lote": "Send the batch",
    "Enviar o lote ({0} candidatura)": "Send the batch ({0} application)",
    "Enviar o lote ({0} candidaturas)": "Send the batch ({0} applications)",
    "Capturas esperando envio": "Captures waiting to be sent",
    "Nada esperando. O que você salvar com o SotuHire fechado aparece aqui.":
      "Nothing waiting. What you save while SotuHire is closed shows up here.",
    "Baixar cópia": "Download a copy",
    "Trazer cópia": "Bring a copy back",
    "Arquivo com capturas": "File with captures",
    "Descartar": "Discard",
    "Descartar {0}": "Discard {0}",
    "{0} captura esperando envio": "{0} capture waiting to be sent",
    "{0} capturas esperando envio": "{0} captures waiting to be sent",
    "Mudar": "Change",
    "Ler mais arquivos e commits": "Read more files and commits",
    "Demora mais e usa mais da cota pública do GitHub":
      "Takes longer and uses more of GitHub's public quota",
    "A página trouxe dados que o SotuHire não aceita ({0}). Nada foi salvo.":
      "The page brought data SotuHire does not accept ({0}). Nothing was saved.",
    "{0} candidaturas enviadas.": "{0} applications sent.",
    "Analisar este projeto": "Analyze this project",
    "Salvar no SotuHire": "Save to SotuHire",
    "Do GitHub, vai para a IA só o que ele mostra a qualquer pessoa: README, arquivos, commits e linguagens. De outra página, vai o texto que está na tela. Projetos salvos ficam em Fontes e Captura; nada entra no seu Perfil sem você confirmar.":
      "From GitHub, AI gets only what it shows to anyone: README, files, commits and languages. From another page, it gets the text on screen. Saved projects stay in Sources & Capture; nothing enters your Profile until you confirm it.",
    "O GitHub não confirmou que esta página é pública, então nada foi enviado para IA.":
      "GitHub did not confirm that this page is public, so nothing was sent to AI.",
    "Quem analisa os projetos": "Who analyzes the projects",
    "Análise feita por": "Analysis by",
    "Análise por: {0}": "Analysis by: {0}",
    "Análise por": "Analysis by",
    "IA configurada no SotuHire": "AI set up in SotuHire",
    "Regras no navegador, sem IA": "Rules in the browser, no AI",
    "Google Gemini, com a minha chave": "Google Gemini, with my key",
    "OpenAI, com a minha chave": "OpenAI, with my key",
    "Chave": "Key",
    "Obter uma chave no site oficial": "Get a key on the official site",
    "Cole sua chave aqui": "Paste your key here",
    "Mostrar": "Show",
    "Guardar neste navegador": "Keep in this browser",
    "Sem marcar, a chave some quando o navegador fechar":
      "If unchecked, the key is gone when the browser closes",
    "Salvar e testar": "Save and test",
    "Remover chave": "Remove key",
    "Modelo": "Model",
    "Atualizar lista": "Refresh list",
    "Aparência": "Appearance",
    "Idioma": "Language",
    "O do navegador": "Same as the browser",
    "Tema": "Theme",
    "O do sistema": "Same as the system",
    "Claro": "Light",
    "Escuro": "Dark",
    "Conexão e versões": "Connection and versions",
    "Parear de novo": "Pair again",
    "O que a extensão recebe": "What the extension receives",
    "Ajuda e privacidade": "Help and privacy",
    "O SotuHire precisa estar aberto?": "Does SotuHire need to be open?",
    "Para copiar texto e analisar projetos públicos, não. Para salvar vagas e comparar com o seu Perfil, sim. O que você salvar antes fica guardado aqui e é enviado depois.":
      "Not to copy text or analyze public projects. Yes to save jobs and compare them with your Profile. What you save before that is kept here and sent later.",
    "Como abrir o SotuHire?": "How do I open SotuHire?",
    "Na pasta do SotuHire, rode": "In the SotuHire folder, run",
    ". Depois volte aqui e use Parear.": ". Then come back here and use Pair.",
    "O que sai do meu computador?": "What leaves my computer?",
    "Nada, a menos que você analise um projeto: os dados públicos vêm do GitHub e, se você escolher Gemini ou OpenAI, vão para esse serviço com a sua chave.":
      "Nothing, unless you analyze a project: its public data comes from GitHub and, if you choose Gemini or OpenAI, goes to that service with your key.",
    "O que a extensão nunca faz?": "What does the extension never do?",
    "Não envia candidatura, não preenche formulário, não passa por login e não lê páginas em segundo plano.":
      "It never submits applications, fills in forms, gets past logins or reads pages in the background.",
    // connection
    "Verificando…": "Checking…",
    "Modo independente": "Standalone mode",
    "O SotuHire está fechado. O que você salvar fica guardado aqui e é enviado depois.":
      "SotuHire is closed. What you save is kept here and sent later.",
    "SotuHire aberto, falta o pareamento": "SotuHire is open, not paired yet",
    "Um clique, e vale até você fechar o navegador.":
      "One click, and it lasts until you close the browser.",
    "Atualização necessária": "Update needed",
    "SotuHire conectado": "Connected to SotuHire",
    "O que você salvar vai direto para o seu computador.":
      "What you save goes straight to your computer.",
    "Extensão {0}, SotuHire {1}, API {2}: {3}.": "Extension {0}, SotuHire {1}, API {2}: {3}.",
    "compatível": "compatible",
    "incompatível": "not compatible",
    "As versões aparecem aqui quando o SotuHire está conectado.":
      "The versions show up here when SotuHire is connected.",
    "Extensão {0}": "Extension {0}",
    "Extensão pareada": "Extension paired",
    "Vale até você fechar o navegador.": "It lasts until you close the browser.",
    // the page
    "Lendo a página…": "Reading the page…",
    "Página sem título": "Untitled page",
    "Cargo": "Title",
    "Empresa": "Company",
    "Local": "Location",
    "Descrição": "Description",
    "do site": "from the site",
    "a conferir": "check it",
    "não achei": "not found",
    "Lido dos dados que o próprio site publica sobre a vaga.":
      "Read from the data the site itself publishes about the job.",
    "O site não publica os dados da vaga. Li o texto da tela: confira cargo e empresa no SotuHire.":
      "The site does not publish the job's data. I read the text on screen: check the title and company in SotuHire.",
    "O anúncio parece estar dentro de um quadro de {0}. Abra-o em uma aba própria para ler tudo.":
      "The posting seems to be inside a frame from {0}. Open it in its own tab to read all of it.",
    "O navegador não deixa extensões lerem esta página. Abra o anúncio em uma aba comum.":
      "The browser does not let extensions read this page. Open the posting in a regular tab.",
    "A página não respondeu. Recarregue a aba e tente de novo.":
      "The page did not answer. Reload the tab and try again.",
    "Repositório do GitHub": "GitHub repository",
    "Perfil do GitHub": "GitHub profile",
    "Não é um repositório nem perfil do GitHub: será lida como portfólio.":
      "Not a GitHub repository or profile: it will be read as a portfolio.",
    // outcomes
    "Fechar": "Close",
    "Processando…": "Working…",
    "Pronto": "Done",
    "Guardada neste navegador": "Kept in this browser",
    "Não foi possível concluir": "Could not finish",
    "O SotuHire está fechado. Assim que você abrir e parear, ela é enviada.":
      "SotuHire is closed. As soon as you open and pair it, this is sent.",
    "Falta parear a extensão. Use o botão Parear, no topo.":
      "The extension is not paired. Use the Pair button at the top.",
    "O SotuHire demorou demais para responder.": "SotuHire took too long to answer.",
    "O serviço de IA demorou demais para responder.": "The AI service took too long to answer.",
    "O SotuHire está ocupado agora.": "SotuHire is busy right now.",
    "O SotuHire está fechado.": "SotuHire is closed.",
    "1 captura enviada.": "1 capture sent.",
    "{0} capturas enviadas.": "{0} captures sent.",
    "{0} capturas enviadas; {1} ainda esperam.": "{0} captures sent; {1} still waiting.",
    "Nada foi enviado: {0}": "Nothing was sent: {0}",
    "tente de novo em instantes.": "try again in a moment.",
    "Não há nada esperando.": "There is nothing waiting.",
    "Cópia baixada": "Copy downloaded",
    "O arquivo não leva nenhuma chave.": "The file carries no keys.",
    "Cópia trazida": "Copy brought back",
    "Repetidas foram juntadas.": "Repeated ones were merged.",
    "Não foi possível ler o arquivo": "Could not read the file",
    "Escolha uma cópia baixada por esta extensão.": "Choose a copy downloaded by this extension.",
    "Arquivo de fila incompatível.": "This file is not a copy from this extension.",
    "Projeto público": "Public project",
    "Lista de candidaturas": "List of applications",
    "Edital": "Exam notice",
    "Ver em Fontes e Captura": "See it in Sources & Capture",
    "Ver no Tracker": "See it in the Tracker",
    "Revisar e importar": "Review and import",
    "Não encontrei uma lista de candidaturas nesta página.":
      "I found no list of applications on this page.",
    "{0} novas no lote": "{0} new in the batch",
    "O lote tem {0} candidaturas. Passe para a próxima página ou envie.":
      "The batch has {0} applications. Go to the next page or send it.",
    "O SotuHire não confirmou que salvou a vaga.":
      "SotuHire did not confirm that it saved the job.",
    "Vaga aberta no SotuHire": "Job open in SotuHire",
    "Texto copiado": "Text copied",
    "Cole em Oportunidades, Vaga, no SotuHire ou onde quiser.":
      "Paste it in Opportunities, Job, in SotuHire or wherever you like.",
    "Um resumo do seu Perfil": "A summary of your Profile",
    "Nada do seu Perfil": "Nothing from your Profile",
    "Preencha o Perfil no SotuHire para comparar vagas.":
      "Fill in your Profile in SotuHire to compare jobs.",
    "Currículo, contatos e dados sensíveis nunca vêm para a extensão.":
      "Your resume, contacts and sensitive data never come to the extension.",
    "Falha de conexão": "Connection failed",
    "Falha desconhecida.": "Unknown failure.",
    // AI and keys
    "Usa a IA e as permissões que você escolheu no SotuHire. Com ele fechado, a análise sai por regras.":
      "Uses the AI and permissions you chose in SotuHire. While it is closed, the analysis is made by rules.",
    "Sempre o mesmo resultado para a mesma página. Não usa chave nem serviço externo.":
      "Always the same result for the same page. No key and no outside service.",
    "Os dados públicos do projeto vão para o Google, com a sua chave.":
      "The project's public data goes to Google, with your key.",
    "Os dados públicos do projeto vão para a OpenAI, com a sua chave.":
      "The project's public data goes to OpenAI, with your key.",
    "Nenhuma chave salva.": "No key saved.",
    "Chave guardada neste navegador.": "Key kept in this browser.",
    "Chave ativa até o navegador fechar.": "Key active until the browser closes.",
    "Lista oficial de {0}.": "Official list from {0}.",
    "A chave funciona": "The key works",
    "{0} modelos disponíveis.": "{0} models available.",
    "Chave removida": "Key removed",
    "Ela não está mais neste navegador.": "It is no longer in this browser.",
    "Lista atualizada": "List refreshed",
    "Análise local": "Local analysis",
    "A chave parece incompleta.": "The key looks incomplete.",
    "A chave funciona, mas não dá acesso a nenhum modelo de texto.":
      "The key works, but gives access to no text model.",
    "Salve sua chave para ver a lista atual de modelos.":
      "Save your key to see the current list of models.",
    "Não foi possível atualizar a lista de modelos: {0}":
      "Could not refresh the list of models: {0}",
    "Salve sua chave {0} em Configurações.": "Save your {0} key in Settings.",
    "Serviço de IA desconhecido.": "Unknown AI service.",
    "O serviço de IA respondeu HTTP {0} sem conteúdo legível.":
      "The AI service answered HTTP {0} with nothing readable.",
    "O serviço de IA respondeu sem conteúdo.": "The AI service answered with nothing.",
    "O serviço de IA respondeu fora do formato pedido.":
      "The AI service did not answer in the requested format.",
    "Não foi possível abrir o cofre local da extensão.":
      "Could not open the extension's local vault.",
    "Não foi possível ler o cofre local da extensão.":
      "Could not read the extension's local vault.",
    "Não foi possível salvar no cofre local da extensão.":
      "Could not save to the extension's local vault.",
    "Não foi possível limpar o cofre local da extensão.":
      "Could not clear the extension's local vault.",
    // the project report
    "SotuHire Insight: análise de {0}": "SotuHire Insight: analysis of {0}",
    "Analisar este repositório": "Analyze this repository",
    "Analisar este perfil": "Analyze this profile",
    "Para a IA vai só o que o GitHub mostra a qualquer pessoa: README, arquivos, commits e linguagens.":
      "AI gets only what GitHub shows to anyone: README, files, commits and languages.",
    "Lendo README, arquivos e commits públicos…": "Reading the public README, files and commits…",
    "Copiar resumo": "Copy summary",
    "Baixar relatório": "Download report",
    "Resumo copiado.": "Summary copied.",
    "Enviando para o SotuHire…": "Sending to SotuHire…",
    "Projeto salvo. Está em Fontes e Captura, para você revisar.":
      "Project saved. It is in Sources & Capture for you to review.",
    "Nota {0}/100": "Score {0}/100",
    "{0} recebeu nota {1}/100.": "{0} scored {1}/100.",
    "{0} recebeu nota {1}/100. Tecnologias encontradas: {2}. Arquivos centrais: {3}.":
      "{0} scored {1}/100. Technologies found: {2}. Main files: {3}.",
    "Projeto {0} usa {1}.": "Project {0} uses {1}.",
    "Documentação útil para entendimento e uso.": "The documentation helps people understand and use it.",
    "Estrutura do projeto transmite organização.": "The project structure looks organized.",
    "Há sinais visíveis de testes.": "There are visible signs of tests.",
    "Mensagens de commit comunicam mudanças com clareza.": "Commit messages describe changes clearly.",
    "Stack técnica detectável e rastreável.": "The tech stack can be detected and traced.",
    "README/documentação precisa explicar melhor instalação, uso e decisões.":
      "The README or docs should explain installation, use and decisions better.",
    "Estrutura do projeto oferece poucos sinais arquiteturais.":
      "The project structure gives few signs of architecture.",
    "Não foram encontrados sinais suficientes de testes.": "Not enough signs of tests were found.",
    "Mensagens de commit podem ser mais específicas e consistentes.":
      "Commit messages could be more specific and consistent.",
    "Stack técnica pouco evidente na página analisada.":
      "The tech stack is hard to see on the analyzed page.",
    "O relatório completo abre no botão SotuHire Insight, na própria página.":
      "The full report opens from the SotuHire Insight button on the page itself.",
    "Feita por regras no navegador, sem IA.": "Made by rules in the browser, without AI.",
    "Feita por regras no navegador, sem IA. {0}": "Made by rules in the browser, without AI. {0}",
    "Feita pelas regras do SotuHire, sem IA.": "Made by SotuHire's rules, without AI.",
    "Feita pelas regras do SotuHire, sem IA. {0}": "Made by SotuHire's rules, without AI. {0}",
    "A IA configurada no SotuHire falhou. Confira a chave e a cota em Configurações.":
      "The AI set up in SotuHire failed. Check the key and the quota in Settings.",
    "A página é longa: a IA leu {0} dos {1} caracteres.":
      "The page is long: AI read {0} of its {1} characters.",
    "Feita por {0}, modelo {1}.": "Made by {0}, model {1}.",
    "Li {0} caracteres de README, {1} arquivos e {2} commits.":
      "I read {0} characters of README, {1} files and {2} commits.",
    "A API do GitHub não ajudou ({0}): li só o que está na tela.":
      "The GitHub API did not help ({0}): I read only what is on screen.",
    "Arquitetura": "Architecture",
    "Profundidade": "Depth",
    "Manutenção": "Maintenance",
    "Para recrutadores": "For recruiters",
    "Tecnologias encontradas": "Technologies found",
    "Pontos fortes": "Strengths",
    "Pontos fracos": "Weaknesses",
    "Inconsistências": "Inconsistencies",
    "O que melhorar primeiro": "What to improve first",
    "Frases para o currículo": "Lines for the resume",
    "São sugestões: use só o que você fez e consegue explicar.":
      "These are suggestions: use only what you did and can explain.",
    "Prompt {0}, versão {1}.": "Prompt {0}, version {1}.",
    "Este resultado ajudou?": "Did this result help?",
    "A resposta fica no seu SotuHire. Nada do projeto vai junto.":
      "The answer stays in your SotuHire. Nothing about the project goes with it.",
    "Útil e aceito": "Useful and accepted",
    "Útil após editar": "Useful after editing",
    "Não útil": "Not useful",
    "Afirma algo sem prova": "Claims something without proof",
    "Avaliação registrada no seu SotuHire.": "Rating recorded in your SotuHire.",
    "Só análises feitas pela IA do SotuHire recebem avaliação.":
      "Only analyses made by SotuHire's AI can be rated.",
    "Feedback inválido.": "Invalid rating.",
    "README oferece contexto útil.": "The README gives useful context.",
    "A estrutura do projeto é organizada.": "The project structure is organized.",
    "Commits comunicam mudanças com clareza.": "Commits describe changes clearly.",
    "README precisa explicar melhor instalação e uso.":
      "The README should explain installation and use better.",
    "Poucos sinais de arquitetura visíveis.": "Few visible signs of architecture.",
    "Mensagens de commit podem ser mais específicas.": "Commit messages could be more specific.",
    "Prioridade {0}: {1}": "Priority {0}: {1}",
    "Projeto {0} demonstra {1}.": "Project {0} shows {1}.",
    "Repositório público": "Public repository",
    "Análise concluída pelo SotuHire.": "Analysis finished by SotuHire.",
    "GitHub público: HTTP {0}": "Public GitHub: HTTP {0}",
    // the service worker and SotuHire
    "A extensão parou de responder. Feche e abra este painel.":
      "The extension stopped answering. Close and open this panel.",
    "A extensão foi atualizada. Recarregue esta página.":
      "The extension was updated. Reload this page.",
    "Pareie a extensão com o SotuHire.": "Pair the extension with SotuHire.",
    "A porta 8765 está ocupada por outro programa.": "Port 8765 is taken by another program.",
    "O SotuHire respondeu HTTP {0}.": "SotuHire answered HTTP {0}.",
    "Origem da mensagem não reconhecida.": "Unknown message origin.",
    "Esta ação só pode ser feita pelo popup da extensão.":
      "Only the extension's popup can do this.",
    "Endereço do SotuHire não permitido.": "This SotuHire address is not allowed.",
    "Ação da extensão não reconhecida.": "Unknown extension action.",
    "Vaga salva no SotuHire.": "Job saved to SotuHire.",
    "Vaga comparada com o seu Perfil.": "Job compared with your Profile.",
    "Vaga salva. Preencha o seu Perfil no SotuHire para comparar.":
      "Job saved. Fill in your Profile in SotuHire to compare it.",
    "Vaga no Tracker.": "Job in the Tracker.",
    "Edital salvo para você revisar.": "Exam notice saved for you to review.",
    "Projeto salvo no SotuHire.": "Project saved to SotuHire.",
    "Projeto analisado. Nada foi salvo.": "Project analyzed. Nothing was saved.",
    "Repositório analisado pelo SotuHire.": "Repository analyzed by SotuHire.",
    "Feedback registrado.": "Rating recorded.",
    "A vaga mudou; análises, variante e kit anteriores devem ser recalculados.":
      "The job changed; earlier analyses, resume version and kit should be redone.",
    "{0} candidaturas processadas: {1} novas e {2} já existentes.":
      "{0} applications processed: {1} new and {2} already there.",
    "SotuHire Local Companion disponível.": "SotuHire Local Companion available.",
    "Extensão {0} é anterior ao mínimo suportado.":
      "Extension {0} is older than the minimum supported.",
    "Extensão {0} é mais nova que a versão testada.":
      "Extension {0} is newer than the tested version.",
    "Perfil local ainda sem resumo seguro ativo.": "The local Profile has no safe summary yet.",
    "Resumo seguro disponível no backend local.":
      "A safe summary is available in the local SotuHire.",
    "Este Companion foi iniciado sem os serviços do SotuHire. Inicie-o com python -m modules.local_api.server.":
      "This Companion was started without the SotuHire services. Start it with python -m modules.local_api.server.",
    "Os dados locais estão ocupados ou precisam de recuperação. Nada foi gravado; tente de novo ou abra Privacidade no SotuHire.":
      "The local data is busy or needs recovery. Nothing was written; try again or open Privacy in SotuHire.",
    "Pareamento local obrigatório.": "Local pairing required.",
    "Muitas requisições locais.": "Too many local requests.",
    "Tempo limite da requisição excedido.": "The request timed out.",
    "A Local API aceita somente localhost.": "The Local API only accepts localhost.",
    "A Local Companion API deve usar 127.0.0.1.": "The Local Companion API must use 127.0.0.1.",
    "A captura deve usar uma URL HTTP ou HTTPS.": "The capture must use an HTTP or HTTPS URL.",
    "Captura não encontrada após análise.": "Capture not found after the analysis.",
    "Captura não encontrada.": "Capture not found.",
    "Content-Type não aceito.": "Content-Type not accepted.",
    "Endpoint não encontrado.": "Endpoint not found.",
    "Host local inválido.": "Invalid local host.",
    "Idempotency key inválida.": "Invalid idempotency key.",
    "Idempotency key já usada com outro payload.":
      "Idempotency key already used with another payload.",
    "O corpo da requisição excede o limite.": "The request body is over the limit.",
    "O corpo deve ser um objeto JSON.": "The body must be a JSON object.",
    "Origem de pairing não autorizada.": "Pairing origin not allowed.",
    "Origem não autorizada.": "Origin not allowed.",
    "Payload local inválido.": "Invalid local payload.",
    "Use {0} em {1}.": "Use {0} on {1}.",
  };

  const resolveLocale = (preference) => {
    if (preference === "pt-BR" || preference === "en-US") return preference;
    return globalThis.navigator?.language?.toLowerCase().startsWith("pt") ? "pt-BR" : "en-US";
  };
  const resolveTheme = (preference) => {
    if (preference === "light" || preference === "dark") return preference;
    return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  };

  const fill = (source, values = []) =>
    values.length ? source.replace(/\{(\d)\}/g, (_match, index) => String(values[index] ?? "")) : source;

  // Texts that arrive already filled ("3 capturas enviadas.") are matched by their fixed part.
  const PATTERNS = Object.entries(EN)
    .filter(([source]) => /\{\d\}/.test(source))
    .map(([source, english]) => {
      const fixed = source.split(/\{\d\}/).map((part) => part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
      return [new RegExp(`^${fixed.join("([\\s\\S]*?)")}$`), english];
    });

  const translate = (source, locale, values = []) => {
    if (locale !== "en-US" || !source) return fill(source, values);
    const inEnglish = values.map((value) =>
      typeof value === "string" ? translate(value, locale) : value,
    );
    if (Object.hasOwn(EN, source)) return fill(EN[source], inEnglish);
    if (!values.length) {
      for (const [pattern, english] of PATTERNS) {
        const match = source.match(pattern);
        if (match) return fill(english, match.slice(1).map((value) => translate(value, locale)));
      }
    }
    return fill(source, values);
  };

  return { EN, fill, translate, resolveLocale, resolveTheme };
})();
