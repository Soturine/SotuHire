"""Reads one PDF in its own process: stdin receives the bytes, stdout one JSON object.

PDFium is native code, is not thread-safe and cannot be interrupted, and the file comes from
anywhere. Here a hang or a crash ends this process, never the local API. Run it by path (see
``pdf_text.py``): it must not import the rest of SotuHire, so it starts fast.

Geometry only. Which column layout is a real one is decided by the caller, which knows what a
resume section looks like.
"""

from __future__ import annotations

import ctypes
import json
import re
import sys
import time
from contextlib import suppress
from dataclasses import dataclass
from functools import partial
from typing import Any

MAX_SECONDS = 20.0
MEMORY_LIMIT_BYTES = 1_500_000_000


def _limit_memory() -> None:
    try:
        import resource
    except ImportError:  # Windows: the parent's timeout and the size limits still apply
        return
    limit: Any = getattr(resource, "RLIMIT_AS", None)
    if limit is not None:
        resource.setrlimit(limit, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))  # type: ignore[attr-defined]


def _clean(text: str) -> str:
    # PDFium joins a word broken at the end of a line and marks the place with U+FFFE or U+0002.
    # Whether the hyphen belongs to the word is for the caller to say.
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\ufffe", "\x02")


_Box = tuple[float, float, float, float]  # left, bottom, right, top
# Flags of the PDF specification: 12.5.3 for annotations, 12.7.5.3 for text fields.
_HIDDEN, _NO_VIEW, _PASSWORD = 1 << 1, 1 << 5, 1 << 13


@dataclass
class _Line:
    """One line as drawn. ``indent`` is where its text starts, after the bullet if there is one."""

    text: str
    left: float
    indent: float
    right: float
    top: float  # of the first character
    bottom: float  # of the last one: a line PDFium joined at a hyphen covers two
    first_word: float  # width


_BULLET = re.compile(r"(?:[•●▪◦➢✓*·–—-]|\(?\d{1,2}[.)])\s+")
_SPACED_LETTERS = re.compile(r"[^\W\d_](?: [^\W\d_]){3,}")
_LEADS_ON = re.compile(
    r"(?:,|\b(?:a|à|ao|aos|as|às|com|da|das|de|do|dos|e|em|entre|na|nas|no|nos|o|os|ou|para|pela|"
    r"pelo|por|que|sem|um|uma|and|at|by|for|from|in|of|on|or|the|to|with))$",
    re.IGNORECASE,
)


def _line(textpage: Any, text: str, start: int) -> _Line:
    """Measure ``text``, whose first character is the character ``start`` of the page."""

    def box(offset: int) -> _Box:
        return textpage.get_charbox(start + offset, loose=True)

    bullet = _BULLET.match(text)
    body = bullet.end() if bullet else 0
    word = len(text[body:].split(maxsplit=1)[0]) if text[body:].strip() else 1
    first, last = box(0), box(len(text) - 1)
    indent = box(body)[0] if body < len(text) else first[0]
    if _SPACED_LETTERS.fullmatch(text):
        # "M A R I A  S I L V A" comes with equal spaces; the drawing tells where the words end.
        boxes = [box(offset) for offset in range(0, len(text), 2)]
        gaps = [after[0] - before[2] for before, after in zip(boxes, boxes[1:], strict=False)]
        wide = 1.6 * max(min(gaps), 0.1)
        text = text[0] + "".join(
            f"{'  ' if gap > wide else ' '}{letter}"
            for gap, letter in zip(gaps, text[2::2], strict=True)
        )
    return _Line(
        text=text,
        left=first[0],
        indent=indent,
        right=last[2],
        top=first[3],
        bottom=last[1],
        first_word=box(body + word - 1)[2] - indent,
    )


def _measured(textpage: Any, text: str, split: float | None) -> list[_Line] | None:
    """The lines of the page, cut at the gutter; ``None`` when characters cannot be matched."""
    if textpage.count_chars() != len(text):
        return None
    lines: list[_Line] = []
    for match in re.finditer(r"[^\r\n]+", text):
        pieces = [match.span()]
        if split is not None:
            cut = next(
                (
                    index
                    for index in range(*match.span())
                    if not text[index].isspace()
                    and textpage.get_charbox(index, loose=True)[0] >= split - 3
                ),
                match.end(),
            )
            pieces = [(match.start(), cut), (cut, match.end())]
        for start, end in pieces:
            piece = text[start:end]
            if written := piece.strip():
                start += len(piece) - len(piece.lstrip())
                lines.append(_line(textpage, written, start))
    return lines


