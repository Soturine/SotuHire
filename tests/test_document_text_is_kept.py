"""Every line of an imported resume reaches the draft, under the section it belongs to."""

from __future__ import annotations

import io
from collections import Counter
from itertools import product
from pathlib import Path

import pytest
from docx import Document
from modules.application_lab.ingestion_service import ResumeIngestionService
from modules.application_lab.models import MasterResume
from modules.application_lab.profile_projection import _ENGLISH_TITLE, SECTION_LAYOUT
from modules.ats.report import build_structure_report
from modules.parsers.resume_parser import _section_marker, parse_resume_text
from reportlab.pdfgen import canvas

SENTENCE = (
    "Coordenou a escala da UTI adulto do Hospital Alfa e treinou quarenta pessoas em protocolo "
    "de sepse."
)
HEADINGS = {
    "known": ["Experiência", "Formação", "Idiomas"],
    "unknown": ["Por onde passei", "Onde estudei", "O que falo"],
    "none": ["", "", ""],
}


def _pages(rows: list[str], per_page: int) -> bytes:
    output = io.BytesIO()
    pdf = canvas.Canvas(output, invariant=1)
    for start in range(0, len(rows), per_page):
        for index, row in enumerate(rows[start : start + per_page]):
            pdf.drawString(50, 780 - index * 24, row)
        pdf.showPage()
    pdf.save()
    return output.getvalue()


def _docx(rows: list[str]) -> bytes:
    document = Document()
    for row in rows:
        document.add_paragraph(row)
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


def _written(rows: list[str]) -> dict[str, tuple[str, bytes]]:
    html = "".join(f"<p>{row}</p>" for row in rows)
    return {
        "lines": ("cv.txt", "\n".join(rows).encode()),
        "paragraphs": ("cv.txt", "\n\n".join(rows).encode()),
        "windows": ("cv.txt", "\r\n\r\n".join(rows).encode()),
        "old-mac": ("cv.txt", "\r\r".join(rows).encode()),
        "html": ("cv.html", f"<html><body>{html}</body></html>".encode()),
        "docx": ("cv.docx", _docx(rows)),
        "pdf": ("cv.pdf", _pages(rows, 40)),
        "pdf-line-per-page": ("cv.pdf", _pages(rows, 1)),
    }


def _draft(tmp_path: Path, name: str, content: bytes) -> tuple[MasterResume, str]:
    document, draft = ResumeIngestionService(tmp_path / "resume.db").ingest(name, content)
    return draft, " ".join(item.text for item in document.readability.omitted)


def _text(draft: MasterResume) -> str:
    return "\n".join(
        part
        for section in draft.sections
        for part in (section.title, section.content, *(entry.content for entry in section.entries))
    )


def _sections(draft: MasterResume) -> dict[str, list[str]]:
    return {
        section.title: [entry.content for entry in section.entries] for section in draft.sections
    }


LAYOUTS = [
    (contact, headings, body, tail)
    for contact, headings, body, tail in product(
        (["Ana Teste"], ["Ana Teste", "ana@example.com", "(11) 98888-7777", "COREN-SP 123456"]),
        HEADINGS,
        ("short", "sentence", "empty", "mixed"),
        ([], ["Disponível para viagens"]),
    )
]


def _rows(contact: list[str], headings: str, body: str, tail: list[str]) -> list[str]:
    under = {
        "short": [["Enfermeira"], ["Enfermagem"], ["Inglês avançado"]],
        "sentence": [[SENTENCE], ["Bacharelado em Enfermagem, 2015."], ["Inglês avançado."]],
        "empty": [[], [], []],
        "mixed": [["Enfermeira", SENTENCE], [], ["Inglês avançado"]],
    }[body]
    rows = list(contact)
    for heading, lines in zip(HEADINGS[headings], under, strict=True):
        rows += [heading, *lines] if heading else lines
    return [*rows, *tail]


@pytest.mark.parametrize("layout", LAYOUTS, ids=lambda value: None)
def test_every_line_reaches_the_draft_or_is_listed_as_omitted(
    layout: tuple[list[str], str, str, list[str]], tmp_path: Path
) -> None:
    rows = _rows(*layout)
    for how, (name, content) in _written(rows).items():
        draft, omitted = _draft(tmp_path, name, content)
        kept = Counter(f"{_text(draft)} {omitted}".split())
        lost = Counter(" ".join(rows).split()) - kept
        assert not lost, (how, lost)


def test_short_paragraphs_without_a_known_heading_stay_under_the_section(tmp_path: Path) -> None:
    rows = ["Ana Teste", "COREN-SP 123456", "Trajetos", SENTENCE, "Recife, PE"]
    # Before: only the last short paragraph before the sentence survived, as its title.
    draft, _ = _draft(tmp_path, "cv.txt", "\n\n".join(rows).encode())
    assert _sections(draft) == {
        "Conteúdo": ["Ana Teste\n\nCOREN-SP 123456"],
        "Trajetos": [f"{SENTENCE}\n\nRecife, PE"],
    }


def test_a_heading_with_nothing_under_it_is_still_a_section(tmp_path: Path) -> None:
    draft, _ = _draft(tmp_path, "cv.txt", b"Ana Teste\nIdiomas\nProjetos\nTriagem Alfa")
    assert _sections(draft)["Idiomas"] == []
    assert _sections(draft)["Projetos"] == ["Triagem Alfa"]


