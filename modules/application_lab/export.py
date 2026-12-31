"""Cross-platform, canonical and privacy-conscious Resume Studio exports."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer

from modules.application_lab.canonical_document import (
    CanonicalDocumentEntry,
    CanonicalProfessionalDocument,
    ResumeDocument,
    canonical_document,
)
from modules.application_lab.json_resume_export import json_resume
from modules.application_lab.models import ResumeExport
from modules.parsers.resume_parser import without_marker

_NOT_IN_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
ExportFormat = Literal["json_resume", "pdf", "docx"]
PageSize = Literal["A4", "Letter"]
# what choosing a template changes in the file. The database lists two more ("technical",
# "academic") that never changed anything; they are accepted for old exports and not offered.
_SCALE = {"classic": 1.0, "compact": 0.9}
OFFERED_TEMPLATES = frozenset(_SCALE)
_FONT, _FONT_BOLD = "AtkinsonHyperlegibleNext-Regular", "AtkinsonHyperlegibleNext-Bold"


def prepare_resume_export(
    resume: ResumeDocument,
    *,
    export_format: ExportFormat,
    template_id: str = "classic",
    page_size: PageSize = "A4",
) -> tuple[ResumeExport, dict[str, Any]]:
    """Render one canonical document to JSON Resume, PDF or DOCX entirely locally."""
    canonical = canonical_document(resume)
    scale = _SCALE.get(template_id, 1.0)
    stem = _safe_stem(canonical.title or "curriculo")
    warnings: list[str] = []
    if export_format == "json_resume":
        exported, warnings = json_resume(canonical)
        payload = exported.model_dump(mode="json", exclude_none=True, by_alias=True)
        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        file_name = f"{stem}.resume.json"
        media_type = "application/json"
        response_payload = payload
    elif export_format == "docx":
        encoded = _render_docx(canonical, page_size=page_size, scale=scale)
        file_name = f"{stem}.docx"
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        response_payload = _binary_payload(encoded, media_type, page_size, canonical)
    else:
        encoded, lost = _render_pdf(canonical, page_size=page_size, scale=scale)
        if lost:
            warnings.append(
                f"O PDF não tem estes caracteres e os trocou ou tirou: {' '.join(lost)}. "
                "Confira o arquivo, ou baixe em DOCX."
            )
        file_name = f"{stem}.pdf"
        media_type = "application/pdf"
        response_payload = _binary_payload(encoded, media_type, page_size, canonical)
    ready = ResumeExport(
        master_resume_id=canonical.master_resume_id,
        resume_variant_id=canonical.resume_variant_id,
        template_id=template_id,
        format=export_format,
        status="ready",
        file_name=file_name,
        content_hash=hashlib.sha256(encoded).hexdigest(),
        warnings=warnings,
    )
    return ready, response_payload


def resume_plain_text(resume: ResumeDocument) -> str:
    """Render the same canonical content used by snapshots and downloadable files."""
    return canonical_document(resume).plain_text()


def _binary_payload(
    content: bytes,
    media_type: str,
    page_size: PageSize,
    canonical: CanonicalProfessionalDocument,
) -> dict[str, Any]:
    return {
        "content_base64": base64.b64encode(content).decode("ascii"),
        "media_type": media_type,
        "byte_size": len(content),
        "page_size": page_size,
        "canonical_content_hash": canonical.content_hash,
    }


def _render_docx(
    document: CanonicalProfessionalDocument, *, page_size: PageSize, scale: float
) -> bytes:
    output = io.BytesIO()
    result = Document()
    section = result.sections[0]
    width, height = A4 if page_size == "A4" else LETTER
    section.page_width, section.page_height = Pt(width), Pt(height)
    section.top_margin = section.bottom_margin = Inches(0.65 * scale)
    section.left_margin = section.right_margin = Inches(0.75 * scale)
    normal: Any = result.styles["Normal"]
    normal.font.size = Pt(11 * scale)
    normal.paragraph_format.space_after = Pt(6 * scale**3)
    name, *contact = map(_writable, document.contact or [""])
    if name:
        result.add_heading(name, level=0)
    if contact:
        result.add_paragraph(" | ".join(contact))
    if document.target_role:
        result.add_paragraph(_writable(document.target_role))
    if document.summary:
        result.add_paragraph(_writable(document.summary))
    for canonical_section in document.body:
        result.add_heading(_writable(canonical_section.title), level=1)
        if canonical_section.content:
            result.add_paragraph(_writable(canonical_section.content))
        for entry in canonical_section.entries:
            heading = entry.heading
            if heading:
                paragraph = result.add_paragraph()
                paragraph.add_run(_writable(heading)).bold = True
            for line, item in _content_lines(entry):
                result.add_paragraph(_writable(line), style="List Bullet" if item else None)
    # The properties of a DOCX take 255 characters, and refuse the whole file for one more.
    result.core_properties.title = (name or _writable(document.title))[:255]
    result.core_properties.author = name[:255]
    result.save(output)
    return output.getvalue()


def _writable(text: str) -> str:
    """Without the invisible characters that text copied from a PDF may bring and XML refuses."""
    return _NOT_IN_XML.sub("", text)


def _render_pdf(
    document: CanonicalProfessionalDocument, *, page_size: PageSize, scale: float
) -> tuple[bytes, list[str]]:
    """One column of real text, in reading order, so any resume reader can follow it.

    Also returns the characters the font does not have, so the person is told about them.
    """
    _register_fonts()
    output = io.BytesIO()
    name, *contact = document.contact or [""]
    body = ParagraphStyle(
        "body", fontName=_FONT, fontSize=10 * scale, leading=14 * scale, spaceAfter=3 * scale
    )
    styles = {
        "name": ParagraphStyle(
            "name", body, fontName=_FONT_BOLD, fontSize=19 * scale, leading=24 * scale
        ),
        "heading": ParagraphStyle(
            "heading",
            body,
            fontName=_FONT_BOLD,
            fontSize=12 * scale,
            leading=16 * scale,
            spaceBefore=11 * scale,
            spaceAfter=4 * scale,
            keepWithNext=1,
        ),
        "entry": ParagraphStyle(
            "entry", body, fontName=_FONT_BOLD, spaceBefore=4, spaceAfter=1, keepWithNext=1
        ),
        "bullet": ParagraphStyle(
            "bullet", body, leftIndent=11, bulletIndent=1, bulletFontName=_FONT
        ),
        "body": body,
    }
    flow: list[Flowable] = []
    lost: dict[str, None] = {}

    def write(text: str, style: str, **options: Any) -> None:
        for line in filter(str.strip, text.splitlines()):  # a Paragraph would join them
            drawn = "".join(_drawable(char, lost) for char in line)
            flow.append(Paragraph(escape(drawn), styles[style], **options))

    write(name, "name")
    write(" | ".join(contact), "body")
    write(document.target_role, "body")
    write(document.summary, "body")
    for section in document.body:
        write(section.title, "heading")
        write(section.content, "body")
        for entry in section.entries:
            write(entry.heading, "entry")
            for line, item in _content_lines(entry):
                if item:
                    write(line, "bullet", bulletText="•")
                else:
                    write(line, "body")
    SimpleDocTemplate(
        output,
        pagesize=A4 if page_size == "A4" else LETTER,
        leftMargin=50 * scale,
        rightMargin=50 * scale,
        topMargin=45 * scale,
        bottomMargin=45 * scale,
        title=name or document.title,
        author=name,
        creator="SotuHire",
        invariant=1,
    ).build(flow or [Spacer(1, 1)])
    return output.getvalue(), list(lost)


@lru_cache(maxsize=1)
def _register_fonts() -> None:
    """Embed an open Unicode font: the built-in ones lose the bullet and most accents abroad."""
    folder = Path(__file__).parent / "fonts"
    for name in (_FONT, _FONT_BOLD):
        pdfmetrics.registerFont(TTFont(name, str(folder / f"{name}.ttf")))


@lru_cache(maxsize=1)
def _glyphs() -> frozenset[int]:
    font: Any = pdfmetrics.getFont(_FONT)
    return frozenset(font.face.charToGlyph)


_CLOSEST = {"→": "->", "←": "<-", "✓": "-", "✔": "-", "●": "•", "▪": "•", "■": "•", "★": "*"}


def _drawable(char: str, lost: dict[str, None]) -> str:
    """The character, or the closest one the font has: "Nguyễn" keeps every letter."""
    known = _glyphs()
    if ord(char) in known or char.isspace():
        return char
    if unicodedata.category(char) in {"Cf", "Mn", "Cc"}:
        return ""  # invisible marks
    lost[char] = None
    if char in _CLOSEST:
        return _CLOSEST[char]
    if not unicodedata.decomposition(char).startswith("<super>"):  # 10⁴ is not 104
        same = unicodedata.normalize("NFKC", char)  # "ﬁ" is "fi", and one "µ" is the other "μ"
        if same != char and all(ord(letter) in known for letter in same):
            return same
    base = unicodedata.normalize("NFD", char)
    while len(base) > 1:
        base = base[:-1]
        composed = unicodedata.normalize("NFC", base)
        if len(composed) == 1 and ord(composed) in known:
            return composed
    return ""


def _content_lines(entry: CanonicalDocumentEntry) -> list[tuple[str, bool]]:
    """Each line the person wrote, and whether it is an item of a list.

    The marker they typed is left out: the document adds its own. When only some lines have one,
    the others are not items: "Enfermeira — Alfa | 2021 - 2024" opens the list of what was done.
    """
    lines = [line.strip() for line in entry.content.splitlines() if line.strip()]
    marked = [without_marker(line) != line for line in lines]
    listed = marked if any(marked) else [True] * len(lines)
    pairs = zip(map(without_marker, lines), listed, strict=True)
    return [(line, item) for line, item in pairs if line]


def _safe_stem(value: str) -> str:
    plain = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    cleaned = re.sub(r"[^a-zA-Z0-9._]+", "-", plain).strip("-.")
    return cleaned[:80] or "curriculo"


__all__ = [
    "OFFERED_TEMPLATES",
    "ExportFormat",
    "PageSize",
    "prepare_resume_export",
    "resume_plain_text",
]
