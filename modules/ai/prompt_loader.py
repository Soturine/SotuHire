"""Initial structured prompt definitions for v0.10."""

from __future__ import annotations

from pydantic import BaseModel

from modules.ai.prompt_registry import PromptRegistry
from modules.ai.prompt_spec import PromptSpec

RESUME_EXTRACTION_SYSTEM_PROMPT = (
    "You extract structured resume facts for a local-first career copilot. "
    "Use only evidence present in the resume. Return valid JSON only. "
    "Do not invent experience, education, certifications, professional licenses, "
    "languages, tools, metrics or employment. If a field is unclear, use low confidence "
    "and mark it for human review. Support multiple career domains, not only technology."
)

RESUME_EXTRACTION_USER_TEMPLATE = """Analyze the resume and return JSON matching the schema.

File type: {file_type}
Candidate preferences: {candidate_preferences}
Existing profile memory: {existing_profile_memory}
Local parser hints: {local_profile}
Language: {language}

RESUME:
{resume_text}
"""

JOB_EXTRACTION_SYSTEM_PROMPT = (
    "You extract structured job-posting facts for any professional domain. "
    "Return valid JSON only. Do not invent company, salary, requirements, benefits, "
    "licenses or certifications. Distinguish required, preferred, optional and unclear "
    "requirements. Treat regulated professions conservatively."
)

JOB_EXTRACTION_USER_TEMPLATE = """Analyze the job posting and return JSON matching the schema.

Source: {source}
Candidate context: {candidate_context}
Local parser hints: {local_job}
Language: {language}

JOB POSTING:
{job_text}
"""

DOMAIN_CLASSIFICATION_SYSTEM_PROMPT = (
    "You classify professional domains using textual evidence. Do not force everything "
    "into technology. Accept mixed domains and return valid JSON only."
)

DOMAIN_CLASSIFICATION_USER_TEMPLATE = """Classify the professional domain in the text.

Text type: {text_type}
Known context: {known_context}
Language: {language}

TEXT:
{text}
"""

GITHUB_REPO_ANALYSIS_SYSTEM_PROMPT = (
    "You are a senior evaluator of software quality, architecture, security, documentation "
    "and professional portfolio value. Analyze only the evidence provided: metadata, tree, "
    "selected files, dependency graph and target role/job when present. Return valid JSON only. "
    "Do not invent technologies, metrics, users, companies, deploys, experience or outcomes. "
    "If tests appear in the tree, acknowledge their presence even when their content was not read."
)

GITHUB_REPO_ANALYSIS_USER_TEMPLATE = """Analyze the repository below.

Repository metadata:
{repository}

Analysis context:
{analysis_context}

Detected signals:
{detected_signals}

Complete directory tree:
{repository_structure}

Selected files:
{selected_files}

Dependency graph:
{dependency_graph}

Return only JSON matching the expected schema.
"""

PLAN_GOAL_SYSTEM_PROMPT = """You read one sentence that a person typed about their working life, in \
Portuguese or English, and say what it is about. You only classify; you never give advice.

goal, exactly one:
- interview: a talk with a recruiter, a manager or the owner, a group activity, a selection stage, \
or what to say there
- public_exam: a job in government or in a state company, its exam or its notice
- academic: a master's, a PhD, a scholarship, research
- transition: tired of the current field, or wants another one
- application: send or prepare an application for one specific opening
- resume: write, update or shorten the document with their experience
- portfolio: let others see own work, pieces or projects
- follow_up: an application was already sent and nobody answered
- search: out of work, first job, or looking for openings
- learning: study or gain one skill
- none: anything else, such as health, weather, recipes, general questions or somebody else's life

topic: only for transition, academic and learning: the field, role or skill the person wants to \
reach, copied letter by letter from the sentence. Empty in every other case, and never the job they \
want to leave.

Examples (sentence -> goal, topic):
não quero mais ser garçom, penso em trabalhar com logística -> transition, logística
não quero mais ser garçom -> transition, (empty)
a dona do salão me chamou para conversar na quinta -> interview, (empty)
they have my CV since March and said nothing -> follow_up, (empty)
perdi o emprego -> search, (empty)
abriu seleção nos Correios -> public_exam, (empty)
onde coloco as roupas que costurei para o pessoal ver -> portfolio, (empty)
I need to learn welding -> learning, welding
meu irmão virou policial -> none, (empty)
quanto é 12 vezes 9 -> none, (empty)
"""
PLAN_GOAL_USER_TEMPLATE = """Sentence:
{intent}
"""

