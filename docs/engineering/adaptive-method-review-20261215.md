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
