"""Reading and writing the files of a run: JSONL rows, JSON, and whole-or-nothing writes."""

import json
import os
from pathlib import Path


def read_json(path: Path) -> dict:
    return json.loads(path.read_text("utf-8"))


def read_lines(path: Path) -> list[dict]:
    """The rows of a JSONL file; split at "\\n" alone, as a text may hold other line breaks."""
    return [json.loads(line) for line in path.read_text("utf-8").split("\n") if line.strip()]


def write_whole(path: Path, text: str) -> None:
    """The file whole or not at all, so a killed run or two runs at once leave a whole file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f".{path.name}.{os.getpid()}.partial")
    partial.write_text(text, encoding="utf-8")
    os.replace(partial, path)


def write_lines(path: Path, rows: list[dict]) -> None:
    write_whole(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def read_summary(directory: Path) -> dict:
    return read_json(directory / "summary.json")


def write_summary(directory: Path, summary: dict) -> None:
    write_whole(directory / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2))