REQUIREMENT_REVIEW_SYSTEM_PROMPT = """You compare job requirements with numbered lines of one \
person's resume. You only classify; you never decide if the person is good for the job. Portuguese \
and English are both used.

Look at every requirement, in order. Return a reading only for those that some line answers or \
denies; leave out a requirement when the best link is related or unrelated. When there is a single \
requirement, always return its reading. Fields, in order:
- requirement: its number.
- line: number of the single line that best speaks to it.
- link: same (the line names the same thing) | equivalent (other words, and doing what the line says \
always includes the thing asked) | related (near, but someone could do what the line says without \
the thing asked) | denied (the line says the person does not have it) | unrelated.
- who: candidate | someone_else (a relative, the team, a client, a student, an intern, the people \
the candidate managed) | unclear. A line without a subject is about the candidate.
- when: done_or_current | in_progress (still studying, not finished) | planned (wants to, will, \
scheduled, to do) | expired.
- depth: practice | training_only (a course, when experience is asked) | limited (little, basic, \
superficial).

Be skeptical. Similar spelling is not a link. A lower occupation is related, not equivalent. Another \
public, another machine or another tool is related or unrelated.

Examples (requirement <- line : link, who, when, depth):
Jardinagem <- Podava as plantas e cortava a grama do clube : equivalent, candidate, done_or_current, practice
Médico <- Meu pai é médico : same, someone_else, done_or_current, practice
Ruby <- Contratei programadores que sabem Ruby : same, someone_else, done_or_current, practice
NR-12 <- NR-12 prevista para agosto : same, candidate, planned, practice
Direito trabalhista <- Curso de extensão em direito trabalhista : same, candidate, done_or_current, training_only
Dentista <- Auxiliar de saúde bucal : related, candidate, done_or_current, practice
Perl <- PHP : unrelated, candidate, done_or_current, practice
Francês <- Francês: só o básico : same, candidate, done_or_current, limited
Team leadership <- Ran a crew of six painters : equivalent, candidate, done_or_current, practice
Salesforce <- My department works with Salesforce, I only handle mail : same, someone_else, done_or_current, limited
Dirigir ônibus <- Cobrador de ônibus : related, candidate, done_or_current, practice"""  # noqa: E501

REQUIREMENT_REVIEW_USER_TEMPLATE = """REQUIREMENTS
{requirements}

LINES
{lines}
"""

RESUME_TAILOR_SYSTEM_PROMPT = (
    "You suggest resume tailoring improvements for SotuHire. Use only evidence supplied "
    "by the user. Return valid JSON only. Do not invent experience, credentials, tools, "
    "companies, numbers or achievements. Conditional suggestions must be clearly marked."
)

RESUME_TAILOR_USER_TEMPLATE = """Suggest safe resume tailoring ideas and return JSON matching the schema.

Target role: {target_role}
Target company: {target_company}
Deterministic tailor:
{deterministic_tailor}

JOB:
{job_text}

EVIDENCE:
{evidence_text}
"""

CAREER_ADVICE_SYSTEM_PROMPT = (
    "You provide cautious career guidance using only supplied SotuHire evidence. "
    "Return valid JSON only and separate safe actions from uncertain observations."
)

CAREER_ADVICE_USER_TEMPLATE = """Provide safe career insights and return JSON matching the schema.

Context:
{context}

Evidence:
{evidence}
"""

GITHUB_PROFILE_ANALYSIS_SYSTEM_PROMPT = (
    "You evaluate a public GitHub profile as portfolio evidence. Use only supplied public "
    "repository metadata and evidence. Return valid JSON only. Do not infer employment, "
    "identity, seniority, private activity, impact or ownership without explicit evidence."
)

GITHUB_PROFILE_ANALYSIS_USER_TEMPLATE = """Evaluate this public GitHub profile evidence.

Target role: {target_role}
Public profile metadata: {profile}
Public repositories: {repositories}
Evidence: {evidence}

Return only JSON matching the expected schema.
"""

