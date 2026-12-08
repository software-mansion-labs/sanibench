"""What an Extra run writes and records about itself: what answered, and the code that scored."""

import hashlib
import json
from pathlib import Path

from sanibench.extra.common import sessions
from sanibench.files import read_json, write_whole
from sanibench.provenance import scoring_code

EXTRA = Path(__file__).parents[1]
MANIFEST = "manifest.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def answered_by(tool, steps: list[dict]) -> dict:
    """The model and API version the LLM's replies came from (each step's `llm`); of a Velonos
    tool what its `info` records (app version, the dates of its model and commit, whether the
    checkout had changes), and the file that drove its session when it has one."""
    llm = [step["llm"] for step in steps]
    found = {
        key: sorted({one[key] for one in llm if key in one}) for key in ("model", "api_version")
    }
    answered = {key: values for key, values in found.items() if values}
    if "app_version" in (info := tool.info()):
        answered["velonos"] = {
            key: info.get(key) for key in ("app_version", "model_date", "commit_date", "dirty")
        }
    if (session := getattr(tool, "session_file", None)) is not None:
        answered["session"] = {sessions.SESSION: digest(session)}
    return answered


def code_hashes() -> dict[str, dict[str, str]]:
    return {
        "scoring": scoring_code(),
        "extra": {
            path.relative_to(EXTRA).as_posix(): digest(path) for path in sorted(EXTRA.rglob("*.py"))
        },
    }


def read_manifest(folder: Path) -> dict:
    return read_json(folder / MANIFEST)


def write_manifest(folder: Path, manifest: dict) -> None:
    write_whole(
        folder / MANIFEST,
        json.dumps({**manifest, **code_hashes()}, ensure_ascii=False, indent=2) + "\n",
    )
