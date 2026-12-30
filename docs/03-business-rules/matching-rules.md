# Regras de match

## Objetivo

O match do SotuHire não deve ser apenas uma porcentagem bonita. Ele precisa ser explicável. Toda recomendação deve responder:

- por que essa vaga combina?
- por que talvez não combine?
- o que falta?
- vale aplicar mesmo assim?
- o currículo precisa ser adaptado?

## Faixas de score

| Score | Rótulo | Recomendação |
|---|---|---|
| 80-100 | Match forte | Aplicar |
| 60-79 | Bom match | Aplicar com cautela |
| 40-59 | Match fraco | Revisar antes de aplicar |
| 0-39 | Baixa aderência | Provavelmente não aplicar |

## O que conta como prova

- Só fatos sobre a pessoa: o currículo escolhido e o que ela confirmou no Perfil ou na Evidência.
  Vaga salva, meta, preferência e fato não confirmado não provam requisito.
- Fato marcado como sensível nunca é usado.
- Todo requisito atendido mostra o trecho que o sustenta. Sem trecho, não é "atendido".
- Negação é respeitada ("não tenho", "nunca usei", "sem experiência em").
- Nível e tempo pedidos são comparados com o que está escrito; quando o texto não diz, o estado é
  parcial ou desconhecido, não atendido.
- Termos casam como palavra inteira, e apelidos vêm de listas revisadas (`modules/domain_intelligence`).

Estados: atendido, parcial, ausente, desconhecido e não se aplica.

## O que limita a nota

- Requisito eliminatório ausente: no máximo 45.
- Registro ou licença profissional obrigatória ausente: no máximo 40.
- Requisito desejável nunca elimina, mesmo que seja uma habilitação.

Na comparação de vagas lado a lado não há nota: a tela mostra requisito por requisito.

## Regras de senioridade

Senioridade deve ter peso alto. Uma vaga com stack compatível, mas nível sênior, não deve receber match alto para candidato de estágio/júnior.

Exemplo:

```text
Vaga: Engenheiro de IA Sênior
Requisitos: 5+ anos, AWS avançado, produção com agentes, liderança técnica
Resultado: baixa aderência, mesmo que cite Python e IA
```

## Fórmula

A nota final é calculada pelo código. A IA pode apoiar classificação e
explicação, mas não decide o score final sozinha.

| Dimensão | Peso |
|---|---:|
| Requisitos obrigatórios | 30% |
| Requisitos desejáveis | 15% |
| Aderência de domínio | 10% |
| Senioridade | 10% |
| Formação, certificações e registros | 10% |
| Força das evidências | 10% |
| Evidências GitHub/portfolio | 5% |
| ATS keyword alignment | 5% |
| Preferências/logística | 5% |

O `risk_adjustment` aplica penalidade depois do cálculo base, e os limites acima valem por último.

## Pesos por área

Os pesos da tabela são o padrão; `modules/matching/domain_weights.py` ajusta por área:

- TI: stack, projetos, arquitetura, testes e GitHub podem pesar mais.
- Cybersecurity: labs, writeups, ferramentas, fundamentos, segurança e ética pesam mais.
- Enfermagem: COREN, setor, procedimentos, escala e ambiente hospitalar pesam mais.
- Psicologia: CRP, público atendido, contexto e abordagem pesam mais.
- Pedagogia: etapa de ensino, BNCC, inclusão e sala de aula pesam mais.
- Engenharia civil: CREA, obras, orçamento, cronograma, AutoCAD/Revit e normas pesam mais.
- Arquitetura/interiores: portfólio visual, ferramentas, projeto executivo e atendimento pesam mais.

## Competências transferíveis

Competências transferíveis devem ajudar, mas não substituir requisitos críticos.

Exemplo:

```text
Experiência com atendimento ao público em saúde pode ajudar em vaga de healthtech,
mas não comprova experiência em produto, dados ou desenvolvimento.
```

## Regra importante

O sistema nunca deve dizer que o usuário tem uma habilidade se ela não aparece no currículo. Pode dizer:

> A vaga pede Power BI. Se você realmente tiver conhecimento, vale destacar melhor no currículo.

Mas não deve inventar:

> Você possui Power BI avançado.

## Registros profissionais sensíveis

O SotuHire trata registros profissionais e conselhos de classe como requisitos sensíveis quando a
vaga os exige.

Catálogo inicial:

- saúde: CRM, CRO, CRF, COREN, CREFITO, CRN, CRMV, CRP, CREF, CRTR;
- engenharia/arquitetura/técnico/indústria: CREA, CAU, CFT, CRT, CRQ;
- humanas/gestão/comunicação/sociais: OAB, CRC, CRA, CORECON, CRB, CRESS, CONRERP, CRECI;
- ciências e outras áreas: CRBio;
- registro profissional vinculado ao trabalho: MTE/DRT como `professional_registration`.

Regras:

- registro obrigatório explícito vira `importance = required` e `criticality = knockout`;
- registro desejável vira `importance = preferred` e `criticality = medium`;
- registro obrigatório ausente vira `match_status = missing` e `gap_severity = knockout`;
- MTE/DRT não são tratados como conselho de classe, mas como `professional_registration`;
- a opção genérica `Outro conselho / Outro registro profissional` deve ser aceita para cadastro ou
  revisão manual.

Sugestão correta:

```text
A vaga exige CREA. Como o currículo não mostra esse registro, isso deve ser tratado como gap
crítico. Se você possui CREA ativo, destaque no currículo; caso contrário, a vaga pode não ser
compatível.
```

Medidas e casos: `tests/test_requirement_adherence.py`, `tests/test_term_matching.py`,
`tests/test_evidence_is_about_the_person.py`.
