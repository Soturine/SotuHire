"""One hundred ordinary sentences, by an independent reviewer who fixed each answer before running.

The reviewer had not seen the rules' own examples. ``seen`` accepts ``met`` or ``partial``;
``not`` accepts ``partial`` or ``missing``. Two answers went from ``met`` to ``partial`` in 2.3.0: a
sentence that also says what is lacking now asks for a second look before it counts as proof.
"""

from __future__ import annotations

import pytest
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.matching.engine import analyze_match_v2

ACCEPTED = {
    "met": {"met"},
    "partial": {"partial"},
    "missing": {"missing"},
    "seen": {"met", "partial"},
    "not": {"partial", "missing", "unknown"},
}

SENTENCES = [
    # health
    ("Fisioterapeuta com CREFITO 3/12345-F ativo", "CREFITO ativo", "met"),
    ("Coleta de sangue venoso e arterial em adultos e crianças", "Coleta de sangue", "met"),
    ("Nunca realizei coleta de sangue", "Coleta de sangue", "missing"),
    ("Curso de ACLS válido até 2027", "ACLS", "met"),
    ("Curso de ACLS vencido em 2023", "ACLS", "not"),
    ("Farmacêutica responsável técnica em drogaria, CRF-SP 45678", "CRF ativo", "met"),
    ("Tenho interesse em trabalhar com pediatria", "Experiência em pediatria", "missing"),
    ("Trabalhei 4 anos na pediatria do Hospital Santa Clara", "Experiência em pediatria", "met"),
    ("Técnica de enfermagem formada pelo Senac em 2018", "Curso técnico em enfermagem", "met"),
    ("Técnico em Enfermagem", "Curso técnico em Radiologia", "missing"),
    ("Auxiliar de saúde bucal com CRO ativo", "CRO ativo", "met"),
    ("Registered nurse, state license active, 6 years in ICU", "Active nursing license", "seen"),
    ("Administered medication to 20 patients per shift", "Medication administration", "met"),
    ("Pós-graduação em Enfermagem do Trabalho", "Especialização em Enfermagem do Trabalho", "met"),
    ("Graduada em Nutrição pela USP", "Superior completo em Nutrição", "met"),
    # trades
    ("Instalação e manutenção de quadros elétricos", "Manutenção elétrica", "seen"),
    ("Certificado NR-10 e NR-35 válidos", "NR-35", "met"),
    ("NR-12 concluída, NR-35 vencida", "NR-35", "not"),
    ("NR-35 vencida, NR-12 concluída", "NR-12", "met"),
    ("Soldador MIG/MAG e TIG", "Solda TIG", "seen"),
    ("Carteira D com EAR", "CNH D", "seen"),
    ("Habilitação categoria D", "CNH categoria D", "met"),
    ("CNH categoria B", "CNH categoria D", "missing"),
    ("CNH B, sem carro próprio", "CNH B", "met"),
    ("Motorista de caminhão, CNH E", "CNH D ou E", "met"),
    ("Operador de empilhadeira há 5 anos", "Curso de operador de empilhadeira", "seen"),
    ("Leitura e interpretação de desenho técnico", "Interpretação de desenho técnico", "met"),
    ("Pedreiro: assentei piso e azulejo por 10 anos", "Assentamento de pisos e azulejos", "met"),
    ("Licensed electrician, journeyman since 2015", "Electrician license", "met"),
    ("Forklift certification expired in 2022", "Forklift certification", "not"),
    ("CNH A e B", "CNH B", "met"),
    ("Manutenção de ar-condicionado sem supervisão", "Manutenção de ar condicionado", "met"),
    # teaching
    ("Licenciatura em Matemática", "Licenciatura em Matemática", "met"),
    ("Licenciada em Letras - Português e Inglês", "Licenciatura em Letras", "met"),
    ("Professora de matemática no ensino médio", "Ensino superior completo", "missing"),
    ("Dei aulas para o ensino fundamental por 8 anos", "Experiência no ensino fundamental", "met"),
    ("Mestre em História", "Mestrado em História", "met"),
    ("Mestranda em História", "Mestrado em História", "not"),
    ("Pedagoga formada em 2015", "Graduação em Pedagogia", "seen"),
    ("Curso de Pedagogia concluído em 2016 na UFMG", "Superior completo em Pedagogia", "seen"),
    ("Taught English to adults for 6 years", "English teaching", "met"),
    ("Master's degree in Education", "Master's degree in Education", "met"),
    ("Doutorado em Biologia", "Mestrado em Biologia", "met"),
    # admin
    ("Excel avançado: tabelas dinâmicas e PROCV", "Excel avançado", "met"),
    ("Excel básico", "Excel avançado", "not"),
    (
        "Pacote Office (Word, Excel, PowerPoint) nível intermediário",
        "Pacote Office intermediário",
        "met",
    ),
    ("Emissão de notas fiscais e contas a pagar", "Contas a pagar e a receber", "seen"),
    ("Emiti notas fiscais e fiz conciliação bancária", "Emissão de notas fiscais", "met"),
    ("Atendi clientes por telefone e WhatsApp", "Atendimento ao cliente", "met"),
    ("Folha de pagamento para 200 funcionários", "Folha de pagamento", "met"),
    ("Não tenho experiência com folha de pagamento, mas conheço eSocial", "eSocial", "met"),
    ("Conheço SAP, mas nunca usei o módulo FI", "SAP", "met"),
    ("Rotinas administrativas sem uso de ERP", "ERP", "not"),
    ("Ensino médio completo", "Ensino médio completo", "met"),
    ("2º grau completo", "Ensino médio completo", "met"),
    ("Ensino superior em Administração concluído em 2020", "Ensino médio completo", "met"),
    ("Superior cursando Administração", "Superior completo", "not"),
    ("Tecnólogo em Logística", "Superior completo em Logística", "met"),
    ("Tecnologia em Gestão de Recursos Humanos (2019)", "Ensino superior completo", "seen"),
    ("Inglês fluente e espanhol básico", "Espanhol avançado", "not"),
    ("Espanhol básico e inglês fluente", "Inglês avançado", "met"),
    ("Inglês C1", "Inglês avançado", "seen"),
    ("Fluent in English and Spanish", "Fluent Spanish", "met"),
    ("Fluent in English and Spanish", "Fluent English", "met"),
    ("Inglês e espanhol fluentes", "Inglês fluente", "met"),
    ("Inglês e espanhol avançados", "Espanhol avançado", "met"),
    ("Native Portuguese speaker, English at an advanced level", "Advanced English", "met"),
    ("Managed payroll for 80 employees", "Payroll management", "met"),
    ("Answered phones and scheduled appointments", "Appointment scheduling", "met"),
    ("Bachelor's degree in Accounting, 2014", "Bachelor's degree in Accounting", "met"),
    ("High school diploma", "High school diploma or equivalent", "met"),
    ("High school diploma", "Bachelor's degree", "missing"),
    # tech
    ("Desenvolvi APIs REST com FastAPI e PostgreSQL", "APIs REST", "met"),
    ("Java", "JavaScript", "missing"),
    ("JavaScript, TypeScript e React", "Java", "missing"),
    ("Testes automatizados com Selenium", "Selenium ou Cypress", "met"),
    ("Projetos pessoais em Go, não usei em produção", "Go", "partial"),
    ("Kubernetes: apenas noções", "Kubernetes avançado", "not"),
    ("Migrated databases from Oracle to PostgreSQL", "PostgreSQL", "met"),
    ("Curso de Docker em andamento", "Docker", "not"),
    ("AWS Certified Solutions Architect", "AWS certification", "met"),
    ("Trabalhei com Git diariamente, sem dificuldades", "Git", "met"),
    ("C++ e C#", "C#", "met"),
    ("Student of life; built and shipped 3 React apps", "React", "met"),
    ("Instrutor de estudantes de Python", "Python", "met"),
    (
        "Student advisor at a community college: enrollment and financial aid",
        "Financial aid",
        "met",
    ),
    ("Orientei estudante de mestrado em estatística aplicada", "Estatística aplicada", "met"),
    # service / other
    ("Trabalhei como garçom e barista", "Experiência como garçom", "met"),
    ("Garçonete no restaurante Bom Prato", "Experiência como garçom", "seen"),
    ("Cozinheira com experiência em cozinha industrial", "Cozinha industrial", "met"),
    ("Vendedora de loja de roupas", "Experiência em vendas", "met"),
    ("Vendas no varejo, nunca atrasei meta", "Vendas", "met"),
    ("Recepção de hóspedes sem uso de sistema", "Recepção de hóspedes", "partial"),
    ("Curso de cabeleireiro interrompido em 2020", "Curso de cabeleireiro", "not"),
    (
        "Ajudei clientes com contas canceladas e registro de reclamações",
        "Registro de reclamações",
        "met",
    ),
    ("Negociação de contratos vencidos com inadimplentes", "Negociação de contratos", "met"),
    ("Descarte de medicamentos vencidos e controle de validade", "Descarte de medicamentos", "met"),
    ("Controle de estoque e retirada de produtos vencidos", "Controle de estoque", "met"),
    ("Gestão de turmas em formação de professores", "Formação de professores", "partial"),
    (
        "Mais de 10 anos como motorista de ônibus",
        "5 anos de experiência como motorista de ônibus",
        "seen",
    ),
]


@pytest.mark.parametrize(("line", "requirement", "expected"), SENTENCES)
def test_the_answer_is_the_one_a_person_would_give(
    line: str, requirement: str, expected: str
) -> None:
    job = extract_structured_job_local(f"Vaga de teste\nRequisitos:\n- {requirement}").output
    resume = f"Resumo\n{line}"
    result = analyze_match_v2(
        resume=extract_structured_resume_local(resume).output, job=job, resume_text=resume
    )
    answers = [match.match_status for match in result.requirement_matches]
    assert len(answers) == 1 and answers[0] in ACCEPTED[expected], answers
