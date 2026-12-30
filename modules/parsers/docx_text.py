"""DOCX text in document order, with the parts python-docx's paragraph list leaves out.

``Document.paragraphs`` skips tables, text boxes, headers, footers, footnotes and tracked
insertions, and appending tables at the end moves their content out of its section.
"""

from __future__ import annotations

import io
from typing import Any

from modules.parsers.readability import ReadabilityFinding

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
_PICTURE = "{http://schemas.openxmlformats.org/drawingml/2006/picture}pic"
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


class DocxText:
    def __init__(self) -> None:
        self.text = ""
        self.links: list[str] = []
        self.findings: list[ReadabilityFinding] = []


def read_docx(content: bytes) -> DocxText:
    """Extract every visible text of a DOCX already checked against zip bombs."""
    from docx import Document

    try:
        document = Document(io.BytesIO(content))
    except Exception as exc:  # python-docx raises whatever its XML parser did
        raise ValueError("DOCX inválido ou corrompido.") from exc
    result = DocxText()
    body = _lines(document.element.body)
    header = _edge_lines(document, "header")
    footer = _edge_lines(document, "footer")
    notes = [
        line
        for relation in document.part.rels.values()
        if relation.reltype == f"{_REL}/footnotes" and not relation.is_external
        for line in _part_lines(relation.target_part)
    ]
    lines = [*header, *body, *footer, *notes]
    result.text = "\n".join(lines)
    result.links = [
        relation.target_ref
        for relation in document.part.rels.values()
        if relation.reltype == f"{_REL}/hyperlink" and relation.is_external
    ]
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
                message="Há tabela. Aqui ela foi lida linha a linha; outros leitores podem trocar "
                "a ordem das células.",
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
    pictures = sum(1 for _ in element.iter(_PICTURE))
    if pictures:
        result.findings.append(
            ReadabilityFinding(
                code="images",
                severity="info",
                message=f"{pictures} imagem(ns). Texto dentro de imagem não é lido.",
            )
        )
    return result


def _edge_lines(document: Any, kind: str) -> list[str]:
    lines: list[str] = []
    for section in document.sections:
        for name in (kind, f"first_page_{kind}", f"even_page_{kind}"):
            part = getattr(section, name)
            if not part.is_linked_to_previous:
                lines.extend(line for line in _lines(part._element) if line not in lines)
    return lines


def _part_lines(part: Any) -> list[str]:
    from docx.oxml.parser import parse_xml  # the hardened parser python-docx itself uses

    return _lines(parse_xml(part.blob))


def _lines(element: Any) -> list[str]:
    """Visible lines under ``element``, in document order; deleted text is not visible."""
    lines: list[str] = []
    for child in element:
        if not isinstance(child.tag, str) or child.tag in {_MC_FALLBACK, f"{_W}del"}:
            continue
        if child.tag == f"{_W}p":
            boxes: list[Any] = []
            text = _run_text(child, boxes)
            written = [line.strip() for line in text.split("\n") if line.strip()]
            if written and _is_list_item(child):
                # Word draws the bullet; without it a duty reads like the title of the next job.
                written[0] = f"• {written[0].lstrip('•*-– ')}"
            lines.extend(written)
            for box in boxes:
                lines.extend(_lines(box))
        elif child.tag == f"{_W}tr":
            cells = [" ".join(_lines(cell)) for cell in child.iter(f"{_W}tc") if _own(cell, child)]
            if row := " | ".join(cell for cell in cells if cell):
                lines.append(row)
        else:
            lines.extend(_lines(child))
    return lines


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


def _run_text(element: Any, boxes: list[Any]) -> str:
    text = ""
    for child in element:
        if not isinstance(child.tag, str) or child.tag in {_MC_FALLBACK, f"{_W}del"}:
            continue
        if child.tag == f"{_W}t":
            text += child.text or ""
        elif child.tag == f"{_W}tab":
            text += " "
        elif child.tag in {f"{_W}br", f"{_W}cr"}:
            text += "\n"
        elif child.tag == f"{_W}noBreakHyphen":
            text += "-"
        elif child.tag == f"{_W}txbxContent":
            boxes.append(child)
        elif child.tag != f"{_W}pPr":
            text += _run_text(child, boxes)
    return text
