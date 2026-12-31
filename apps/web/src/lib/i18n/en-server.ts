/**
 * English versions of the messages the local API writes. The API keeps writing Portuguese; the client
 * translates what it recognizes (see `server.ts`). `tests/test_api_english.py` keeps this in step.
 */
export const enServer: Readonly<Record<string, string>> = {
  "Com resposta": "Got a reply",
  "{0} de {1} candidaturas. Amostra pequena: é só um sinal.":
    "{0} of {1} applications. Small sample: only a hint.",
  "{0} de {1} candidaturas. Isso não mostra a causa.":
    "{0} of {1} applications. This does not show the cause.",
  "Capturas da extensão prontas para revisar.": "Extension captures ready for review.",
  "Nenhuma captura da extensão ainda.": "No extension captures yet.",
  "A API local foi configurada com origin remota; revise o risco de exposição.":
    "The local API was set up with a remote origin; review the exposure risk.",
  "A API local deve permanecer vinculada a um endereço loopback.":
    "The local API must stay bound to a loopback address.",
  "Payload inválido para o contrato da API.": "Invalid payload for the API contract.",
  "Os dados locais estão em uso por outro processo. Tente de novo em instantes.":
    "The local data is in use by another process. Try again in a moment.",
  "Um arquivo de dados local está danificado e foi preservado em quarentena. Nada foi sobrescrito: restaure um backup em Configurações › Dados.":
    "A local data file is damaged and was kept in quarantine. Nothing was overwritten: restore a backup in Settings › Data.",
  "Pareamento ou token local válido é obrigatório.":
    "Local pairing or a valid local token is required.",
  "O Host informado não é aceito pela API local.": "The local API does not accept this Host.",
  "A origem não está autorizada.": "This origin is not authorized.",
  "Content-Type não aceito.": "Content-Type not accepted.",
  "O pairing exige uma origem local autorizada.": "Pairing requires an authorized local origin.",
  "O corpo da requisição excede o limite.": "The request body is over the limit.",
  "Task de carreira não registrada.": "Career task not found.",
  "Tarefa vinculada não existe.": "The linked task does not exist.",
  "Não foi possível validar o arquivo de dados.": "Could not validate the data file.",
  "Análise de perfil pela extensão permanece no roadmap seguro.":
    "Profile analysis from the extension stays in the safe roadmap.",
  "Preparação de entrevista não encontrada.": "Interview preparation not found.",
  "Entrevista não encontrada.": "Interview not found.",
  "Task de entrevista não registrada.": "Interview task not found.",
  "Vínculo da entrevista não existe.": "The interview link does not exist.",
  "Entrevista vinculada não existe.": "The linked interview does not exist.",
  "Pergunta vinculada não existe.": "The linked question does not exist.",
  "Vínculo do follow-up não existe.": "The follow-up link does not exist.",
  "Não há execuções suficientes para gerar métricas confiáveis.":
    "There are not enough runs for reliable metrics.",
  "Métricas descritivas; compare providers somente com amostra suficiente.":
    "Descriptive metrics; compare providers only with a large enough sample.",
  "{0} sem chave no backend local; usei análise local.":
    "{0} has no key in the local backend; I used the local analysis.",
  "Provider configurado com sucesso.": "Provider configured.",
  "Não foi possível testar o provider. Verifique a chave e o modelo.":
    "Could not test the provider. Check the key and the model.",
  "Falta instalar o pacote deste provedor. Feche o SotuHire e abra de novo com python start.py.":
    "This provider's package is not installed. Close SotuHire and open it again with python start.py.",
  "IA desativada para {0}; usei análise local.": "AI off for {0}; I used the local analysis.",
  "Gemini selecionado, mas nenhuma chave foi salva no backend local.":
    "Gemini selected, but no key was saved in the local backend.",
  "O arquivo local de chaves está ilegível e não foi alterado. Restaure-o ou apague {0} e informe as chaves de novo.":
    "The local key file cannot be read and was not changed. Restore it, or delete {0} and enter the keys again.",
  "Anthropic selecionado, mas nenhuma chave foi salva no backend local.":
    "Anthropic selected, but no key was saved in the local backend.",
  "OpenAI selecionado, mas nenhuma chave foi salva no backend local.":
    "OpenAI selected, but no key was saved in the local backend.",
  "Evidência local encontrada para: {0}": "Local evidence found for: {0}",
  "Poucas evidências estruturadas foram detectadas no currículo.":
    "Little structured evidence was detected in the resume.",
  "Contexto de carreira não foi enviado ao provider externo.":
    "Career context was not sent to the external provider.",
  "ATS consultou evidências do Career Context Engine.":
    "ATS used evidence from the Career Context Engine.",
  "Provider não retornou análise GitHub estruturada; usei análise local.":
    "The provider did not return a structured GitHub analysis; I used the local analysis.",
  "Envie resume_text ou profile.": "Send resume_text or profile.",
  "Envie job_text ou job.": "Send job_text or job.",
  "Provider de IA falhou no ajuste de currículo; mantive sugestões locais.":
    "The AI provider failed on the resume tailoring; I kept the local suggestions.",
  "Projeto não encontrado no portfólio.": "Project not found in the portfolio.",
  "Sessão do Application Lab não encontrada.": "Application Lab session not found.",
  "Currículo Mestre ainda não foi criado.": "The Master Resume has not been created yet.",
  "Currículo Mestre já existe; use as atualizações do Perfil para trazer itens novos.":
    "A Master Resume already exists; use the Profile updates to bring new items.",
  "O Perfil ainda não tem itens confirmados para montar o Currículo Mestre.":
    "The Profile has no confirmed items to build the Master Resume yet.",
  "Currículo Mestre não encontrado.": "Master Resume not found.",
  "Variante não encontrada.": "Variant not found.",
  "Template de currículo desconhecido.": "Unknown resume template.",
  "Já existe um Currículo Mestre; confirme a substituição para adotar este currículo no lugar dele.":
    "A Master Resume already exists; confirm the replacement to adopt this resume in its place.",
  "O Currículo Mestre mudou depois de ser exibido; revise de novo antes de substituí-lo.":
    "The Master Resume changed after it was shown; review it again before replacing it.",
  "Vaga sem título": "Untitled job",
  "Execução de IA não encontrada.": "AI run not found.",
  "Backup local não encontrado.": "Local backup not found.",
  "Tipo de arquivo de dados inválido.": "Invalid data file type.",
  "Nome de backup inválido.": "Invalid backup name.",
  'Digite "{0}" para confirmar a restauração.': 'Type "{0}" to confirm the restoration.',
  "Backup validado. Nenhum dado foi alterado.": "Backup validated. No data was changed.",
  "Restauração concluída após criar um backup de segurança.":
    "Restoration finished after creating a safety backup.",
  "Backup sem manifesto.": "Backup without a manifest.",
  "Captura pode contribuir com contexto após revisão.":
    "The capture can contribute context after review.",
  "Edital/concurso capturado para importação revisável; não altera o Perfil automaticamente.":
    "Exam notice captured for a reviewed import; it does not change the Profile automatically.",
  "Sem candidatos de perfil detectados.": "No profile candidates detected.",
  "Projeto pode gerar evidências revisáveis para o Perfil.":
    "A project may create evidence for you to review in the Profile.",
  "Vaga pode atualizar objetivos, preferências ou gaps revisáveis.":
    "A job may update goals, preferences or gaps, always for review.",
  "Resumo seguro da extensão montado para revisão do Perfil.":
    "Safe extension summary built for the Profile review.",
  "{0} [candidato de perfil gerado|candidatos de perfil gerados] para revisão.":
    "{0} profile [candidate|candidates] created for review.",
  "{0} [item confirmado e salvo|itens confirmados e salvos] no Perfil.":
    "{0} [item|items] confirmed and saved in the Profile.",
  "{0} [candidato de perfil gerado|candidatos de perfil gerados] para o projeto.":
    "{0} profile [candidate|candidates] created for the project.",
  "{0} [item de projeto confirmado e salvo|itens de projeto confirmados e salvos] no Perfil.":
    "{0} project [item|items] confirmed and saved in the Profile.",
  "Captura importada para a tela de Vaga.": "Capture imported to the Job screen.",
  "Captura importada como rascunho de Edital/Concurso. Revise antes de salvar.":
    "Capture imported as an exam notice draft. Review it before saving.",
  "Captura não encontrada.": "Capture not found.",
  "Resumo seguro: o perfil completo não é enviado para a extensão.":
    "Safe summary: the full profile is not sent to the extension.",
  "Candidatos gerados localmente; revise antes de salvar no Perfil.":
    "Candidates created locally; review them before saving to the Profile.",
  "Confirme privacidade antes de salvar.": "Confirm privacy before saving.",
  "Projeto gera candidatos revisáveis; nada foi salvo automaticamente.":
    "The project creates candidates to review; nothing was saved automatically.",
  "Confirme privacidade antes de importar.": "Confirm privacy before importing.",
  "A captura não parece ser um repositório GitHub.":
    "The capture does not look like a GitHub repository.",
  "Captura sem texto visível para edital.": "The capture has no visible text for an exam notice.",
  "Localidade observada em captura de vaga; confirmar se é preferência.":
    "Place seen in a job capture; confirm whether it is a preference.",
  "Modelo de trabalho observado em captura de vaga; confirmar preferência.":
    "Work model seen in a job capture; confirm the preference.",
  "Tipo de contrato observado em captura de vaga; confirmar preferência.":
    "Contract type seen in a job capture; confirm the preference.",
  "Requisito da vaga capturada; usar como gap/interesse, não como habilidade confirmada.":
    "Requirement of the captured job; use it as a gap or interest, not as a confirmed skill.",
  "Vaga capturada para revisão: {0}": "Job captured for review: {0}",
  "Notificação não encontrada.": "Notification not found.",
  "Asset profissional não encontrado.": "Professional text not found.",
  "Item removido do perfil.": "Item removed from the profile.",
  "{0} [notificação lida|notificações lidas].": "{0} [notification|notifications] read.",
  "{0} [notificação removida|notificações removidas].": "{0} [notification|notifications] removed.",
  "{0} [sugestão de duplicidade encontrada|sugestões de duplicidade encontradas].":
    "{0} duplicate [suggestion|suggestions] found.",
  "Contexto do Perfil Profissional montado localmente.":
    "Professional Profile context built locally.",
  "Cole um texto para importar.": "Paste a text to import.",
  "Cole um texto do Lattes para importar.": "Paste a Lattes text to import.",
  "Selecione ao menos um item para confirmar.": "Select at least one item to confirm.",
  "IA indisponível; usei extração local do perfil.":
    "AI unavailable; I used the local profile extraction.",
  "Provider de IA falhou; extração local utilizada.":
    "The AI provider failed; local extraction used.",
  "IA indisponível; usei parser local de Lattes.":
    "AI unavailable; I used the local Lattes parser.",
  "Itens sugeridos pela IA exigem revisão antes de entrar no perfil.":
    "Items suggested by AI need review before entering the profile.",
  "IA falhou; usei extração local do perfil.":
    "The AI failed; I used the local profile extraction.",
  "Edital não encontrado.": "Exam notice not found.",
  "IA indisponível; usei parser local de edital.":
    "AI unavailable; I used the local notice parser.",
  "Fonte do Radar criada.": "Radar source created.",
  "Fonte do Radar atualizada.": "Radar source updated.",
  "Fonte do Radar desativada.": "Radar source turned off.",
  "Agendamento executado para revisão manual.": "Schedule run for your review.",
  "Resultado salvo na Caixa de Entrada.": "Result saved to the Inbox.",
  "Resultado salvo em Candidaturas.": "Result saved to Applications.",
  "Payload de IA contém campo inseguro.": "The AI payload has an unsafe field.",
  "Informe o que você está buscando.": "Say what you are looking for.",
  "IA indisponível para Radar.": "AI unavailable for the Radar.",
  "Provider de IA indisponível ou resposta inválida.":
    "AI provider unavailable, or invalid answer.",
  "Provider de IA falhou na explicação do Radar.":
    "The AI provider failed on the Radar explanation.",
  "Revise manualmente antes de salvar a wishlist.":
    "Review it yourself before saving the wishlist.",
  "IA indisponível ou resposta inválida; usei rascunho local.":
    "AI unavailable or invalid answer; I used a local draft.",
  "Captura assistida salva na Caixa de Entrada para revisão.":
    "Assisted capture saved to the Inbox for review.",
  "Duplicata mesclada com histórico preservado.": "Duplicate merged with its history kept.",
  "Item importado para Vaga.": "Item imported to Job.",
  "Item salvo em Candidaturas.": "Item saved to Applications.",
  "IA de importação indisponível ou local; usei extração local.":
    "Import AI unavailable or local; I used the local extraction.",
  "Confirme que o uso da fonte autenticada está autorizado antes de coletar.":
    "Confirm that you are authorized to use the signed-in source before collecting.",
  "Metadata de captura não pode conter cookies, tokens, sessão ou segredos.":
    "Capture metadata cannot contain cookies, tokens, session data or secrets.",
  "Envie texto visível para revisar.": "Send visible text to review.",
  "Envie items ou json_text.": "Send items or json_text.",
  "Enviar para Match antes de salvar no Tracker.": "Send to Match before saving to the Tracker.",
  "Revisar gaps e requisitos sem evidência.": "Review gaps and requirements without evidence.",
  "Salvar no Radar ou Tracker somente após revisão humana.":
    "Save to the Radar or Tracker only after human review.",
  "Link importado para a Caixa de Entrada.": "Link imported to the Inbox.",
  "A URL foi registrada com aviso para revisão manual.":
    "The URL was recorded with a warning for your review.",
  "JSON deve ser uma lista de objetos.": "The JSON must be a list of objects.",
  "IA falhou na importação; usei enriquecimento local.":
    "The AI failed on the import; I used local enrichment.",
  "Rodar Match/Tailor com evidências atualizadas antes da próxima ação.":
    "Run Match and Tailoring with updated evidence before the next action.",
  "Sem evidência local forte; revisar Match antes de aplicar.":
    "No strong local evidence; review the Match before applying.",
  "Validar gaps antes de ajustar currículo ou aplicar.":
    "Check the gaps before tailoring the resume or applying.",
  "Análise não encontrada: {0}": "Analysis not found: {0}",
  "Priorizar plano de estudo ou projeto com evidência.":
    "Prioritize a study plan or a project with evidence.",
  "Extração local conservadora: nada é salvo sem revisão humana.":
    "Conservative local extraction: nothing is saved without human review.",
  "O SotuHire não acessa sua conta Lattes nem faz scraping autenticado.":
    "SotuHire does not access your Lattes account and does not scrape behind a login.",
  "Estrutura de seções não foi detectada; usei heurísticas locais.":
    "The section structure was not detected; I used local heuristics.",
  "Itens de baixa confiança precisam de confirmação explícita.":
    "Low-confidence items need explicit confirmation.",
  "Quais itens extraídos representam fatos que você quer manter no Perfil?":
    "Which extracted items are facts you want to keep in the Profile?",
  "Alguma publicação, DOI, vínculo, instituição ou bolsa precisa ser corrigida?":
    "Does any publication, DOI, affiliation, institution or grant need a correction?",
  "Algum item sensível deve permanecer fora do Perfil?":
    "Should any sensitive item stay out of the Profile?",
  "Itens sugeridos pela IA exigem revisão humana antes de entrar no Perfil.":
    "Items suggested by AI need human review before entering the Profile.",
  "IA indisponível ou resposta inválida; usei parser local de Lattes.":
    "AI unavailable or invalid answer; I used the local Lattes parser.",
  "Provider externo não autorizado; fallback local usado.":
    "External provider not authorized; local fallback used.",
  "Fallback local: nenhum fato novo foi criado.": "Local fallback: no new fact was created.",
  "Teste outro modelo configurado no wizard.": "Try another configured model in the wizard.",
  "Endpoint de IA local deve usar HTTP ou HTTPS.": "The local AI endpoint must use HTTP or HTTPS.",
  "Endpoint de IA não pode conter credenciais, query ou fragmento.":
    "The AI endpoint cannot contain credentials, a query or a fragment.",
  "Resposta do provider local excedeu o limite seguro.":
    "The local provider's answer is over the safe limit.",
  "Porta do endpoint de IA inválida.": "Invalid port in the AI endpoint.",
  "Endpoint respondeu à listagem explícita de modelos.":
    "The endpoint answered the explicit model listing.",
  "Selecione explicitamente um modelo local.": "Choose a local model explicitly.",
  "Provider local não retornou JSON válido.": "The local provider did not return valid JSON.",
  "Endpoint indisponível ou inválido ({0}).": "Endpoint unavailable or invalid ({0}).",
  "Provider não retornou modelos compatíveis.": "The provider did not return compatible models.",
  "Não foi possível atualizar modelos via provider; mantive cache/builtin. Motivo: {0}.":
    "Could not update models from the provider; I kept the cached or built-in list. Reason: {0}.",
  "Catálogo Anthropic é local; nada foi consultado.":
    "The Anthropic catalog is local; nothing was queried.",
  "Chave ausente no backend local; mantive catálogo local/builtin.":
    "No key in the local backend; I kept the local or built-in catalog.",
  "Anthropic não configurado no backend local.":
    "Anthropic is not configured in the local backend.",
  "Resposta interrompida pelo limite de tokens.": "The answer was cut off by the token limit.",
  "Resposta truncada pelo limite de output.": "The answer was cut off by the output limit.",
  "Gemini não configurado no backend local.": "Gemini is not configured in the local backend.",
  "OpenAI não configurado no backend local.": "OpenAI is not configured in the local backend.",
  "GEMINI_API_KEY não configurada.": "GEMINI_API_KEY is not configured.",
  "Gemini configurado e pronto para uso.": "Gemini configured and ready to use.",
  "Cole uma chave Gemini antes de salvar.": "Paste a Gemini key before saving.",
  "Não foi possível autenticar no Gemini.": "Could not sign in to Gemini.",
  "Evidência encontrada para: {0}": "Evidence found for: {0}",
  "Currículo fornecido e disponível para revisão direcionada.":
    "Resume provided and available for a focused review.",
  "Descrição da vaga vazia.": "Empty job description.",
  "Descrição da vaga curta ou vaga.": "Short or vague job description.",
  "Possível oportunidade sem remuneração.": "Possibly an unpaid opportunity.",
  "Remuneração possivelmente baseada apenas em comissão.": "Pay may be based on commission only.",
  "Senioridade da vaga pode estar acima das evidências do currículo.":
    "The job's seniority may be above what the resume shows.",
  "Conteúdo importado permanece sourced até confirmação explícita no editor.":
    "Imported content stays marked as sourced until you confirm it in the editor.",
  "Kit de candidatura": "Application kit",
  "Plano de ação": "Action plan",
  "Sem evidência confirmada; não aceitar como fato.":
    "No confirmed evidence; do not accept as fact.",
  "{0} [item do Perfil ainda não confirmado ficou|itens do Perfil ainda não confirmados ficaram] de fora; confirme no Perfil para trazê-los.":
    "{0} Profile [item|items] not confirmed yet left out; confirm in the Profile to bring them.",
  "Readiness é uma medida de cobertura e preparação; não é probabilidade de entrevista.":
    "Readiness measures coverage and preparation; it is not a chance of an interview.",
  "{0} de {1} requisitos tiveram evidência textual.":
    "{0} of {1} requirements had textual evidence.",
  "Completar a seção {0} com fatos confirmados.": "Complete the {0} section with confirmed facts.",
  "A vaga não trouxe requisitos estruturados suficientes para cobertura completa.":
    "The job did not have enough structured requirements for full coverage.",
  "GitHub marcado como not_applicable para esta vaga/área.":
    "GitHub marked as not applicable to this job or field.",
  "Menos da metade das entradas possui confirmação ou referência de origem.":
    "Fewer than half of the entries have a confirmation or a source reference.",
  "Média ponderada e renormalizada das dimensões aplicáveis; requisitos e evidências são calculados deterministicamente. GitHub não penaliza áreas onde não é relevante.":
    "Weighted average, renormalized over the dimensions that apply; requirements and evidence are computed deterministically. GitHub does not penalize fields where it is not relevant.",
  "Não há informação suficiente para classificar os requisitos.":
    "There is not enough information to classify the requirements.",
  "Dimensão não aplicável à vaga atual.": "This dimension does not apply to this job.",
  "Conteúdo suficiente e habilitado no currículo mestre.":
    "Enough content, turned on in the master resume.",
  "Conteúdo presente, mas ainda incompleto ou pouco detalhado.":
    "Content is there but still incomplete or thin.",
  "Nenhum conteúdo confirmado foi encontrado nesta dimensão.":
    "No confirmed content was found in this dimension.",
  "Informação insuficiente; confirme antes de concluir.":
    "Not enough information; confirm before concluding.",
  "Dimensão não aplicável.": "This dimension does not apply.",
  "Requisito sem evidência: {0}": "Requirement without evidence: {0}",
  "Revisar evidência para {0}.": "Review the evidence for {0}.",
  "Cobertura de estrutura e requisitos calculada por regras locais.":
    "Coverage of structure and requirements computed by local rules.",
  "Clareza do resumo, experiências e projetos para o alvo selecionado.":
    "Clarity of the summary, experience and projects for the chosen target.",
  "Confirmação e proveniência das afirmações usadas na candidatura.":
    "Confirmation and source of the claims used in the application.",
  "Não foram detectadas afirmações habilitadas sem origem.":
    "No enabled claim without a source was detected.",
  "Item vazio não pode ser aceito.": "An empty item cannot be accepted.",
  "Item com afirmações exige evidência antes da aceitação.":
    "An item with claims needs evidence before it is accepted.",
  "O Currículo Mestre mudou depois de ser carregado; recarregue e tente de novo.":
    "The Master Resume changed after it was loaded; reload and try again.",
  "Esta variante foi salva em outra aba ou sessão depois de ser aberta aqui.":
    "This variant was saved in another tab or session after you opened it here.",
  "Sessão cancelada; reative-a antes de analisar.":
    "Session canceled; reactivate it before analyzing.",
  "Sugestão não encontrada nesta sessão.": "Suggestion not found in this session.",
  "Informe o texto revisado antes de aceitar a edição.":
    "Enter the reviewed text before accepting the edit.",
  "Afirmações sem evidência não podem ser aceitas.": "Claims without evidence cannot be accepted.",
  "Sugestão não encontrada.": "Suggestion not found.",
  "Execute a análise antes de criar o Application Kit.":
    "Run the analysis before creating the Application Kit.",
  "Crie o Application Kit antes de revisar seus itens.":
    "Create the Application Kit before reviewing its items.",
  "Item do Application Kit não encontrado.": "Application Kit item not found.",
  "Application Kit não encontrado.": "Application Kit not found.",
  "Execute a análise antes de criar o plano de ação.":
    "Run the analysis before creating the action plan.",
  "Confirme o aviso de privacidade antes de salvar no Tracker.":
    "Confirm the privacy notice before saving to the Tracker.",
  "Execute a análise antes de salvar no Tracker.": "Run the analysis before saving to the Tracker.",
  "Bundle de análise ausente; execute a análise novamente.":
    "The analysis bundle is missing; run the analysis again.",
  "Selecione um Currículo Mestre.": "Select a Master Resume.",
  "Selecione uma vaga antes de continuar.": "Select a job before continuing.",
  "Snapshot da vaga não encontrado.": "Job snapshot not found.",
  "Não foi possível concluir a análise: {0}": "Could not finish the analysis: {0}",
  "Sugestão {0} não contém texto aplicável.": "Suggestion {0} has no text to apply.",
  "Sugestão {0} preservada no diff, mas o texto-base mudou.":
    "Suggestion {0} was kept in the changes, but the base text is different now.",
  "Texto-base não localizado; revisão manual necessária.":
    "Base text not found; review it by hand.",
  "Gap priorizado pelo relatório determinístico de prontidão.":
    "Gap prioritized by the deterministic readiness report.",
  "A análise falhou sem alterar sugestões já revisadas.":
    "The analysis failed without changing suggestions already reviewed.",
  "Currículo muito curto para demonstrar evidências suficientes.":
    "The resume is too short to show enough evidence.",
  "Formatação em colunas ou tabelas pode dificultar a leitura por ATS.":
    "Column or table layout may make ATS reading harder.",
  "Baixa cobertura das palavras-chave da vaga.": "Low coverage of the job's keywords.",
  "Está confirmado no seu Perfil, mas o currículo não mostra.":
    "It is confirmed in your Profile, but the resume does not show it.",
  "{0} de {1} frases de experiência trazem um número.":
    "{0} of {1} experience sentences include a number.",
  "E-mail e telefone aparecem no texto.": "Email and phone appear in the text.",
  "Não encontrei e-mail nem telefone no texto.": "I found no email or phone in the text.",
  "Não encontrei e-mail no texto.": "I found no email in the text.",
  "Não encontrei telefone no texto.": "I found no phone in the text.",
  "Análise local": "Local analysis",
  "Há tarefas vencidas que exigem revisão humana.": "Some tasks are overdue and need your review.",
  "Há entrevista agendada nos próximos sete dias.": "There is an interview in the next seven days.",
  "Torna projetos comprováveis e reutilizáveis.": "Makes projects provable and reusable.",
  "Evita reutilizar material desatualizado.": "Avoids reusing outdated material.",
  "Apagar a tarefa criada": "Remove the created task",
  "Voltar a evidência à situação anterior": "Restore the evidence to its earlier status",
  "Escreva o contato como texto no corpo do documento, não em imagem ou cabeçalho.":
    "Write contact details as text in the body of the document, not in an image or header.",
  "{0} seções com título reconhecível.": "{0} sections with a recognizable title.",
  "{0} [seção|seções] com título reconhecível.":
    "{0} [section|sections] with a recognizable title.",
  "Use títulos comuns em linha própria: Experiência, Formação, Habilidades, Idiomas.":
    "Use common titles on their own line: Experience, Education, Skills, Languages.",
  "Há experiência ou projetos em seção própria.": "Experience or projects have their own section.",
  "Nenhum parágrafo com mais de 80 palavras.": "No paragraph over 80 words.",
  "{0} [parágrafo|parágrafos] com mais de 80 palavras.":
    "{0} [paragraph|paragraphs] over 80 words.",
  "Divida em frases curtas, uma realização por linha.":
    "Split into short sentences, one achievement per line.",
  "Nenhuma palavra repetida em excesso.": "No word repeated too often.",
  "Repetir palavras da vaga não prova experiência e cansa quem lê.":
    "Repeating the job's words does not prove experience and tires the reader.",
  "Nenhum ícone ou símbolo ilegível no texto.": "No unreadable icon or symbol in the text.",
  "{0} [símbolo|símbolos] que outros leitores podem não entender.":
    "{0} [symbol|symbols] that other readers may not understand.",
  "{0} palavras: pouco texto para avaliar.": "{0} words: too little text to assess.",
  "Descreva o que você fez em cada experiência, curso ou projeto.":
    "Describe what you did in each job, course or project.",
  "{0} palavras: mais de duas páginas, em geral.": "{0} words: more than two pages, as a rule.",
  "Priorize o que tem relação com a vaga. Currículo acadêmico pode ser longo.":
    "Prioritize what relates to the job. An academic resume may be long.",
  "Não encontrei uma seção de experiência ou de projetos.":
    "I found no experience or projects section.",
  "Estágio, voluntariado, projeto de curso e trabalho informal também contam.":
    "Internships, volunteering, course projects and informal work count too.",
  "{0} de {1} experiências têm período.": "{0} of {1} jobs have dates.",
  "Informe mês/ano de início e fim, no mesmo formato em todas.":
    "Give the start and end month/year, in the same format for all.",
  "Se você tiver números reais (volume, prazo, equipe), eles dão contexto. Não estime nem invente.":
    "If you have real numbers (volume, deadline, team), they add context. Do not estimate or make them up.",
  "O término do evento ICS exige timezone explícito.":
    "The end of the ICS event needs an explicit timezone.",
  "Contexto local-first; revise antes de compartilhar com providers externos.":
    "Local-first context; review it before sharing with external providers.",
  "Dados sensíveis devem permanecer locais sem permissão explícita.":
    "Sensitive data must stay local without explicit permission.",
  "Nenhuma evidência local foi encontrada; use revisão manual.":
    "No local evidence was found; review by hand.",
  "Há evidências sensíveis; não envie a provider externo sem revisar.":
    "There is sensitive evidence; do not send it to an external provider without review.",
  "Perfil local indisponível; contexto foi montado sem perfil salvo.":
    "Local profile unavailable; the context was built without a saved profile.",
  "Skill detectada em arquivos do repositório; revisar antes de salvar.":
    "Skill detected in repository files; review before saving.",
  "Evidência acadêmica de portfólio GitHub": "Academic evidence from a GitHub portfolio",
  "Evidência de portfólio GitHub": "Evidence from a GitHub portfolio",
  "{0} evidências confirmadas e {1} para revisar.":
    "{0} confirmed evidence items and {1} to review.",
  "Evita perder um prazo já registrado.": "Avoids missing a deadline already on record.",
  "Cria espaço para preparação baseada em evidências.":
    "Makes room for preparation based on evidence.",
  "Aumenta a cobertura sem transformar inferência em fato.":
    "Increases coverage without turning inference into fact.",
  "Projetos confirmados ainda não possuem item de portfólio.":
    "Confirmed projects do not have a portfolio item yet.",
  "{0} [evidência aguarda|evidências aguardam] confirmação.":
    "{0} evidence [item awaits|items await] confirmation.",
  "{0} [competência|competências] sem experiência ou projeto que [a|as] mostre.":
    "{0} [skill|skills] with no experience or project that shows [it|them].",
  "Explicita quais experiências ou projetos realmente comprovam cada skill.":
    "Shows which experiences or projects really prove each skill.",
  "Há oportunidades com fit determinístico alto e evidência suficiente.":
    "There are opportunities with a high deterministic fit and enough evidence.",
  "Prioriza revisão; não inicia candidatura automática.":
    "Prioritizes review; does not start an automatic application.",
  "Há evidências ou materiais marcados como obsoletos.":
    "Some evidence or materials are marked as outdated.",
  "Plano para o objetivo descrito": "Plan for the goal you described",
  "Lê o estado agregado da carreira.": "Reads the aggregate career state.",
  "Cria somente uma proposta de variante.": "Creates only a variant proposal.",
  "Cria somente um rascunho local.": "Creates only a local draft.",
  "Cria uma tarefa local após aprovação.": "Creates a local task after approval.",
  "Arquiva evidência com undo.": "Archives evidence, with undo.",
  "Sem resumo direcionado.": "No focused summary.",
  "Sem resumo sugerido.": "No suggested summary.",
  "Não há contexto suficiente para afirmar alinhamento com vaga específica.":
    "There is not enough context to claim alignment with a specific job.",
  "A árvore do GitHub veio truncada.": "The GitHub tree came back truncated.",
  "Testes não foram encontrados na árvore analisada.": "No tests were found in the analyzed tree.",
  "Use como evidência apenas os pontos com arquivos-fonte no índice de evidências.":
    "Use as evidence only the points with source files in the evidence index.",
  "CI detectado na árvore.": "CI detected in the tree.",
  "Testes detectados na árvore.": "Tests detected in the tree.",
  "Manifestos de dependência/build detectados.": "Dependency or build manifests detected.",
  "Stack técnica rastreável por arquivos do repositório.":
    "Technical stack traceable through repository files.",
  "Adicionar testes melhoraria valor de portfólio.":
    "Adding tests would raise the portfolio value.",
  "Arquivo ou configuração de segurança detectada.": "Security file or configuration detected.",
  "Exemplo de ambiente sugere separação de configuração.":
    "A sample environment suggests configuration is kept separate.",
  "Resolver possível segredo exposto antes de usar como portfólio.":
    "Resolve a possible exposed secret before using it as a portfolio.",
  "Adicionar README com objetivo, setup e uso.": "Add a README with goal, setup and usage.",
  "Adicionar testes ou documentar estratégia de validação.":
    "Add tests or document the validation strategy.",
  "Arquivos de documentação detectados.": "Documentation files detected.",
  "Documentação não encontrada na árvore analisada.":
    "Documentation not found in the analyzed tree.",
  "Testes não encontrados na árvore analisada.": "Tests not found in the analyzed tree.",
  "O repositório possui sinais fortes para a vaga ou cargo alvo informado.":
    "The repository has strong signals for the job or target role.",
  "Lock file detectado sem manifesto correspondente na árvore filtrada.":
    "Lock file detected without a matching manifest in the filtered tree.",
  "Melhorar README com objetivo, setup, uso e decisões.":
    "Improve the README with goal, setup, usage and decisions.",
  "Criar README com objetivo, setup, uso e exemplos.":
    "Create a README with goal, setup, usage and examples.",
  "Adicionar testes mínimos ou uma seção explicando validação.":
    "Add minimal tests or a section explaining validation.",
  "Adicionar workflow simples de CI.": "Add a simple CI workflow.",
  "Adicionar testes para comprovar comportamento.": "Add tests to prove behavior.",
  "Adicionar CI para validar mudanças.": "Add CI to validate changes.",
  "Adicionar manifesto de dependências/build quando aplicável.":
    "Add a dependency or build manifest when it applies.",
  "Scores finais foram calculados por código a partir das dimensões e travas de calibração.":
    "Final scores were computed in code from the dimensions and calibration limits.",
  "Arquivo selecionado para análise.": "File selected for analysis.",
  "Explique decisões usando evidências em {0}.": "Explain decisions using evidence in {0}.",
  "Emprego, usuários reais, métricas de produção ou certificações sem evidência explícita.":
    "Jobs, real users, production metrics or certifications without explicit evidence.",
  "Remover o segredo do histórico e rotacionar a credencial.":
    "Remove the secret from the history and rotate the credential.",
  "Repositório pronto para portfólio.": "Repository ready for a portfolio.",
  "Repositório útil, mas ainda precisa de ajustes antes de virar evidência forte.":
    "Useful repository, but it needs adjustments before becoming strong evidence.",
  "Respostas de entrevista precisam citar evidência revisável.":
    "Interview answers must cite evidence that can be reviewed.",
  "Conte uma situação confirmada em que precisou priorizar trabalho.":
    "Describe a confirmed situation in which you had to prioritize work.",
  "Descreva um conflito real e o que aprendeu com ele.":
    "Describe a real conflict and what you learned from it.",
  "Qual evidência confirma sua experiência com {0}?":
    "What evidence confirms your experience with {0}?",
  "Como você aplicou {0}? Cite apenas exemplos confirmados.":
    "How have you applied {0}? Cite only confirmed examples.",
  "Quais são as prioridades atuais da equipe?": "What are the team's current priorities?",
  "Edital salvo para você revisar.": "Exam notice saved for you to review.",
  "Captura não encontrada após análise.": "Capture not found after the analysis.",
  "Projeto analisado. Nada foi salvo.": "Project analyzed. Nothing was saved.",
  "Projeto salvo no SotuHire.": "Project saved to SotuHire.",
  "Perfil local ainda sem resumo seguro ativo.":
    "Local profile without an active safe summary yet.",
  "Origem de pairing não autorizada.": "Pairing origin not authorized.",
  "Resumo seguro disponível no backend local.": "Safe summary available in the local backend.",
  "{0} [captura de edital/concurso aguarda|capturas de edital/concurso aguardam] revisão.":
    "{0} exam-notice [capture awaits|captures await] review.",
  "Endpoint não encontrado.": "Endpoint not found.",
  "Os dados locais estão ocupados ou precisam de recuperação. Nada foi gravado; tente de novo ou abra Privacidade no SotuHire.":
    "The local data is busy or needs recovery. Nothing was written; try again or open Privacy in SotuHire.",
  "A captura deve usar uma URL HTTP ou HTTPS.": "The capture must use an HTTP or HTTPS URL.",
  "Origem não autorizada.": "Origin not authorized.",
  "Tempo limite da requisição excedido.": "Request time limit exceeded.",
  "Pesos determinísticos por domínio; dimensões não aplicáveis são removidas e o score é renormalizado. A política não usa atributos pessoais.":
    "Deterministic weights by field; dimensions that do not apply are removed and the score is renormalized. The policy uses no personal attributes.",
  "Detectado no GitHub Analyzer 2: {0}": "Detected in GitHub Analyzer 2: {0}",
  "Match {0}/100 baixo ou incerto para esta vaga.": "Match {0}/100, low or uncertain for this job.",
  "Match {0}/100 com gap crítico. Revise requisitos obrigatórios antes de aplicar.":
    "Match {0}/100 with a critical gap. Review the required items before applying.",
  "Match {0}/100 com boa compatibilidade e evidências úteis.":
    "Match {0}/100 with a good fit and useful evidence.",
  "Match {0}/100 com compatibilidade parcial e ajustes necessários.":
    "Match {0}/100 with a partial fit and adjustments needed.",
  "Adicionar evidências reais no GitHub/portfólio quando elas existirem.":
    "Add real evidence to GitHub or a portfolio when it exists.",
  "Usar GitHub/portfólio como evidência complementar no currículo e entrevista.":
    "Use GitHub or a portfolio as extra evidence in the resume and interview.",
  "Penalidade de risco: {0}/100.": "Risk penalty: {0}/100.",
  "Se for verdadeiro, tornar essa evidência mais clara no currículo.":
    "If it is true, make this evidence clearer in the resume.",
  "Não afirmar esse requisito sem evidência; buscar vaga compatível ou obter a credencial real.":
    "Do not claim this requirement without evidence; look for a compatible job or get the real credential.",
  "Descrever a experiência relacionada sem afirmar domínio direto sem evidência.":
    "Describe the related experience without claiming direct command of it without evidence.",
  "Confirmar o requisito e buscar evidência antes de concluir o fit.":
    "Confirm the requirement and look for evidence before concluding the fit.",
  "A vaga exige {0}. Como não há evidência no currículo, trate como gap {1}. Se você possui esse registro ativo, torne essa informação visível; caso contrário, a vaga pode não ser compatível.":
    "The job requires {0}. As the resume shows no evidence of it, treat it as a {1} gap. If you hold this active license, make it visible; otherwise the job may not be compatible.",
  "Requisito obrigatório ausente ou sem evidência suficiente: {0}.":
    "Required item missing or without enough evidence: {0}.",
  "A vaga exige {0} e não há evidência desse registro nas fontes analisadas.":
    "The job requires {0} and there is no evidence of this license in the sources analyzed.",
  "Critério pessoal: não entra na avaliação.": "Personal criterion: not part of the assessment.",
  "As regras responderam todos os requisitos; a IA não foi chamada.":
    "The rules answered every requirement; the AI was not called.",
  "A IA leu {0} de {1} requisitos em aberto e falhou nos outros. Analise de novo para ela tentar o resto.":
    "The AI read {0} of {1} open requirements and failed on the others. Analyze again for it to try the rest.",
  "Outra aba salvou este campo. Salve de novo para ficar com o seu texto, ou descarte para ver o que está salvo.":
    "Another tab saved this field. Save again to keep your text, or discard to see what is saved.",
  "Não estavam na cópia e continuam aqui: {0}.": "Not in the copy and still here: {0}.",
  "A IA leu {0} de {1} requisitos em aberto a tempo. Analise de novo para ela ler o resto.":
    "The AI read {0} of {1} open requirements in time. Analyze again for it to read the rest.",
  "{0} [linha passou|linhas passaram] do limite e não [foi enviada|foram enviadas] à IA.":
    "{0} [line|lines] went over the limit and [was|were] not sent to the AI.",
  "{0} recusou a chave salva. O resultado é só das regras locais.":
    "{0} refused the saved key. The result comes from the local rules only.",
  "{0} não liberou este modelo para a sua chave. O resultado é só das regras locais.":
    "{0} did not allow this model for your key. The result comes from the local rules only.",
  "{0} informou que a cota da conta acabou. O resultado é só das regras locais.":
    "{0} says the account quota is used up. The result comes from the local rules only.",
  "{0} pediu para ativar a cobrança da conta. O resultado é só das regras locais.":
    "{0} asks for billing to be enabled. The result comes from the local rules only.",
  "{0} informou que o limite do projeto acabou. O resultado é só das regras locais.":
    "{0} says the project limit was reached. The result comes from the local rules only.",
  "{0} pediu para esperar antes de novas consultas. O resultado é só das regras locais.":
    "{0} asks to wait before new requests. The result comes from the local rules only.",
  "{0} não tem o modelo escolhido. O resultado é só das regras locais.":
    "{0} does not have the chosen model. The result comes from the local rules only.",
  "{0} está com o modelo indisponível agora. O resultado é só das regras locais.":
    "{0} has this model unavailable right now. The result comes from the local rules only.",
  "{0} se recusou a ler este texto. O resultado é só das regras locais.":
    "{0} refused to read this text. The result comes from the local rules only.",
  "{0} respondeu fora do formato combinado. O resultado é só das regras locais.":
    "{0} answered outside the agreed format. The result comes from the local rules only.",
  "{0} devolveu uma resposta vazia. O resultado é só das regras locais.":
    "{0} returned an empty answer. The result comes from the local rules only.",
  "{0} cortou a resposta no meio. O resultado é só das regras locais.":
    "{0} cut the answer short. The result comes from the local rules only.",
  "{0} não respondeu a tempo. O resultado é só das regras locais.":
    "{0} did not answer in time. The result comes from the local rules only.",
  "{0} não respondeu a tempo e pode ter cobrado o pedido. O resultado é só das regras locais.":
    "{0} did not answer in time and may have charged for the request. The result comes from the local rules only.",
  "{0} não respondeu. O resultado é só das regras locais.":
    "{0} did not answer. The result comes from the local rules only.",
  "A IA entendeu esta linha como a mesma coisa com outras palavras. Só você sabe: confirme.":
    "The AI read this line as the same thing in other words. Only you know: confirm it.",
  "A IA entendeu esta linha como um curso sobre isso; a vaga pede experiência. Confirme.":
    "The AI read this line as a course about it; the job asks for experience. Check it.",
  "As palavras estão no currículo, mas a IA entendeu que você não tem ou não faz isso. Confira a linha.":
    "The words are in the resume, but the AI read that you do not have or do this. Check the line.",
  "As palavras estão no currículo, mas a IA entendeu que isso é de outra pessoa. Confira a linha.":
    "The words are in the resume, but the AI read that this is about someone else. Check the line.",
  "As palavras estão no currículo, mas a IA entendeu que isso ainda não aconteceu ou não terminou. Confira a linha.":
    "The words are in the resume, but the AI read that this has not happened or finished yet. Check the line.",
  "As palavras estão no currículo, mas a IA entendeu que isso não vale mais. Confira a linha.":
    "The words are in the resume, but the AI read that this is no longer valid. Check the line.",
  "A vaga pede {0}. “{1}” parece ser a mesma coisa. Se for, confirme na lista de requisitos.":
    "The job asks for {0}. “{1}” looks like the same thing. If it is, confirm it in the requirements list.",
  "Escolha um modelo do servidor local de IA.": "Choose a model from the local AI server.",
  "O endereço do servidor de IA precisa ser deste computador, como http://127.0.0.1:11434/v1.":
    "The AI server address must be on this computer, such as http://127.0.0.1:11434/v1.",
  "{0} sem modelo ou endereço válido; usei análise local.":
    "{0} has no valid model or address; I used the local analysis.",
  "{0} respondeu e tem o modelo {1}.": "{0} answered and has the model {1}.",
  "{0} não respondeu. Abra o programa e teste de novo.":
    "{0} did not answer. Open the program and test again.",
  "{0} respondeu, mas não tem o modelo escolhido.":
    "{0} answered, but does not have the chosen model.",
  "Costuma ser curso superior ou vir depois de um, mas o currículo não diz.":
    "This is usually a university course or comes after one, but the resume does not say.",
  "As palavras aparecem, mas a frase não diz claramente que é experiência sua. Confira a linha.":
    "The words are there, but the sentence does not clearly say it is your experience. Check the line.",
  "O currículo fala da atividade com outra palavra. Confira se é o mesmo trabalho.":
    "The resume names the activity with another word. Check whether it is the same work.",
  "A linha também fala em falta, plano, limite, exigência da vaga ou outra pessoa. Confira se vale para este item.":
    "The line also mentions a lack, a plan, a limit, something the job asks for or someone else. Check whether that applies to this item.",
  "Esta linha descreve trabalho dessa área com outras palavras. Só você sabe se é o mesmo: confirme.":
    "This line describes work in that area in other words. Only you know if it is the same: confirm it.",
  "O currículo fala de um cargo auxiliar ao pedido. Confira se vale.":
    "The resume names a role that assists the one asked for. Check whether it counts.",
  "O currículo fala de uma versão anterior à pedida. Confira se vale.":
    "The resume names a version older than the one asked for. Check whether it counts.",
  "O currículo diz duas coisas. A outra linha: “{0}”. Confira qual vale.":
    "The resume says two things. The other line: “{0}”. Check which one holds.",
  "O tema aparece, mas a linha não diz por quanto tempo. Confira as datas.":
    "The topic appears, but the line does not say for how long. Check the dates.",
  "O tempo pode chegar ao pedido, mas faltam os meses para ter certeza. Confira.":
    "The time may reach what is asked, but without the months it is not certain. Check it.",
  "O tempo escrito nesta linha é menor que o pedido. Confira se outras experiências somam.":
    "The time written in this line is less than what is asked. Check if other experience adds up.",
  "O currículo indica conhecimento limitado. Confira se basta para a vaga.":
    "The resume shows limited knowledge. Check if it is enough for the job.",
  "O currículo mostra um curso; a vaga pede experiência.":
    "The resume shows a course; the job asks for experience.",
  "A linha fala de pessoas com quem você trabalhou. Confira se vale para você.":
    "The line is about people you worked with. Check if it applies to you.",
  "A linha fala de outra pessoa, não de você: “{0}”.":
    "The line is about someone else, not you: “{0}”.",
  "As palavras aparecem em trechos diferentes do currículo. Confira o contexto.":
    "The words appear in different parts of the resume. Check the context.",
  "O próprio currículo diz que não: “{0}”.": "The resume itself says no: “{0}”.",
  "O currículo indica que ainda não está concluído ou válido: “{0}”.":
    "The resume says it is not finished or not valid yet: “{0}”.",
  "O nível aparece no currículo, mas não fica claro que é deste item. Confira.":
    "A level appears in the resume, but it is not clear that it refers to this item. Check it.",
  "O nível que aparece no currículo é menor que o pedido.":
    "The level in the resume is lower than the one asked for.",
  "A área aparece, mas a formação encontrada é de outro nível.":
    "The field appears, but the degree found is of another level.",
  "A área aparece, mas o currículo não diz o nível da formação.":
    "The field appears, but the resume does not say the level of the degree.",
  "O tema aparece, mas não o nível, o número ou o tempo pedido. Confira.":
    "The topic appears, but not the level, number or period asked for. Check it.",
  "A vaga pede {0}. Está confirmado no seu Perfil, mas não aparece no currículo. Escreva no Estúdio.":
    "The role asks for {0}. It is confirmed in your Profile but the resume does not show it. Write it in the Studio.",
  "Confirmado no Perfil, mas sem seção própria no currículo: {0}. Se quiser mostrar, escreva no Estúdio.":
    "Confirmed in the Profile, but with no section of its own in the resume: {0}. If you want to show it, write it in the Studio.",
  "O PDF não tem estes caracteres e os trocou ou tirou: {0}. Confira o arquivo, ou baixe em DOCX.":
    "The PDF font does not have these characters, so they were replaced or removed: {0}. Check the file, or download the DOCX.",
  "Não dá para comprovar por palavras. Confirme você.":
    "This cannot be proven by words. You confirm it.",
  "Ensino pode apoiar treinamento, mas não comprova experiência corporativa direta.":
    "Teaching may support training, but it does not prove direct corporate experience.",
  "Docência demonstra comunicação e planejamento com evidência adequada.":
    "Teaching shows communication and planning when the evidence is adequate.",
  "Planejamento pedagógico pode apoiar organização de rotinas.":
    "Lesson planning may support organizing routines.",
  "Protocolos clínicos transferem para ambientes regulados e documentados.":
    "Clinical protocols transfer to regulated, documented environments.",
  "Atuação em saúde pode demonstrar trabalho sob pressão.":
    "Health work may show the ability to work under pressure.",
  "Psicologia pode apoiar RH, mas não substitui experiência direta na função.":
    "Psychology may support HR, but does not replace direct experience in the role.",
  "Escuta ativa é transferível quando há evidência no currículo.":
    "Active listening transfers when the resume shows evidence.",
  "Pode apoiar trilhas de desenvolvimento e cultura.": "May support development paths and culture.",
  "Planejamento de obras transfere para cronograma e execução.":
    "Construction planning transfers to scheduling and execution.",
  "Orçamento de obra pode apoiar análise financeira operacional.":
    "Construction budgeting may support operational financial analysis.",
  "Gestão de obra é evidência forte para coordenação técnica.":
    "Construction management is strong evidence of technical coordination.",
  "Briefing com cliente transfere para discovery e requisitos.":
    "Client briefing transfers to discovery and requirements.",
  "CAD/BIM apoia requisitos de desenho técnico quando explicitado.":
    "CAD/BIM supports technical drawing requirements when stated.",
  "Projetos acadêmicos/autorais ajudam, mas não viram experiência corporativa.":
    "Academic or personal projects help, but do not become corporate experience.",
  "Diagnóstico técnico transfere para suporte e análise de falhas.":
    "Technical diagnosis transfers to support and failure analysis.",
  "Experiência com equipamentos apoia ambientes industriais.":
    "Experience with equipment supports industrial environments.",
  "Análise de risco transfere para compliance e segurança.":
    "Risk analysis transfers to compliance and safety.",
  "Investigação técnica apoia análise de incidentes.":
    "Technical investigation supports incident analysis.",
  "Documentação técnica ajuda processos de segurança.":
    "Technical documentation helps security processes.",
  "Skill presente no currículo: {0}": "Skill present in the resume: {0}",
  "Memória não encontrada: {0}": "Memory not found: {0}",
  "Mesma origem ou evidência normalizada; registro atualizado.":
    "Same source or normalized evidence; record updated.",
  "Total de itens: {0}": "Total items: {0}",
  "Associação exploratória; não demonstra causalidade.":
    "Exploratory association; does not show causality.",
  "Sinais exploratórios baseados em eventos manuais. Amostra e associação não demonstram causalidade.":
    "Exploratory signals based on manual events. Sample and association do not show causality.",
  "Formato não suportado. Use PDF, DOCX, HTML, TXT ou JSON Resume.":
    "Unsupported format. Use PDF, DOCX, HTML, TXT or JSON Resume.",
  "Arquivo binário não suportado.": "Unsupported binary file.",
  "O arquivo tem senha ou é do formato antigo do Word (.doc). Abra-o no Word e salve como .docx, sem senha.":
    "The file has a password or is in the old Word format (.doc). Open it in Word and save it as .docx, without a password.",
  "Conteúdo ativo HTML foi removido durante a ingestão.":
    "Active HTML content was removed during the import.",
  "JSON Resume deve ser um objeto JSON.": "A JSON Resume must be a JSON object.",
  "Nome de arquivo inválido; caminhos não são aceitos.":
    "Invalid file name; paths are not accepted.",
  "Documento excede o limite local de 10 MiB.": "The document is over the local 10 MiB limit.",
  "Conteúdo do arquivo não corresponde à extensão declarada.":
    "The file content does not match its extension.",
  "Texto extraído excede o limite local de segurança.":
    "The extracted text is over the local safety limit.",
  "Nenhum texto legível foi extraído; revise o arquivo original.":
    "No readable text was extracted; check the original file.",
  "O arquivo não está em UTF-8 e as letras saíram trocadas. Salve-o de novo com a codificação UTF-8.":
    "The file is not in UTF-8 and its letters came out wrong. Save it again with the UTF-8 encoding.",
  "O fim do arquivo não foi lido: um trecho de script ou objeto do HTML não foi fechado. Abra a página no navegador e salve em PDF.":
    "The end of the file was not read: a script or object in the HTML was never closed. Open the page in a browser and save it as a PDF.",
  "Relações externas do DOCX foram ignoradas; nenhuma rede foi acessada.":
    "External DOCX relationships were ignored; no network was accessed.",
  "Campos do JSON sem lugar no currículo ficaram de fora: {0}. Se importarem, escreva-os no editor.":
    "JSON fields with no place in the resume were left out: {0}. If they matter, write them in the editor.",
  "Sem confirmação, ficaram fora do JSON Resume: {0}. Confirme no editor e exporte de novo.":
    "Not confirmed, so left out of the JSON Resume: {0}. Confirm them in the editor and export again.",
  "O JSON Resume não tem lugar para estas seções: {0}. Baixe também em PDF ou DOCX.":
    "JSON Resume has no place for these sections: {0}. Download it in PDF or DOCX too.",
  "O JSON Resume não tem lugar para este contato: {0}.":
    "JSON Resume has no place for this contact: {0}.",
  "JSON não atende ao contrato JSON Resume aceito.":
    "The JSON does not follow the accepted JSON Resume contract.",
  "DOCX excede o limite descompactado de segurança.": "The DOCX is over the safe unpacked size.",
  "DOCX apresenta razão de compressão insegura.": "The DOCX has an unsafe compression ratio.",
  "DOCX inválido ou corrompido.": "Invalid or corrupted DOCX.",
  "O contato está só no cabeçalho ou rodapé. Aqui ele foi lido, mas alguns leitores ignoram essa área; repita-o no corpo.":
    "The contact details are only in the header or footer. They were read here, but some readers ignore that area; repeat them in the body.",
  "Há tabela. Aqui ela foi lida linha a linha, ou célula a célula quando serve de moldura; outros leitores podem trocar a ordem.":
    "There is a table. It was read line by line here, or cell by cell when it only frames the text; other readers may swap the order.",
  "Há caixa de texto. Aqui ela foi lida; muitos leitores a ignoram.":
    "There is a text box. It was read here; many readers ignore it.",
  "{0} [imagem|imagens]. Texto dentro de imagem não é lido.":
    "{0} [image|images]. Text inside an image is not read.",
  "Cargo não informado.": "Role not provided.",
  "Empresa não informada.": "Company not provided.",
  "Localização não informada.": "Location not provided.",
  "Modalidade não informada.": "Work model not provided.",
  "Tipo de contrato não informado.": "Contract type not provided.",
  "Faixa salarial não informada.": "Salary range not provided.",
  "PDF criptografado ou protegido por senha não é aceito.":
    "Encrypted or password-protected PDFs are not accepted.",
  "PDF inválido ou corrompido.": "Invalid or corrupted PDF.",
  "A leitura do PDF passou do tempo limite e foi interrompida.":
    "Reading the PDF passed the time limit and was stopped.",
  "{0} sem texto, ou quase: é imagem, digitalização ou letra convertida em desenho. Exporte o arquivo a partir do editor de texto. Para tentar ler a imagem neste computador, abra o SotuHire com python start.py --ocr.":
    "{0} without text, or almost: it is an image, a scan or letters turned into drawings. Export the file from a text editor. To try to read the image on this computer, open SotuHire with python start.py --ocr.",
  "{0} sem texto, ou quase: é imagem, digitalização ou letra convertida em desenho. O OCR deste computador não chegou a ela ou não reconheceu nada: ele lê até 10 páginas por arquivo. Divida o arquivo ou exporte-o a partir do editor de texto.":
    "{0} without text, or almost: it is an image, a scan or letters turned into drawings. The OCR on this computer did not get to it or recognized nothing: it reads up to 10 pages per file. Split the file or export it from a text editor.",
  "{0}: a imagem parece fraca ou torta, e parte do texto pode não ter sido lida. Compare com o arquivo. Digitalize de novo, reta e com mais resolução, ou exporte o arquivo a partir do editor de texto.":
    "{0}: the image looks faint or crooked, and part of the text may not have been read. Compare it with the file. Scan it again, straight and at a higher resolution, or export the file from a text editor.",
  "{0}: a fonte do arquivo não diz qual é cada letra, e algumas saíram trocadas ou sumiram. Exporte o arquivo de novo a partir do editor de texto.":
    "{0}: the font in the file does not say which letter is which, and some came out wrong or were lost. Export the file again from a text editor.",
  "{0}: imagem ou digitalização. As letras foram reconhecidas neste computador (OCR) e podem ter trocas: confira. Outros leitores podem não ler nada; exporte o arquivo a partir do editor de texto.":
    "{0}: an image or a scan. The letters were recognized on this computer (OCR) and may be wrong: check them. Other readers may see nothing; export the file from a text editor.",
  "{0} não foi lida: falha ou limite de tempo e tamanho.":
    "{0} not read: failure, or time or size limit.",
  "{0} com imagem grande. O que estiver escrito dentro dela não foi lido.":
    "{0} with a large image. Whatever is written inside it was not read.",
  "{0} em duas colunas. Aqui cada coluna foi lida por inteiro; outros leitores podem misturar as linhas.":
    "{0} in two columns. Each column was read in full here; other readers may mix the lines.",
  "{0} com texto lado a lado. Confira se a ordem de leitura ficou certa.":
    "{0} with side-by-side text. Check that the reading order is right.",
  "Formato não suportado. Use TXT, PDF ou DOCX.": "Unsupported format. Use TXT, PDF or DOCX.",
  "Documentação útil para entendimento e uso.": "Documentation useful for understanding and usage.",
  "Estrutura do projeto transmite organização.": "The project structure conveys organization.",
  "Há sinais visíveis de testes.": "There are visible signs of tests.",
  "Mensagens de commit comunicam mudanças com clareza.":
    "Commit messages communicate changes clearly.",
  "Estrutura do projeto oferece poucos sinais arquiteturais.":
    "The project structure offers few architectural signals.",
  "Não foram encontrados sinais suficientes de testes.": "Not enough signs of tests were found.",
  "Mensagens de commit podem ser mais específicas e consistentes.":
    "Commit messages could be more specific and consistent.",
  "Stack técnica pouco evidente na página analisada.":
    "The technical stack is not very evident on the analyzed page.",
  "O projeto deve usar uma URL HTTP ou HTTPS.": "The project must use an HTTP or HTTPS URL.",
  "Asset com afirmações exige evidência antes da confirmação.":
    "A text with claims needs evidence before it is confirmed.",
  "Extração local conservadora: revise antes de adicionar ao perfil.":
    "Conservative local extraction: review before adding to the profile.",
  "Seu nome e contato não viram fato: eles ficam em Identidade e objetivos.":
    "Your name and contact do not become a fact: they go in Identity and goals.",
  "{0} [trecho não virou|trechos não viraram] item: {1}. Se algum importar, adicione à mão no Perfil.":
    "{0} [passage|passages] did not become an item: {1}. If any matters, add it by hand in the Profile.",
  "O texto tem itens demais para uma revisão só: {0} ficaram de fora, a partir do fim. Importe essa parte em outra vez.":
    "The text has too many items for one review: {0} were left out, from the end. Import that part another time.",
  "Algum registro, curso ou certificação precisa de evidência adicional?":
    "Does any license, course or certification need more evidence?",
  "Informação de perfil a revisar": "Profile information to review",
  "Contexto montado para: {0}.": "Context built for: {0}.",
  "Conflito preservado para revisão; Universal confirmado mantém prioridade.":
    "Conflict kept for review; the confirmed Universal Profile has priority.",
  "Contexto de perfil inválido.": "Invalid profile context.",
  "Sinal de extensão: {0}": "Extension signal: {0}",
  "Momento de carreira: {0}": "Career stage: {0}",
  "Item de perfil não encontrado.": "Profile item not found.",
  "Mesma referência de origem ou conteúdo normalizado; revise antes de mesclar.":
    "Same source reference or normalized content; review before merging.",
  "O SotuHire ajuda a organizar e interpretar editais, mas o edital oficial sempre prevalece. Revise manualmente requisitos, datas, taxa, documentos, conteúdo programático e regras da banca.":
    "SotuHire helps you organize and read exam notices, but the official notice always prevails. Check requirements, dates, fee, documents, syllabus and exam-board rules yourself.",
  "Edital importado para revisão": "Notice imported for review",
  "CNH exigida no edital.": "The notice requires a driver's license.",
  "Nacionalidade brasileira ou regra equivalente.": "Brazilian nationality or an equivalent rule.",
  "Teste de aptidão física previsto.": "A physical fitness test is planned.",
  "Texto curto: o edital pode estar truncado ou incompleto.":
    "Short text: the notice may be cut off or incomplete.",
  "Não encontrei data clara de fim de inscrição.": "I found no clear registration deadline.",
  "Não encontrei data clara de prova.": "I found no clear exam date.",
  "Não encontrei requisitos claros; revise o edital oficial.":
    "I found no clear requirements; check the official notice.",
  "Salário, vencimento ou bolsa não foi identificado com clareza.":
    "Salary or grant was not clearly identified.",
  "Taxa de inscrição não foi identificada com clareza.":
    "The registration fee was not clearly identified.",
  "Conteúdo programático não foi identificado ou parece incompleto.":
    "The syllabus was not identified or looks incomplete.",
  "Os cargos, datas e requisitos extraídos batem com o edital oficial?":
    "Do the extracted roles, dates and requirements match the official notice?",
  "Algum requisito legal precisa de leitura manual da banca ou do órgão?":
    "Does any legal requirement need you to read the exam board's or agency's text?",
  "Qual cargo você quer comparar com o seu Perfil Profissional Universal?":
    "Which role do you want to compare with your Universal Professional Profile?",
  "Comprovante de escolaridade.": "Proof of education.",
  "Registro ativo em {0}.": "Active license at {0}.",
  "Evidência de experiência compatível.": "Evidence of matching experience.",
  "Pontuação inicial: revise requisitos legais e edital oficial antes de decidir.":
    "Initial score: review the legal requirements and the official notice before deciding.",
  "O SotuHire não presume registro profissional, graduação concluída ou inscrição feita.":
    "SotuHire does not assume a professional license, a completed degree or a registration.",
  "Há requisitos obrigatórios sem evidência no Perfil.":
    "There are required items without evidence in the Profile.",
  "Há requisitos que precisam de confirmação manual.": "Some requirements need your confirmation.",
  "Há sinal no contexto, mas falta evidência confirmada no Perfil.":
    "There is a signal in the context, but no confirmed evidence in the Profile.",
  "Edital revisado salvo localmente. Nenhuma inscrição foi feita.":
    "Reviewed notice saved locally. No registration was made.",
  "Rascunho estruturado por IA: revise todos os campos antes de salvar.":
    "Draft structured by AI: review every field before saving.",
  "IA indisponível ou resposta inválida; usei parser local de edital.":
    "AI unavailable or invalid answer; I used the local notice parser.",
  "Mesmo edital por URL normalizada, número oficial ou conteúdo.":
    "Same notice by normalized URL, official number or content.",
  "Edital duplicado consolidado com fontes preservadas.":
    "Duplicate notice merged with its sources kept.",
  "Plano inicial: ajuste manualmente conforme edital oficial, banca e sua rotina.":
    "Initial plan: adjust it to the official notice, the exam board and your routine.",
  "O plano não promete aprovação e não substitui leitura do edital.":
    "The plan does not promise approval and does not replace reading the notice.",
  "Data de prova ausente; gerei prioridade sem calendário.":
    "No exam date; I set priorities without a calendar.",
  "Reserva: {0}h para simulados, leitura do edital e revisão.":
    "Reserve: {0}h for practice exams, reading the notice and review.",
  "Use HH:MM para horário silencioso.": "Use HH:MM for quiet hours.",
  "{0} encontrou oportunidades para revisão manual.": "{0} found opportunities for your review.",
  "Agendamento não encontrado.": "Schedule not found.",
  "{0} encontrou oportunidades para revisão manual alinhadas a {1}.":
    "{0} found opportunities for your review that match {1}.",
  "Lease local já está em uso.": "The local lease is already in use.",
  "Agendamento já está em execução.": "The schedule is already running.",
  "Abra e revise manualmente a fonte {0}. O SotuHire não coleta cookies, tokens, sessão ou headers.":
    "Open and review the source {0} yourself. SotuHire does not collect cookies, tokens, session data or headers.",
  "{0} [resultado|resultados] do Radar agendado": "{0} scheduled Radar [result|results]",
  "Radar agendado encontrou erro de fonte": "The scheduled Radar found a source error",
  "Revise as fontes do agendamento antes da próxima execução.":
    "Review the schedule's sources before the next run.",
  "Fonte planejada ou desativada; nada foi consultado automaticamente.":
    "Planned or disabled source; nothing was queried automatically.",
  "API oficial exige contrato documentado e conector específico antes de consultar.":
    "An official API needs a documented contract and its own connector before it is queried.",
  "Fonte exige chave do usuário; a chave deve ficar apenas no backend local.":
    "This source needs your key; the key must stay only in the local backend.",
  "Revisar o texto original antes de salvar.": "Review the original text before saving.",
  "Enviar para Caixa de Entrada se a vaga fizer sentido.":
    "Send to the Inbox if the job makes sense.",
  "Rodar compatibilidade com currículo antes de se candidatar.":
    "Check the match with your resume before applying.",
  "Wishlist não encontrada.": "Wishlist not found.",
  "Fonte do Radar não encontrada.": "Radar source not found.",
  "Resultado do Radar não encontrado.": "Radar result not found.",
  "Alerta do Radar não encontrado.": "Radar alert not found.",
  "Modelo de trabalho compatível com a preferência.": "The work model matches your preference.",
  "Empresa aparece na lista desejada.": "The company is on your wanted list.",
  "Empresa aparece na lista de exclusão da wishlist.":
    "The company is on the wishlist's exclusion list.",
  "ATS estimado abaixo do mínimo definido.": "Estimated ATS below your minimum.",
  "Resultado mantido para revisão manual; sinais ainda são fracos.":
    "Result kept for your review; the signals are still weak.",
  "Evidências limitadas ao texto público da fonte.":
    "Evidence limited to the source's public text.",
  "Nenhuma fonte ativa configurada para o Radar.": "No active source set up for the Radar.",
  "Nenhuma wishlist ativa; crie uma wishlist ou informe palavras-chave.":
    "No active wishlist; create a wishlist or enter keywords.",
  "Esta vaga já aparece na Caixa de Entrada ou no Tracker.":
    "This job already appears in the Inbox or the Tracker.",
  "Refresh manual, limitado e com revisão humana.": "Manual, limited refresh with human review.",
  "Leitura pontual, sem login, sem insistir em bloqueios.":
    "One-off reading, with no login and no insisting on blocked pages.",
  "Estrutura segura; conector real depende de contrato oficial documentado.":
    "Safe structure; a real connector depends on a documented official contract.",
  "Agendável como lembrete local revisável; não coleta cookies, tokens, sessão ou headers.":
    "Can be scheduled as a local reminder to review; does not collect cookies, tokens, session data or headers.",
  "Fonte recorrente CSV/JSON fica planejada para uma versão futura.":
    "A recurring CSV/JSON source is planned for a future version.",
  "Título parcialmente alinhado com os cargos alvo.": "The title partly matches the target roles.",
  "Cargo não bate claramente com a wishlist.": "The role does not clearly match the wishlist.",
  "Nova vaga com {0}% de aderência": "New job with a {0}% fit",
  "IA falhou no Radar; usei explicação local.":
    "The AI failed on the Radar; I used the local explanation.",
  "Usei apenas sinais do texto livre e do contexto local permitido.":
    "I used only signals from the free text and from the allowed local context.",
  "Campos ausentes ficaram em branco ou como sugestões conservadoras.":
    "Missing fields were left blank or as conservative suggestions.",
  "Quais cargos você realmente aceita?": "Which roles would you really accept?",
  "Alguma cidade, contrato, escala ou empresa deve ser excluída?":
    "Should any city, contract, shift or company be excluded?",
  "A wishlist não foi salva automaticamente; revise antes de confirmar.":
    "The wishlist was not saved automatically; review it before confirming.",
  "Não inventei formação, registro profissional, certificação ou experiência.":
    "I did not make up education, licenses, certifications or experience.",
  "Rascunho gerado a partir de texto livre. Revise cargos, requisitos e filtros antes de salvar.":
    "Draft created from free text. Review roles, requirements and filters before saving.",
  "Deseja usar o perfil local para complementar preferências?":
    "Do you want to use the local profile to complete the preferences?",
  "Keyword pedida pela vaga sem evidência suficiente: {0}":
    "Keyword requested by the job without enough evidence: {0}",
  "Nenhuma evidência fornecida para criar sugestões de currículo.":
    "No evidence provided to create resume suggestions.",
  "Gap crítico do Match Engine 2.0: {0}": "Critical gap from the Match Engine: {0}",
  "Não declarar sem evidência: {0}": "Do not claim without evidence: {0}",
  "A seção '{0}' foi marcada como informação inventada.":
    "The section '{0}' was marked as made-up information.",
  "A seção '{0}' não possui fonte de evidência.": "The section '{0}' has no evidence source.",
  "URL inicial do navegador inválida.": "Invalid browser start URL.",
  "A URL inicial deve usar HTTP ou HTTPS.": "The start URL must use HTTP or HTTPS.",
  "A URL inicial não pode conter credenciais.": "The start URL cannot contain credentials.",
  "O endpoint CDP deve usar HTTP local sem credenciais.":
    "The CDP endpoint must use local HTTP without credentials.",
  "O endpoint CDP permitido é o loopback local na porta 9222.":
    "The only allowed CDP endpoint is the local loopback on port 9222.",
  "Chrome, Edge ou Chromium não foi encontrado. Defina SOTUHIRE_BROWSER_PATH com o caminho do executável.":
    "Chrome, Edge or Chromium was not found. Set SOTUHIRE_BROWSER_PATH to the executable path.",
  "O endpoint CDP precisa informar uma porta.": "The CDP endpoint must include a port.",
  "O navegador foi iniciado, mas o endpoint CDP não respondeu a tempo.":
    "The browser started, but the CDP endpoint did not answer in time.",
  "Navegador do SotuHire aberto. Faça login manualmente nele e depois inicie a coleta.":
    "SotuHire browser open. Sign in yourself, then start collecting.",
  "Nenhum navegador do SotuHire está ouvindo neste endpoint.":
    "No SotuHire browser is listening on this endpoint.",
  "Coleta pública falhou com HTTP {0}.": "The public collection failed with HTTP {0}.",
  "Cole o conteúdo visível da vaga atual antes de capturar.":
    "Paste the visible content of the current job before capturing.",
  "A fonte autenticada precisa de seletores 'item' ou 'link' configurados.":
    "The signed-in source needs 'item' or 'link' selectors.",
  "Navegador autenticado desconectado. Clique em 'Abrir navegador para login' e faça login manualmente antes de coletar.":
    "The signed-in browser is disconnected. Click 'Open browser to sign in' and sign in yourself before collecting.",
  "A plataforma solicitou login, checkpoint ou CAPTCHA. Resolva manualmente no navegador antes de tentar novamente.":
    "The platform asked for a sign-in, checkpoint or CAPTCHA. Resolve it yourself in the browser before trying again.",
  "Nenhum contexto Chromium autenticado foi encontrado via CDP.":
    "No signed-in Chromium context was found through CDP.",
  "Confirme a autorização desta fonte antes da coleta autenticada.":
    "Confirm the authorization for this source before the signed-in collection.",
  "O identificador do board Greenhouse é inválido.": "Invalid Greenhouse board identifier.",
  "A resposta Greenhouse não contém uma URL pública de detalhe válida.":
    "The Greenhouse answer has no valid public detail URL.",
  "Informe uma URL pública de board Greenhouse.": "Enter a public Greenhouse board URL.",
  "HTML excede o limite seguro para JSON-LD.": "The HTML is over the safe limit for JSON-LD.",
  "O identificador do site Lever é inválido.": "Invalid Lever site identifier.",
  "A resposta Lever não contém uma URL pública de detalhe válida.":
    "The Lever answer has no valid public detail URL.",
  "A API pública Lever retornou um contrato inesperado.":
    "The public Lever API returned an unexpected contract.",
  "Informe uma URL pública de site Lever.": "Enter a public Lever site URL.",
  "O endereço não respondeu com um feed RSS ou Atom. Use o link do feed, não o da página.":
    "The address did not answer with an RSS or Atom feed. Use the link of the feed, not of the page.",
  "{0}: lidas as {1} primeiras vagas de {2}.": "{0}: read the first {1} jobs of {2}.",
  "Feed excede o limite seguro de coleta.": "The feed is over the safe collection limit.",
  "Oportunidade sem título": "Untitled opportunity",
  "A URL pública excedeu o limite de redirects.": "The public URL redirected too many times.",
  "Informe uma URL pública HTTP ou HTTPS.": "Enter a public HTTP or HTTPS URL.",
  "URLs públicas não podem conter credenciais.": "Public URLs cannot contain credentials.",
  "A coleta pública não acessa endereços locais.":
    "Public collection does not access local addresses.",
  "O host público não pode ser resolvido.": "The public host could not be resolved.",
  "Método HTTP público não permitido.": "Public HTTP method not allowed.",
  "Corpo da requisição pública excede o limite seguro.":
    "The public request body is over the safe limit.",
  "A coleta pública não acessa endereços locais ou privados.":
    "Public collection does not access local or private addresses.",
  "Header de coleta pública inválido.": "Invalid public collection header.",
  "A URL pública possui uma porta inválida.": "The public URL has an invalid port.",
  "Redirect HTTPS para HTTP não é permitido.": "Redirecting from HTTPS to HTTP is not allowed.",
  "Resposta excede o limite seguro de coleta.": "The answer is over the safe collection limit.",
  "A URL parece exigir autenticação. A coleta pública não é permitida; use o modo Navegador autenticado autorizado quando aplicável.":
    "The URL seems to require a sign-in. Public collection is not allowed; use the authorized signed-in browser when it applies.",
  "Para LinkedIn, selecione 'Navegador autenticado autorizado', abra o navegador dedicado e faça login manualmente nele.":
    "For LinkedIn, choose 'Authorized signed-in browser', open the dedicated browser and sign in yourself.",
  "Tipo de fonte não registrado: {0}": "Unregistered source type: {0}",
  "Página pública de carreira indicada pelo radar.": "Public career page suggested by the radar.",
  'Criar alerta manual para "{0}" e {1}.': 'Create a manual alert for "{0}" and {1}.',
  'Acompanhar posts com "estamos contratando", "vaga aberta" e "time crescendo".':
    'Follow posts with "we are hiring", "open position" and "growing team".',
  "Revisar páginas públicas de carreira das empresas-alvo uma vez por semana.":
    "Check the public career pages of your target companies once a week.",
  "Cargo sem senioridade ou responsabilidades claras.":
    "A role without seniority or clear responsibilities.",
  "Post sem empresa, localização ou forma oficial de candidatura.":
    "A post without a company, a place or an official way to apply.",
  "Descrição genérica que pede muitas áreas sem prioridade.":
    "A generic description that asks for many fields without priority.",
  "Segunda: executar as queries principais para {0} e salvar até 5 oportunidades.":
    "Monday: run the main queries for {0} and save up to 5 opportunities.",
  "Quarta: procurar posts públicos, páginas de carreira e cargos equivalentes.":
    "Wednesday: look for public posts, career pages and equivalent roles.",
  "Encontrar posts públicos com vagas, indicações e times crescendo.":
    "Find public posts with jobs, referrals and growing teams.",
  "Pesquisar páginas públicas de carreira de empresas de tecnologia.":
    "Search the public career pages of technology companies.",
  "Priorizar estágio e início de carreira.": "Prioritize internships and early-career jobs.",
  "Priorizar oportunidades remotas no Brasil.": "Prioritize remote opportunities in Brazil.",
  "O armazenamento de autenticação local é inválido.": "The local authentication store is invalid.",
  "O pairing exige uma origem local explícita.": "Pairing requires an explicit local origin.",
  "A sessão local não está autenticada.": "The local session is not signed in.",
  "O armazenamento de autenticação local está corrompido.":
    "The local authentication store is corrupted.",
  "O pairing já foi utilizado.": "This pairing was already used.",
  "O pairing expirou ou não existe.": "The pairing expired or does not exist.",
  "A prova de pairing é inválida.": "The pairing proof is invalid.",
  "A sessão local expirou ou pertence a outra origem.":
    "The local session expired or belongs to another origin.",
  "A página não pode ser lida automaticamente. Se ela exigir login, bloquear acesso ou não permitir leitura pública simples, faça login manualmente no navegador autorizado ou cole o texto da vaga manualmente. Detalhe local: {0}":
    "The page cannot be read automatically. If it requires a login, blocks access or does not allow simple public reading, sign in yourself in the authorized browser or paste the job text. Local detail: {0}",
  "IA em lote usa enriquecimento local nesta versão.":
    "Batch AI uses local enrichment in this version.",
  "CSV sem cabeçalho.": "CSV without a header.",
  "Captura existente não encontrada.": "Existing capture not found.",
  "Páginas de carreira abertas": "Open career pages",
  "Leitura pública simples futura, sempre com revisão manual.":
    "Simple public reading in the future, always with human review.",
  "RSS/Atom público com refresh manual pelo Radar, sem salvar no tracker sem ação.":
    "Public RSS/Atom with manual refresh in the Radar; nothing is saved to the tracker without your action.",
  "Somente APIs documentadas, com chave do usuário quando aplicável.":
    "Documented APIs only, with your own key when one applies.",
  "Importação manual recorrente com revisão antes de analisar ou salvar.":
    "Recurring manual import with review before analyzing or saving.",
  "Links adicionados pelo usuário e registrados no histórico local.":
    "Links you add, recorded in the local history.",
  "A página pública não trouxe texto legível.": "The public page had no readable text.",
  "Captura assistida autenticada; revisar antes de salvar.":
    "Signed-in assisted capture; review before saving.",
  "Mesclada com {0}; histórico preservado.": "Merged with {0}; history kept.",
  "Salva em Candidaturas como {0}.": "Saved to Applications as {0}.",
  "Diretório seguro: não faz login automático, bypass de CAPTCHA ou candidatura automática.":
    "Safe directory: no automatic login, CAPTCHA bypass or automatic application.",
  "Backup não encontrado: {0}": "Backup not found: {0}",
  "Formato de backup incompatível: {0}": "Incompatible backup format: {0}",
  "Backup criado por versão incompatível do aplicativo: {0}":
    "Backup created by an incompatible version of the app: {0}",
  "Banco versionado sem schema_metadata.": "Versioned database without schema_metadata.",
  "Schema divergente dentro do banco arquivado.":
    "The schema inside the archived database differs.",
  "Backup contém caminhos duplicados no manifesto.": "The backup manifest has duplicate paths.",
  "Backup sem manifest.json.": "Backup without manifest.json.",
  "Versão de aplicativo inválida no backup: {0}": "Invalid app version in the backup: {0}",
  "Caminho inseguro no backup: {0}": "Unsafe path in the backup: {0}",
  "Arquivo declarado ausente no backup: {0}": "Declared file missing from the backup: {0}",
  "Banco SQLite inválido no backup: {0}": "Invalid SQLite database in the backup: {0}",
  "Banco SQLite corrompido no backup: {0}": "Corrupted SQLite database in the backup: {0}",
  "Schema do banco diverge do manifesto: {0} != {1}":
    "The database schema differs from the manifest: {0} != {1}",
  "JSON raiz deve ser objeto ou lista.": "The JSON root must be an object or a list.",
  "Banco SQLite ainda não existe; execute a migração quando desejar.":
    "The SQLite database does not exist yet; run the migration when you want.",
  "Store em quarantine; restauração explícita necessária. Erro: {0}.":
    "Store in quarantine; an explicit restoration is needed. Error: {0}.",
  "ID duplicado no store legado.": "Duplicate ID in the legacy store.",
  "Candidatura legada sem snapshot da vaga.": "Legacy application without a job snapshot.",
  "Oportunidade sem referência de origem.": "Opportunity without a source reference.",
  "Oportunidade sem snapshot imutável.": "Opportunity without an immutable snapshot.",
  "Edital sem snapshot imutável.": "Exam notice without an immutable snapshot.",
  "Execução de IA com metadados incompletos.": "AI run with incomplete metadata.",
  "Banco SQLite inválido ou ilegível: {0}.": "Invalid or unreadable SQLite database: {0}.",
  "{0} memórias não possuem referência de origem.": "{0} memories have no source reference.",
  "Data inválida no campo {0}.": "Invalid date in the field {0}.",
  "Restore permitido somente de backup ou quarantine do store.":
    "Restoration is allowed only from the store's backup or quarantine.",
  "Store em estado degraded; execute restore explícito antes de gravar: {0}":
    "Degraded store; run an explicit restoration before writing: {0}",
  "Store JSON indisponível para leitura: {0}": "JSON store cannot be read: {0}",
  "Store JSON em uso por outro processo: {0}": "JSON store in use by another process: {0}",
  "Histórico local deve conter uma lista JSON.": "The local history must contain a JSON list.",
  "Confirme o aviso de privacidade antes de salvar.": "Confirm the privacy notice before saving.",
  "Caminho relativo de armazenamento inválido.": "Invalid relative storage path.",
  "Caminho absoluto externo não é permitido.": "An external absolute path is not allowed.",
  "O diretório raiz não pode ser usado como arquivo.": "The root folder cannot be used as a file.",
  "Caminho fora do armazenamento permitido.": "Path outside the allowed storage.",
  "Métricas descritivas; não demonstram causalidade nem garantem resultado futuro.":
    "Descriptive metrics; they do not show causality or guarantee a future result.",
  "Amostra pequena (n<5); não generalize as taxas.":
    "Small sample (n<5); do not generalize the rates.",
  "Sem candidaturas aplicadas no período; taxas usam denominador zero.":
    "No applications sent in this period; the rates have a zero denominator.",
  "Currículo usado na análise": "Resume used in the analysis",
  "Currículo ajustado para {0}": "Resume tailored for {0}",
  "Feedback não encontrado.": "Feedback not found.",
  "Uma das evidências da relação não existe.":
    "One of the evidence items in the link does not exist.",
  "Evidência não encontrada.": "Evidence not found.",
  "Plano não encontrado.": "Plan not found.",
  "Proposta não encontrada.": "Proposal not found.",
  "Candidatura não encontrada.": "Application not found.",
  "Mapeamento não encontrado.": "Mapping not found.",
  "Conteúdo base64 inválido.": "Invalid base64 content.",
  "Captura atualizada.": "Capture updated.",
  "Nenhuma alteração aplicada.": "No change applied.",
  "Notificação dispensada.": "Notification dismissed.",
  "Notificação marcada como lida.": "Notification marked as read.",
  "Perfil atualizado.": "Profile updated.",
  "Item adicionado ao perfil.": "Item added to the profile.",
  "Item atualizado.": "Item updated.",
  "Payload contém campo inseguro.": "The payload has an unsafe field.",
  "Wishlist criada.": "Wishlist created.",
  "Wishlist atualizada.": "Wishlist updated.",
  "Wishlist desativada.": "Wishlist turned off.",
  "Agendamento criado.": "Schedule created.",
  "Agendamento atualizado.": "Schedule updated.",
  "Agendamento pausado.": "Schedule paused.",
  "Resultado atualizado.": "Result updated.",
  "Alerta atualizado.": "Alert updated.",
  "Radar concluído: {0} [vaga|vagas], {1} [alerta|alertas], {2} [erro|erros].":
    "Radar finished: {0} [job|jobs], {1} [alert|alerts], {2} [error|errors].",
  "Captura assistida exige revisão humana.": "Assisted capture needs human review.",
  "Importação concluída: {0} [item|itens], {1} [duplicado|duplicados].":
    "Import finished: {0} [item|items], {1} [duplicate|duplicates].",
  "Importação concluída: {0} itens, {1} duplicados, {2} erros.":
    "Import finished: {0} items, {1} duplicates, {2} errors.",
  "JSON inválido.": "Invalid JSON.",
  "{0} [item acadêmico adicionado|itens acadêmicos adicionados] ao Perfil Profissional Universal.":
    "{0} academic [item|items] added to the Universal Professional Profile.",
  "Gemini indisponível. Usando análise local.": "Gemini unavailable. Using the local analysis.",
  "“{0}” aparece {1} vezes.": "“{0}” appears {1} times.",
  "Vaga salva no SotuHire.": "Job saved to SotuHire.",
  "Vaga comparada com o seu Perfil.": "Job compared with your Profile.",
  "Vaga salva. Preencha o seu Perfil no SotuHire para comparar.":
    "Job saved. Fill in your Profile in SotuHire to compare it.",
  "Vaga no Tracker.": "Job in the Tracker.",
  "Navegador autenticado conectado e pronto.": "Signed-in browser connected and ready.",
  "Buscar vagas corporativas brasileiras por cargo e senioridade.":
    "Search Brazilian corporate jobs by role and seniority.",
  "Executar manualmente as queries sugeridas e comparar fontes.":
    "Run the suggested queries yourself and compare sources.",
  "Mescla visual confirmada pelo usuário; histórico preservado.":
    "Merge confirmed by the user; history kept.",
  "Schema atual {0}; esperado {1}.": "Current schema {0}; expected {1}.",
  "Arquivo legado inválido: {0}.": "Invalid legacy file: {0}.",
  "Snapshots distintos possuem conteúdo idêntico.": "Different snapshots have identical content.",
  "Uma das vagas escolhidas não está mais salva.": "One of the chosen jobs is no longer saved.",
  "Escolha vagas diferentes para comparar.": "Choose different jobs to compare.",
  "A vaga pede {0}. Está confirmado no seu Perfil, mas não aparece no currículo.":
    "The role asks for {0}. It is confirmed in your Profile but the resume does not show it.",
  "A vaga pede {0} e o currículo mostra só uma parte. Detalhe no Perfil o que você já fez.":
    "The role asks for {0} and the resume shows only part of it. Describe in your Profile what you have done.",
  "A vaga pede {0} e nada confirmado no seu Perfil mostra isso. Se você tem, adicione ao Perfil. Se não tem, não escreva.":
    "The role asks for {0} and nothing confirmed in your Profile shows it. If you have it, add it to your Profile. If you do not, leave it out.",
  Requisitos: "Requirements",
  "Sem fato confirmado no currículo para escrever este texto.":
    "The resume has no confirmed fact to write this text from.",
  "O anúncio também pede {0}, que o seu currículo não mostra.":
    "The ad also asks for {0}, which your resume does not show.",
  "Escreva o que atrai você nesta vaga: o SotuHire não inventa motivação.":
    "Write what draws you to this role: SotuHire does not make up motivation.",
  "Nenhum projeto confirmado neste currículo.": "This resume has no confirmed project.",
  "Esta lista é um lembrete: nada é enviado por você.":
    "This list is a reminder: nothing is sent for you.",
  Contato: "Contact",
  "Dados que ficaram fora desta cópia: {0}.": "Data left out of this copy: {0}.",
  "Um texto que você salvou parece conter uma chave de acesso, e a cópia leva esse texto. Apague a chave antes de entregar a cópia a alguém: {0}.":
    "A text you saved seems to contain an access key, and the copy carries that text. Delete the key before giving the copy to anyone: {0}.",
  "Estão danificados na cópia e não serão restaurados: {0}.":
    "They are damaged in the copy and will not be restored: {0}.",
  "Há um diagrama ou gráfico. Aqui o texto dele foi lido no fim; muitos leitores o ignoram.":
    "There is a diagram or a chart. Here its text was read at the end; many readers ignore it.",
  "Há outro documento embutido neste, e ele não foi lido. Abra no Word, salve de novo como .docx e envie o novo arquivo.":
    "There is another document embedded in this one, and it was not read. Open it in Word, save it again as .docx and send the new file.",
  "Encontrei o que parece ser uma chave de acesso e troquei por [REDACTED] só na cópia: {0}.":
    "I found what looks like an access key and replaced it with [REDACTED] in the copy only: {0}.",
  "A cópia de segurança feita antes ficou sem: {0}.":
    "The safety copy made first does not have: {0}.",
  "A restauração parou por um erro. A pasta continua vazia, como estava.":
    "The restore stopped because of an error. The folder is still empty, as it was.",
  "A restauração parou no meio e parte dos dados pode estar misturada. Restaure a cópia de segurança feita antes: {0}.":
    "The restore stopped halfway and part of the data may be mixed. Restore the safety copy made first: {0}.",
  "Uma restauração foi interrompida e ainda não consegui desfazer o que ela mudou. Feche outros programas que usam os dados do SotuHire, confira se há espaço no disco e tente de novo. A cópia de segurança feita antes é {0}.":
    "A restore was interrupted and I could not undo what it changed yet. Close other programs that use the SotuHire data, check that the disk has space and try again. The safety copy made first is {0}.",
  "O SotuHire fechou no meio de uma restauração. Tudo voltou a ser como estava antes dela. Se ainda quiser restaurar, faça de novo.":
    "SotuHire closed in the middle of a restore. Everything is back as it was before it. If you still want to restore, do it again.",
  "O SotuHire fechou no meio de uma restauração e parte dos dados pode estar misturada. Restaure a cópia de segurança feita antes: {0}.":
    "SotuHire closed in the middle of a restore and part of the data may be mixed. Restore the safety copy made first: {0}.",
  "Uma restauração está em andamento ou parou no meio, e os dados podem estar misturados. Abra o SotuHire: ele desfaz o que ficou pela metade.":
    "A restore is running or stopped halfway, and the data may be mixed. Open SotuHire: it undoes what was left half done.",
  "Outro programa está usando os dados locais e a restauração parou. Tudo voltou a ser como estava. A cópia de segurança feita antes é {0}.":
    "Another program is using the local data and the restore stopped. Everything is back as it was. The safety copy made first is {0}.",
  "A restauração parou por um erro. Tudo voltou a ser como estava. A cópia de segurança feita antes é {0}.":
    "The restore stopped because of an error. Everything is back as it was. The safety copy made first is {0}.",
  "Não consegui fazer a cópia de segurança antes de restaurar. Nada foi alterado.":
    "I could not make the safety copy before restoring. Nothing was changed.",
  "O backup mais recente não tem este arquivo de dados. Crie outro backup.":
    "The latest backup does not have this data file. Create another backup.",
  "A IA explicou {0} de {1} vagas novas, começando pelas mais compatíveis. Outras {2} ficaram só com a análise local.":
    "The AI explained {0} of {1} new jobs, starting with the best matches. Another {2} only have the local analysis.",
  "Você ligou um lembrete a esta tarefa, e desfazer apagaria os dois. Nada foi mudado.":
    "You linked a reminder to this task, and undoing would delete both. Nothing was changed.",
  "Aprove a proposta antes de executar.": "Approve the proposal before running it.",
  "A proposta venceu antes de ser executada. Peça de novo ao Copilot.":
    "The proposal expired before it ran. Ask the Copilot again.",
  "Seus dados mudaram depois desta proposta, então ela não foi executada. Peça uma nova.":
    "Your data changed after this proposal, so it did not run. Ask for a new one.",
  "A ação não terminou. Nada foi mudado.": "The action did not finish. Nothing was changed.",
  "Só dá para desfazer uma ação já executada e que permite desfazer.":
    "Only an action that already ran and allows it can be undone.",
  "Esta ação não pode ser desfeita por aqui.": "This action cannot be undone here.",
  "Esta tarefa já existia antes da proposta. Nada foi mudado.":
    "This task existed before the proposal. Nothing was changed.",
  "A tarefa foi mudada depois da ação, e desfazer apagaria essa mudança. Nada foi mudado.":
    "The task was changed after the action, and undoing would erase that change. Nothing was changed.",
  "A evidência foi mudada depois da ação, e desfazer apagaria essa mudança. Nada foi mudado.":
    "The evidence was changed after the action, and undoing would erase that change. Nothing was changed.",
  "Escreva o que você quer planejar.": "Write what you want to plan.",
  "Este plano já foi concluído ou cancelado.": "This plan was already finished or cancelled.",
  "Esta proposta já foi decidida. Atualize a tela para ver como ficou.":
    "This proposal was already decided. Refresh the page to see the result.",
  "Esta proposta mudou em outra aba. Atualize a tela e tente de novo.":
    "This proposal changed in another tab. Refresh the page and try again.",
  "Este plano mudou em outra aba. Atualize a tela e tente de novo.":
    "This plan changed in another tab. Refresh the page and try again.",
};
