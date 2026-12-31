"""DOCX, HTML and plain text: what a person sees is read, and what they do not see is listed."""

from __future__ import annotations

import io
import subprocess
import sys
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml.parser import parse_xml
from modules.parsers.document_ingestion import IngestedDocument, LocalDocumentIngestionPipeline

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _read(name: str, content: bytes) -> IngestedDocument:
    return LocalDocumentIngestionPipeline().ingest(name, content)


def _lines(document: IngestedDocument) -> list[str]:
    return document.pages[0].text.split("\n")


def _docx(build: Callable[[Any], None]) -> IngestedDocument:
    document = Document()
    build(document)
    output = io.BytesIO()
    document.save(output)
    return _read("cv.docx", output.getvalue())


def _codes(document: IngestedDocument) -> list[str]:
    return [finding.code for finding in document.readability.findings]


def _cells(document: Any, *rows: list[str]) -> None:
    table = document.add_table(rows=len(rows), cols=len(rows[0]))
    for row, texts in zip(table.rows, rows, strict=True):
        for cell, text in zip(row.cells, texts, strict=True):
            first, *rest = text.split("\n")
            cell.text = first
            for line in rest:
                cell.add_paragraph(line)


def test_a_table_that_frames_the_page_is_read_cell_by_cell() -> None:
    side = "Contato\nana@example.com\nIdiomas\nInglês avançado"
    main = "Experiência\nEnfermeira — Alfa | 2021 - 2024\nEscala da UTI\nFormação\nEnfermagem, USP"
    result = _docx(lambda document: _cells(document, [side, main]))
    # Before: the whole resume was one line.
    assert _lines(result) == [*side.split("\n"), *main.split("\n")]
    assert [section.kind for section in result.sections] == [
        "contact",
        "languages",
        "experiences",
        "education",
    ]


def test_rows_of_data_stay_in_one_line_and_what_was_done_goes_below() -> None:
    def build(document: Any) -> None:
        document.add_paragraph("Experiência")
        _cells(
            document,
            ["2021 a 2024", "Enfermeira na Alfa\nEscala da UTI\nTreinamento"],
            ["2018 a 2020", "Recepcionista na Beta"],
        )

    result = _docx(build)
    assert _lines(result) == [
        "Experiência",
        "2021 a 2024 | Enfermeira na Alfa",
        "Escala da UTI",
        "Treinamento",
        "2018 a 2020 | Recepcionista na Beta",
    ]
    assert len(result.sections[0].entries) == 2


def test_hidden_and_moved_text_is_not_read_but_the_hidden_one_is_listed() -> None:
    def build(document: Any) -> None:
        paragraph = document.add_paragraph("Enfermeira")
        paragraph.add_run(" (pretensão 9000)").font.hidden = True
        shown = document.add_paragraph("Escala").add_run(" da UTI")
        shown.font.hidden = False
        for tag, identifier in (("moveFrom", 1), ("moveTo", 2)):
            document.add_paragraph()._p.append(
                parse_xml(
                    f'<w:{tag} {W} w:id="{identifier}" w:author="a"><w:r><w:t>Treinei 40 pessoas'
                    f"</w:t></w:r></w:{tag}>"
                )
            )

    result = _docx(build)
    # Before: the hidden sentence went to the resume and to the exported file.
    assert _lines(result) == ["Enfermeira", "Escala da UTI", "Treinei 40 pessoas"]
    assert [(one.text, one.reason) for one in result.readability.omitted] == [
        ("(pretensão 9000)", "hidden_text")
    ]


def test_a_header_reads_its_tabs_and_links_and_turned_off_versions_are_listed() -> None:
    def build(document: Any) -> None:
        document.add_paragraph("Experiência")
        section = document.sections[0]
        paragraph = section.header.paragraphs[0]
        paragraph.add_run("Ana Teste")
        paragraph._p.append(
            parse_xml(
                f'<w:r {W}><w:ptab w:relativeTo="margin" w:alignment="right" w:leader="none"/></w:r>'
            )
        )
        paragraph.add_run("ana@example.com ")
        link = section.header.part.relate_to(
            "https://linkedin.com/in/ana-teste", RELATIONSHIP_TYPE.HYPERLINK, is_external=True
        )
        paragraph._p.append(
            parse_xml(
                f'<w:hyperlink {W} xmlns:r="{R}" r:id="{link}"><w:r><w:t>LinkedIn</w:t></w:r>'
                "</w:hyperlink>"
            )
        )
        section.first_page_header.paragraphs[0].text = "Ana Antiga"
        section.different_first_page_header_footer = False

    result = _docx(build)
    # Before: "Ana Testeana@example.com" and no link.
    assert _lines(result) == ["Ana Teste ana@example.com LinkedIn", "Experiência"]
    assert result.readability.links == ["https://linkedin.com/in/ana-teste"]
    assert [one.text for one in result.readability.omitted] == ["Ana Antiga"]


