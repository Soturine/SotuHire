"""Reads the text drawn in some pages of a PDF, in its own process and without the network.

Runs only when the optional extra ``ocr`` is installed and a page has no text of its own. Called by
path, like ``pdf_worker.py``: stdin receives the bytes, stdout one JSON object. A page that could
not be read, or that the time did not reach, is simply not in the answer.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import socket
import sys
import time
from pathlib import Path
from typing import Any

MAX_SECONDS = 60.0
MAX_PAGES = 10
MINIMUM_SCORE = 0.5  # below it the letters are noise, and the line is left out
DOUBTFUL_SCORE = 0.8
DOUBTFUL_SHARE = 0.2  # of the lines of a page: from here on the image is too poor to rely on
_POINTS_TO_PIXELS = 2.5  # 180 dpi
_MAX_SIDE = 3_000


def _refuse(*_: object, **__: object) -> None:
    raise OSError("The text of a resume never leaves this computer.")


def _pdf_worker() -> Any:
    spec = importlib.util.spec_from_file_location(
        "sotuhire_pdf_worker", Path(__file__).with_name("pdf_worker.py")
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up
    spec.loader.exec_module(module)
    return module


def layout(
    found: list[tuple[str, tuple[float, float, float, float]]], width: float
) -> tuple[str, list[dict[str, str]]]:
    """The text line by line and, with a gutter, the bands of two columns ``pdf_text`` decides on.

    Boxes are (left, bottom, right, top) in points, growing upwards as in a PDF.
    """
    geometry = _pdf_worker()
    texts = {box: text for text, box in found}
    rows = [sorted(row) for row in geometry._rows(list(texts))]

    def written(boxes: list[Any]) -> str:
        return " ".join(texts[box] for box in boxes)

    text = "\n".join(map(written, rows))
    split = geometry._gutter(list(texts), 0.0, width)
    if split is None:
        return text, []
    bands: list[dict[str, str]] = []
    for row in rows:
        if any(box[0] < split - 6 and box[2] > split + 2 for box in row):
            bands.append({"full": written(row)})
            continue
        sides = {
            "left": written([box for box in row if box[0] < split - 3]),
            "right": written([box for box in row if box[0] >= split - 3]),
        }
        if bands and "left" in bands[-1]:
            for side, value in sides.items():
                bands[-1][side] = "\n".join(filter(None, [bands[-1][side], value]))
        else:
            bands.append(sides)
    return text, bands


def read(content: bytes, numbers: list[int]) -> dict[str, Any]:
    import pypdfium2
    from rapidocr import RapidOCR  # pyright: ignore[reportMissingImports]

    logging.disable(logging.CRITICAL)  # its log quotes nothing, but nobody reads it here
    started = time.monotonic()
    # Its answer has four declared types; the default steps give one. It would leave out the lines
    # it could not read without saying so: here they are counted.
    engine: Any = RapidOCR(params={"Global.text_score": 0.0})
    document: Any = pypdfium2.PdfDocument(content)
    pages: list[dict[str, Any]] = []
    for number in numbers[:MAX_PAGES]:
        if time.monotonic() - started > MAX_SECONDS:
            break
        page = document[number - 1]
        width, height = page.get_size()
        scale = min(_POINTS_TO_PIXELS, _MAX_SIDE / max(width, height))
        answer = engine(page.render(scale=scale).to_numpy())
        if answer.txts is None:
            continue
        found = []
        scores = [score for text, score in zip(answer.txts, answer.scores, strict=True) if text]
        doubtful = sum(score < DOUBTFUL_SCORE for score in scores)
        for text, corners, score in zip(answer.txts, answer.boxes, answer.scores, strict=True):
            xs, ys = [float(x) / scale for x, _ in corners], [float(y) / scale for _, y in corners]
            if score >= MINIMUM_SCORE and text.strip():
                box = (min(xs), height - max(ys), max(xs), height - min(ys))
                found.append((text.strip(), box))
        if found:
            text, columns = layout(found, width)
            in_part = min(scores) < MINIMUM_SCORE or doubtful >= DOUBTFUL_SHARE * len(scores)
            pages.append({"number": number, "text": text, "columns": columns, "in_part": in_part})
    return {"pages": pages}


def main() -> int:
    socket.socket.connect = _refuse  # type: ignore[method-assign, assignment]
    socket.getaddrinfo = _refuse  # type: ignore[assignment]
    result = read(sys.stdin.buffer.read(), [int(number) for number in sys.argv[1].split(",")])
    sys.stdout.buffer.write(json.dumps(result).encode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