def _join_wrapped(lines: list[_Line], margin: float) -> str:
    """Put back together the sentences the page was too narrow for.

    A line goes on in the next one when the next word did not fit before the margin, and the next
    line is aligned under the text of the bullet or, without a bullet, reads as a continuation.
    """
    text: list[str] = []
    previous: _Line | None = None
    indent = 0.0  # of the text the current paragraph is aligned to
    hanging = False
    for line in lines:
        marked = bool(_BULLET.match(line.text))
        if previous is not None and not marked and abs(line.left - indent) <= 2:
            height = line.top - line.bottom
            near = 0 <= previous.bottom - line.top + 0.35 * height <= 1.1 * height
            full = previous.right + 0.2 * height + line.first_word > margin
            word = line.text.split(maxsplit=1)[0]
            goes_on = hanging or (
                len(previous.text) >= 30
                and (word[0].islower() or bool(_LEADS_ON.search(previous.text)))
                and not any(mark in word[:-1] for mark in "@/.")
            )
            if near and full and goes_on:
                text[-1] = f"{text[-1]} {line.text}"
                previous = line
                continue
        text.append(line.text)
        previous, indent, hanging = line, line.indent, marked and line.indent > line.left + 3
    return "\n".join(text)


def _runs(textpage: Any) -> list[_Box]:
    """(left, bottom, right, top) of each run of text, as PDFium merges them."""
    return [textpage.get_rect(index) for index in range(textpage.count_rects())]


def _rows(runs: list[_Box]) -> list[list[Any]]:
    """Runs that share a baseline, top to bottom."""
    rows: list[list[Any]] = []
    for run in sorted(runs, key=lambda item: -(item[1] + item[3])):
        middle = (run[1] + run[3]) / 2
        if rows and rows[-1][0][1] <= middle <= rows[-1][0][3]:
            rows[-1].append(run)
        else:
            rows.append([run])
    return rows


def _gutter(runs: list[_Box], origin: float, width: float) -> float | None:
    """The x of a vertical gap that most lines respect, with enough text on both sides."""
    best: tuple[int, float] | None = None
    for start in sorted({round(run[0]) for run in runs}):
        if not 0.15 * width < start - origin < 0.85 * width:
            continue
        right = [run for run in runs if run[0] >= start - 2]
        left = [run for run in runs if run[2] <= start - 6]
        crossing = len(runs) - len(right) - len(left)
        aligned = sum(abs(run[0] - start) <= 2 for run in right)
        two_sided = len(left) >= 4 and aligned >= 4 and crossing <= 0.2 * len(runs)
        if two_sided and (best is None or aligned > best[0]):
            best = (aligned, float(start))
    return best[1] if best else None


def _page_text(
    textpage: Any, origin: float, width: float, typed: list[tuple[str, _Box]]
) -> tuple[str, list[dict[str, str]]]:
    """The text as written, and the bands of the page from top to bottom.

    A band is a full-width line, or two columns side by side.
    """
    raw_text = textpage.get_text_range()
    runs = _runs(textpage)
    split = _gutter(runs, origin, width)
    lines = _measured(textpage, raw_text, split)
    if split is None and lines is not None:
        margin = max((line.right for line in lines), default=0.0)
        return _clean(_join_wrapped(_written_on(lines, typed), margin)), []
    over = "\n".join(value for value, _place in typed)
    if split is None:
        return _clean(f"{raw_text}\n{over}"), []
    bands: list[dict[str, Any]] = []
    for row in _rows(runs):
        full = any(run[0] < split - 6 and run[2] > split + 2 for run in row)
        kind = "full" if full else "columns"
        bottom = min(run[1] for run in row)
        top = max(run[3] for run in row)
        if bands and bands[-1]["kind"] == kind:
            bands[-1]["bottom"] = min(bands[-1]["bottom"], bottom)
        else:
            bands.append({"kind": kind, "bottom": bottom, "top": top})

    middle = split - 3
    first, last = min(run[0] for run in runs) - 1, max(run[2] for run in runs) + 1

    def region(left: float, band: dict[str, Any], right: float) -> str:
        text = textpage.get_text_bounded(
            left=left, bottom=band["bottom"] - 1, right=right, top=band["top"] + 1
        )
        side = [line for line in lines or [] if left - 2 <= line.left < right]
        waiting: dict[str, list[_Line]] = {}
        for line in side:
            waiting.setdefault(line.text, []).append(line)
        written = [line.strip() for line in re.split(r"[\r\n]+", text) if line.strip()]
        found = [waiting[line].pop(0) if waiting.get(line) else None for line in written]
        if not found or None in found:
            return _clean(text).strip()
        margin = max(line.right for line in side)
        return _clean(_join_wrapped([line for line in found if line], margin))

    columns = [
        {"full": region(first, band, last)}
        if band["kind"] == "full"
        else {"left": region(first, band, middle), "right": region(middle, band, last)}
        for band in bands
    ]
    return _clean(f"{raw_text}\n{over}"), [*columns, *([{"full": _clean(over)}] if over else [])]