def test_endnotes_are_read_like_footnotes() -> None:
    document = Document()
    document.add_paragraph("Publicações")
    plain = io.BytesIO()
    document.save(plain)
    changes = {
        "[Content_Types].xml": (
            b"</Types>",
            b'<Override PartName="/word/endnotes.xml" ContentType="application/vnd.openxmlformats-'
            b'officedocument.wordprocessingml.endnotes+xml"/></Types>',
        ),
        "word/_rels/document.xml.rels": (
            b"</Relationships>",
            f'<Relationship Id="rId99" Type="{R}/endnotes" Target="endnotes.xml"/>'
            "</Relationships>".encode(),
        ),
    }
    output = io.BytesIO()
    with zipfile.ZipFile(plain) as source, zipfile.ZipFile(output, "w") as target:
        for item in source.infolist():
            target.writestr(
                item.filename, source.read(item).replace(*changes.get(item.filename, (b"", b"")))
            )
        target.writestr(
            "word/endnotes.xml",
            f'<w:endnotes {W}><w:endnote w:id="1"><w:p><w:r><w:t>Revista Exemplo, 2022</w:t></w:r>'
            "</w:p></w:endnote></w:endnotes>",
        )
    assert _lines(_read("cv.docx", output.getvalue())) == ["Publicações", "Revista Exemplo, 2022"]


def _html(body: str) -> IngestedDocument:
    return _read("cv.html", f"<html><body>{body}</body></html>".encode())


def test_html_lines_end_where_the_browser_ends_them() -> None:
    result = _html(
        "<h1>Ana Teste</h1><h2>Experiência</h2><p>Enfermeira — Alfa | 2021 - 2024</p>\n"
        "<ul><li><p>Coordenei <b>projetos</b> e ensinei\n  <i>idiomas</i> à equipe</p></li>"
        "<li>Escala<br>noturna</li></ul><p><b>D</b>esenvolvedora R&amp;D</p>"
        "<pre>linha um\nlinha dois</pre>fim & cabo"
    )
    # Before: "projetos" and "idiomas" were lines of their own, and opened sections.
    assert _lines(result) == [
        "Ana Teste",
        "Experiência",
        "Enfermeira — Alfa | 2021 - 2024",
        "• Coordenei projetos e ensinei idiomas à equipe",
        "• Escala",
        "noturna",
        "Desenvolvedora R&D",
        "linha um",
        "linha dois",
        "fim & cabo",
    ]
    assert [section.kind for section in result.sections] == ["header", "experiences"]


def test_html_links_are_reported() -> None:
    result = _html(
        "<a href='https://linkedin.com/in/ana-teste'>LinkedIn</a> "
        "<a href='mailto:ana@example.com'>ana@example.com</a> <a href='#fim'>fim</a>"
    )
    assert result.readability.links == [
        "https://linkedin.com/in/ana-teste",
        "mailto:ana@example.com",
    ]
    assert _codes(result) == ["hidden_links"]


def test_html_after_an_active_element_is_read_or_declared_missing() -> None:
    after = "<h2>Experiência</h2><p>Enfermeira</p>"
    for closed in ("<embed src='a.svg'>", "<object><p>x</object>", "<script>1<2</script>"):
        result = _html(f"<p>Ana</p>{closed}{after}")
        assert _lines(result) == ["Ana", "Experiência", "Enfermeira"], closed
        assert _codes(result) == ["active_content"]
    for unclosed in ("<iframe src='a'>", "<script>x"):
        result = _html(f"<p>Ana</p>{unclosed}{after}")
        # Before: "Lido", with everything after it gone.
        assert _codes(result) == ["page_not_read", "active_content"], unclosed
        assert not result.readability.complete
    # Newer Python releases read what follows an open iframe as its content, as browsers do.
    result = _html(f"<p>Ana</p><object><iframe></object>{after}")
    assert "page_not_read" in _codes(result) or "Enfermeira" in _lines(result)


def test_text_in_another_alphabet_saved_without_utf8_is_declared() -> None:
    result = _read("cv.txt", "Иван Петров, инженер".encode("cp1251"))
    assert _codes(result) == ["replaced_characters"]
    assert _codes(_read("cv.txt", "Иван Петров, инженер".encode())) == []
    assert _codes(_read("cv.txt", "Formação técnica, inglês".encode("cp1252"))) == []


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-sig"])
def test_text_saved_by_notepad_is_read(encoding: str) -> None:
    result = _read("cv.txt", "Ana Conceição\r\nIdiomas\r\nInglês".encode(encoding))
    assert _lines(result) == ["Ana Conceição", "Idiomas", "Inglês"]
    assert result.status == "accepted"