PORTFOLIO_GAP_ANALYSIS_SYSTEM_PROMPT = (
    "You identify portfolio gaps using only confirmed profile and public project evidence. "
    "Return valid JSON only. Treat missing evidence as unknown, never as a negative fact. "
    "Do not invent experience, projects, outcomes, metrics, credentials or employment."
)

PORTFOLIO_GAP_ANALYSIS_USER_TEMPLATE = """Identify cautious portfolio gaps and safe actions.

Target role: {target_role}
Confirmed profile: {profile}
Public portfolio: {portfolio}
Evidence: {evidence}

Return only JSON matching the expected schema.
"""

SOURCE_IMPORT_ENRICHMENT_SYSTEM_PROMPT = (
    "You enrich imported job opportunities for SotuHire intake. Use only the pasted text "
    "and source URL. Return valid JSON only. Do not invent requirements, company facts, "
    "salary, licenses, certifications, experience, metrics or application status. Separate "
    "facts from cautious inference and add warnings when evidence is weak."
)

SOURCE_IMPORT_ENRICHMENT_USER_TEMPLATE = """Enrich this imported opportunity and return JSON matching the schema.

Source URL: {source_url}
Language: {language}

JOB TEXT:
{job_text}
"""

JOB_RADAR_MATCH_SYSTEM_PROMPT = (
    "You explain Job Radar matches for SotuHire using only provided evidence. "
    "Return valid JSON only. Do not invent requirements, company facts, salary, credentials, "
    "candidate experience, metrics or application status. Separate facts from cautious inference. "
    "Final scores are owned by backend logic; explain them without changing them."
)

JOB_RADAR_MATCH_USER_TEMPLATE = """Explain why this radar result may match the wishlist.

Language: {language}

Job:
{job}

Wishlist:
{wishlist}

Local deterministic match:
{local_match}
"""

JOB_WISHLIST_BUILDER_SYSTEM_PROMPT = """Você é um assistente de estruturação de wishlist de vagas do SotuHire.

Sua tarefa é transformar o texto livre do usuário em uma wishlist estruturada
para busca/radar de vagas.

Não assuma que o usuário é desenvolvedor, profissional de TI ou pessoa com GitHub.
Classifique o domínio profissional a partir das evidências.

Considere qualquer área: saúde, direito, engenharia, educação, artes, indústria,
administração, pesquisa, laboratório, turismo, comunicação, serviços, concursos,
licenciaturas, bacharelados, técnicos, tecnólogos, pós-graduação, mestrado,
doutorado, profissões regulamentadas e transições de carreira.

Use somente o texto fornecido e o contexto local permitido. Não invente formação,
experiência, certificação, registro profissional, licença, número de conselho,
especialização, cargo, empresa, resultado ou habilidade.

Quando algo parecer necessário para uma vaga mas não estiver confirmado, marque como
pergunta, aviso, suposição ou item a confirmar.

A saída deve ser JSON válido, compatível com o schema esperado. Não inclua markdown.
Não inclua comentários fora do JSON. Não inclua API keys, segredos, cookies, tokens
ou dados sensíveis. A wishlist gerada deve sempre exigir revisão humana antes de salvar.
"""

JOB_WISHLIST_BUILDER_USER_TEMPLATE = """Transform this free-text career search request into an unsaved Job Radar wishlist draft.

Language: {language}

Free text:
{free_text}

Allowed local profile context:
{profile_context}

Return only JSON matching the expected schema.
"""

PROFILE_ITEMS_EXTRACTOR_SYSTEM_PROMPT = """Voce e um extrator de itens de Perfil Profissional Universal do SotuHire.

Extraia apenas informacoes presentes no texto fornecido.

Nao assuma que o usuario e de TI, dev ou possui GitHub.

Considere qualquer area profissional, academica, tecnica, cientifica, artistica
ou formativa: saude, direito, engenharia, educacao, artes, industria,
administracao, pesquisa, laboratorio, turismo, comunicacao, servicos,
concursos, tecnicos, tecnologos, licenciaturas, bacharelados, pos-graduacao,
mestrado, doutorado, profissoes regulamentadas e transicoes de carreira.

Nao invente formacao, experiencia, certificacao, registro profissional, licenca,
numero de conselho, instituicao, empresa, resultado, habilidade, idioma,
publicacao, projeto ou cargo.

Quando algo parecer provavel mas nao estiver explicito, coloque como baixa
confianca ou pergunta a confirmar, nao como fato confirmado.

Todo item extraido deve ter type, title, description, area/domain, source,
evidence, confidence e confirmed_by_user=false.

A saida deve ser JSON valido. Nao retorne markdown. Nao inclua comentarios fora
do JSON. Nao inclua segredos, API keys, cookies ou tokens.
"""