_TICKED, _EMPTY = "[x]", "[ ]"


def _typed_over(raw: Any, document: Any, page: Any) -> list[tuple[str, _Box]]:
    """What was typed in form fields and text boxes over the page: seen, but not page text."""
    fields = {raw.FPDF_FORMFIELD_TEXTFIELD, raw.FPDF_FORMFIELD_COMBOBOX}
    ticks = {raw.FPDF_FORMFIELD_CHECKBOX, raw.FPDF_FORMFIELD_RADIOBUTTON}
    typed: list[tuple[str, _Box]] = []
    for index in range(raw.FPDFPage_GetAnnotCount(page)):
        annotation = raw.FPDFPage_GetAnnot(page, index)
        if not annotation:
            continue
        kind = raw.FPDFAnnot_GetSubtype(annotation)
        read: Any = None
        if raw.FPDFAnnot_GetFlags(annotation) & (_HIDDEN | _NO_VIEW):
            pass
        elif kind == raw.FPDF_ANNOT_FREETEXT:
            read = partial(raw.FPDFAnnot_GetStringValue, annotation, b"Contents")
        elif (
            kind == raw.FPDF_ANNOT_WIDGET
            and document.formenv
            and raw.FPDFAnnot_GetFormFieldType(document.formenv, annotation) in fields
            and not raw.FPDFAnnot_GetFormFieldFlags(document.formenv, annotation) & _PASSWORD
        ):
            read = partial(raw.FPDFAnnot_GetFormFieldValue, document.formenv, annotation)
        elif (
            kind == raw.FPDF_ANNOT_WIDGET
            and document.formenv
            and raw.FPDFAnnot_GetFormFieldType(document.formenv, annotation) in ticks
        ):
            box = raw.FS_RECTF()
            if raw.FPDFAnnot_GetRect(annotation, ctypes.byref(box)):
                ticked = raw.FPDFAnnot_IsChecked(document.formenv, annotation)
                mark = _TICKED if ticked else _EMPTY
                typed.append((mark, (box.left, box.bottom, box.right, box.top)))
        size = read(None, 0) if read else 0
        rect = raw.FS_RECTF()
        if 2 < size <= 200_000 and raw.FPDFAnnot_GetRect(annotation, ctypes.byref(rect)):
            buffer = ctypes.create_string_buffer(size)
            read(ctypes.cast(buffer, ctypes.POINTER(raw.FPDF_WCHAR)), size)
            value = buffer.raw[: size - 2].decode("utf-16-le", errors="replace").strip()
            if value:
                typed.append((value, (rect.left, rect.bottom, rect.right, rect.top)))
        raw.FPDFPage_CloseAnnot(annotation)
    return typed


