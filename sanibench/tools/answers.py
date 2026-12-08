"""The answers of a tool: asking for them, saving them (outputs.jsonl) in its folder of the run and
reading them back. An error keeps few characters: the report quotes it, and a tool must not put
record text in it."""

import hashlib
import re
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from sanibench.dataset.profiles import counted_records
from sanibench.dataset.records import Record
from sanibench.files import read_lines, write_lines
from sanibench.text import SHORT, contains, normalize
from sanibench.tools.base import BaseTool, Item, Sanitized, described, failed, masked
from sanibench.tools.setup import Setup

ERROR_LENGTH = 200
OUTPUTS = "outputs.jsonl"


def sanitize_all(
    tool: BaseTool, items: list[Item], labelled: dict[str, list[str]] | None = None
) -> dict[str, Sanitized]:
    """The tool's answer to each (key, text, lang); `labelled`: values an error must not quote."""
    if not items:
        return {}
    labelled = labelled or {}
    try:
        outputs = tool.sanitize_batch(items)
    except Exception as exc:
        outputs = {key: failed(exc) for key, _, _ in items}
    return {key: _readable(result, labelled.get(key, [])) for key, result in outputs.items()}


def readable_error(error: str | Exception, values: Sequence[str] = ()) -> str:
    """The error as one line fit to publish: `values` it quotes (`text.contains`) are
    left out, the rest cut to ERROR_LENGTH."""
    error = described(error).encode("utf-8", "backslashreplace").decode("utf-8")
    error = " ".join(error.replace(str(Path.home()), "~").split())
    if error and any(len(normalize(v)) >= SHORT and contains(error, v) for v in values):
        kind = re.match(r"[\w.]+(?=:)", error)
        error = f"{kind[0] if kind else 'An error'}, its message left out: it may quote the record"
    return error if len(error) <= ERROR_LENGTH else error[: ERROR_LENGTH - 1] + "…"


def write_outputs(directory: Path, records: list[Record], outputs: dict[str, Sanitized]) -> None:
    """Write the answers, in the order of `records`."""
    rows = []
    for record in records:
        out = outputs[record.id]
        row = {"id": record.id, "key": _text_key(record), "status": out.status, "text": out.text}
        if out.error:
            row["error"] = out.error
        if out.spans is not None:
            row["spans"] = out.spans
        rows.append(row)
    write_lines(directory / OUTPUTS, rows)


def saved_answers(
    folder: Path, records: list[Record], setup: Setup
) -> tuple[list[Record], dict[str, Sanitized]]:
    """The records a section counts and its saved answers by record, each written again from its
    spans under the section's classes. A record with no saved answer is refused: the tool is to
    be run again."""
    counting = counted_records(records, setup.profile)
    saved = _saved(folder)
    answers = {}
    for record in counting:
        if (key := (record.id, _text_key(record))) in saved:
            answers[record.id] = _remasked(saved[key], record.text, setup)
    if missing := [r.id for r in counting if r.id not in answers]:
        raise ValueError(
            f"{folder.name}: {len(missing)} of {len(counting)} records have no saved answer: "
            "run it again"
        )
    return counting, answers


def _readable(result: Sanitized, values: list[str]) -> Sanitized:
    """Fails a record, not the run, on text UTF-8 cannot hold; makes its error fit to publish."""
    try:
        result.text.encode("utf-8")
    except UnicodeEncodeError as exc:
        result = failed(exc)
    return replace(result, error=readable_error(result.error, values))


def _text_key(record: Record) -> str:
    """What a tool was asked: the text and its language; a saved answer counts for the same."""
    return hashlib.sha256(f"{record.lang}\0{record.text}".encode()).hexdigest()


def _saved(directory: Path) -> dict[tuple[str, str], Sanitized]:
    """A tool folder's answers by (record, `_text_key`)."""
    path = directory / OUTPUTS
    rows = read_lines(path) if path.exists() else []
    return {
        (row["id"], row["key"]): Sanitized(
            row["text"], row["status"], row.get("error", ""), row.get("spans")
        )
        for row in rows
    }


def _remasked(out: Sanitized, text: str, setup: Setup) -> Sanitized:
    """The answer with its text written again from its saved spans, as a run writes it now; spans
    a run would have refused (a label outside the tool's map too) fail the record again."""
    if out.status != "ok" or out.spans is None:
        return out
    return masked(text, out.spans, setup.classes, setup.known, "the saved answer")
