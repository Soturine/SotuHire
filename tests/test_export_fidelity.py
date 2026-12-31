from __future__ import annotations

import base64
import io
from typing import Any, Literal, cast

import pytest
from docx import Document
from modules.application_lab.export import prepare_resume_export
from modules.application_lab.models import MasterResume, ResumeEntry, ResumeSection
from modules.parsers.document_ingestion import LocalDocumentIngestionPipeline
from pypdf import PdfReader


def _resume() -> MasterResume:
    return MasterResume(
        master_resume_id="master-fidelity",
        title="Currículo Fictício",
        target_role="Analista de Dados",
        summary="Resumo profissional com Python e qualidade.",
        sections=[
            ResumeSection(
                section_type="experience",
                title="Experiencia",
                entries=[
                    ResumeEntry(
                        title="Analista",
                        subtitle="Organizacao Exemplo",
                        content="Automatizou relatorios e revisou indicadores.",
                        source_refs=["fixture://experience/1"],
                        confirmed_by_user=True,
                    ),
                    ResumeEntry(
                        title="Claim nao revisada",
                        content="Nao deve sair no export.",
                        source_refs=["fixture://candidate/1"],
                    ),
                    ResumeEntry(
                        title="Bloco desabilitado",
                        content="Tambem nao deve sair.",
                        enabled=False,
                        confirmed_by_user=True,
                    ),
                ],
            )
        ],
    )


def test_pdf_docx_and_json_resume_preserve_enabled_canonical_content() -> None:
    resume = _resume()
    json_export, json_payload = prepare_resume_export(resume, export_format="json_resume")
    pdf_export, pdf_payload = prepare_resume_export(resume, export_format="pdf")
    docx_export, docx_payload = prepare_resume_export(resume, export_format="docx")

    pdf_bytes = base64.b64decode(cast(str, pdf_payload["content_base64"]))
    docx_bytes = base64.b64decode(cast(str, docx_payload["content_base64"]))
    pdf = PdfReader(io.BytesIO(pdf_bytes))
    pdf_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    assert (pdf.metadata or {}).get("/Author", "") == ""
    document = Document(io.BytesIO(docx_bytes))
    docx_text = "\n".join(paragraph.text for paragraph in document.paragraphs)

    for exported_text in (pdf_text, docx_text):
        assert "Automatizou relatorios" in exported_text
        assert "Nao deve sair" in exported_text
        assert "Tambem nao deve sair" not in exported_text
        assert "SOTUHIRE_TEST_" not in exported_text
    assert "Automatizou relatorios" in str(json_payload)
    assert "Nao deve sair" not in str(json_payload)
    assert "Tambem nao deve sair" not in str(json_payload)
    assert document.core_properties.author in {None, "", "python-docx"}
    assert json_export.status == pdf_export.status == docx_export.status == "ready"
    assert pdf_bytes.startswith(b"%PDF-")
    assert docx_bytes.startswith(b"PK")


def test_pdf_page_size_matches_a4_and_letter_contracts() -> None:
    resume = _resume()
    _, a4_payload = prepare_resume_export(resume, export_format="pdf", page_size="A4")
    _, letter_payload = prepare_resume_export(resume, export_format="pdf", page_size="Letter")

    a4_rect = (
        PdfReader(io.BytesIO(base64.b64decode(cast(str, a4_payload["content_base64"]))))
        .pages[0]
        .mediabox
    )
    letter_rect = (
        PdfReader(io.BytesIO(base64.b64decode(cast(str, letter_payload["content_base64"]))))
        .pages[0]
        .mediabox
    )

    assert round(float(a4_rect.width)) == 595
    assert round(float(a4_rect.height)) == 842
    assert round(float(letter_rect.width)) == 612
    assert round(float(letter_rect.height)) == 792


def test_professional_registration_has_its_own_json_resume_extension() -> None:
    resume = _resume().model_copy(
        update={
            "sections": [
                ResumeSection(
                    section_type="professional_registrations",
                    title="Registros profissionais",
                    entries=[
                        ResumeEntry(
                            title="Registro Profissional 123",
                            subtitle="Conselho Exemplo",
                            content="Ativo; dado inteiramente ficticio.",
                            source_refs=["fixture://registration/123"],
                            confirmed_by_user=True,
                        )
                    ],
                )
            ]
        }
    )

    _, payload = prepare_resume_export(resume, export_format="json_resume")
    _, pdf_payload = prepare_resume_export(resume, export_format="pdf")
    _, docx_payload = prepare_resume_export(resume, export_format="docx")

    assert payload["certificates"] == []
    registrations = payload["x-sotuhire"]["professionalRegistrations"]
    assert registrations == [
        {
            "name": "Registro Profissional 123",
            "authority": "Conselho Exemplo",
            "summary": "Ativo; dado inteiramente ficticio.",
            "sourceRefs": ["fixture://registration/123"],
        }
    ]
    pdf = PdfReader(io.BytesIO(base64.b64decode(cast(str, pdf_payload["content_base64"]))))
    pdf_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    document = Document(io.BytesIO(base64.b64decode(cast(str, docx_payload["content_base64"]))))
    docx_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Registros profissionais" in pdf_text
    assert "Registros profissionais" in docx_text


