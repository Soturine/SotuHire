"""What a person sees in the file reaches the text, in reading order, or the report says it did not."""

from __future__ import annotations

import io
import json
import sys
import zipfile

import pytest
from docx import Document
from docx.oxml.parser import parse_xml
from modules.application_lab.ingestion_service import ResumeIngestionService
from modules.parsers import pdf_text
from modules.parsers.document_ingestion import IngestedDocument, LocalDocumentIngestionPipeline
from modules.parsers.resume_parser import parse_resume_file
from reportlab.pdfgen import canvas
from tests.document_corpus import CorpusDocument, order, pdf_corpus, recall

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
CORPUS = {document.name: document for document in pdf_corpus()}


def _read(document: CorpusDocument) -> IngestedDocument:
    return LocalDocumentIngestionPipeline().ingest(f"{document.name}.pdf", document.content)


def _text(document: IngestedDocument) -> str:
    return "\n".join(page.text for page in document.pages)


def _codes(document: IngestedDocument) -> set[str]:
    return {finding.code for finding in document.readability.findings}


@pytest.mark.parametrize("name", CORPUS)
def test_every_visible_word_is_read_or_declared(name: str) -> None:
    source = CORPUS[name]
    result = _read(source)
    omitted = " ".join(item.text for item in result.readability.omitted)
    assert recall(source.gold, f"{_text(result)} {omitted}") == 1.0
    unreadable = [
        page
        for finding in result.readability.findings
        if finding.code == "page_is_image"
        for page in finding.pages
    ]
    assert tuple(unreadable) == source.unreadable
    assert result.readability.complete is (not source.unreadable)


@pytest.mark.parametrize("name", [name for name in CORPUS if name != "repeated-header"])
def test_text_comes_in_human_reading_order(name: str) -> None:
    # Before: 0.62 for the columns drawn row by row.
    assert order(CORPUS[name].gold, _text(_read(CORPUS[name]))) == 1.0


def test_dates_beside_facts_are_not_torn_apart_as_columns() -> None:
    from tests.document_corpus import HEIGHT, _pdf

    rows = [(f"20{n} a 20{n + 1}", f"Analista na Empresa {n}") for n in range(10, 18)]

    def draw(page) -> None:
        page.drawString(50, HEIGHT - 50, "Experiência")
        for index, (date, job) in enumerate(rows):
            page.drawString(50, HEIGHT - 80 - 18 * index, date)
            page.drawString(240, HEIGHT - 80 - 18 * index, job)

    result = LocalDocumentIngestionPipeline().ingest("a.pdf", _pdf(draw))
    for date, job in rows:
        assert f"{date} {job}" in " ".join(_text(result).split())
    assert _codes(result) == {"columns_unconfirmed"}
    assert result.status == "accepted"


def test_a_page_of_letters_turned_into_drawings_is_declared_among_readable_ones() -> None:
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, invariant=1)
    page.drawString(72, 700, "Experiência em dados")
    page.showPage()
    page.rect(20, 20, 80, 80, fill=1)
    page.save()
    result = LocalDocumentIngestionPipeline().ingest("a.pdf", buffer.getvalue())
    assert [(item.code, item.pages) for item in result.readability.findings] == [
        ("page_is_image", [2])
    ]
    assert result.status == "needs_review"
    assert not result.readability.complete


def test_repeated_headers_and_page_numbers_leave_the_text_but_not_the_record() -> None:
    result = _read(CORPUS["repeated-header"])
    assert _text(result).count("currículo") == 1
    reasons = [(item.page, item.reason) for item in result.readability.omitted]
    assert reasons.count((2, "repeated_header_or_footer")) == 1
    assert [page for page, reason in reasons if reason == "page_number"] == [1, 2, 3]


def test_sections_and_jobs_keep_the_page_they_came_from() -> None:
    result = _read(CORPUS["columns-by-row"])
    experience = next(section for section in result.sections if section.kind == "experiences")
    assert [entry.content.split(",")[0] for entry in experience.entries] == [
        "Empresa Aurora",
        "Empresa Boreal",
    ]
    assert all(entry.pages == [1] for entry in experience.entries)