@pytest.mark.parametrize(
    ("heading", "section"),
    [
        ("Trajetória Profissional", "experiences"),
        ("Histórico Profissional", "experiences"),
        ("Work History", "experiences"),
        ("Career History", "experiences"),
        ("Professional Background", "experiences"),
        ("Resumo de Qualificações", "summary"),
        ("Cursos e Certificações", "courses"),
        ("Certificados & Treinamentos", "certifications"),
        ("Certificates", "certifications"),
        ("Habilidades e Competências", "skills"),
        ("Conhecimentos de Informática", "skills"),
        ("Core Competencies", "skills"),
        ("KEY SKILLS:", "skills"),
        ("Formação Complementar", "courses"),
        ("Interesses", "interests"),
        ("References", "references"),
    ],
)
def test_a_line_made_of_section_words_is_a_heading(heading: str, section: str) -> None:
    assert _section_marker(heading)[0] == section


@pytest.mark.parametrize(
    "line",
    [
        "Informática",
        "Professional Training",
        "Coordenação de projetos sociais",
        "Experiência com atendimento",
        "Cursos de primeiros socorros para professores",
        "Histórico-cultural",
        "Conhecimentos de",
        "Ana Resumo",
    ],
)
def test_a_line_that_says_more_than_a_section_is_not_a_heading(line: str) -> None:
    assert _section_marker(line)[0] is None


def test_every_title_the_app_writes_is_a_heading_the_app_reads() -> None:
    titles = [title for *_, title in SECTION_LAYOUT] + list(_ENGLISH_TITLE.values())
    assert [title for title in titles if _section_marker(title)[0] is None] == []


@pytest.mark.parametrize(
    "duty",
    [
        "Projetos: implantação do protocolo de sepse",
        "• Idiomas: atendimento em inglês e espanhol",
        "• Cursos - instrutora de primeiros socorros",
        "- Projetos",
    ],
)
def test_a_duty_that_opens_with_a_section_word_stays_in_the_job(duty: str, tmp_path: Path) -> None:
    text = (
        f"Ana Teste\nExperiência\nEnfermeira — Alfa | 2021 - 2024\n{duty}\nEscala da UTI\n"
        "Recepcionista — Beta | 2018 - 2020\nAgenda\nIdiomas: inglês\n"
    )
    draft, _ = _draft(tmp_path, "cv.txt", text.encode())
    assert _sections(draft) == {
        "Identificação e contato": ["Ana Teste"],
        "Experiência": [
            f"Enfermeira — Alfa | 2021 - 2024\n{duty}\nEscala da UTI",
            "Recepcionista — Beta | 2018 - 2020\nAgenda",
        ],
        "Idiomas": ["inglês"],
    }


def test_bulleted_headings_still_open_sections(tmp_path: Path) -> None:
    text = "Ana Teste\n• Experiência\nEnfermeira — Alfa | 2021 - 2024\n• Idiomas\nInglês\n"
    draft, _ = _draft(tmp_path, "cv.txt", text.encode())
    assert list(_sections(draft)) == ["Identificação e contato", "Experiência", "Idiomas"]


def test_text_before_the_first_heading_is_not_contact(tmp_path: Path) -> None:
    pitch = "Enfermeira com dez anos de UTI adulto, com foco em sepse e em formação de equipes."
    contact = "Ana Teste\nEnfermeira intensivista\nana@example.com | Recife, PE"
    draft, _ = _draft(tmp_path, "cv.txt", f"{contact}\n{pitch}\nIdiomas\nInglês".encode())
    assert [(one.section_type, one.title) for one in draft.sections[:2]] == [
        ("contact", "Identificação e contato"),
        ("summary", "Apresentação"),
    ]
    assert [one.entries[0].content for one in draft.sections[:2]] == [contact, pitch]
    assert [one.position for one in draft.sections] == [0, 1, 2]

    jobs = "Enfermeira — Alfa | 2021 - 2024\nEscala da UTI"
    draft, _ = _draft(tmp_path, "cv.txt", f"Ana Teste\n{jobs}\nIdiomas\nInglês".encode())
    assert [(one.section_type, one.entries[0].content) for one in draft.sections[:2]] == [
        ("contact", "Ana Teste"),
        ("imported", jobs),
    ]


def test_company_and_role_above_the_period_open_the_job(tmp_path: Path) -> None:
    jobs = [
        "Hospital Alfa\nEnfermeira\njaneiro de 2021 - fevereiro de 2024\nEscala da UTI",
        "Clínica Beta\nRecepcionista\njaneiro de 2018 - dezembro de 2020\nAgenda",
        "Loja Gama\nVendedora\nmarço de 2016 - dezembro de 2017\nCaixa",
    ]
    text = "\n".join(["Ana Teste", "Experiência", *jobs])
    # Before: the company of each job was the last line of the job above it.
    assert _sections(_draft(tmp_path, "cv.txt", text.encode())[0])["Experiência"] == jobs


@pytest.mark.parametrize("period", ["2019-2021", "2019 - 2021", "2019 2021", "20192021"])
def test_a_period_is_not_a_phone(period: str) -> None:
    text = f"Ana Teste\nExperiência\nEnfermeira — Alfa | {period}\nEscala da UTI"
    profile = parse_resume_text(text)
    assert not profile.phone
    assert any("Enfermeira — Alfa" in item for item in profile.experiences)
    assert "telefone aparecem" not in build_structure_report(text).model_dump_json()


@pytest.mark.parametrize(
    "phone", ["(11) 98888-7777", "+55 11 98888-7777", "11988887777", "3333-2019", "81 2019-3344"]
)
def test_phones_are_still_phones(phone: str) -> None:
    assert parse_resume_text(f"Ana Teste\nTelefone: {phone}\n").phone


def test_a_fact_beside_a_link_is_not_dropped_as_contact() -> None:
    text = (
        "Ana Teste\nana@example.com | (11) 98888-7777\nProjetos\n"
        "Triagem — app usado por 40 enfermeiros: https://example.com/triagem\n"
    )
    assert any("40 enfermeiros" in item for item in parse_resume_text(text).projects)