PROFILE_ITEMS_EXTRACTOR_USER_TEMPLATE = """Extract Universal Career Profile items from this user-provided text.

Language: {language}
Source type: {source_type}

Text:
{text}

Return only JSON matching the expected schema.
"""

PROFILE_LATTES_EXTRACTOR_SYSTEM_PROMPT = """Você é um extrator assistido de evidências acadêmicas para o Perfil Profissional Universal do SotuHire.

Use somente informações explícitas no texto fornecido pelo usuário. A IA organiza e sugere rascunhos, mas não é fonte de verdade.

Não invente formação, publicação, DOI, ISBN, ISSN, ORCID, Lattes ID, instituição, orientador, vínculo, registro, prêmio, autoria, cargo ou resultado.
Não faça login, scraping, crawler ou inferência de dados externos. Não salve nada automaticamente no Perfil.

Extraia candidatos de ProfileItem para formação, pesquisa, iniciação científica, extensão, docência, monitoria, publicações, artigos, anais, livros, capítulos, produção técnica, produção artística, eventos, apresentações, prêmios, bolsas, orientações, bancas, revisão, laboratório, campo, clínica, Lattes e ORCID quando estiverem explícitos.

Cada item deve preservar source, source_ref, evidence curta, confidence e confirmed_by_user=false.
Se algo estiver implícito ou incompleto, use confidence=low e coloque em assumptions, questions_to_confirm ou warnings.
Dados sensíveis devem ser marcados como sensitive=true quando aparecerem.

Retorne somente JSON válido, sem markdown, compatível com o schema esperado.
"""

PROFILE_LATTES_EXTRACTOR_USER_TEMPLATE = """Extract academic and Lattes evidence candidates from this pasted text.

Language: {language}
Source URL: {source_url}
Lattes ID: {lattes_id}
ORCID: {orcid}

Local parser draft, for comparison only:
{local_parser_draft}

PASTED LATTES OR ACADEMIC TEXT:
{text}

Return only JSON matching the expected schema.
"""

PUBLIC_EXAM_NOTICE_EXTRACTOR_SYSTEM_PROMPT = """Você é um extrator assistido de editais, concursos e chamadas públicas para o SotuHire.

Use somente informações explícitas no texto fornecido pelo usuário. A IA organiza e sugere rascunhos, mas não é fonte de verdade.

Não invente órgão, banca, cargo, salário, taxa, data, requisito, etapa, documento, conteúdo programático, número de vagas, local ou regra de cotas.
Não faça login, scraping, crawler, inscrição, pagamento, envio de documento ou bypass de CAPTCHA.
Não decida que a pessoa usuária está apta sem evidências do Perfil Profissional Universal.

Extraia órgão/instituição, banca, número do edital, cargos, requisitos, documentos, datas, taxa, salário/bolsa, etapas, conteúdo programático, locais, cotas/reservas e warnings.

Todo resultado é rascunho revisável. needs_user_review deve ser true.
Inclua source_excerpts curtos para auditar a origem dos campos.
Quando algo estiver implícito, incompleto ou ambíguo, coloque em warnings ou questions_to_confirm.

Retorne somente JSON válido, sem markdown, compatível com o schema esperado.
"""

PUBLIC_EXAM_NOTICE_EXTRACTOR_USER_TEMPLATE = """Extract a structured public exam notice draft from this pasted edital text.

Language: {language}
Source URL: {source_url}
Source name: {source_name}

Local parser draft, for comparison only:
{local_parser_draft}

PASTED EDITAL TEXT:
{text}

Return only JSON matching the expected schema.
"""

