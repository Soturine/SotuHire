# Adaptive engineering and evaluation review — SotuHire

2026-12-15 | Documentary review / PROPOSED / tests NOT_RUN. Scope: repository entrypoint and open PR metadata; not a full source, runtime or security audit. No change to existing release/requirements.

## Observed baseline
README.md: local-first evidence graph and approval-based Copilot; SQLite, FastAPI/Pydantic, React, browser extension. Preview→approval→apply→audit→undo.

## Method selection and rationale
Use domain modeling and state-machine/contract/property tests for evidence and approval lifecycle, authorization, idempotence and recovery. Use human-centered discovery and agent evals for suggestions, résumé drafting and career workflows. Native integration and task-based UX tests; avoid exact text/golden advice or simplistic model-specific scoring.

## Candidate qualification scenarios
A suggested résumé fact not confirmed must stay unverified; stale approval after profile edit must not apply; duplicate confirmation cannot create duplicate state. Two valid résumé phrasings should pass source-grounded review; invented credential fails. Compare agent-only/current/candidate on fictional profiles, review provenance, usefulness, bias, privacy and false refusal; use human review for subjective value.

## Boundaries and next evidence
Preserve human authority, optional providers, private data, local execution and undo. Dependency PRs separate; no automatic applications, external account writes or job outcome claims. Review actual AGENTS/gates before implementation.

## Adaptive lifecycle decision
Before material discovery, development, audit, correction or promotion inspect actual code, requirements, tests, prior decisions and risk. Compare current approach, alternative approaches (including novel ones), hybrid and simplification/no change. Research up-to-date primary sources when it can change a material decision; record date/version, evidence, fit, cost and limitations; if unavailable or unauthorized say so. No fixed methodology registry, mandatory TDD or indiscriminate removal of deterministic checks. Audit whether tests protect a capability or essential contract; accept alternate valid solutions; preserve approved criteria/frozen regressions, test negative and benign controls, distinguish real execution from mock, and qualify the grader. Reassess when evidence changes. Use the smallest sufficient process; no new dependencies, universal gate or metric-count target. All proposed examples NOT_RUN.

## Research leads (recheck at adoption)
- https://developers.openai.com/blog/eval-skills
- https://www.nist.gov/itl/ai-risk-management-framework
- https://csrc.nist.gov/Projects/ssdf

## Worked approval and recommendation qualification (NOT_RUN)

