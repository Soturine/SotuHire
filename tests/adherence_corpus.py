"""Fictitious vacancy and resume pairs with the answer a careful recruiter would give.

``DEVELOPMENT`` guided the rules; ``HELD_OUT`` was written before they ran and only measures them.
Statuses: met, partial, missing, unknown (cannot be told from words) and not_applicable (a personal
trait, which is never assessed).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    job: str
    resume: str
    expected: dict[str, tuple[str, str]]  # requirement text -> (importance, status)
    never_required: tuple[str, ...] = ()


DEVELOPMENT = [
    Case(
        name="nurse",
        job="""Enfermeira Assistencial
Sobre nós
Somos um hospital inovador com pessoas incríveis no coração de São Paulo.
Requisitos
- Graduação em Enfermagem
- COREN ativo
- Experiência com UTI neonatal
- Protocolos de segurança do paciente
Desejável
- Inglês avançado
- Pós-graduação em Terapia Intensiva
Benefícios
Vale-refeição e plano de saúde""",
        resume="""Ana Fictícia
ana@example.com | (11) 90000-0000
Resumo
Enfermeira com foco em segurança do paciente.
Experiência
Enfermeira, Hospital Aurora, 2020 - 2024
- Coordenei equipe de 12 técnicos e protocolos de segurança do paciente
- Não tenho experiência com UTI neonatal
Formação
Graduação em Enfermagem, 2019
Idiomas
Inglês intermediário""",
        expected={
            "Graduação em Enfermagem": ("required", "met"),
            "COREN": ("required", "missing"),
            "UTI neonatal": ("required", "missing"),
            "Protocolos de segurança do paciente": ("required", "met"),
            "Inglês avançado": ("preferred", "partial"),
            "Pós-graduação em Terapia Intensiva": ("preferred", "missing"),
        },
        never_required=("inovador", "coração", "vale", "saúde"),
    ),
    Case(
        name="data-analyst",
        job="""Analista de Dados
Requisitos obrigatórios: Python, SQL e Power BI
- Mínimo 3 anos de experiência com dados
Nice to have: AWS, dbt""",
        resume="""Bruno Fictício
Experiência
Analista de dados, Boreal, 2021 - atual
Relatórios em Power BI e consultas em PostgreSQL""",
        expected={
            "Python": ("required", "missing"),
            "SQL": ("required", "met"),
            "Power BI": ("required", "met"),
            # The line states the period, 2021 until now, so the time can be compared.
            "Mínimo 3 anos de experiência com dados": ("required", "met"),
            "AWS": ("preferred", "missing"),
            "dbt": ("preferred", "missing"),
        },
    ),
    Case(
        name="english-support",
        job="""Customer Support Specialist
About us
We are a fast-growing company with a passion for people.
What you'll do
- Answer tickets and calls
Requirements
- Bachelor's degree or equivalent experience
- Fluent English
- Experience with Zendesk or Freshdesk
- Strong communication skills
Preferred qualifications
- Spanish
Benefits
- Health insurance""",
        resume="""Carla Example
Experience
Support Analyst, Blue Co, 2022 - 2025
- Handled 60 tickets a day in Freshdesk
Languages
English (fluent), Spanish (basic)
Education
Bachelor of Arts, 2021""",
        expected={
            "Bachelor's degree or equivalent experience": ("required", "met"),
            "Fluent English": ("required", "met"),
            "Zendesk or Freshdesk": ("required", "met"),
            "Strong communication skills": ("required", "unknown"),
            # "Spanish (basic)": the ad gives no level, so the person decides if basic is enough.
            "Spanish": ("preferred", "partial"),
        },
        never_required=("Answer tickets", "Health insurance", "passion"),
    ),
    Case(
        name="personal-traits",
        job="""Recepcionista
Requisitos:
- Ensino médio completo
- Boa aparência
- Idade entre 18 e 35 anos
- Pacote Office
- Disponibilidade para trabalhar aos sábados""",
        resume="""Dário Fictício
Formação
Ensino médio completo, 2018
Habilidades
Pacote Office, atendimento ao público""",
        expected={
            "Ensino médio completo": ("required", "met"),
            "Boa aparência": ("required", "not_applicable"),
            "Idade entre 18 e 35 anos": ("required", "not_applicable"),
            "Pacote Office": ("required", "met"),
            "Disponibilidade para trabalhar aos sábados": ("required", "unknown"),
        },
    ),
]

HELD_OUT = [
    Case(
        name="logistics",
        job="""Vaga: Auxiliar de Logística
Atividades
- Separar pedidos e conferir notas fiscais
O que buscamos
- Experiência em separação de pedidos
- Conhecimento em Excel
- CNH categoria B
Diferenciais
- Curso de operador de empilhadeira
- Vivência com WMS""",
        resume="""Elis Fictícia
Experiência
Auxiliar de estoque, Norte Distribuidora, 2022 - 2024
- Separação de pedidos e inventário mensal
- Planilhas de Excel para controle de entrada
Cursos
Operador de empilhadeira, 2023""",
        expected={
            "separação de pedidos": ("required", "met"),
            "Excel": ("required", "met"),
            "CNH categoria B": ("required", "missing"),
            "Curso de operador de empilhadeira": ("preferred", "met"),
            "WMS": ("preferred", "missing"),
        },
        never_required=("notas fiscais",),
    ),
    Case(
        name="lawyer",
        job="""Advogado(a) Trabalhista Pleno
Qualificações:
* Bacharelado em Direito
* OAB ativa
* Experiência em direito do trabalho e audiências
* Inglês intermediário (desejável)""",
        resume="""Fábio Fictício
OAB/SP 000000
Experiência profissional
Advogado, Lima Associados, 2019 - 2025
Atuação em direito do trabalho, com audiências semanais
Formação acadêmica
Bacharel em Direito, 2018
Idiomas
Inglês avançado""",
        expected={
            "Bacharelado em Direito": ("required", "met"),
            "OAB": ("required", "met"),
            "direito do trabalho e audiências": ("required", "met"),
            "Inglês intermediário": ("preferred", "met"),
        },
    ),
    Case(
        name="teacher-transition",
        job="""Instructional Designer
What we're looking for
- Experience creating online courses
- Knowledge of Articulate Storyline
- Teaching experience
- 2+ years of experience in corporate training
Nice to have
- Figma, Canva and video editing""",
        resume="""Gita Example
Summary
Teacher moving into instructional design.
Experience
Science Teacher, Green School, 2018 - 2025
- Teaching experience with 150 students a year
- Created online courses for 8th grade on Moodle
Skills
Canva, video editing
I have never used Articulate Storyline.""",
        expected={
            "creating online courses": ("required", "met"),
            "Articulate Storyline": ("required", "missing"),
            "Teaching experience": ("required", "met"),
            "2+ years of experience in corporate training": ("required", "missing"),
            "Figma": ("preferred", "missing"),
            "Canva": ("preferred", "met"),
            "video editing": ("preferred", "met"),
        },
    ),
    Case(
        name="scattered-words",
        job="""Coordenador de Projetos Sociais
Requisitos
- Gestão de projetos sociais
- Captação de recursos
Seria um diferencial
- Certificação PMP""",
        resume="""Hugo Fictício
Experiência
Gerente de loja, Varejo Sul, 2017 - 2024
- Gestão de estoque e de equipe
- Voluntário em projetos sociais do bairro""",
        expected={
            "Gestão de projetos sociais": ("required", "partial"),
            "Captação de recursos": ("required", "missing"),
            "Certificação PMP": ("preferred", "missing"),
        },
    ),
]