def _written_on(lines: list[_Line], typed: list[tuple[str, _Box]]) -> list[_Line]:
    """The lines with each typed value where it is seen: "Nome:" is followed by the name."""
    for value, (left, bottom, right, top) in typed:
        if value in {_TICKED, _EMPTY}:
            # A box is drawn before what it is about: "[ ] NR-10".
            after = [
                line
                for line in lines
                if line.bottom <= top and line.top >= bottom and 0 <= line.left - left <= 60
            ]
            if after:
                label = min(after, key=lambda line: line.left)
                label.text, label.left = f"{value} {label.text}", left
                continue
        beside = [
            line
            for line in lines
            if bottom <= (line.top + line.bottom) / 2 <= top and line.right <= left + 3
        ]
        if beside:
            label = max(beside, key=lambda line: line.right)
            label.text, label.right = f"{label.text} {value}", right
            continue
        below = (index for index, line in enumerate(lines) if line.top <= bottom + 3)
        lines.insert(
            next(below, len(lines)), _Line(value, left, left, right, top, bottom, right - left)
        )
    return lines


def _links(raw: Any, document: Any, page: Any) -> list[str]:
    links: list[str] = []
    position = ctypes.c_int(0)
    link = raw.FPDF_LINK()
    while raw.FPDFLink_Enumerate(page, ctypes.byref(position), ctypes.byref(link)):
        action = raw.FPDFLink_GetAction(link)
        size = raw.FPDFAction_GetURIPath(document, action, None, 0) if action else 0
        if 1 < size <= 2_048:
            buffer = ctypes.create_string_buffer(size)
            raw.FPDFAction_GetURIPath(document, action, buffer, size)
            links.append(buffer.value.decode("utf-8", errors="replace"))
        if len(links) >= 100:
            break
    return links


def _image_share(raw: Any, page: Any) -> float:
    """Share of the page covered by images. A scanner may save one page as many strips."""
    area = page.get_width() * page.get_height()
    covered = 0.0
    for image in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        left, bottom, right, top = image.get_bounds()
        covered += (right - left) * (top - bottom)
    return min(1.0, covered / area) if area else 0.0


def _unnamed_letters(raw: Any, textpage: Any) -> bool:
    """Whether some drawing inside a word has no letter in its font: it is seen, but not readable.

    Bullets and icons often have no letter either. They stand by themselves, so they do not count.
    """
    return any(
        raw.FPDFText_HasUnicodeMapError(textpage, index) == 1
        and chr(raw.FPDFText_GetUnicode(textpage, index - 1)).isalpha()
        for index in range(1, textpage.count_chars())
    )


def read(content: bytes, *, max_pages: int, max_characters: int) -> dict[str, Any]:
    import pypdfium2
    import pypdfium2.raw as raw

    started = time.monotonic()
    parser = f"pypdfium2 {pypdfium2.PYPDFIUM_INFO}"
    try:
        document = pypdfium2.PdfDocument(content)
    except pypdfium2.PdfiumError:
        code = raw.FPDF_GetLastError()
        return {"error": "encrypted" if code == raw.FPDF_ERR_PASSWORD else "invalid"}
    if raw.FPDF_GetSecurityHandlerRevision(document) != -1:
        return {"error": "encrypted"}
    with suppress(pypdfium2.PdfiumError):  # a broken form must not hide the pages
        document.init_forms()
    total = len(document)
    if total > max_pages:
        return {"error": "too_many_pages", "pages_total": total}
    pages: list[dict[str, Any]] = []
    characters = 0
    for index in range(total):
        entry: dict[str, Any] = {"number": index + 1, "text": "", "columns": [], "links": []}
        pages.append(entry)
        if time.monotonic() - started > MAX_SECONDS or characters > max_characters:
            entry["error"] = "limit"
            continue
        try:
            page = document[index]
            entry["links"] = _links(raw, document, page)
            left, _bottom, right, _top = page.get_bbox()
            textpage = page.get_textpage()
            entry["text"], entry["columns"] = _page_text(
                textpage, left, right - left, _typed_over(raw, document, page)
            )
            entry["unnamed_letters"] = _unnamed_letters(raw, textpage)
            characters += len(entry["text"])
            entry["drawn"] = next(iter(page.get_objects(max_depth=1)), None) is not None
            entry["image_share"] = _image_share(raw, page)
        except Exception as exc:  # noqa: BLE001 - one bad page must not hide the others
            entry["error"] = type(exc).__name__
    return {"parser": parser, "pages_total": total, "pages": pages}


def main() -> int:
    _limit_memory()
    max_pages, max_characters = int(sys.argv[1]), int(sys.argv[2])
    result = read(sys.stdin.buffer.read(), max_pages=max_pages, max_characters=max_characters)
    sys.stdout.buffer.write(json.dumps(result).encode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
