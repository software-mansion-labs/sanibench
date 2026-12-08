"""lexedit's HerBERT legal NER, decoded as in the card's examples/inference_onnx.py (lexedit,
CC BY 4.0, https://creativecommons.org/licenses/by/4.0/), changed to read long texts whole in
windows, on the CPU."""

import sys
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jsonl_tool import run  # noqa: E402

MODEL = "lexedit/herbert-polish-legal-ner"
REVISION = "3b0f37e527cd65f863dde911ab908da6b3b2534a"
PER_THRESHOLD = 0.2
MAX_LENGTH, STRIDE = 512, 128
DEVICE = "cpu"


def info() -> dict:
    return {
        "transformers": version("transformers"),
        "torch": version("torch"),
        "model": MODEL,
        "revision": REVISION,
        "per_threshold": PER_THRESHOLD,
        "stride": STRIDE,
        "device": DEVICE,
    }


def load(args):
    import torch
    from transformers import AutoModelForTokenClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForTokenClassification.from_pretrained(MODEL, revision=REVISION)
    model.eval().to(DEVICE)
    labels = model.config.id2label

    def find(text: str, lang: str) -> list[tuple[int, int, str, float]]:
        windows = tokenizer(
            text,
            truncation=True,
            max_length=MAX_LENGTH,
            stride=STRIDE,
            return_overflowing_tokens=True,
            return_offsets_mapping=True,
            padding=True,
            return_tensors="pt",
        )
        offsets = windows.pop("offset_mapping").tolist()
        windows.pop("overflow_to_sample_mapping")
        with torch.inference_mode():
            probs = model(**windows.to(DEVICE)).logits.softmax(-1).tolist()
        pieces = zip(probs, offsets, strict=True)
        return [
            span
            for piece_probs, piece_offsets in pieces
            for span in decode(piece_probs, piece_offsets, labels)
        ]

    return find


def decode(probs, offsets, labels: dict[int, str]) -> list[tuple[int, int, str, float]]:
    """One piece's spans; a score, ours, is the mean of the probabilities that chose its tokens."""
    person = [i for i, label in labels.items() if label.endswith("-PER")]
    spans: list[list] = []
    current = None
    for token, (start, end) in zip(probs, offsets, strict=True):
        if start == end:
            current = None
            continue
        best = max(range(len(token)), key=token.__getitem__)
        label, score = labels[best], token[best]
        if label == "O" and (mass := sum(token[i] for i in person)) >= PER_THRESHOLD:
            label = "I-PER" if current and current[2] == "PER" else "B-PER"
            score = mass
        if label == "O":
            current = None
            continue
        tag, kind = label.split("-", 1)
        if tag == "B" or current is None or current[2] != kind:
            current = [start, end, kind, [score]]
            spans.append(current)
        else:
            current[1] = end
            current[3].append(score)
    return [(start, end, kind, sum(scores) / len(scores)) for start, end, kind, scores in spans]


if __name__ == "__main__":
    run(load, info)
