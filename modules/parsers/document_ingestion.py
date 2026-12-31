"""Secure, provenance-preserving local document ingestion."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from collections.abc import Iterable
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Literal, Protocol, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from modules.core.text_utils import counted
from modules.parsers.docx_text import read_docx
from modules.parsers.json_resume_text import json_resume_sections
from modules.parsers.pdf_text import read_pdf
from modules.parsers.readability import DocumentReadability, OmittedText, ReadabilityFinding
from modules.parsers.resume_parser import split_entries, split_sections
from modules.schemas.json_resume import JSONResume

DocumentType = Literal["pdf", "docx", "html", "txt", "json"]
# rejected: nothing could be read. The file is not an empty resume, and is never adopted as one.
IngestionStatus = Literal["accepted", "needs_review", "rejected"]

MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
MAX_EXTRACTED_CHARACTERS = 2_000_000
MAX_PDF_PAGES = 200
MAX_ZIP_ENTRIES = 2_000
MAX_ZIP_UNCOMPRESSED_BYTES = 40 * 1024 * 1024
MAX_COMPRESSION_RATIO = 250


# Elements whose text is never kept and whose presence counts as active content.
_ACTIVE_TAGS = frozenset({"script", "style", "noscript", "iframe", "object", "embed"})
# Elements a browser starts and ends on a line of their own.
_BLOCK_TAGS = frozenset(
    [
        "address",
        "article",
        "aside",
        "blockquote",
        "body",
        "br",
        "caption",
        "center",
        "dd",
        "details",
        "dialog",
        "div",
        "dl",
        "dt",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "head",
        "header",
        "hr",
        "html",
        "legend",
        "li",
        "main",
        "nav",
        "ol",
        "option",
        "p",
        "pre",
        "section",
        "summary",
        "table",
        "tbody",
        "td",
        "tfoot",
        "th",
        "thead",
        "title",
        "tr",
        "ul",
    ]
)
MAX_LINKS = 100
_UTF16_MARKS = (b"\xff\xfe", b"\xfe\xff")
_OLD_OFFICE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # Word also wraps a .docx with a password in it


class DocumentPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=1)
    text: str = ""


class DocumentEntry(BaseModel):
    """One item to review, and the pages it was read from."""

    model_config = ConfigDict(extra="forbid")

    content: str
    pages: list[int] = Field(default_factory=list)


class DocumentSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    content: str
    kind: str = ""  # a section of modules.parsers.resume_parser.SECTION_ALIASES, or "header"
    pages: list[int] = Field(default_factory=list)
    entries: list[DocumentEntry] = Field(default_factory=list)


class DocumentProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    source_ref: str
    extraction_method: str
    location: dict[str, str | int] = Field(default_factory=dict)


class IngestedDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    document_type: DocumentType
    media_type: str
    byte_size: int = Field(ge=0)
    status: IngestionStatus
    text_blocks: list[str] = Field(default_factory=list)
    pages: list[DocumentPage] = Field(default_factory=list)
    sections: list[DocumentSection] = Field(default_factory=list)
    structured_data: dict[str, Any] = Field(default_factory=dict)
    source_hash: str
    warnings: list[str] = Field(default_factory=list)
    provenance: list[DocumentProvenance] = Field(default_factory=list)
    readability: DocumentReadability


class _Extraction:
    def __init__(self, pages: list[str], method: str) -> None:
        self.pages = [
            DocumentPage(number=number, text=text) for number, text in enumerate(pages, 1)
        ]
        self.method = method
        self.findings: list[ReadabilityFinding] = []
        self.links: list[str] = []
        self.omitted: list[OmittedText] = []
        self.sections: list[DocumentSection] = []  # when the format already names them
        self.structured_data: dict[str, Any] = {}

    def find(self, code: Any, severity: Any, message: str) -> None:
        self.findings.append(ReadabilityFinding(code=code, severity=severity, message=message))


class DocumentIngestionPipeline(Protocol):
    def ingest(
        self,
        filename: str,
        content: bytes,
        *,
        document_type: DocumentType | None = None,
    ) -> IngestedDocument: ...


class LocalDocumentIngestionPipeline:
    """Parse supported documents without network access, macros or active content."""

    def ingest(
        self,
        filename: str,
        content: bytes,
        *,
        document_type: DocumentType | None = None,
    ) -> IngestedDocument:
        safe_name = Path(filename).name
        normalized_name = filename.replace("\\", "/")
        if not safe_name or "/" in normalized_name or safe_name != normalized_name:
            raise ValueError("Nome de arquivo inválido; caminhos não são aceitos.")
        if not content:
            raise ValueError("Documento vazio.")
        if len(content) > MAX_DOCUMENT_BYTES:
            raise ValueError("Documento excede o limite local de 10 MiB.")
        resolved_type = document_type or _type_from_filename(safe_name)
        detected_type = _sniff_type(content)
        if (resolved_type in {"pdf", "docx"} and detected_type != resolved_type) or (
            detected_type is not None and detected_type != resolved_type
        ):
            raise ValueError("Conteúdo do arquivo não corresponde à extensão declarada.")
        digest = hashlib.sha256(content).hexdigest()
        extraction = _extract(content, resolved_type)
        pages = extraction.pages
        if sum(len(page.text) for page in pages) > MAX_EXTRACTED_CHARACTERS:
            raise ValueError("Texto extraído excede o limite local de segurança.")
        text = "\n".join(page.text for page in pages)
        words = len(text.split())
        if not words:
            extraction.find(
                "no_text",
                "problem",
                "Nenhum texto legível foi extraído; revise o arquivo original.",
            )
        hidden = [link for link in extraction.links if _visible_form(link) not in text]
        if hidden:
            extraction.find(
                "hidden_links",
                "info",
                counted(
                    f"{len(hidden)} [link só aparece|links só aparecem] ao clicar. Escreva o endereço por extenso se "
                    "ele for importante."
                ),
            )
        blocks = _blocks(page.text for page in pages)
        warnings = [item.message for item in extraction.findings if item.severity != "info"]
        status: IngestionStatus = (
            "rejected" if not words else "needs_review" if warnings else "accepted"
        )
        media_type = _media_type(resolved_type)
        provenance = [
            DocumentProvenance(
                source="local_upload",
                source_ref=f"ingest://{digest}/page/{page.number}",
                extraction_method=extraction.method,
                location={"file_name": safe_name, "page": page.number},
            )
            for page in pages
        ]
        return IngestedDocument(
            document_id=f"document:{digest[:24]}",
            document_type=resolved_type,
            media_type=media_type,
            byte_size=len(content),
            status=status,
            text_blocks=blocks,
            pages=pages,
            sections=extraction.sections or _sections(pages, blocks),
            structured_data=extraction.structured_data,
            source_hash=digest,
            warnings=warnings,
            provenance=provenance,
            readability=DocumentReadability(
                parser=extraction.method,
                pages_total=len(pages),
                pages_with_text=sum(bool(page.text.strip()) for page in pages),
                words=words,
                links=extraction.links,
                omitted=extraction.omitted,
                findings=extraction.findings,
            ),
        )


def _type_from_filename(filename: str) -> DocumentType:
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix not in {"pdf", "docx", "html", "htm", "txt", "json"}:
        raise ValueError("Formato não suportado. Use PDF, DOCX, HTML, TXT ou JSON Resume.")
    return cast(DocumentType, "html" if suffix == "htm" else suffix)


def _sniff_type(content: bytes) -> DocumentType | None:
    if content.startswith(_UTF16_MARKS):
        return None  # Notepad's "Unicode": text, although every other byte is zero
    if content.startswith(_OLD_OFFICE):
        raise ValueError(
            "O arquivo tem senha ou é do formato antigo do Word (.doc). Abra-o no Word e salve "
            "como .docx, sem senha."
        )
    prefix = content[:4096].lstrip()
    if prefix.startswith(b"%PDF-"):
        return "pdf"
    if prefix.startswith(b"PK"):
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if "word/document.xml" in archive.namelist():
                    return "docx"
        except zipfile.BadZipFile as exc:
            raise ValueError("Contêiner ZIP/DOCX inválido.") from exc
    lowered = prefix.lower()
    if lowered.startswith((b"<!doctype html", b"<html", b"<body")):
        return "html"
    if prefix.startswith((b"{", b"[")):
        return "json"
    if b"\x00" in prefix:
        raise ValueError("Arquivo binário não suportado.")
    return None


def _extract(content: bytes, document_type: DocumentType) -> _Extraction:
    if document_type == "pdf":
        pdf = read_pdf(content, max_pages=MAX_PDF_PAGES, max_characters=MAX_EXTRACTED_CHARACTERS)
        extraction = _Extraction(pdf.pages, pdf.parser)
        extraction.findings = pdf.findings
        extraction.links = pdf.links
        extraction.omitted = pdf.omitted
        return extraction
    if document_type == "docx":
        external = _validate_docx_container(content)
        docx = read_docx(content)
        extraction = _Extraction([docx.text], "ooxml")
        extraction.findings = docx.findings
        extraction.links = docx.links
        extraction.omitted = docx.omitted
        if external:
            extraction.find(
                "external_relations",
                "attention",
                "Relações externas do DOCX foram ignoradas; nenhuma rede foi acessada.",
            )
        return extraction

    decoded, broken = _decode(content)
    decoded = decoded.replace("\r\n", "\n").replace("\r", "\n")
    page: _VisibleTextParser | None = None
    if document_type == "html":
        page = _VisibleTextParser()
        page.feed(decoded)
        page.close()
        extraction = _Extraction(["\n".join(page.lines)], "html.parser")
    elif document_type == "json":
        extraction = _extract_json_resume(decoded)
    else:
        extraction = _Extraction([decoded], "text")
    if broken:
        extraction.find("replaced_characters", "problem", broken)
    if page is None:
        return extraction
    extraction.links = list(dict.fromkeys(page.links))[:MAX_LINKS]
    if page.cut:
        extraction.find(
            "page_not_read",
            "problem",
            "O fim do arquivo não foi lido: um trecho de script ou objeto do HTML não foi fechado. "
            "Abra a página no navegador e salve em PDF.",
        )
    if page.active_content_count:
        extraction.find(
            "active_content",
            "attention",
            "Conteúdo ativo HTML foi removido durante a ingestão.",
        )
    return extraction


def _decode(content: bytes) -> tuple[str, str]:
    """The text, and what is wrong with it. UTF-8, or what Windows editors save Portuguese in."""
    encodings = ("utf-16",) if content.startswith(_UTF16_MARKS) else ("utf-8-sig", "cp1252")
    for encoding in encodings:
        try:
            text = content.decode(encoding)
        except UnicodeDecodeError:
            continue
        letters = sum(char.isalpha() for char in text)
        strange = sum(char.isalpha() and not char.isascii() for char in text)
        if encoding == "cp1252" and strange > 0.4 * letters:
            # Any bytes are cp1252: Cyrillic or Greek text comes out as "Èâàí" instead of failing.
            return text, (
                "O arquivo não está em UTF-8 e as letras saíram trocadas. Salve-o de novo com a "
                "codificação UTF-8."
            )
        return text, ""
    return content.decode(encodings[0], errors="replace"), (
        "Caracteres inválidos foram substituídos."
    )


def _visible_form(link: str) -> str:
    return link.split("://", 1)[-1].removeprefix("mailto:").removeprefix("www.").rstrip("/")


def _validate_docx_container(content: bytes) -> bool:
    """Refuse an unsafe container; return whether it points to anything outside itself."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ZIP_ENTRIES:
                raise ValueError("DOCX contém entradas demais.")
            total_size = sum(item.file_size for item in entries)
            if total_size > MAX_ZIP_UNCOMPRESSED_BYTES:
                raise ValueError("DOCX excede o limite descompactado de segurança.")
            for item in entries:
                if item.file_size and item.compress_size == 0:
                    raise ValueError("DOCX contém entrada comprimida inválida.")
                if (
                    item.compress_size
                    and item.file_size / item.compress_size > MAX_COMPRESSION_RATIO
                ):
                    raise ValueError("DOCX apresenta razão de compressão insegura.")
            return any(
                _external_relation(archive.read(name))
                for name in archive.namelist()
                if name.endswith(".rels")
            )
    except zipfile.BadZipFile as exc:
        raise ValueError("DOCX inválido.") from exc