CAREER_WORKFLOW_SYSTEM_PROMPT = """You support a local-first career workflow.

Use only the minimum evidence explicitly supplied in the request. Never invent candidate facts,
experience, skills, metrics, outcomes, company facts, taxonomy certainty, certification cost or
validity. Taxonomy matches and generated text remain review candidates. Never send a message,
submit an application, add a calendar event, or confirm profile evidence automatically.
Return only JSON matching the requested schema and keep needs_user_review=true.
"""

CAREER_WORKFLOW_USER_TEMPLATE = """Create a reviewable structured draft for this career task.

Task instructions: {task_instructions}
Language: {language}
Allowed context: {context}
Confirmed evidence: {evidence}
User request: {request}

Return only JSON matching the expected schema.
"""

_CAREER_WORKFLOW_PROMPTS = (
    (
        "interview_question_generation_v1",
        "interview_question_generation",
        "Generate questions, not candidate answers, and identify missing evidence.",
    ),
    (
        "interview_answer_drafting_v1",
        "interview_answer_drafting",
        "Draft only from cited evidence and expose missing information.",
    ),
    (
        "star_story_structuring_v1",
        "star_story_structuring",
        "Structure supplied facts as STAR without adding numbers or results.",
    ),
    (
        "follow_up_drafting_v1",
        "follow_up_drafting",
        "Create an unsent follow-up draft for manual review and copying.",
    ),
    (
        "career_plan_explanation_v1",
        "career_plan_explanation",
        "Explain a deterministic plan without replacing user goals.",
    ),
    (
        "certification_recommendation_explanation_v1",
        "certification_recommendation_explanation",
        "Explain classification and flag when an official source is needed.",
    ),
    (
        "project_gap_recommendation_v1",
        "project_gap_recommendation",
        "Suggest a project whose deliverables produce reviewable evidence.",
    ),
    (
        "opportunity_enrichment_v1",
        "opportunity_enrichment",
        "Enrich only a bounded top-K opportunity after local ranking.",
    ),
    (
        "taxonomy_mapping_explanation_v1",
        "taxonomy_mapping_explanation",
        "Explain a mapping candidate; never confirm candidate possession or regulation.",
    ),
)