def test_a_compact_template_fits_more_and_the_docx_uses_the_chosen_page() -> None:
    """Four templates used to give the same file, and every DOCX came out in Letter."""
    resume = _resume()
    resume.sections[0].entries *= 100

    def made(
        export_format: Literal["pdf", "docx"], template_id: str, page: Literal["A4", "Letter"]
    ):
        ready, payload = prepare_resume_export(
            resume, export_format=export_format, template_id=template_id, page_size=page
        )
        assert ready.file_name.startswith("Curriculo-Ficticio.")
        return io.BytesIO(base64.b64decode(cast(str, payload["content_base64"])))

    pages = {name: len(PdfReader(made("pdf", name, "A4")).pages) for name in ("classic", "compact")}
    assert pages["compact"] < pages["classic"]
    widths = [
        Document(made("docx", "classic", page)).sections[0].page_width for page in ("A4", "Letter")
    ]
    assert [round((width or 0) / 12700) for width in widths] == [595, 612]


def _exported_lines(resume: MasterResume, export_format: Literal["pdf", "docx"]) -> list[str]:
    _, payload = prepare_resume_export(resume, export_format=export_format)
    content = base64.b64decode(cast(str, payload["content_base64"]))
    if export_format == "docx":
        return [
            ("• " if paragraph.style and paragraph.style.name == "List Bullet" else "") + line
            for paragraph in Document(io.BytesIO(content)).paragraphs
            for line in paragraph.text.split("\n")
        ]
    read = LocalDocumentIngestionPipeline().ingest("cv.pdf", content)
    return "\n".join(page.text for page in read.pages).split("\n")


@pytest.mark.parametrize("export_format", ["pdf", "docx"])
def test_the_file_says_what_was_written_line_by_line(
    export_format: Literal["pdf", "docx"],
) -> None:
    def entry(content: str) -> ResumeEntry:
        return ResumeEntry(content=content, confirmed_by_user=True)

    resume = MasterResume(
        title="CV",
        summary="Primeira frase\nSegunda frase",
        sections=[
            ResumeSection(
                section_type="experience",
                title="Experiência",
                entries=[
                    entry("-30% no tempo de espera\n- Treinamento\x01 da equipe"),
                    entry("Enfermeira — Alfa | 2021 - 2024\n• Escala\n• Triagem"),
                    entry("-5 dias no prazo\nAgenda"),
                ],
            ),
            ResumeSection(
                section_type="skills", title="Competências", position=1, content="Python\nSQL"
            ),
        ],
    )
    # Before: "30% no tempo", "Python SQL" in the PDF, and no DOCX at all because of the \x01.
    assert _exported_lines(resume, export_format) == [
        "Primeira frase",
        "Segunda frase",
        "Experiência",
        "-30% no tempo de espera",
        "• Treinamento da equipe",
        "Enfermeira — Alfa | 2021 - 2024",
        "• Escala",
        "• Triagem",
        "• -5 dias no prazo",
        "• Agenda",
        "Competências",
        "Python",
        "SQL",
    ]


def test_every_letter_of_the_pdf_comes_from_a_font_that_goes_in_the_file() -> None:
    _, payload = prepare_resume_export(_resume(), export_format="pdf")
    content = base64.b64decode(cast(str, payload["content_base64"]))
    used: set[str] = set()

    def visit(text: str, _cm: object, _tm: object, font: Any, _size: object) -> None:
        if text.strip():
            used.add(font["/BaseFont"].split("+")[-1])

    PdfReader(io.BytesIO(content)).pages[0].extract_text(visitor_text=visit)
    # Before: the bullets came from Helvetica, which the file does not carry.
    assert used == {"AtkinsonHyperlegibleNext-Bold", "AtkinsonHyperlegibleNext-Regular"}


def test_a_character_the_font_lacks_gives_way_to_the_same_one_written_otherwise() -> None:
    resume = _resume()
    resume.sections = [
        ResumeSection(
            section_type="skills",
            title="Competências",
            content="10 \u00b5m, certi\ufb01cação, H\u2082O",
        )
    ]
    ready, _ = prepare_resume_export(resume, export_format="pdf")
    # Before: "10 m, certicação, HO".
    assert "10 \u03bcm, certificação, H2O" in _exported_lines(resume, "pdf")
    assert "\u00b5" in " ".join(ready.warnings)


def test_a_long_first_line_does_not_stop_the_docx() -> None:
    line = " | ".join(["Ana Souza Fictícia", "ana@example.com", "https://example.com/" + "a" * 240])
    resume = _resume()
    resume.sections.append(
        ResumeSection(section_type="contact", title="Contato", content=line, position=1)
    )
    # Before: ValueError, and no file.
    assert line in _exported_lines(resume, "docx")
