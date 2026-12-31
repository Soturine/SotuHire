"""Listen to the narration and time it: python hear.py <pt|en> <folder> [beat,beat]

faster-whisper transcribes every beat. The words of the script get the times of the words it heard
(``words.json``: what captions and scenes follow), ``seconds.json`` gets the length of each beat,
and every difference between what was written and what was heard is printed for a person to read.
"""

import difflib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

HERE = Path(__file__).resolve().parent


def sound(file: Path) -> np.ndarray:
    """What the model listens to: 16 kHz, one channel."""
    command = ["ffmpeg", "-v", "error", "-i", str(file), "-ac", "1", "-ar", "16000", "-f", "f32le"]
    raw = subprocess.run([*command, "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def bare(word: str) -> str:
    plain = unicodedata.normalize("NFD", word.lower())
    return re.sub(r"[^a-z0-9]", "", plain)


def timed(script: list[str], heard: list[tuple[str, float, float]], length: float) -> list[list]:
    """Each written word with the time it is said; what was heard differently shares its span."""
    match = difflib.SequenceMatcher(
        None, [bare(w) for w in script], [bare(w[0]) for w in heard], autojunk=False
    )
    out: list[list] = []
    for kind, a0, a1, b0, b1 in match.get_opcodes():
        if kind == "equal":
            out += [[script[a0 + i], *heard[b0 + i][1:]] for i in range(a1 - a0)]
        elif a1 > a0:
            start = heard[b0][1] if b0 < b1 else (out[-1][2] if out else 0.0)
            end = heard[b1 - 1][2] if b0 < b1 else (heard[b0][1] if b0 < len(heard) else length)
            step = max(end - start, 0.0) / (a1 - a0)
            out += [
                [script[a0 + i], round(start + i * step, 2), round(start + (i + 1) * step, 2)]
                for i in range(a1 - a0)
            ]
    return out


def main() -> None:
    lang, folder = sys.argv[1], Path(sys.argv[2])
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    model = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=5)
    chapters = json.loads((HERE / "../script/tour.json").read_text("utf-8"))
    words, seconds = (
        json.loads((folder / f"{name}.json").read_text("utf-8")) if only else {}
        for name in ("words", "seconds")
    )
    same = total = 0
    for beat in (beat for chapter in chapters for beat in chapter["beats"]):
        if only and beat["id"] not in only:
            continue
        file = folder / f"{beat['id']}.wav"
        info = sf.info(file)
        segments, _ = model.transcribe(
            sound(file), language=lang, word_timestamps=True, condition_on_previous_text=False
        )
        heard = [
            (w.word.strip(), round(w.start, 2), round(w.end, 2)) for s in segments for w in s.words
        ]
        script = beat[lang].split()
        seconds[beat["id"]] = round(info.duration, 3)
        words[beat["id"]] = timed(script, heard, info.duration)
        a, b = [bare(w) for w in script], [bare(w[0]) for w in heard]
        for kind, a0, a1, b0, b1 in difflib.SequenceMatcher(
            None, a, b, autojunk=False
        ).get_opcodes():
            if kind == "equal":
                same += a1 - a0
            else:
                print(f"{beat['id']}: {' '.join(a[a0:a1])!r} heard as {' '.join(b[b0:b1])!r}")
        total += len(a)
    print(f"{same} of {total} words heard as written, {sum(seconds.values()):.0f} s")
    for name, data in (("words", words), ("seconds", seconds)):
        (folder / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main()
