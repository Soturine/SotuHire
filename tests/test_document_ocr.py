"""Pages that are images: read on this computer when the optional OCR is there, declared when not."""

from __future__ import annotations

import io
import socket
import subprocess
import sys
from typing import Any

import pytest
from modules.parsers import ocr_worker, pdf_text
from modules.parsers.document_ingestion import LocalDocumentIngestionPipeline
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

WIDTH, HEIGHT = 595, 842
LINES = [
    "Ana Souza Fictícia",
    "Experiência",
    "Técnica de Enfermagem, Hospital Fictício, 03/2019 - 11/2023",
    "Administração de medicação em até 14 leitos",
    "Não atuei em centro cirúrgico",
    "Formação",
    "Curso Técnico em Enfermagem, conclusão em 2018",
]


def _pdf(draw) -> bytes:
    buffer = io.BytesIO()
    page = Canvas(buffer, pagesize=(WIDTH, HEIGHT), invariant=1)
    draw(page)
    page.save()
    return buffer.getvalue()


def _scan(draw) -> bytes:
    """The same page as a photograph of it: an image and no letters."""
    import pypdfium2

    image = pypdfium2.PdfDocument(_pdf(draw))[0].render(scale=2).to_pil().convert("RGB")
    return _pdf(lambda page: page.drawImage(ImageReader(image), 0, 0, WIDTH, HEIGHT))


def _resume(page: Canvas) -> None:
    page.setFont("Helvetica", 12)
    for index, line in enumerate(LINES):
        page.drawString(50, HEIGHT - 60 - 24 * index, line)


def test_two_columns_of_boxes_are_not_mixed() -> None:
    left = ["Habilidades", "Curativos", "Triagem", "Vacinas", "Escalas"]
    right = ["Experiência", "Hospital A", "Clínica B", "Posto C", "Asilo D"]
    found = [("Ana Souza Fictícia, enfermeira", (50.0, 790.0, 500.0, 802.0))]
    for row, pair in enumerate(zip(left, right, strict=True)):
        top = 760.0 - 20 * row
        found += [(pair[0], (50.0, top - 12, 130.0, top)), (pair[1], (250.0, top - 11, 400.0, top))]

    text, bands = ocr_worker.layout(found, WIDTH)

    assert text.split("\n")[1] == "Habilidades Experiência"
    assert bands == [
        {"full": "Ana Souza Fictícia, enfermeira"},
        {"left": "\n".join(left), "right": "\n".join(right)},
    ]


def test_a_reader_that_fails_leaves_the_page_declared_as_an_image(monkeypatch) -> None:
    run = subprocess.run

    def broken(command: list[str], **options: object):
        if str(pdf_text.OCR_WORKER) in command:
            raise subprocess.TimeoutExpired(command, 1)
        return run(command, **options)  # type: ignore[call-overload]

    monkeypatch.setattr(pdf_text, "can_read_images", lambda: True)
    monkeypatch.setattr(pdf_text.subprocess, "run", broken)
    result = LocalDocumentIngestionPipeline().ingest(
        "a.pdf", _pdf(lambda page: page.rect(20, 20, 80, 80, fill=1))
    )
    assert "page_is_image" in {item.code for item in result.readability.findings}
    assert result.status == "rejected"


def test_a_page_past_the_limit_of_the_ocr_is_not_told_to_turn_it_on(monkeypatch) -> None:
    monkeypatch.setattr(pdf_text, "can_read_images", lambda: True)
    monkeypatch.setattr(
        pdf_text, "_read_images", lambda *_: {1: {"text": "Ana Souza", "columns": []}}
    )

    def two_pages(page: Canvas) -> None:
        for _ in range(2):
            page.rect(20, 20, 80, 80, fill=1)
            page.showPage()

    found = LocalDocumentIngestionPipeline().ingest("a.pdf", _pdf(two_pages)).readability.findings
    messages = {item.code: (item.pages, item.message) for item in found}
    assert messages["page_is_image"][0] == [2]
    assert "--ocr" not in messages["page_is_image"][1]


@pytest.mark.skipif(not pdf_text.can_read_images(), reason="the optional extra `ocr` is not here")
@pytest.mark.parametrize(("scale", "angle", "blur"), [(0.45, 0, 0.5), (0.6, 3, 0.8)])
def test_a_scan_too_poor_to_read_says_that_text_is_missing(
    scale: float, angle: float, blur: float
) -> None:
    import pypdfium2
    from PIL import ImageFilter

    page: Any = pypdfium2.PdfDocument(_pdf(_resume))[0]  # its scale is declared as int
    image = page.render(scale=scale).to_pil().convert("RGB")
    image = image.rotate(angle, fillcolor="white").filter(ImageFilter.GaussianBlur(blur))
    scan = _pdf(lambda page: page.drawImage(ImageReader(image), 0, 0, WIDTH, HEIGHT))
    result = LocalDocumentIngestionPipeline().ingest("scan.pdf", scan)
    assert result.pages[0].text.split("\n") != LINES
    # Before: only "the letters may be wrong", with whole lines left out.
    # Read in part, or nothing at all: another computer draws the same letters a little differently.
    said = {(item.code, item.severity, *item.pages) for item in result.readability.findings}
    assert said & {("page_read_in_part", "problem", 1), ("page_is_image", "problem", 1)}
    assert not result.readability.complete


def test_the_worker_cannot_open_a_connection() -> None:
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        # In place of the reading, a library that calls home.
        code = f"""
import io, socket, sys
sys.path.insert(0, {str(pdf_text.OCR_WORKER.parent)!r})
import ocr_worker
ocr_worker.read = lambda *_: socket.create_connection(("127.0.0.1", {port}))
sys.argv, sys.stdin = ["worker", "1"], io.TextIOWrapper(io.BytesIO())
ocr_worker.main()
"""
        run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert "never leaves this computer" in run.stderr


@pytest.mark.skipif(not pdf_text.can_read_images(), reason="the optional extra `ocr` is not here")
def test_a_scanned_resume_is_read_and_marked_to_be_checked() -> None:
    result = LocalDocumentIngestionPipeline().ingest("scan.pdf", _scan(_resume))
    assert result.pages[0].text.split("\n") == LINES
    assert [(item.code, item.pages) for item in result.readability.findings] == [
        ("page_read_by_ocr", [1])
    ]
    assert result.status == "needs_review"
    assert [section.kind for section in result.sections] == ["header", "experiences", "education"]