READ = """
import sys
from modules.application_lab.kit_texts import text_language
from modules.parsers import pdf_text
from modules.parsers.document_ingestion import LocalDocumentIngestionPipeline as Pipeline
from modules.parsers.resume_parser import parse_resume_text

run = sys.argv[1] * 20_000
text = f"Ana{run}x\\nExperiencia{run}\\nEnfermeira{run}2020 - 2021\\n{run}\\n{run}x\\nIdiomas{run}:x"
parse_resume_text(text)
Pipeline().ingest("a.txt", text.encode())
Pipeline().ingest("a.html", f"<html><body>{run}<p>{text}</p><{run}></body>".encode())
page = {"text": f"{text}\\x02{run}", "columns": []}
pdf_text._mend_words(page, set())
pdf_text._tidy(page["text"])
result = pdf_text.PdfText()
result.pages = [f"{run}x\\na\\n{run}", f"{run}x\\nb\\nx{run}"]
pdf_text._drop_repeated_lines(result)
"""


@pytest.mark.parametrize("character", [" ", "\t", "\u00a0", "-", "|", "a", "a ", "1", "<", "&"])
def test_long_runs_of_one_character_do_not_stop_the_reading(character: str) -> None:
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", READ, character],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr


def test_what_word_draws_outside_the_text_is_read_or_told() -> None:
    vml = 'xmlns:v="urn:schemas-microsoft-com:vml"'
    diagram = "http://schemas.openxmlformats.org/drawingml/2006/diagram"
    drawing = "http://schemas.openxmlformats.org/drawingml/2006/main"

    def build(document: Any) -> None:
        document.add_paragraph("Experiência")
        body = document.element.body
        for inside in ('<v:textpath string="Técnica de Enfermagem"/>', "<v:imagedata/>"):
            body.insert(
                -1,
                parse_xml(
                    f"<w:p {W} {vml}><w:r><w:pict><v:shape>{inside}</v:shape></w:pict></w:r></w:p>"
                ),
            )
        body.insert(-1, parse_xml(f"<w:altChunk {W}/>"))
        part = Part(
            PackURI("/word/diagrams/data1.xml"),
            "application/vnd.openxmlformats-officedocument.drawingml.diagramData+xml",
            (
                f'<d:dataModel xmlns:d="{diagram}" xmlns:a="{drawing}"><d:ptLst><d:pt><d:t><a:p>'
                "<a:r><a:t>Excel avançado</a:t></a:r></a:p></d:t></d:pt></d:ptLst></d:dataModel>"
            ).encode(),
            document.part.package,
        )
        document.part.relate_to(
            part, f"{RELATIONSHIP_TYPE.HYPERLINK.rpartition('/')[0]}/diagramData"
        )

    result = _docx(build)
    # Before: "accepted", with none of it in the text and nothing said.
    assert _lines(result) == ["Experiência", "Técnica de Enfermagem", "Excel avançado"]
    assert {one.code for one in result.readability.findings} == {
        "diagram",
        "embedded_document",
        "images",
    }
    assert not result.readability.complete


def test_what_a_chart_says_is_read() -> None:
    chart = "http://schemas.openxmlformats.org/drawingml/2006/chart"
    drawing = "http://schemas.openxmlformats.org/drawingml/2006/main"
    names = "".join(
        f'<c:pt idx="{index}"><c:v>{name}</c:v></c:pt>'
        for index, name in enumerate(["Soldagem", "Torneamento"])
    )

    def build(document: Any) -> None:
        document.add_paragraph("Competências")
        part = Part(
            PackURI("/word/charts/chart1.xml"),
            "application/vnd.openxmlformats-officedocument.drawingml.chart+xml",
            (
                f'<c:chartSpace xmlns:c="{chart}" xmlns:a="{drawing}"><c:chart><c:title><c:tx>'
                "<c:rich><a:p><a:r><a:t>Domínio </a:t></a:r><a:r><a:t>por área</a:t></a:r></a:p>"
                "</c:rich></c:tx></c:title><c:plotArea><c:barChart><c:ser><c:tx><c:strRef>"
                '<c:strCache><c:pt idx="0"><c:v>Nível</c:v></c:pt></c:strCache></c:strRef></c:tx>'
                f"<c:cat><c:strRef><c:strCache>{names}</c:strCache></c:strRef></c:cat></c:ser>"
                f"<c:ser><c:cat><c:strRef><c:strCache>{names}</c:strCache></c:strRef></c:cat>"
                "</c:ser></c:barChart></c:plotArea></c:chart></c:chartSpace>"
            ).encode(),
            document.part.package,
        )
        document.part.relate_to(part, f"{R}/chart")

    result = _docx(build)
    # Before: "accepted", without the skills and with nothing said.
    assert _lines(result) == [
        "Competências",
        "Domínio por área",
        "Nível",
        "Soldagem",
        "Torneamento",
    ]
    assert _codes(result) == ["diagram"]


def test_a_docx_with_a_password_is_refused_for_that_reason() -> None:
    with pytest.raises(ValueError, match="senha"):
        _read("cv.docx", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 512)
