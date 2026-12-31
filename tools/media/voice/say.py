"""Narrate the tour: python say.py <pt|en> <folder> [beat,beat]

Kokoro-82M (Apache-2.0) runs on the CPU with voices that ship with it; no real person is imitated.
``script/say.json`` tells it how to say the names it would misread.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

HERE = Path(__file__).resolve().parent
VOICES = {"pt": ("p", "pm_alex", 0.93), "en": ("a", "af_heart", 0.95)}
RATE = 24_000


def main() -> None:
    lang, folder = sys.argv[1], Path(sys.argv[2])
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    code, voice, speed = VOICES[lang]
    folder.mkdir(parents=True, exist_ok=True)
    chapters = json.loads((HERE / "../script/tour.json").read_text("utf-8"))
    say = json.loads((HERE / "../script/say.json").read_text("utf-8"))[lang]
    read = KPipeline(lang_code=code, repo_id="hexgrad/Kokoro-82M", device="cpu")
    for beat in (beat for chapter in chapters for beat in chapter["beats"]):
        if only and beat["id"] not in only:
            continue
        text = beat[lang]
        for written, spoken in say.items():
            text = re.sub(rf"(?<!\w){written}(?!\w)", spoken, text)
        sound = np.concatenate(
            [part.audio.numpy() for part in read(text, voice=voice, speed=speed)]
        )
        sf.write(folder / f"{beat['id']}.wav", sound, RATE)


if __name__ == "__main__":
    main()
