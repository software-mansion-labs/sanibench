"""OpenAI Privacy Filter at a pinned checkpoint, on the CPU, with a context window that reads
every text whole."""

import json
import sys
from importlib.metadata import distribution, version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jsonl_tool import run  # noqa: E402

MODEL = "openai/privacy-filter"
REVISION = "7ffa9a043d54d1be65afb281eddf0ffbe629385b"
DEVICE = "cpu"
CONTEXT = 128000


def info() -> dict:
    origin = json.loads(distribution("opf").read_text("direct_url.json") or "{}")
    return {
        "opf": version("opf"),
        "commit": origin.get("vcs_info", {}).get("commit_id"),
        "model": MODEL,
        "revision": REVISION,
        "device": DEVICE,
        "context_window": CONTEXT,
    }


def load(args):
    from huggingface_hub import snapshot_download
    from opf import OPF

    path = Path(snapshot_download(MODEL, revision=REVISION, allow_patterns=["original/*"]))
    model = OPF(model=path / "original", device=DEVICE, context_window_length=CONTEXT)
    return lambda text, lang: from_result(model.redact(text).to_dict(), text)


def from_result(result: dict, text: str) -> list[tuple[int, int, str, None]]:
    """The spans of OPF's published result schema, whose offsets must be into the text asked."""
    if result["text"] != text:
        raise ValueError("OPF's result holds another text than the one asked")
    return [(span["start"], span["end"], span["label"], None) for span in result["detected_spans"]]


if __name__ == "__main__":
    run(load, info)
