"""PDF: what is seen on the page is read as it was written, or the report says what is missing."""

from __future__ import annotations

import io
from collections.abc import Callable
from typing import Any

import pytest
from modules.parsers import pdf_text
from modules.parsers.document_ingestion import IngestedDocument, LocalDocumentIngestionPipeline
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import FreeText
from pypdf.generic import DictionaryObject, RectangleObject
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

WIDTH, HEIGHT = A4
BITMAP = b"P5\n2 2\n255\n\x80\x90\xa0\xb0"


def _pdf(draw: Callable[[Canvas], None]) -> bytes:
    output = io.BytesIO()
    page = Canvas(output, pagesize=A4, invariant=1)
    draw(page)
    page.save()
    return output.getvalue()


def _lines(page: Canvas, rows: list[str], *, x: float = 50, step: float = 18) -> None:
    page.setFont("Helvetica", 11)
    for index, row in enumerate(rows):
        page.drawString(x, HEIGHT - 60 - step * index, row)


def _read(content: bytes) -> IngestedDocument:
    return LocalDocumentIngestionPipeline().ingest("cv.pdf", content)


def _text(content: bytes) -> list[str]:
    return "\n".join(page.text for page in _read(content).pages).split("\n")


def _changed(content: bytes, change: Callable[[PdfWriter], None]) -> bytes:
    writer = PdfWriter(PdfReader(io.BytesIO(content)))
    change(writer)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_a_scan_with_a_typed_page_number_is_still_a_scan() -> None:
    def draw(page: Canvas) -> None:
        _lines(page, ["Ana Teste", "Experiência", "Enfermeira 2020 - 2023"])
        page.showPage()
        page.drawImage(ImageReader(io.BytesIO(BITMAP)), 0, 0, WIDTH, HEIGHT)
        page.drawString(250, 20, "Página 2 de 2")

    result = _read(_pdf(draw))
    # Before: "Lido por inteiro", with one page of the resume missing.
    assert [(one.code, one.pages) for one in result.readability.findings] == [
        ("page_is_image", [2])
    ]
    assert not result.readability.complete


def test_a_scan_saved_in_strips_with_a_typed_footer_is_still_a_scan(monkeypatch) -> None:
    """Scanners cut the page into strips, and phone apps write their name under it."""

    def draw(page: Canvas) -> None:
        for strip in range(8):
            bitmap = ImageReader(io.BytesIO(BITMAP))
            page.drawImage(bitmap, 0, HEIGHT / 8 * strip, WIDTH, HEIGHT / 8)
        page.drawString(200, 12, "Digitalizado com Aplicativo Fictício")

    monkeypatch.setattr(pdf_text, "can_read_images", lambda: False)
    result = _read(_pdf(draw))
    # Before: "accepted", with the footer as the whole resume and nothing said.
    assert [(one.code, one.pages) for one in result.readability.findings] == [
        ("page_is_image", [1])
    ]
    assert not result.readability.complete


def _without_letters(writer: PdfWriter) -> None:
    """Drop the table that says which letter each drawing of the font is."""
    for number in range(1, len(writer._objects) + 1):
        value = writer.get_object(number)
        if isinstance(value, DictionaryObject) and "/ToUnicode" in value:
            del value["/ToUnicode"]


def test_letters_the_font_does_not_name_are_declared() -> None:
    pdfmetrics.registerFont(TTFont("Vera", "Vera.ttf"))

    def draw(page: Canvas) -> None:
        page.setFont("Vera", 11)
        page.drawString(50, HEIGHT - 60, "Atuação em operação e gestão no Hospital Fictício")

    content = _pdf(draw)
    assert _read(content).readability.findings == []
    result = _read(_changed(content, _without_letters))
    assert "Atuação" not in result.pages[0].text
    # Before: "accepted", with "Atua\x04o em opera\x04o" and nothing said.
    assert [(one.code, one.pages) for one in result.readability.findings] == [
        ("replaced_characters", [1])
    ]


