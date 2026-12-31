# Escopo atual do produto

O SotuHire v2.3 é um copiloto de carreira local-first, multiárea e orientado por evidências. Ele
organiza perfil, documentos, oportunidades e candidaturas em um Evidence Graph; deriva Career
State e próximas ações deterministicamente; e só executa escritas locais depois de preview e
aprovação humana. IA externa é opcional e nunca substitui o caminho determinístico local.

## Entregue

- API FastAPI local com pairing, sessão HttpOnly/CSRF, token nativo, Host/Origin estritos,
  rate limit e limites de corpo, lote e profundidade;
- Perfil Universal com fatos confirmados separados de conteúdo sourced/candidate/rejected;
- ingestão local PDF, DOCX, HTML, TXT e JSON Resume com proveniência e revisão; PDF digitalizado com o
  extra opcional `ocr`, em processo isolado e sem rede;
- Currículo Mestre, variantes, diff, preview e exports reais PDF/DOCX/JSON Resume;
- Preparar candidatura em cinco etapas, da vaga salva ao currículo certo, com cada mudança aceita ou recusada;
- revisão ATS em três respostas separadas (leitura, estrutura, aderência), com a linha que sustenta cada uma;
- "Parece atender": um modelo aponta uma linha, as regras conferem e só a pessoa confirma;
- comparação de duas a quatro vagas pelo que a pessoa confirmou, sem nota nem ranking;
- Professional Assets e Application Kit com lifecycle, aprovação por item e stale;
- Tracker transacional em SQLite, snapshots, outcomes manuais, Radar paginado e leases locais;
- fontes Greenhouse, Lever, JobPosting e RSS/Atom com proveniência e dedupe;
- taxonomias CBO/QBQ/ESCO/O*NET versionadas e ranking local explicável;
- Interview Preparation, STAR, perguntas, respostas e follow-up draft;
- tarefas, lembretes, Career Plan e export ICS explícito;
- instalação e abertura com `python start.py` no Windows, no Linux e no macOS;
- português e inglês em todas as telas, temas claro e escuro, ajuda contextual e onboarding;
- extensão MV3 0.12.0, em português e inglês, com captura que espera o SotuHire abrir;
- Gemini, OpenAI e Claude opt-in, fallback local explícito, schema estruturado e erros tipados.
- Ollama, LM Studio e OpenAI-compatible como provedor de todas as tarefas, só em endereços da própria máquina;
- matching determinístico por domínio, analytics descritivo e taxonomy updater reversível;
- boundaries SSRF, URL, paths, restore e launcher endurecidos e dependências auditadas.
- Evidence Inbox/Graph, portfólio multidisciplinar, Career State e Next Best Actions;
- Copilot contextual com planos persistentes, proposals, preview, risco, approval, audit e undo;
- Cockpit, fila de aprovações, busca universal e SQLite schema 8 como writer dos domínios v2.

## Modos

| Modo | Garantia |
|---|---|
| Dados de exemplo | dados fictícios no navegador; nenhum dado real é lido ou persistido |
| Meus dados | páginas pareadas com a API local; SQLite/stores locais persistem o trabalho |
| Site sem extensão | todos os fluxos de documento e candidatura continuam disponíveis |
| Extensão | captura a página visível mediante ação; não lê currículos locais |

## Fora do escopo

Não há auto-apply, login automático, form filling, bypass de CAPTCHA, pagamento, inscrição,
envio de documento/mensagem, scraping autenticado agressivo ou decisão crítica autônoma.
Download automático de datasets oficiais, envio de follow-up e calendário externo também ficam fora. Os
cartões antigos do Tracker em JSON entram no SQLite uma vez, com cópia antes, e o arquivo não é apagado.
MCP também não é
exposto até existir transporte autenticado, escopos e auditoria equivalentes ao registry interno.

O antigo documento de MVP foi preservado como [histórico](../history/mvp-scope.md), sem ser
usado como descrição do produto atual.
