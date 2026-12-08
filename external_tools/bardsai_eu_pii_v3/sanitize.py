"""bards.ai EU PII v3 through pii_detector.py, the decoder its repository ships, on the CPU."""

import importlib.util
import sys
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jsonl_tool import run  # noqa: E402

MODEL = "bardsai/eu-pii-anonimization-multilang-v3"
REVISION = "091984b5fbce4c161abc4776ed0f4e3206e1b374"
FILES = ["*.json", "model.safetensors", "pii_detector.py"]
DEVICE = "cpu"


def info() -> dict:
    return {
        "transformers": version("transformers"),
        "torch": version("torch"),
        "model": MODEL,
        "revision": REVISION,
        "decoder": "pii_detector.py of the snapshot",
        "device": DEVICE,
    }


def load(args):
    """Nothing is written into the model's snapshot: the decoder is imported without bytecode."""
    from huggingface_hub import snapshot_download

    path = Path(snapshot_download(MODEL, revision=REVISION, allow_patterns=FILES))
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("pii_detector", path / "pii_detector.py")
    decoder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    detector = decoder.PIIDetector(str(path), device=DEVICE)
    return lambda text, lang: spans(detector.predict(text))


def spans(predicted: list[dict]) -> list[tuple]:
    """The decoder's character spans as (start, end, label, None): it gives no score."""
    return [(span["start"], span["end"], span["label"], None) for span in predicted]


if __name__ == "__main__":
    run(load, info)
