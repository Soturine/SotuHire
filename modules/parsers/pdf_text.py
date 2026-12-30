"""PDF text in human reading order, read by an isolated process (see ``pdf_worker.py``)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from modules.core.text_utils import normalize_text
from modules.parsers.readability import OmittedText, ReadabilityFinding
from modules.parsers.resume_parser import detected_sections

WORKER = Path(__file__).with_name("pdf_worker.py")
TIMEOUT_SECONDS = 45
_LIGATURES = str.maketrans(
    {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\ufb05": "st",
        "\ufb06": "st",
        "\u00ad": None,  # soft hyphen
        "\u200b": None,  # zero-width space
    }
)
_PAGE_NUMBER = re.compile(r"^(?:pagina|page|pag\.?|p\.?)?\s*\d{1,3}(?:\s*(?:de|of|/)\s*\d{1,3})?$")
_SPACED_WORD = re.compile(r"(?<!\S)(?:[^\W\d_] ){3,}[^\W\d_](?!\S)")
_ERRORS = {
    "encrypted": "PDF criptografado ou protegido por senha não é aceito.",
    "too_many_pages": "PDF excede o limite de {limit} páginas.",
    "invalid": "PDF inválido ou corrompido.",
}


class PdfText:
    def __init__(self) -> None:
        self.parser = ""
        self.pages: list[str] = []
        self.links: list[str] = []
        self.omitted: list[OmittedText] = []
        self.findings: list[ReadabilityFinding] = []


def read_pdf(content: bytes, *, max_pages: int, max_characters: int) -> PdfText:
    """Read a PDF, saying which pages could not be read; raises ``ValueError`` on a refused file."""
    raw = _run_worker(content, max_pages=max_pages, max_characters=max_characters)
    if "error" in raw:
        raise ValueError(_ERRORS[raw["error"]].format(limit=max_pages))
    result = PdfText()
    result.parser = raw["parser"]
    images: list[int] = []
    pictured: list[int] = []
    not_read: list[int] = []
    separated: list[int] = []
    unconfirmed: list[int] = []
    for page in raw["pages"]:
        number = page["number"]
        text, columns = _reading_order(page)
        text = _tidy(text)
        if page.get("error"):
            not_read.append(number)
        elif not text.strip() and page["drawn"]:
            images.append(number)
        elif page["image_share"] >= 0.3:
            pictured.append(number)
        if columns == "separated":
            separated.append(number)
        elif columns == "unconfirmed":
            unconfirmed.append(number)
        result.pages.append(text)
        result.links.extend(link for link in page["links"] if link not in result.links)
    _drop_repeated_lines(result)
    result.findings = _findings(
        images=images,
        pictured=pictured,
        not_read=not_read,
        separated=separated,
        unconfirmed=unconfirmed,
    )
    return result


def _run_worker(content: bytes, *, max_pages: int, max_characters: int) -> dict[str, Any]:
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        # -I: no PYTHONPATH, user site or current directory on the import path.
        completed = subprocess.run(
            [sys.executable, "-I", str(WORKER), str(max_pages), str(max_characters)],
            input=content,
            capture_output=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
            creationflags=flags,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("A leitura do PDF passou do tempo limite e foi interrompida.") from exc
    if completed.returncode != 0:
        # The worker's stderr may quote the document; it is not logged or returned.
        raise ValueError(_ERRORS["invalid"])
    return json.loads(completed.stdout)


def _reading_order(page: dict[str, Any]) -> tuple[str, str]:
    """Read two columns one after the other only when each has a resume heading of its own.

    The geometry of a sidebar resume and of "dates on the left, facts on the right" is the same;
    splitting the second would tear each date from its job.
    """
    bands = page["columns"]
    if not bands:
        return page["text"], ""
    left = "\n".join(band["left"] for band in bands if "left" in band)
    right = "\n".join(band["right"] for band in bands if "right" in band)
    if not (detected_sections(_tidy(left)) and detected_sections(_tidy(right))):
        return page["text"], "unconfirmed"
    parts = [
        band["full"] if "full" in band else f"{band['left']}\n{band['right']}" for band in bands
    ]
    # A page-wide line between two stretches of columns must not cut a column in half.
    if sum("left" in band for band in bands) > 1:
        full = [band["full"] for band in bands if "full" in band]
        parts = [*full, left, right]
    return "\n".join(parts), "separated"


def _tidy(text: str) -> str:
    text = text.translate(_LIGATURES)
    lines = (re.sub(r"[^\S\n]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(
        _SPACED_WORD.sub(lambda match: match[0].replace(" ", ""), line) for line in lines
    ).strip()


def _drop_repeated_lines(result: PdfText) -> None:
    """Drop page numbers and lines repeated at the edge of every page, recording each one."""
    if len(result.pages) < 2:
        return
    pages = [[line for line in page.split("\n") if line] for page in result.pages]
    filled = [lines for lines in pages if lines]
    edges = [{normalize_text(line) for line in (lines[0], lines[-1])} for lines in filled]
    repeated = set.intersection(*edges) if len(edges) > 1 else set()
    for index, lines in enumerate(pages):
        kept: list[str] = []
        for position, line in enumerate(lines):
            normalized = normalize_text(line)
            at_edge = position in {0, len(lines) - 1}
            if at_edge and _PAGE_NUMBER.match(normalized):
                reason = "page_number"
            elif at_edge and index > 0 and normalized in repeated:
                reason = "repeated_header_or_footer"
            else:
                kept.append(line)
                continue
            result.omitted.append(OmittedText(page=index + 1, text=line, reason=reason))
        result.pages[index] = "\n".join(kept)


def _findings(
    *,
    images: list[int],
    pictured: list[int],
    not_read: list[int],
    separated: list[int],
    unconfirmed: list[int],
) -> list[ReadabilityFinding]:
    findings: list[ReadabilityFinding] = []
    if images:
        findings.append(
            ReadabilityFinding(
                code="page_is_image",
                severity="problem",
                pages=images,
                message=f"{_pages(images)} sem texto: é imagem, digitalização ou letra convertida "
                "em desenho. OCR não é executado; exporte o arquivo a partir do editor de texto.",
            )
        )
    if not_read:
        findings.append(
            ReadabilityFinding(
                code="page_not_read",
                severity="problem",
                pages=not_read,
                message=f"{_pages(not_read)} não foi lida: falha ou limite de tempo e tamanho.",
            )
        )
    if pictured:
        findings.append(
            ReadabilityFinding(
                code="images",
                severity="info",
                pages=pictured,
                message=f"{_pages(pictured)} com imagem grande. O que estiver escrito dentro "
                "dela não foi lido.",
            )
        )
    if separated:
        findings.append(
            ReadabilityFinding(
                code="columns_read_separately",
                severity="attention",
                pages=separated,
                message=f"{_pages(separated)} em duas colunas. Aqui cada coluna foi lida por "
                "inteiro; outros leitores podem misturar as linhas.",
            )
        )
    if unconfirmed:
        findings.append(
            ReadabilityFinding(
                code="columns_unconfirmed",
                severity="info",
                pages=unconfirmed,
                message=f"{_pages(unconfirmed)} com texto lado a lado. Confira se a ordem de "
                "leitura ficou certa.",
            )
        )
    return findings


def _pages(numbers: list[int]) -> str:
    label = "Página" if len(numbers) == 1 else "Páginas"
    return f"{label} {', '.join(map(str, numbers))}"
