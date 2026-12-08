"""NVIDIA GLiNER-PII, asked for the classes its tier turns on, in overlapping windows it reads
whole; a window it would cut fails the record."""

import re
import sys
import warnings
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jsonl_tool import run  # noqa: E402

MODEL = "nvidia/gliner-PII"
REVISION = "bd23e8ef4425fd04e34c5204ab49ffaa706eae79"
THRESHOLD = 0.5
WINDOW = 350
OVERLAP = 50
DEVICE = "cpu"
_WORD = re.compile(r"\w+(?:[-_]\w+)*|\S")


def info() -> dict:
    return {
        "gliner": version("gliner"),
        "model": MODEL,
        "revision": REVISION,
        "threshold": THRESHOLD,
        "device": DEVICE,
    }


def load(args):
    labels = sorted(args.classes)
    from gliner import GLiNER

    warnings.filterwarnings("error", message="Sentence of length")
    model = GLiNER.from_pretrained(MODEL, revision=REVISION, map_location=DEVICE)
    return lambda text, lang: find(model, text, labels)


def find(model, text: str, labels: list[str]) -> list[tuple[int, int, str, float]]:
    found = []
    for offset, piece in windows(text):
        for entity in model.predict_entities(piece, labels, threshold=THRESHOLD):
            start, end = offset + entity["start"], offset + entity["end"]
            found.append((start, end, entity["label"], float(entity["score"])))
    return found


def windows(text: str) -> list[tuple[int, str]]:
    starts = [match.start() for match in _WORD.finditer(text)]
    pieces = []
    for first in range(0, len(starts), WINDOW - OVERLAP):
        after = first + WINDOW
        end = starts[after] if after < len(starts) else len(text)
        pieces.append((starts[first], text[starts[first] : end]))
        if after >= len(starts):
            break
    return pieces


if __name__ == "__main__":
    run(load, info)