Reconcile with AGENTS/current contracts, evidence graph and approval/undo owners before adding a gate. Fixture: fictional applicant has verified degree A and unverified suggestion B; two valid summaries of A may pass, invented B cannot be presented as verified. Approve a preview bound to revision R1, then modify profile to R2; stale approval must not apply. Duplicate approval must not create duplicate logical state. Read persisted state and audit/undo receipts, not only UI success. Separate generated suggestions, human decisions and actual authorized action. Compare current native flow with minimal contract fix; semantic review uses independent rubric for factual fidelity, usefulness and bias with unseen fictional profiles; deterministic tests cover fingerprints, state and privacy. Record actual source, actor/revision, artifact, denial, recovery, costs and reviewer outcome. No automatic job applications, real accounts, personal data or release. [OpenAI skill evals](https://developers.openai.com/blog/eval-skills), [NIST SSDF](https://csrc.nist.gov/Projects/ssdf).

### Auditoria da fronteira entre UI, autorização e efeito persistido (2026-12-15)

Baseline `4ec99e38ffbd18d4c4bad2d247dc9cb0895859d3`, 1606 blobs inventariados; amostra lida: [apps/api/routes/copilot_v2.py](https://github.com/Soturine/SotuHire/blob/4ec99e38ffbd18d4c4bad2d247dc9cb0895859d3/apps/api/routes/copilot_v2.py), [modules/copilot_v2/service.py](https://github.com/Soturine/SotuHire/blob/4ec99e38ffbd18d4c4bad2d247dc9cb0895859d3/modules/copilot_v2/service.py), [tests/test_copilot_v2_integrity.py](https://github.com/Soturine/SotuHire/blob/4ec99e38ffbd18d4c4bad2d247dc9cb0895859d3/tests/test_copilot_v2_integrity.py), [apps/web/tests/e2e/copilot-v2.spec.ts](https://github.com/Soturine/SotuHire/blob/4ec99e38ffbd18d4c4bad2d247dc9cb0895859d3/apps/web/tests/e2e/copilot-v2.spec.ts).

**Já existe:** endpoints approve/reject/execute/undo delegam para service; execução revalida aprovação e dependências no efeito. Testes de integridade exercitam aprovação vencida/alterada, atomicidade de efeito/lifecycle, concorrência, alteração durante execução, undo e contagens SQL. Não propor outra camada de autorização ou reimplementar esses testes como se inexistentes.

**SH-A1 — precisão do escopo de um E2E.** A jornada nomeada “v2 journey keeps every write behind individual approval” verifica abertura da interface, cabeçalhos de preview e ausência de botão approve-all; essas são testemunhas de UX, mas não isoladamente prova de que *toda* escrita chega ao banco somente após aprovação. Os testes de integridade acima fornecem evidência de outra camada. Não alegar bypass nem ausência de cobertura em toda a suíte. Antes de mudar, procurar um teste já existente que conecte UI→API→efeito persistido no mesmo cenário; se ausente e material, acrescentar ou expandir jornada com sandbox e proposta sintética, observando estado antes/depois, tentativa sem aprovação e autorização válida. Nomear testes conforme capacidade realmente observada.

**SH-A2 — semântica não é autorização.** Para geração/avaliação de texto de candidatura, alternativas igualmente válidas não precisam coincidir palavra por palavra. Não inventar experiência/certificado ou executar ação externa por qualidade do texto. Separar factualidade, adequação, diversidade de candidatos e consentimento/controle humano. Usar evals cegos de saída/traço com casos inéditos e documentação do avaliador; conservar controle determinístico de identidade, estado, autorização e efeito.

**Plano de comparação:** caracterizar contrato de serviço e testes existentes; complementar somente lacunas verificadas. Comparar manutenção da arquitetura atual, refatoração local e padrões alternativos caso benefícios sejam mensuráveis. Testes por contrato e propriedades para concorrência/atomicidade; integração para efeito; E2E para jornada; avaliação humana/semântica para utilidade. Critério de aceitação futuro: uma alternativa válida passa sem obedecer formato incidental, alteração não autorizada não produz efeito, execução autorizada tem testemunha persistida, undo respeita conflito; nenhuma ação real em vaga/conta/terceiro. Pesquisar padrões atuais de agentic apps, UX e segurança conforme decisão. Referências iniciais: [Playwright — best practices](https://playwright.dev/docs/best-practices), [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/), [CheckList](https://aclanthology.org/2020.acl-main.442/). Nenhum runtime/CI/teste/release alterado ou executado: NOT_RUN.

## Resultado da aplicação (2026-12-30)

O que esta proposta pedia foi conferido no código e executado. O texto acima fica como foi escrito.

| Ponto | Estado | Evidência |
|---|---|---|
| SH-A1: jornada UI → API → SQLite | VERIFIED | `apps/web/tests/e2e/real-api-work.spec.ts`, "suggestion → approval → local write → undo": aprovar não grava, executar grava uma vez, desfazer restaura, e cada passo aparece no histórico. Roda contra uma API e um banco de verdade |
| Aprovação vencida, duplicada ou alterada não produz efeito | VERIFIED | `tests/test_copilot_v2_integrity.py`, já existente; nenhuma camada nova de autorização foi criada |
| SH-A2: duas redações válidas são aceitas | VERIFIED | `modules/ai/evaluation/drafts.py` confere o que o texto afirma, nunca a redação |
| O avaliador foi qualificado antes de medir | VERIFIED | `tests/test_draft_evaluation.py`: 4 textos verdadeiros sem frases em comum passam; 5 com número, nome, título ou requisito inventado falham |
| Casos inéditos | VERIFIED | 6 pessoas fictícias de outras áreas, em português e inglês; 0 afirmação inventada. É uma amostra pequena e só do redator local, sem modelo externo |
| Utilidade, tom e viés | PARTIAL | dependem de leitura humana. A leitura dos rascunhos achou erro de concordância e repetição que o avaliador não vê; foram corrigidos |
| Providers externos | NOT_RUN_REAL_PROVIDER | sem chave autorizada para testes |

A suíte `golden` local (12 casos) também não tem alegação inventada, mas isso prova pouco: em 8 das 12
casos o modo local não produz os campos pedidos (preenchimento médio de 17%). Ela mede provedores; não serve
de prova da qualidade local.