def test_a_bullet_the_font_does_not_name_is_not_a_missing_letter() -> None:
    pdfmetrics.registerFont(TTFont("Vera", "Vera.ttf"))

    def draw(page: Canvas) -> None:
        for line in range(3):
            page.setFont("Vera", 11)
            page.drawString(50, HEIGHT - 60 - 18 * line, "•")
            page.setFont("Helvetica", 11)
            page.drawString(65, HEIGHT - 60 - 18 * line, f"Atendimento no setor {line}")

    assert _read(_changed(_pdf(draw), _without_letters)).readability.findings == []


def test_a_page_with_a_picture_and_its_own_text_is_read() -> None:
    def draw(page: Canvas) -> None:
        page.drawImage(ImageReader(io.BytesIO(BITMAP)), 0, 0, WIDTH, HEIGHT)
        _lines(page, ["Ana Teste", "Experiência", "Enfermeira na UTI adulto do Hospital Alfa"] * 2)

    result = _read(_pdf(draw))
    assert [one.code for one in result.readability.findings] == ["images"]
    assert result.readability.complete


def test_what_was_typed_in_a_form_follows_its_label() -> None:
    def draw(page: Canvas) -> None:
        _lines(page, ["Nome:", "Cargo:", "Senha:", "Fim"])
        for index, value in enumerate(["Ana Teste", "Enfermeira", "segredo"]):
            page.acroForm.textfield(
                name=f"field{index}",
                value=value,
                x=150,
                y=int(HEIGHT) - 65 - 18 * index,
                width=200,
                height=16,
                fieldFlags="password" if value == "segredo" else "",
            )

    # Before: the labels alone, and nothing said about the answers.
    assert _text(_pdf(draw)) == ["Nome: Ana Teste", "Cargo: Enfermeira", "Senha:", "Fim"]


def test_a_ticked_box_is_told_from_an_empty_one() -> None:
    def draw(page: Canvas) -> None:
        for index, (name, ticked) in enumerate([("NR-35", True), ("NR-10", False)]):
            page.drawString(100, HEIGHT - 60 - 30 * index, f"{name} com certificado em mãos")
            page.acroForm.checkbox(
                name=name, checked=ticked, x=72, y=int(HEIGHT) - 62 - 30 * index, size=14
            )

    # Before: "NR-35" and "NR-10", as if both were ticked.
    assert _text(_pdf(draw)) == [
        "[x] NR-35 com certificado em mãos",
        "[ ] NR-10 com certificado em mãos",
    ]


def test_text_typed_over_the_page_is_read_where_it_is_seen() -> None:
    page = _pdf(lambda c: _lines(c, ["Ana Teste", "Experiência"], step=100))
    place = (50, HEIGHT - 120, 400, HEIGHT - 90)

    def note(writer: PdfWriter) -> None:
        writer.add_annotation(0, FreeText(text="COREN-SP 123456", rect=place))

    assert _text(_changed(page, note)) == ["Ana Teste", "COREN-SP 123456", "Experiência"]


def test_columns_are_read_whole_when_the_page_does_not_start_at_zero() -> None:
    left = ["Contato", "ana@example.com", "Recife, PE", "Idiomas", "Inglês avançado", "Espanhol"]
    right = [
        "Experiência",
        "Empresa Aurora, de 2021 a 2024, Recife",
        "Conduziu auditorias internas mensais em oito unidades",
        "Treinou doze pessoas da operação de campo e do escritório",
        "Empresa Boreal, de 2018 a 2021, em Caruaru",
        "Implantou controle de documentos e reduziu perdas em 30%",
    ]

    def draw(page: Canvas) -> None:
        page.translate(100, 0)
        _lines(page, left)
        _lines(page, right, x=240)

    def move(writer: PdfWriter) -> None:
        box = RectangleObject((100, 0, 100 + WIDTH, HEIGHT))
        writer.pages[0].mediabox = box
        writer.pages[0].cropbox = box

    # Before: the end of every line of the right column was cut.
    assert _text(_changed(_pdf(draw), move)) == [*left, *right]


FACT = (
    "Reduzi o tempo médio de espera no pronto atendimento adulto de noventa para quarenta minutos "
    "entre janeiro de 2022 e dezembro de 2022, com nova triagem"
)


def _paragraph(page: Canvas, text: str, top: float, width: float, **style: Any) -> None:
    kind = ParagraphStyle("body", None, fontName="Helvetica", fontSize=11, leading=14, **style)
    block = Paragraph(text, kind, bulletText="•" if style else None)
    _, height = block.wrap(width, HEIGHT)
    block.drawOn(page, 50, top - height)


