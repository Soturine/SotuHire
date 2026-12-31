"""PDF text in human reading order, read by an isolated process (see ``pdf_worker.py``)."""

from __future__ import annotations

import importlib.util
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
OCR_WORKER = Path(__file__).with_name("ocr_worker.py")
OCR_TIMEOUT_SECONDS = 90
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
_PAGE_COUNTER = re.compile(
    r"(?:\b(?:pagina|page|pag|p)\b\.?\s*\d{1,3}(?:\s*(?:de|of|/)\s*\d{1,3})?"
    r"|\b\d{1,3}\s*(?:de|of|/)\s*\d{1,3})$"
)
_SPACED_LETTERS = re.compile(r"[^\W\d_](?: {1,3}[^\W\d_]){3,}")
_BROKEN_WORD = re.compile(r"(?<![^\W\d_])([^\W\d_]+)\x02([^\W\d_]+)")
_FEW_WORDS = 15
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
    recognized = _read_images(content, [p["number"] for p in raw["pages"] if _is_image(p)])
    for page in raw["pages"]:
        page.update(recognized.get(page["number"], {}))
    images: list[int] = []
    pictured: list[int] = []
    not_read: list[int] = []
    separated: list[int] = []
    unconfirmed: list[int] = []
    unnamed: list[int] = []
    words = {
        word
        for page in raw["pages"]
        for word in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", page["text"].casefold())
    }
    for page in raw["pages"]:
        number = page["number"]
        _mend_words(page, words)
        text, columns = _reading_order(page)
        text = _tidy(text)
        if page.get("error"):
            not_read.append(number)
        if columns == "separated":
            separated.append(number)
        elif columns == "unconfirmed":
            unconfirmed.append(number)
        result.pages.append(text)
        result.links.extend(link for link in page["links"] if link not in result.links)
    _drop_repeated_lines(result)
    for page, text in zip(raw["pages"], result.pages, strict=True):
        if page.get("error"):
            continue
        if page["number"] in recognized:
            continue
        if _is_image(page, text):
            images.append(page["number"])
        elif page["image_share"] >= 0.3:
            pictured.append(page["number"])
        if page["unnamed_letters"]:
            unnamed.append(page["number"])
    result.findings = _findings(
        images=images,
        recognized=sorted(recognized),
        # A page of paper has more than a few words; the other lines were not even noticed.
        in_part=sorted(
            number
            for number, page in recognized.items()
            if page.get("in_part") or len(page["text"].split()) < _FEW_WORDS
        ),
        unnamed=unnamed,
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


def _is_image(page: dict[str, Any], text: str | None = None) -> bool:
    """A scan with the page number typed over it is still a scan."""
    if page.get("error"):
        return False
    text = str(page["text"]).strip() if text is None else text
    few = page["image_share"] >= 0.5 and len(text.split()) < _FEW_WORDS
    return (page["drawn"] and not text) or few


def can_read_images() -> bool:
    return bool(importlib.util.find_spec("rapidocr") and importlib.util.find_spec("onnxruntime"))


def _read_images(content: bytes, numbers: list[int]) -> dict[int, dict[str, Any]]:
    """What the optional OCR recognized, by page; nothing when it is absent, fails or is late."""
    if not numbers or not can_read_images():
        return {}
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        completed = subprocess.run(
            [sys.executable, "-I", str(OCR_WORKER), ",".join(map(str, numbers))],
            input=content,
            capture_output=True,
            timeout=OCR_TIMEOUT_SECONDS,
            check=True,
            creationflags=flags,
        )
        return {page["number"]: page for page in json.loads(completed.stdout)["pages"]}
    except (subprocess.SubprocessError, ValueError):
        return {}  # the page is reported as an image, as without OCR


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


def _mend_words(page: dict[str, Any], words: set[str]) -> None:
    """Decide whether the hyphen at the end of a line belongs to the word.

    "atendi-mento" loses it when the document writes "atendimento" elsewhere. With nothing to go
    by it stays: "pronto-socorro" also breaks there.
    """

    def mend(match: re.Match[str]) -> str:
        whole = match[1] + match[2]
        return whole if whole.casefold() in words else f"{match[1]}-{match[2]}"

    def text(value: str) -> str:
        return _BROKEN_WORD.sub(mend, value).replace("\x02", "-")

    page["text"] = text(page["text"])
    page["columns"] = [
        {side: text(value) for side, value in band.items()} for band in page["columns"]
    ]


def _tidy(text: str) -> str:
    return "\n".join(map(_tidy_line, text.translate(_LIGATURES).split("\n"))).strip()


def _tidy_line(line: str) -> str:
    line = line.strip()
    if _SPACED_LETTERS.fullmatch(line):  # "E X P E R I Ê N C I A": words two spaces apart
        return " ".join(word.replace(" ", "") for word in re.split(r" {2,}", line))
    return re.sub(r"\s+", " ", line)


def _drop_repeated_lines(result: PdfText) -> None:
    """Drop page numbers and lines repeated at the edge of every page, recording each one."""
    if len(result.pages) < 2:
        return
    pages = [[line for line in page.split("\n") if line] for page in result.pages]
    filled = [lines for lines in pages if lines]
    edges = [{_without_counter(line) for line in (lines[0], lines[-1])} for lines in filled]
    repeated = set.intersection(*edges) if len(edges) > 1 else set()
    if len(filled) == 2:
        # Two pages may end with the same duty by chance; a header opens both of them.
        opening = {_without_counter(lines[0]) for lines in filled}
        repeated = {
            (line, counted) for line, counted in repeated if counted or opening == {(line, counted)}
        }
    for index, lines in enumerate(pages):
        kept: list[str] = []
        for position, line in enumerate(lines):
            normalized = normalize_text(line)
            at_edge = position in {0, len(lines) - 1}
            if at_edge and _PAGE_NUMBER.match(normalized):
                reason = "page_number"
            elif at_edge and index > 0 and _without_counter(line) in repeated:
                reason = "repeated_header_or_footer"
            else:
                kept.append(line)
                continue
            result.omitted.append(OmittedText(page=index + 1, text=line, reason=reason))
        result.pages[index] = "\n".join(kept)


def _without_counter(line: str) -> tuple[str, bool]:
    """ "Ana Teste, página 2 de 3" is the header of page 3 too; and whether there was a counter."""
    normalized = normalize_text(line)
    plain = _PAGE_COUNTER.sub("", normalized)
    return plain.rstrip(" -|,•·–—"), plain != normalized


def _findings(
    *,
    images: list[int],
    recognized: list[int],
    in_part: list[int],
    unnamed: list[int],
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
                message=f"{_pages(images)} sem texto, ou quase: é imagem, digitalização ou letra "
                "convertida em desenho. O OCR deste computador não chegou a ela ou não reconheceu "
                "nada: ele lê até 10 páginas por arquivo. Divida o arquivo ou exporte-o a partir "
                "do editor de texto."
                if can_read_images()
                else f"{_pages(images)} sem texto, ou quase: é imagem, digitalização ou letra "
                "convertida em desenho. Exporte o arquivo a partir do editor de texto. Para tentar "
                "ler a imagem neste computador, abra o SotuHire com python start.py --ocr.",
            )
        )
    if in_part:
        findings.append(
            ReadabilityFinding(
                code="page_read_in_part",
                severity="problem",
                pages=in_part,
                message=f"{_pages(in_part)}: a imagem parece fraca ou torta, e parte do texto "
                "pode não ter sido lida. Compare com o arquivo. Digitalize de novo, reta e com mais "
                "resolução, ou exporte o arquivo a partir do editor de texto.",
            )
        )
    if unnamed:
        findings.append(
            ReadabilityFinding(
                code="replaced_characters",
                severity="problem",
                pages=unnamed,
                message=f"{_pages(unnamed)}: a fonte do arquivo não diz qual é cada letra, e "
                "algumas saíram trocadas ou sumiram. Exporte o arquivo de novo a partir do editor "
                "de texto.",
            )
        )
    if recognized:
        findings.append(
            ReadabilityFinding(
                code="page_read_by_ocr",
                severity="attention",
                pages=recognized,
                message=f"{_pages(recognized)}: imagem ou digitalização. As letras foram "
                "reconhecidas neste computador (OCR) e podem ter trocas: confira. Outros leitores "
                "podem não ler nada; exporte o arquivo a partir do editor de texto.",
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