def _docx(build) -> bytes:
    document = Document()
    build(document)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_docx_reads_every_visible_part_in_order_and_flags_the_risky_ones() -> None:
    def build(document) -> None:
        document.sections[0].header.paragraphs[0].text = "ana.ficticia@example.com"
        document.add_paragraph("Experiência")
        table = document.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = "2021 a 2024"
        table.rows[0].cells[1].text = "Analista na Aurora"
        document.add_paragraph("Formação")
        paragraph = document.add_paragraph("Engenharia de Produção")
        paragraph._p.append(
            parse_xml(
                f'<w:ins xmlns:w="{W}" w:id="1" w:author="x"><w:r><w:t> revisada</w:t></w:r></w:ins>'
            )
        )
        paragraph._p.append(
            parse_xml(
                f'<w:del xmlns:w="{W}" w:id="2" w:author="x"><w:r><w:delText>apagada</w:delText>'
                "</w:r></w:del>"
            )
        )
        document.add_paragraph()._p.append(
            parse_xml(
                f'<w:r xmlns:w="{W}"><w:pict><w:txbxContent><w:p><w:r><w:t>Caixa lateral</w:t>'
                "</w:r></w:p></w:txbxContent></w:pict></w:r>"
            )
        )

    result = LocalDocumentIngestionPipeline().ingest("a.docx", _docx(build))
    assert _text(result).split("\n") == [
        "ana.ficticia@example.com",
        "Experiência",
        "2021 a 2024 | Analista na Aurora",
        "Formação",
        "Engenharia de Produção revisada",
        "Caixa lateral",
    ]
    assert _codes(result) == {"contact_outside_body", "table", "text_box"}


def test_text_saved_by_older_windows_editors_keeps_its_accents() -> None:
    result = LocalDocumentIngestionPipeline().ingest("a.txt", "Formação técnica".encode("cp1252"))
    assert _text(result) == "Formação técnica"
    assert result.status == "accepted"


@pytest.mark.parametrize(
    "content",
    [b"%PDF-1.7\n" + b"\x00garbage" * 200, b"%PDF-1.4", CORPUS["single-column"].content[:900]],
    ids=["garbage", "header-only", "truncated"],
)
def test_a_broken_pdf_is_refused_with_a_clear_reason(content: bytes) -> None:
    with pytest.raises(ValueError, match="inválido ou corrompido"):
        LocalDocumentIngestionPipeline().ingest("a.pdf", content)


def test_a_pdf_that_hangs_or_crashes_the_reader_does_not_take_the_api_down(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    hanging = tmp_path / "hang.py"
    hanging.write_text("import time; time.sleep(60)")
    monkeypatch.setattr(pdf_text, "WORKER", hanging)
    monkeypatch.setattr(pdf_text, "TIMEOUT_SECONDS", 1)
    with pytest.raises(ValueError, match="tempo limite"):
        _read(CORPUS["single-column"])

    crashing = tmp_path / "crash.py"
    crashing.write_text("import os, sys; sys.stderr.write('Ana'); os._exit(139)")
    monkeypatch.setattr(pdf_text, "WORKER", crashing)
    monkeypatch.setattr(pdf_text, "TIMEOUT_SECONDS", 30)
    with pytest.raises(ValueError) as refused:
        _read(CORPUS["single-column"])
    assert "Ana" not in str(refused.value)


def test_the_worker_ignores_code_planted_in_the_current_directory(tmp_path, monkeypatch) -> None:
    (tmp_path / "pypdfium2.py").write_text("raise SystemExit('planted')")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    assert _read(CORPUS["single-column"]).status == "accepted"
    assert sys.executable


def test_docx_with_a_broken_body_is_refused() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", "<not-closed")
    with pytest.raises(ValueError, match="DOCX inválido"):
        LocalDocumentIngestionPipeline().ingest("a.docx", buffer.getvalue())


def test_both_import_paths_read_the_same_text(tmp_path) -> None:
    source = CORPUS["columns-by-row"]
    profile = parse_resume_file("a.pdf", source.content)
    assert profile.raw_text == _text(_read(source))

    document, draft = ResumeIngestionService(tmp_path / "sotuhire.db").ingest(
        "a.pdf", source.content
    )
    assert [section.section_type for section in draft.sections] == [
        "contact",
        "skills",
        "languages",
        "experience",
        "education",
    ]
    entries = [entry for section in draft.sections for entry in section.entries]
    assert all(entry.source_refs and not entry.confirmed_by_user for entry in entries)
    json.dumps(document.model_dump(mode="json"))
