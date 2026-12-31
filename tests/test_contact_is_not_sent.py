"""What identifies the person stays on the computer; what they did is what a model reads."""

from __future__ import annotations

import pytest
from modules.ai.contact_data import without_contact


@pytest.mark.parametrize(
    "contact",
    [
        "11987654321",
        "(11)987654321",
        "(11) 9 8765-4321",
        "(11) 98765-4321",
        "98765-4321",
        "+351 912 345 678",
        "+1 (555) 010-9999",
        "Telefone: 11987654321",
        "CPF 12345678901",
        "123.456.789-01",
        "RG: 12.345.678-9",
        "CEP 01234-567",
        "Rua das Flores Fictícias, 123, apto 4",
        "Nascimento: 12/03/1990",
        "Estado civil: solteira",
        "ana@example.com",
        "behance.net/ana",
        "t.me/ana",
        "ana.dev.br",
        "anasouza.com",
        "https://example.com/ana",
        "@anasouza",
        "E-mail: ana@example.com | Tel: 11 98765 4321",
    ],
)
def test_contact_and_the_name_above_it_are_left_out(contact: str) -> None:
    sent = without_contact(["Ana Souza Lima", contact, "Atendimento em loja"])
    assert [text for text, _ in sent] == ["Atendimento em loja"]


@pytest.mark.parametrize(
    "line",
    [
        "Analista de dados 03 2019-2021",
        "Caixa, Mercado Fictício, 03/2019 - 11/2021",
        "Estágio de 01.02.2019 a 03.04.2020",
        "Reduzi 12.000.000 de registros duplicados",
        "Atendi 1500 pessoas entre 2015 e 2020",
        "Node.js, Vue.js e ASP.NET",
        "Normas ISO 9001 e NR-12",
        "Contato direto com fornecedores",
        "Portfólio de clientes com 30 empresas",
        "Site da empresa refeito em 2020",
        "Rua e bairro mapeados para a prefeitura",
    ],
)
def test_what_the_person_did_is_sent_as_written(line: str) -> None:
    assert without_contact(["Garçom", line]) == [("Garçom", "Garçom"), (line, line)]


def test_only_the_contact_is_hidden_in_a_line_that_also_says_something() -> None:
    line = "Loja virtual em React, código em github.com/ana/loja"
    assert without_contact([line]) == [("Loja virtual em React, código em", line)]


WORK = "Atendimento a clientes no balcão da farmácia"


@pytest.mark.parametrize(
    "top",
    [
        ["Currículo", "Marina Teste Souza", "marina@example.com"],
        ["Marina Teste Souza | marina@example.com | (11) 98765-4321"],
        ["marina teste souza", "marina@example.com"],
        ["Marina Teste-Souza", "11 98765-4321"],
        ["Marina D'Ávila Souza", "11 98765-4321"],
        ["Marina Teste Souza"],  # no contact line, but a section follows
        ["Marina Teste Souza", "Brasileira, solteira, 32 anos"],
        ["Marina Teste Souza", "Moro na Rua das Flores, 123, Jardim Exemplo"],
        ["Marina Teste Souza", "Nascida em 01/02/1990"],
        ["Marina Teste Souza", "marina.souza (arroba) example"],
        ["Marina Teste Souza", "LinkedIn marina-teste-souza"],
    ],
)
def test_nothing_above_the_first_section_says_who_the_person_is(top: list[str]) -> None:
    sent = without_contact([*top, "", "Experiência", WORK])
    assert [text for text, _ in sent] == ["Experiência", WORK]


@pytest.mark.parametrize(
    "line",
    [
        "Brasileira, solteira, 32 anos",
        "Moro na Rua das Flores, 123, Jardim Exemplo",
        "Nascida em 01/02/1990",
        "marina.souza (arroba) example",
        "LinkedIn marina-teste-souza",
    ],
)
def test_personal_lines_are_hidden_without_a_label_and_anywhere(line: str) -> None:
    assert [text for text, _ in without_contact([WORK, line])] == [WORK]


def test_the_name_is_hidden_where_it_comes_back() -> None:
    lines = ["Marina Teste Souza", "a@example.com", "Resumo", "Marina Souza coordena a loja nova"]
    assert [text for text, _ in without_contact(lines)] == ["Resumo", "coordena a loja nova"]


def test_a_text_without_header_loses_nothing() -> None:
    lines = ["Cozinheira", "Forno e fogão, 10 anos de casa", "Recrutamento pelo LinkedIn Recruiter"]
    assert [text for text, _ in without_contact(lines)] == lines
