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
import sys
import time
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
    # PDFium marks a hyphenated line break with U+FFFE or U+0002.
    return (
        text.replace("\r\n", "\n").replace("\r", "\n").replace("\ufffe", "-").replace("\x02", "-")
    )


def _runs(textpage: Any) -> list[tuple[float, float, float, float]]:
    """(left, bottom, right, top) of each run of text, as PDFium merges them."""
    return [textpage.get_rect(index) for index in range(textpage.count_rects())]


def _rows(runs: list[tuple[float, float, float, float]]) -> list[list[Any]]:
    """Runs that share a baseline, top to bottom."""
    rows: list[list[Any]] = []
    for run in sorted(runs, key=lambda item: -(item[1] + item[3])):
        middle = (run[1] + run[3]) / 2
        if rows and rows[-1][0][1] <= middle <= rows[-1][0][3]:
            rows[-1].append(run)
        else:
            rows.append([run])
    return rows


def _gutter(runs: list[tuple[float, float, float, float]], width: float) -> float | None:
    """The x of a vertical gap that most lines respect, with enough text on both sides."""
    best: tuple[int, float] | None = None
    for start in sorted({round(run[0]) for run in runs}):
        if not 0.15 * width < start < 0.85 * width:
            continue
        right = [run for run in runs if run[0] >= start - 2]
        left = [run for run in runs if run[2] <= start - 6]
        crossing = len(runs) - len(right) - len(left)
        aligned = sum(abs(run[0] - start) <= 2 for run in right)
        two_sided = len(left) >= 4 and aligned >= 4 and crossing <= 0.2 * len(runs)
        if two_sided and (best is None or aligned > best[0]):
            best = (aligned, float(start))
    return best[1] if best else None


def _columns(textpage: Any, width: float) -> list[dict[str, str]]:
    """Bands of the page from top to bottom: a full-width line, or two columns side by side."""
    runs = _runs(textpage)
    split = _gutter(runs, width)
    if split is None:
        return []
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

    def region(left: float, band: dict[str, Any], right: float) -> str:
        return _clean(
            textpage.get_text_bounded(
                left=left, bottom=band["bottom"] - 1, right=right, top=band["top"] + 1
            )
        ).strip()

    middle = split - 3
    return [
        {"full": region(0, band, width)}
        if band["kind"] == "full"
        else {"left": region(0, band, middle), "right": region(middle, band, width)}
        for band in bands
    ]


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
    """Share of the page covered by its largest image."""
    area = page.get_width() * page.get_height()
    largest = 0.0
    for image in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        left, bottom, right, top = image.get_bounds()
        largest = max(largest, (right - left) * (top - bottom))
    return largest / area if area else 0.0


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
            textpage = page.get_textpage()
            entry["text"] = _clean(textpage.get_text_range())
            characters += len(entry["text"])
            entry["drawn"] = next(iter(page.get_objects(max_depth=1)), None) is not None
            entry["image_share"] = _image_share(raw, page)
            entry["columns"] = _columns(textpage, page.get_width())
            entry["links"] = _links(raw, document, page)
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