@pytest.mark.parametrize("style", [{"leftIndent": 11, "bulletIndent": 1}, {}])
def test_a_fact_that_did_not_fit_the_line_is_one_line(style: dict[str, int]) -> None:
    def draw(page: Canvas) -> None:
        _lines(page, ["Ana Teste", "Experiência", "Enfermeira — Alfa | 01/2020 - 02/2024"])
        _paragraph(page, FACT, HEIGHT - 110, 480, **style)
        _paragraph(page, "Treinei quarenta pessoas", HEIGHT - 180, 480, **style)

    mark = "• " if style else ""
    result = _read(_pdf(draw))
    # Before: "janeiro de 2022 e dezembro de 2022" opened a job of its own.
    assert result.sections[-1].entries[0].content.split("\n") == [
        "Enfermeira — Alfa | 01/2020 - 02/2024",
        f"{mark}{FACT}",
        f"{mark}Treinei quarenta pessoas",
    ]
    assert len(result.sections[-1].entries) == 1


def test_a_wrapped_fact_in_a_column_is_one_line() -> None:
    def draw(page: Canvas) -> None:
        _lines(page, ["Contato", "ana@example.com", "Recife, PE", "Idiomas", "Inglês", "Espanhol"])
        rows = ["Experiência", "Aurora, 2021 - 2024", "Auditoria", "Boreal, 2018 - 2021", "Escala"]
        _lines(page, rows, x=240)
        page.translate(190, 0)
        _paragraph(page, FACT, HEIGHT - 150, 300, leftIndent=11, bulletIndent=1)

    assert f"• {FACT}" in _text(_pdf(draw))


def test_separate_lines_are_not_joined() -> None:
    rows = [
        "Atendimento a pacientes da UTI adulto do Hospital Alfa",
        "Treinamento de equipes no protocolo de sepse",
        "ana.teste@example.com | (11) 98888-7777 | Recife, PE",
        "linkedin.com/in/ana-teste | github.com/ana-teste | Brasil",
        "Excel",
        "noções de estatística",
    ]
    assert _text(_pdf(lambda page: _lines(page, rows, step=14))) == rows


def test_a_hyphen_at_the_end_of_a_line_is_kept_unless_the_document_shows_the_word_whole() -> None:
    rows = ["• Coordenação do atendi-", "mento e do pronto-", "socorro", "Atendimento domiciliar"]
    assert _text(_pdf(lambda page: _lines(page, rows))) == [
        "• Coordenação do atendimento e do pronto-socorro",
        "Atendimento domiciliar",
    ]


def test_the_same_duty_at_the_foot_of_two_pages_is_not_a_footer() -> None:
    def draw(page: Canvas) -> None:
        _lines(page, ["Ana Teste", "Experiência", "Enfermeira - Alfa, 2021", "Atendimento"])
        page.showPage()
        _lines(page, ["Recepcionista - Beta, 2018", "Atendimento"])

    result = _read(_pdf(draw))
    assert result.readability.omitted == []
    assert "\n".join(page.text for page in result.pages).count("Atendimento") == 2


def test_a_header_with_a_page_counter_is_a_repeated_header() -> None:
    def draw(page: Canvas) -> None:
        for number in (1, 2, 3):
            _lines(page, [f"Ana Teste - Currículo - Página {number} de 3", f"Fato {number}"])
            page.showPage()

    result = _read(_pdf(draw))
    assert [page.text for page in result.pages] == [
        "Ana Teste - Currículo - Página 1 de 3\nFato 1",
        "Fato 2",
        "Fato 3",
    ]
    assert [one.reason for one in result.readability.omitted] == ["repeated_header_or_footer"] * 2


def test_only_a_line_of_spaced_letters_is_a_spaced_word() -> None:
    rows = ["M A R I A  S I L V A", "E X P E R I Ê N C I A", "CNH A B C D"]
    assert _text(_pdf(lambda page: _lines(page, rows))) == [
        "MARIA SILVA",
        "EXPERIÊNCIA",
        "CNH A B C D",
    ]
