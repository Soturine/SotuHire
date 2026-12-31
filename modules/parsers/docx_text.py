"""DOCX text in document order, with the parts python-docx's paragraph list leaves out.

``Document.paragraphs`` skips tables, text boxes, headers, footers, footnotes and tracked
insertions, and appending tables at the end moves their content out of its section.
"""

from __future__ import annotations

import io
from typing import Any

from modules.core.text_utils import counted
from modules.parsers.readability import OmittedText, ReadabilityFinding
from modules.parsers.resume_parser import detected_sections, without_marker

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
_PICTURE = "{http://schemas.openxmlformats.org/drawingml/2006/picture}pic"
_VML = "{urn:schemas-microsoft-com:vml}"
_DRAWING_TEXT = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"
_DRAWING_PARAGRAPH = "{http://schemas.openxmlformats.org/drawingml/2006/main}p"
_DIAGRAM = "http://schemas.openxmlformats.org/drawingml/2006/diagram"
_CHART = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
# Deleted text, and the place a tracked move took the text from.
_GONE = frozenset({_MC_FALLBACK, f"{_W}del", f"{_W}moveFrom"})


class DocxText:
    def __init__(self) -> None:
        self.text = ""
        self.links: list[str] = []
        self.omitted: list[OmittedText] = []
        self.findings: list[ReadabilityFinding] = []


def read_docx(content: bytes) -> DocxText:
    """Extract every visible text of a DOCX already checked against zip bombs."""
    from docx import Document

    try:
        document = Document(io.BytesIO(content))
    except Exception as exc:  # python-docx raises whatever its XML parser did
        raise ValueError("DOCX inválido ou corrompido.") from exc
    result = DocxText()
    hidden: list[str] = []
    body = _lines(document.element.body, hidden)
    header, header_parts = _edge_lines(document, "header", hidden)
    footer, footer_parts = _edge_lines(document, "footer", hidden)
    notes = [
        relation.target_part
        for kind in ("footnotes", "endnotes")
        for relation in document.part.rels.values()
        if relation.reltype == f"{_REL}/{kind}" and not relation.is_external
    ]
    noted = [line for part in notes for line in _part_lines(part, hidden)]
    drawn = [*_diagram_lines(document), *_chart_lines(document)]
    result.text = "\n".join([*header, *body, *drawn, *footer, *noted])
    result.omitted = [OmittedText(page=1, text=line, reason="hidden_text") for line in hidden]
    result.links = list(
        dict.fromkeys(
            relation.target_ref
            for part in (document.part, *header_parts, *footer_parts, *notes)
            for relation in part.rels.values()
            if relation.reltype == f"{_REL}/hyperlink" and relation.is_external
        )
    )
    element = document.element.body
    if any("@" in line for line in [*header, *footer]) and not any("@" in line for line in body):
        result.findings.append(
            ReadabilityFinding(
                code="contact_outside_body",
                severity="attention",
                message="O contato está só no cabeçalho ou rodapé. Aqui ele foi lido, mas alguns "
                "leitores ignoram essa área; repita-o no corpo.",
            )
        )
    if element.find(f".//{_W}tbl") is not None:
        result.findings.append(
            ReadabilityFinding(
                code="table",
                severity="attention",
                message="Há tabela. Aqui ela foi lida linha a linha, ou célula a célula quando "
                "serve de moldura; outros leitores podem trocar a ordem.",
            )
        )
    if element.find(f".//{_W}txbxContent") is not None:
        result.findings.append(
            ReadabilityFinding(
                code="text_box",
                severity="attention",
                message="Há caixa de texto. Aqui ela foi lida; muitos leitores a ignoram.",
            )
        )
    if drawn:
        result.findings.append(
            ReadabilityFinding(
                code="diagram",
                severity="attention",
                message="Há um diagrama ou gráfico. Aqui o texto dele foi lido no fim; muitos "
                "leitores o ignoram.",
            )
        )
    if element.find(f".//{_W}altChunk") is not None:
        result.findings.append(
            ReadabilityFinding(
                code="embedded_document",
                severity="problem",
                message="Há outro documento embutido neste, e ele não foi lido. Abra no Word, "
                "salve de novo como .docx e envie o novo arquivo.",
            )
        )
    pictures = sum(1 for _ in element.iter(_PICTURE, f"{_VML}imagedata"))
    if pictures:
        result.findings.append(
            ReadabilityFinding(
                code="images",
                severity="info",
                message=counted(f"{pictures} [imagem|imagens]. Texto dentro de imagem não é lido."),
            )
        )
    return result


def _diagram_lines(document: Any) -> list[str]:
    """What is written in SmartArt, one line per shape text; it lives in a part of its own."""
    from docx.oxml.parser import parse_xml

    lines: list[str] = []
    for relation in document.part.rels.values():
        if relation.reltype != f"{_REL}/diagramData" or relation.is_external:
            continue
        for text in parse_xml(relation.target_part.blob).iter(f"{{{_DIAGRAM}}}t"):
            line = "".join(piece.text or "" for piece in text.iter(_DRAWING_TEXT)).strip()
            if line:
                lines.append(line)
    return lines