def _extract_json_resume(decoded: str) -> _Extraction:
    try:
        payload = json.loads(decoded)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Documento JSON inválido.") from exc
    if not isinstance(payload, dict):
        raise ValueError("JSON Resume deve ser um objeto JSON.")
    try:
        resume = JSONResume.model_validate(payload)
    except ValidationError as exc:
        raise ValueError("JSON não atende ao contrato JSON Resume aceito.") from exc
    found, left_out = json_resume_sections(resume)
    sections = [
        DocumentSection(
            title=title or "Identificação e contato",
            kind=kind,
            content="\n\n".join(entries),
            pages=[1],
            entries=[DocumentEntry(content=entry, pages=[1]) for entry in entries],
        )
        for kind, title, entries in found
    ]
    text = "\n\n".join(
        "\n".join(part for part in (title, "\n\n".join(entries)) if part)
        for _kind, title, entries in found
    )
    extraction = _Extraction([text], "json_resume")
    extraction.sections = sections
    extraction.structured_data = resume.model_dump(mode="json")
    if left_out:
        named = ", ".join(left_out[:12])
        named += f" e mais {len(left_out) - 12}" if len(left_out) > 12 else ""
        extraction.find(
            "fields_left_out",
            "problem",
            f"Campos do JSON sem lugar no currículo ficaram de fora: {named}. "
            "Se importarem, escreva-os no editor.",
        )
    return extraction


