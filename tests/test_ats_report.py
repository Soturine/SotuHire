"""Three separate answers about a resume: read, structure and adherence to one vacancy."""

from __future__ import annotations

import base64
import sqlite3

import pytest
from modules.ats.report import build_structure_report
from tests.adherence_corpus import DEVELOPMENT
from tests.api_test_helpers import api_client
from tests.document_corpus import pdf_corpus

RESUME = """Ana Fictícia
ana@example.com | (11) 90000-0000
Resumo
Analista de operações com foco em qualidade e melhoria de processos em empresas de serviço.
Experiência
Analista, Aurora, 01/2021 - 12/2024
- Reduzi o prazo médio de resposta de 5 para 2 dias com um novo roteiro de triagem dos pedidos
- Treinei 8 pessoas no uso do sistema e escrevi o manual que a equipe usa até hoje
- Acompanhei os indicadores semanais e apresentei os resultados para a diretoria da empresa
Assistente, Boreal, 2018 - 2020
- Atendi clientes por telefone e registrei cada solicitação com data, assunto e responsável
- Organizei a agenda da equipe e o arquivo de contratos com fornecedores da região sul do país
- Conferi notas fiscais e apoiei o fechamento mensal junto com a área financeira da empresa
Formação
Administração, Universidade Fictícia, 2018
Habilidades
Excel, Power BI, atendimento
"""


def _status(text: str) -> dict[str, str]:
    return {check.code: check.status for check in build_structure_report(text).checks}


def test_a_well_built_resume_passes_every_check() -> None:
    report = build_structure_report(RESUME)
    assert {check.code: check.status for check in report.checks if check.status != "ok"} == {}
    assert (report.passed, report.total) == (9, 9)


@pytest.mark.parametrize(
    ("text", "code", "status"),
    [
        (RESUME.replace("ana@example.com | (11) 90000-0000", ""), "contact", "problem"),
        (RESUME.replace("ana@example.com | ", ""), "contact", "attention"),
        ("Pessoa sem nenhum título de seção", "sections", "problem"),
        (RESUME.replace("Assistente, Boreal, 2018 - 2020", "Assistente, Boreal"), "results", "ok"),
        (
            "Experiência\nAuxiliar, Loja\n- Atendi clientes no balcão todos os dias",
            "results",
            "attention",
        ),
        (
            "Experiência\nAuxiliar, Loja\n- Atendi clientes no balcão todos os dias",
            "dates",
            "attention",
        ),
        ("Formação\nEnsino médio", "experience", "attention"),
        ("Python " * 40 + RESUME, "repetition", "attention"),
        (RESUME + "\nlonga " * 1200, "length", "attention"),
        (RESUME + "\n" + "palavra comum " * 60, "long_paragraphs", "attention"),
        (RESUME + "\n\uf0e0 contato", "unusual_characters", "attention"),
    ],
)
def test_each_check_points_at_its_own_problem(text: str, code: str, status: str) -> None:
    assert _status(text)[code] == status


def test_personal_traits_do_not_change_the_structure_result() -> None:
    personal = RESUME.replace(
        "Resumo", "52 anos, casada, dois filhos, brasileira, licença-maternidade em 2020\nResumo"
    )
    assert _status(personal) == _status(RESUME)


def test_adherence_says_out_of_how_many_and_what_only_the_profile_shows(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    nurse = DEVELOPMENT[0]
    created = client.post(
        "/api/v1/profile/items",
        json={"type": "language", "title": "Inglês avançado", "evidence": "Certificado revisado."},
    )
    assert created.status_code == 200

    response = client.post(
        "/api/v1/ats/analyze", json={"resume_text": nurse.resume, "job_text": nurse.job}
    )
    report = response.json()["data"]["report"]
    assert report["adherence"]["source"] == "requirements_section"
    assert report["adherence"]["required"] == {
        "met": 2,
        "partial": 0,
        "missing": 2,
        "assessed": 4,
        "not_assessed": 0,
        "similar": 0,
    }
    items = {item["requirement"]: item for item in report["adherence"]["items"]}
    assert items["Inglês avançado"]["status"] == "in_profile"
    assert "não mostra" in items["Inglês avançado"]["note"]
    assert "score" not in str(report)


def test_an_ad_without_requirements_is_reported_as_such() -> None:
    response = api_client().post(
        "/api/v1/ats/analyze",
        json={"resume_text": RESUME, "job_text": "Empresa busca pessoa analista para operações."},
    )
    assert response.json()["data"]["report"]["adherence"]["source"] == "whole_text"


def _send(name: str, content: bytes):
    return api_client().post(
        "/api/v1/resume/read-file",
        json={"file_name": name, "content_base64": base64.b64encode(content).decode()},
    )


def test_a_file_is_read_for_review_without_being_stored(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    source = next(document for document in pdf_corpus() if document.name == "text-and-scan")
    data = _send("cv.pdf", source.content).json()["data"]
    assert "Experiência" in data["pages"][0]["text"]
    assert data["readability"]["findings"][0]["pages"] == [2]
    for database in tmp_path.rglob("*.db"):
        connection = sqlite3.connect(database)
        tables = [
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        ]
        if "document_ingestions" in tables:
            assert connection.execute("SELECT count(*) FROM document_ingestions").fetchone()[0] == 0
        connection.close()


@pytest.mark.parametrize(("name", "content"), [("cv.pdf", b"%PDF-1.4 x"), ("cv.exe", b"MZ")])
def test_an_unreadable_file_is_refused_with_the_reason(name: str, content: bytes) -> None:
    response = _send(name, content)
    assert response.status_code == 422
    assert response.json()


def test_the_largest_document_the_screen_accepts_reaches_the_reader() -> None:
    response = _send("cv.txt", b"a " * (5 * 1024 * 1024))
    assert response.status_code != 413


@pytest.mark.parametrize(
    "phone",
    ["(19) 90000-0000", "+55 11 90000 0000", "(512) 555-0100", "512-555-0100", "+1 512 555 0100"]
    + ["+44 20 7946 0958", "+351 912 345 678"],
)
def test_a_phone_of_any_country_is_a_phone(phone: str) -> None:
    text = RESUME.replace(RESUME.splitlines()[1], f"ana@example.invalid | {phone}")
    assert _status(text)["contact"] == "ok"


@pytest.mark.parametrize("not_a_phone", ["2019-2021", "03/2022 - 11/2024", "CPF 123.456.789-00"])
def test_a_date_or_a_document_is_not_a_phone(not_a_phone: str) -> None:
    text = f"Ana Fictícia\nana@example.invalid\n{not_a_phone}\nExperiência\nAnalista"
    checks = {check.code: check for check in build_structure_report(text).checks}
    assert checks["contact"].message == "Não encontrei telefone no texto."