def _chart_lines(document: Any) -> list[str]:
    """The titles, series and categories of each chart, once; the values are only a drawing."""
    from docx.oxml.parser import parse_xml

    lines: list[str] = []
    for relation in document.part.rels.values():
        if relation.reltype != f"{_REL}/chart" or relation.is_external:
            continue
        written: list[str] = []
        for element in parse_xml(relation.target_part.blob).iter(
            _DRAWING_PARAGRAPH, f"{_CHART}strCache"
        ):
            if element.tag == _DRAWING_PARAGRAPH:
                written.append("".join(text.text or "" for text in element.iter(_DRAWING_TEXT)))
            else:
                written.extend(value.text or "" for value in element.iter(f"{_CHART}v"))
        lines.extend(dict.fromkeys(line.strip() for line in written if line.strip()))
    return lines


def _edge_lines(document: Any, kind: str, hidden: list[str]) -> tuple[list[str], list[Any]]:
    """The header or footer lines and the parts they came from.

    Word keeps the first-page and even-page versions in the file after they are turned off.
    """
    lines: list[str] = []
    parts: list[Any] = []
    for section in document.sections:
        shown = {
            kind: True,
            f"first_page_{kind}": section.different_first_page_header_footer,
            f"even_page_{kind}": document.settings.odd_and_even_pages_header_footer,
        }
        for name, visible in shown.items():
            edge = getattr(section, name)
            if edge.is_linked_to_previous:
                continue
            read = _lines(edge._element, hidden)
            target = lines if visible else hidden
            target.extend(line for line in read if line not in target)
            if visible:
                parts.append(edge.part)
    return lines, parts


def _part_lines(part: Any, hidden: list[str]) -> list[str]:
    from docx.oxml.parser import parse_xml  # the hardened parser python-docx itself uses

    return _lines(parse_xml(part.blob), hidden)


def _lines(element: Any, hidden: list[str]) -> list[str]:
    """Visible lines under ``element``, in document order; what is not visible goes to ``hidden``."""
    lines: list[str] = []
    for child in element:
        if not isinstance(child.tag, str) or child.tag in _GONE:
            continue
        if child.tag == f"{_W}p":
            boxes: list[Any] = []
            unseen: list[str] = []
            text = _run_text(child, boxes, unseen)
            if concealed := " ".join("".join(unseen).split()):
                hidden.append(concealed)
            written = [line.strip() for line in text.split("\n") if line.strip()]
            if written and _is_list_item(child):
                # Word draws the bullet; without it a duty reads like the title of the next job.
                written[0] = f"• {without_marker(written[0])}"
            lines.extend(written)
            for box in boxes:
                lines.extend(_lines(box, hidden))
        elif child.tag == f"{_W}tr":
            cells = [_lines(cell, hidden) for cell in child.iter(f"{_W}tc") if _own(cell, child)]
            lines.extend(_row_lines([cell for cell in cells if cell]))
        else:
            lines.extend(_lines(child, hidden))
    return lines


def _row_lines(cells: list[list[str]]) -> list[str]:
    """A row of data is one line; a table that only places the text on the page is not a row."""
    written = [cell for cell in cells if len(cell) > 1]
    if not cells or len(written) > 1:
        return [line for cell in cells for line in cell]
    if written and any(detected_sections(line) for cell in cells for line in cell):
        return [line for cell in cells for line in cell]
    # "2021 - 2024" beside "Enfermeira — Alfa" and what was done there: the job opens in one line.
    return [" | ".join(cell[0] for cell in cells), *(line for cell in written for line in cell[1:])]


def _is_list_item(paragraph: Any) -> bool:
    style = paragraph.find(f"{_W}pPr/{_W}pStyle")
    name = (style.get(f"{_W}val") or "").casefold() if style is not None else ""
    if name.startswith(("heading", "titulo", "título", "ttulo", "title")):
        return False
    numbered = paragraph.find(f"{_W}pPr/{_W}numPr") is not None
    # "List Paragraph" is only the indentation; Word also puts it on lines without a bullet.
    return numbered or (
        name.startswith(("list", "lista", "commarcadores")) and name != "listparagraph"
    )


def _own(cell: Any, row: Any) -> bool:
    """A nested table's cells belong to its own rows, already included in the outer cell."""
    ancestor = cell.getparent()
    while ancestor is not None and ancestor.tag != f"{_W}tr":
        ancestor = ancestor.getparent()
    return ancestor is row


def _is_hidden(run: Any) -> bool:
    """Font > Hidden: the author does not see it on the page and may have forgotten it."""
    mark = run.find(f"{_W}rPr/{_W}vanish")
    return mark is not None and mark.get(f"{_W}val") not in {"0", "false", "off"}


def _run_text(element: Any, boxes: list[Any], hidden: list[str]) -> str:
    text = ""
    for child in element:
        if not isinstance(child.tag, str) or child.tag in _GONE:
            continue
        if child.tag == f"{_W}t":
            text += child.text or ""
        elif child.tag in {f"{_W}tab", f"{_W}ptab"}:
            text += " "
        elif child.tag in {f"{_W}br", f"{_W}cr"}:
            text += "\n"
        elif child.tag == f"{_W}noBreakHyphen":
            text += "-"
        elif child.tag == f"{_VML}textpath":  # WordArt of older versions
            text += f"\n{child.get('string') or ''}\n"
        elif child.tag == f"{_W}txbxContent":
            boxes.append(child)
        elif child.tag == f"{_W}r" and _is_hidden(child):
            hidden.append(_run_text(child, [], hidden))
        elif child.tag != f"{_W}pPr":
            text += _run_text(child, boxes, hidden)
    return text