def _media_type(document_type: DocumentType) -> str:
    return {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "html": "text/html",
        "txt": "text/plain",
        "json": "application/json",
    }[document_type]


def _external_relation(relations: bytes) -> bool:
    """A hyperlink is a visible address, not something that would be fetched."""
    return any(
        b'TargetMode="External"' in item and b"/hyperlink" not in item
        for item in relations.split(b"<Relationship ")
    )


def _blocks(texts: Iterable[str]) -> list[str]:
    blocks: list[str] = []
    for text in texts:
        for block in str(text).split("\n\n"):
            cleaned = "\n".join(line.strip() for line in block.splitlines() if line.strip())
            if cleaned:
                blocks.append(cleaned)
    return blocks


def _sections(pages: list[DocumentPage], blocks: list[str]) -> list[DocumentSection]:
    """Sections under recognized headings, or under short standalone lines when there is none."""
    lines = [
        (page.number, line.strip())
        for page in pages
        for line in page.text.split("\n")
        if line.strip()
    ]
    found = split_sections([line for _, line in lines])
    if len(found) == 1:
        return _sections_from_blocks(blocks)
    sections: list[DocumentSection] = []
    for section in found:
        entries = [
            DocumentEntry(
                content="\n".join(section.lines[position] for position in positions),
                pages=sorted({lines[section.origins[position]][0] for position in positions}),
            )
            for positions in split_entries(section)
        ]
        if not entries and section.name == "header":
            continue
        sections.append(
            DocumentSection(
                title=section.title or "Identificação e contato",
                kind=section.name,
                content="\n\n".join(entry.content for entry in entries),
                pages=sorted({number for entry in entries for number in entry.pages}),
                entries=entries,
            )
        )
    return sections


