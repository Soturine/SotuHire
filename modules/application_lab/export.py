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
    CanonicalDocumentSection,
    CanonicalProfessionalDocument,
    ResumeDocument,
    canonical_document,
)
from modules.application_lab.models import ResumeExport
from modules.schemas.json_resume import (
    CareerEvidence,
    JSONResume,
    SotuHireJSONResumeExtension,
)

ExportFormat = Literal["json_resume", "pdf", "docx"]
PageSize = Literal["A4", "Letter"]
# what choosing a template changes in the file. The database lists two more ("technical",
# "academic") that never changed anything; they are accepted for old exports and not offered.
_SCALE = {"classic": 1.0, "compact": 0.9}
OFFERED_TEMPLATES = frozenset(_SCALE)
_FONT, _FONT_BOLD = "AtkinsonHyperlegibleNext-Regular", "AtkinsonHyperlegibleNext-Bold"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"\+?\(?\d[\d ().-]{7,}\d")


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
        payload = _json_resume(canonical).model_dump(mode="json", exclude_none=True, by_alias=True)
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


def _json_resume(document: CanonicalProfessionalDocument) -> JSONResume:
    name, *reach = document.contact or [""]
    email = next((found[0] for line in reach if (found := _EMAIL.search(line))), "")
    phone = next(
        (found[0].strip() for line in reach if (found := _PHONE.search(_EMAIL.sub("", line)))), ""
    )
    basics = {
        key: value
        for key, value in {
            "name": name,
            "email": email,
            "phone": phone,
            "label": document.target_role,
            "summary": document.summary
            or next((one.content for one in document.body if one.section_type == "summary"), ""),
        }.items()
        if value
    }
    buckets: dict[str, list[dict[str, Any]]] = {
        "work": [],
        "volunteer": [],
        "education": [],
        "awards": [],
        "skills": [],
        "projects": [],
        "certificates": [],
        "publications": [],
        "languages": [],
        "interests": [],
        "references": [],
        "professional_registrations": [],
    }
    evidence: list[CareerEvidence] = []
    for section in document.body:
        bucket = _section_bucket(section)
        for entry in section.entries:
            if not entry.confirmed_by_user:
                continue
            item = _entry_payload(entry, bucket)
            if bucket:
                buckets[bucket].append(item)
            for source_ref in entry.source_refs[:5]:
                evidence.append(
                    CareerEvidence(
                        fact=entry.title or entry.content[:120],
                        source="sotuhire",
                        source_ref=source_ref,
                        profile_item_id=(
                            entry.source_profile_item_ids[0]
                            if entry.source_profile_item_ids
                            else None
                        ),
                        evidence=entry.content or entry.title,
                        confidence=1.0,
                        can_use_in_resume=True,
                    )
                )
    return JSONResume(
        basics=basics,
        work=buckets["work"],
        volunteer=buckets["volunteer"],
        education=buckets["education"],
        awards=buckets["awards"],
        skills=buckets["skills"],
        projects=buckets["projects"],
        certificates=buckets["certificates"],
        publications=buckets["publications"],
        languages=buckets["languages"],
        interests=buckets["interests"],
        references=buckets["references"],
        sotuhire=SotuHireJSONResumeExtension(
            professional_registrations=buckets["professional_registrations"]
        ),
        evidence=evidence,
    )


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
    name, *contact = document.contact or [""]
    if name:
        result.add_heading(name, level=0)
    if contact:
        result.add_paragraph(" | ".join(contact))
    if document.target_role:
        result.add_paragraph(document.target_role)
    if document.summary:
        result.add_paragraph(document.summary)
    for canonical_section in document.body:
        result.add_heading(canonical_section.title, level=1)
        if canonical_section.content:
            result.add_paragraph(canonical_section.content)
        for entry in canonical_section.entries:
            heading = entry.heading
            if heading:
                paragraph = result.add_paragraph()
                paragraph.add_run(heading).bold = True
            for line in _content_lines(entry):
                result.add_paragraph(line, style="List Bullet")
    result.core_properties.title = name or document.title
    result.core_properties.author = name
    result.save(output)
    return output.getvalue()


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
        "bullet": ParagraphStyle("bullet", body, leftIndent=11, bulletIndent=1),
        "body": body,
    }
    flow: list[Flowable] = []
    lost: dict[str, None] = {}

    def write(text: str, style: str, **options: Any) -> None:
        if text.strip():
            drawn = "".join(_drawable(char, lost) for char in text)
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
            for line in _content_lines(entry):
                write(line, "bullet", bulletText="•")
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
    base = unicodedata.normalize("NFD", char)
    while len(base) > 1:
        base = base[:-1]
        composed = unicodedata.normalize("NFC", base)
        if len(composed) == 1 and ord(composed) in known:
            return composed
    return ""


def _content_lines(entry: CanonicalDocumentEntry) -> list[str]:
    """Each line the person wrote, without the marker they typed: the document adds its own."""
    lines = (line.strip().lstrip("•*-–").strip() for line in entry.content.splitlines())
    return [line for line in lines if line]


def _section_bucket(section: CanonicalDocumentSection) -> str:
    normalized = re.sub(r"[^a-z_]", "", section.section_type.casefold())
    return {
        "experience": "work",
        "work_experience": "work",
        "volunteer": "volunteer",
        "volunteer_work": "volunteer",
        "education": "education",
        "awards": "awards",
        "award": "awards",
        "skills": "skills",
        "projects": "projects",
        "portfolio": "projects",
        "certifications": "certificates",
        "certificates": "certificates",
        "publications": "publications",
        "publication": "publications",
        "professional_registry": "professional_registrations",
        "professional_registration": "professional_registrations",
        "professional_registrations": "professional_registrations",
        "languages": "languages",
        "interests": "interests",
        "references": "references",
    }.get(normalized, "")


def _entry_payload(entry: CanonicalDocumentEntry, bucket: str) -> dict[str, Any]:
    common = {
        "startDate": entry.start_date,
        "endDate": entry.end_date,
    }
    if bucket == "work":
        values = {
            "name": entry.subtitle,
            "position": entry.title,
            "summary": entry.content,
            **common,
        }
    elif bucket == "volunteer":
        values = {
            "organization": entry.subtitle,
            "position": entry.title,
            "summary": entry.content,
            **common,
        }
    elif bucket == "education":
        values = {
            "institution": entry.subtitle,
            "studyType": entry.title,
            "area": entry.content,
            **common,
        }
    elif bucket == "awards":
        values = {"title": entry.title, "awarder": entry.subtitle, "summary": entry.content}
    elif bucket == "certificates":
        values = {"name": entry.title, "issuer": entry.subtitle, "date": entry.end_date}
    elif bucket == "publications":
        values = {
            "name": entry.title,
            "publisher": entry.subtitle,
            "summary": entry.content,
        }
    elif bucket == "skills":
        values = {"name": entry.title, "keywords": [entry.title] if entry.title else []}
    elif bucket == "languages":
        values = {"language": entry.title, "fluency": entry.subtitle or entry.content}
    elif bucket == "interests":
        values = {"name": entry.title, "keywords": [entry.content] if entry.content else []}
    elif bucket == "references":
        values = {"name": entry.title, "reference": entry.content}
    elif bucket == "professional_registrations":
        values = {
            "name": entry.title,
            "authority": entry.subtitle,
            "summary": entry.content,
            "sourceRefs": entry.source_refs,
        }
    else:
        values = {
            "name": entry.title,
            "description": entry.content,
            "keywords": [entry.title] if entry.title else [],
            **common,
        }
    return {key: value for key, value in values.items() if value not in (None, "", [])}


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