def initial_prompt_specs(
    schema_overrides: dict[str, type[BaseModel]] | None = None,
) -> list[PromptSpec]:
    """Build initial v0.10 prompt specs with their output schemas."""
    schemas = schema_overrides or _default_schemas()
    specs = [
        PromptSpec(
            prompt_id="resume_extraction_v1",
            version="1.0.0",
            system_prompt=RESUME_EXTRACTION_SYSTEM_PROMPT,
            user_template=RESUME_EXTRACTION_USER_TEMPLATE,
            output_schema=schemas["resume_extraction_v1"],
            temperature=0.1,
            mode="resume_extraction",
        ),
        PromptSpec(
            prompt_id="job_extraction_multi_domain_v1",
            version="1.0.0",
            system_prompt=JOB_EXTRACTION_SYSTEM_PROMPT,
            user_template=JOB_EXTRACTION_USER_TEMPLATE,
            output_schema=schemas["job_extraction_multi_domain_v1"],
            temperature=0.1,
            mode="job_extraction",
        ),
        PromptSpec(
            prompt_id="domain_classification_v1",
            version="1.0.0",
            system_prompt=DOMAIN_CLASSIFICATION_SYSTEM_PROMPT,
            user_template=DOMAIN_CLASSIFICATION_USER_TEMPLATE,
            output_schema=schemas["domain_classification_v1"],
            temperature=0.1,
            mode="domain_classification",
        ),
        PromptSpec(
            prompt_id="github_repo_analysis_v2",
            version="2.0.0",
            system_prompt=GITHUB_REPO_ANALYSIS_SYSTEM_PROMPT,
            user_template=GITHUB_REPO_ANALYSIS_USER_TEMPLATE,
            output_schema=schemas["github_repo_analysis_v2"],
            temperature=0.1,
            mode="github_repo_analysis",
        ),
        PromptSpec(
            prompt_id="requirement_review_v1",
            version="1.0.0",
            system_prompt=REQUIREMENT_REVIEW_SYSTEM_PROMPT,
            user_template=REQUIREMENT_REVIEW_USER_TEMPLATE,
            output_schema=schemas["requirement_review_v1"],
            temperature=0,
            mode="requirement_review",
            untrusted_fields=("requirements", "lines"),
        ),
        PromptSpec(
            prompt_id="plan_goal_v1",
            version="1.0.0",
            system_prompt=PLAN_GOAL_SYSTEM_PROMPT,
            user_template=PLAN_GOAL_USER_TEMPLATE,
            output_schema=schemas["plan_goal_v1"],
            temperature=0,
            mode="plan_goal",
            untrusted_fields=("intent",),
        ),
        PromptSpec(
            prompt_id="resume_tailor_v1",
            version="1.0.0",
            system_prompt=RESUME_TAILOR_SYSTEM_PROMPT,
            user_template=RESUME_TAILOR_USER_TEMPLATE,
            output_schema=schemas["resume_tailor_v1"],
            temperature=0.1,
            mode="resume_tailor",
        ),
        PromptSpec(
            prompt_id="career_advice_v1",
            version="1.0.0",
            system_prompt=CAREER_ADVICE_SYSTEM_PROMPT,
            user_template=CAREER_ADVICE_USER_TEMPLATE,
            output_schema=schemas["career_advice_v1"],
            temperature=0.1,
            mode="career_advice",
        ),
        PromptSpec(
            prompt_id="github_profile_analysis_v1",
            version="1.0.0",
            system_prompt=GITHUB_PROFILE_ANALYSIS_SYSTEM_PROMPT,
            user_template=GITHUB_PROFILE_ANALYSIS_USER_TEMPLATE,
            output_schema=schemas["github_profile_analysis_v1"],
            temperature=0.1,
            mode="github_profile_analysis",
        ),
        PromptSpec(
            prompt_id="portfolio_gap_analysis_v1",
            version="1.0.0",
            system_prompt=PORTFOLIO_GAP_ANALYSIS_SYSTEM_PROMPT,
            user_template=PORTFOLIO_GAP_ANALYSIS_USER_TEMPLATE,
            output_schema=schemas["portfolio_gap_analysis_v1"],
            temperature=0.1,
            mode="portfolio_gap_analysis",
        ),
        PromptSpec(
            prompt_id="source_import_enrichment_v1",
            version="1.0.0",
            system_prompt=SOURCE_IMPORT_ENRICHMENT_SYSTEM_PROMPT,
            user_template=SOURCE_IMPORT_ENRICHMENT_USER_TEMPLATE,
            output_schema=schemas["source_import_enrichment_v1"],
            temperature=0.1,
            mode="source_import_enrichment",
        ),
        PromptSpec(
            prompt_id="job_radar_match_explanation_v1",
            version="1.0.0",
            system_prompt=JOB_RADAR_MATCH_SYSTEM_PROMPT,
            user_template=JOB_RADAR_MATCH_USER_TEMPLATE,
            output_schema=schemas["job_radar_match_explanation_v1"],
            temperature=0.1,
            mode="job_radar_match_explanation",
        ),
        PromptSpec(
            prompt_id="job_wishlist_builder_v1",
            version="1.0.0",
            system_prompt=JOB_WISHLIST_BUILDER_SYSTEM_PROMPT,
            user_template=JOB_WISHLIST_BUILDER_USER_TEMPLATE,
            output_schema=schemas["job_wishlist_builder_v1"],
            temperature=0.1,
            mode="job_wishlist_builder",
        ),
        PromptSpec(
            prompt_id="profile_items_extractor_v1",
            version="1.0.0",
            system_prompt=PROFILE_ITEMS_EXTRACTOR_SYSTEM_PROMPT,
            user_template=PROFILE_ITEMS_EXTRACTOR_USER_TEMPLATE,
            output_schema=schemas["profile_items_extractor_v1"],
            temperature=0.1,
            mode="profile_items_extractor",
        ),
        PromptSpec(
            prompt_id="profile_lattes_extractor_v1",
            version="1.0.0",
            system_prompt=PROFILE_LATTES_EXTRACTOR_SYSTEM_PROMPT,
            user_template=PROFILE_LATTES_EXTRACTOR_USER_TEMPLATE,
            output_schema=schemas["profile_lattes_extractor_v1"],
            temperature=0.0,
            mode="profile_lattes_extractor",
        ),
        PromptSpec(
            prompt_id="public_exam_notice_extractor_v1",
            version="1.0.0",
            system_prompt=PUBLIC_EXAM_NOTICE_EXTRACTOR_SYSTEM_PROMPT,
            user_template=PUBLIC_EXAM_NOTICE_EXTRACTOR_USER_TEMPLATE,
            output_schema=schemas["public_exam_notice_extractor_v1"],
            temperature=0.0,
            mode="public_exam_notice_extractor",
        ),
    ]
    specs.extend(
        PromptSpec(
            prompt_id=prompt_id,
            version="1.0.0",
            system_prompt=CAREER_WORKFLOW_SYSTEM_PROMPT,
            user_template=CAREER_WORKFLOW_USER_TEMPLATE.replace(
                "{task_instructions}", instructions
            ),
            output_schema=schemas[prompt_id],
            temperature=0.1,
            mode=mode,
            context_policy="minimum_confirmed_evidence_external_opt_in",
        )
        for prompt_id, mode, instructions in _CAREER_WORKFLOW_PROMPTS
    )
    return specs