def _sections_from_blocks(blocks: list[str]) -> list[DocumentSection]:
    """A short block is the title of what follows it; with nothing under it, it is content."""
    found: list[tuple[str, list[str]]] = [("Conteúdo", [])]
    waiting = ""
    for block in blocks:
        short = len(block) <= 80 and "\n" not in block and not block.endswith((".", ";"))
        if waiting and short:
            found[-1][1].append(waiting)
        elif waiting:
            found.append((waiting, [block]))
        elif not short:
            found[-1][1].append(block)
        waiting = block if short else ""
    if waiting:
        found[-1][1].append(waiting)
    return [
        DocumentSection(title=title, content="\n\n".join(content))
        for title, content in found
        if content
    ]


class _VisibleTextParser(HTMLParser):
    """The lines a browser would show: a line ends at a block, not at every ``<b>`` or ``<a>``."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.links: list[str] = []
        self.active_content_count = 0
        self._ignored: list[str] = []  # active elements still open
        self._line: list[str] = []
        self._bullet = ""
        self._preformatted = 0

    @property
    def cut(self) -> bool:
        """An active element was never closed, and everything after it was left out."""
        return bool(self._ignored)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _ACTIVE_TAGS:
            self.active_content_count += 1
            if tag != "embed":  # it has no content and no end tag
                self._ignored.append(tag)
        self.active_content_count += sum(
            1
            for name, value in attrs
            if name.casefold().startswith("on")
            or (value or "").casefold().startswith("javascript:")
        )
        if self._ignored:
            return
        href = (dict(attrs).get("href") or "").strip() if tag == "a" else ""
        if href.casefold().startswith(("http://", "https://", "mailto:")):
            self.links.append(href)
        if tag in _BLOCK_TAGS:
            self._end_line()
        if tag == "li":
            self._bullet = "• "
        self._preformatted += tag == "pre"

    def handle_endtag(self, tag: str) -> None:
        if tag in self._ignored:
            del self._ignored[self._ignored.index(tag) :]
        elif not self._ignored and tag in _BLOCK_TAGS:
            self._end_line()
            if tag == "li":
                self._bullet = ""
            self._preformatted = max(0, self._preformatted - (tag == "pre"))

    def handle_data(self, data: str) -> None:
        if self._ignored:
            return
        first, *rest = data.split("\n") if self._preformatted else [data]
        self._line.append(first)
        for line in rest:
            self._end_line()
            self._line.append(line)

    def close(self) -> None:
        super().close()  # hands over the text after the last tag
        self._end_line()

    def _end_line(self) -> None:
        if text := " ".join("".join(self._line).split()):
            self.lines.append(self._bullet + text)
            self._bullet = ""
        self._line = []


__all__ = [
    "DocumentIngestionPipeline",
    "DocumentPage",
    "DocumentProvenance",
    "DocumentSection",
    "DocumentType",
    "IngestedDocument",
    "LocalDocumentIngestionPipeline",
]
