"""Synthetic resumes with the text and reading order a person would report (fictional data only).

Each PDF reproduces one layout that breaks naive extraction. ``gold`` is the visible text in
reading order; ``unreadable`` lists pages whose content is only an image.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

import reportlab
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

WIDTH, HEIGHT = A4
_FONT = "Vera"


@dataclass(frozen=True)
class CorpusDocument:
    name: str
    content: bytes
    gold: tuple[str, ...]
    unreadable: tuple[int, ...] = field(default=())


PROFILE = [
    "Ana Fictícia Conceição",
    "Analista de Qualidade",
    "ana.ficticia@example.com",
    "Resumo",
    "Atuação em processos, indicadores e auditoria interna.",
    "Experiência",
    "Empresa Aurora, de 2021 a 2024",
    "Reduziu retrabalho com checklists revisados.",
    "Formação",
    "Engenharia de Produção, Universidade Exemplo",
]
LEFT = [
    "Contato",
    "ana.ficticia@example.com",
    "Recife, PE",
    "Competências",
    "Indicadores",
    "Auditoria",
    "Power BI",
    "Idiomas",
    "Inglês avançado",
]
RIGHT = [
    "Experiência",
    "Empresa Aurora, de 2021 a 2024",
    "Conduziu auditorias internas mensais",
    "e treinou doze pessoas da operação.",
    "Empresa Boreal, de 2018 a 2021",
    "Implantou controle de documentos.",
    "Formação",
    "Engenharia de Produção",
    "Universidade Exemplo, 2017",
]


def _font() -> str:
    if _FONT not in pdfmetrics.getRegisteredFontNames():
        vera = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
        pdfmetrics.registerFont(TTFont(_FONT, str(vera)))
    return _FONT


def _pdf(draw, *, font: str = "Helvetica") -> bytes:
    output = io.BytesIO()
    page = canvas.Canvas(output, pagesize=A4, invariant=1)
    page.setFont(font, 11)
    draw(page)
    page.save()
    return output.getvalue()


def _lines(page: canvas.Canvas, x: float, lines: list[str], top: float = HEIGHT - 72) -> None:
    for index, line in enumerate(lines):
        page.drawString(x, top - 18 * index, line)


def _image(page: canvas.Canvas) -> None:
    from reportlab.lib.utils import ImageReader

    # A 2x2 grey bitmap stretched over the page, as a scanner output would be.
    bitmap = b"P5\n2 2\n255\n\x80\x90\xa0\xb0"
    page.drawImage(ImageReader(io.BytesIO(bitmap)), 40, 40, WIDTH - 80, HEIGHT - 80)


def _two_columns_by_row(page: canvas.Canvas) -> None:
    for index, (left, right) in enumerate(zip(LEFT, RIGHT, strict=True)):
        page.drawString(50, HEIGHT - 72 - 18 * index, left)
        page.drawString(240, HEIGHT - 72 - 18 * index, right)


def _headed_two_columns(page: canvas.Canvas) -> None:
    page.drawString(50, HEIGHT - 40, "Ana Fictícia Conceição, Analista de Qualidade em operações")
    _two_columns_by_row(page)


def _repeated_header(page: canvas.Canvas) -> None:
    for number in range(1, 4):
        page.setFont("Helvetica", 11)
        page.drawString(50, HEIGHT - 30, "Ana Fictícia Conceição, currículo")
        _lines(page, 50, [f"Projeto {number}", f"Entregou a etapa {number} no prazo."])
        page.drawString(50, 30, f"Página {number} de 3")
        page.showPage()


def _table(page: canvas.Canvas) -> None:
    rows = [
        ("Período", "Cargo", "Empresa"),
        ("2021", "Analista", "Aurora"),
        ("2018", "Júnior", "Boreal"),
    ]
    for index, row in enumerate(rows):
        for x, cell in zip((50, 150, 300), row, strict=True):
            page.drawString(x, HEIGHT - 72 - 20 * index, cell)


def _mixed(page: canvas.Canvas) -> None:
    _lines(page, 50, PROFILE)
    page.showPage()
    _image(page)


def pdf_corpus() -> list[CorpusDocument]:
    font = _font()
    return [
        CorpusDocument("single-column", _pdf(lambda p: _lines(p, 50, PROFILE)), tuple(PROFILE)),
        CorpusDocument(
            "embedded-font", _pdf(lambda p: _lines(p, 50, PROFILE), font=font), tuple(PROFILE)
        ),
        CorpusDocument(
            "ligatures",
            _pdf(lambda p: _lines(p, 50, ["Certi\ufb01cação em \ufb02uxos"]), font=font),
            ("Certificação em fluxos",),
        ),
        CorpusDocument("columns-by-row", _pdf(_two_columns_by_row), (*LEFT, *RIGHT)),
        CorpusDocument(
            "columns-by-column",
            _pdf(lambda p: (_lines(p, 50, LEFT), _lines(p, 240, RIGHT))),
            (*LEFT, *RIGHT),
        ),
        CorpusDocument(
            "headed-columns",
            _pdf(_headed_two_columns),
            ("Ana Fictícia Conceição, Analista de Qualidade em operações", *LEFT, *RIGHT),
        ),
        CorpusDocument(
            "sidebar-drawn-last",
            _pdf(lambda p: (_lines(p, 240, RIGHT), _lines(p, 50, LEFT))),
            (*LEFT, *RIGHT),
        ),
        CorpusDocument(
            "repeated-header",
            _pdf(_repeated_header),
            tuple(
                line
                for number in (1, 2, 3)
                for line in (
                    "Ana Fictícia Conceição, currículo",
                    f"Projeto {number}",
                    f"Entregou a etapa {number} no prazo.",
                    f"Página {number} de 3",
                )
            ),
        ),
        CorpusDocument(
            "table",
            _pdf(_table),
            ("Período Cargo Empresa", "2021 Analista Aurora", "2018 Júnior Boreal"),
        ),
        CorpusDocument("text-and-scan", _pdf(_mixed), tuple(PROFILE), unreadable=(2,)),
        CorpusDocument("scan-only", _pdf(_image), (), unreadable=(1,)),
    ]


def recall(gold: tuple[str, ...], text: str) -> float:
    """Share of the visible words that were extracted."""
    expected = " ".join(gold).split()
    found = text.split()
    hits = 0
    for word in expected:
        if word in found:
            found.remove(word)
            hits += 1
    return hits / len(expected) if expected else 1.0


def order(gold: tuple[str, ...], text: str) -> float:
    """Share of adjacent visible words that stay adjacent: 1.0 is the human reading order."""
    expected = " ".join(gold).split()
    pairs = list(zip(expected, expected[1:], strict=False))
    words = text.split()
    found = set(zip(words, words[1:], strict=False))
    return sum(pair in found for pair in pairs) / len(pairs) if pairs else 1.0