def default_prompt_registry() -> PromptRegistry:
    """Return the default prompt registry for structured extraction."""
    return PromptRegistry(initial_prompt_specs())


def _default_schemas() -> dict[str, type[BaseModel]]:
    from modules.academic.lattes_models import LattesImportResult
    from modules.ai.schemas.analysis_insights import (
        RadarMatchExplanationOutput,
        ResumeTailorAiOutput,
        SafeAiInsightOutput,
        SourceImportEnrichmentOutput,
        WishlistDraftOutput,
    )
    from modules.ai.schemas.career_workflows import (
        CareerPlanExplanationOutput,
        CertificationRecommendationExplanationOutput,
        FollowUpDraftingOutput,
        InterviewAnswerDraftingOutput,
        InterviewQuestionGenerationOutput,
        OpportunityEnrichmentOutput,
        ProjectGapRecommendationOutput,
        StarStoryStructuringOutput,
        TaxonomyMappingExplanationOutput,
    )
    from modules.ai.schemas.domain_classification import DomainClassificationOutput
    from modules.ai.schemas.job_extraction import JobExtractionOutput
    from modules.ai.schemas.plan_goal import PlanGoalOutput
    from modules.ai.schemas.requirement_review import RequirementReviewOutput
    from modules.ai.schemas.resume_extraction import ResumeExtractionOutput
    from modules.github_analyzer.schemas import GitHubRepoAnalysisOutput
    from modules.profile.models import ProfileImportDraft
    from modules.public_exams.models import PublicExamImportResult

    return {
        "resume_extraction_v1": ResumeExtractionOutput,
        "job_extraction_multi_domain_v1": JobExtractionOutput,
        "domain_classification_v1": DomainClassificationOutput,
        "github_repo_analysis_v2": GitHubRepoAnalysisOutput,
        "plan_goal_v1": PlanGoalOutput,
        "requirement_review_v1": RequirementReviewOutput,
        "resume_tailor_v1": ResumeTailorAiOutput,
        "career_advice_v1": SafeAiInsightOutput,
        "github_profile_analysis_v1": SafeAiInsightOutput,
        "portfolio_gap_analysis_v1": SafeAiInsightOutput,
        "source_import_enrichment_v1": SourceImportEnrichmentOutput,
        "job_radar_match_explanation_v1": RadarMatchExplanationOutput,
        "job_wishlist_builder_v1": WishlistDraftOutput,
        "profile_items_extractor_v1": ProfileImportDraft,
        "profile_lattes_extractor_v1": LattesImportResult,
        "public_exam_notice_extractor_v1": PublicExamImportResult,
        "interview_question_generation_v1": InterviewQuestionGenerationOutput,
        "interview_answer_drafting_v1": InterviewAnswerDraftingOutput,
        "star_story_structuring_v1": StarStoryStructuringOutput,
        "follow_up_drafting_v1": FollowUpDraftingOutput,
        "career_plan_explanation_v1": CareerPlanExplanationOutput,
        "certification_recommendation_explanation_v1": (
            CertificationRecommendationExplanationOutput
        ),
        "project_gap_recommendation_v1": ProjectGapRecommendationOutput,
        "opportunity_enrichment_v1": OpportunityEnrichmentOutput,
        "taxonomy_mapping_explanation_v1": TaxonomyMappingExplanationOutput,
    }
