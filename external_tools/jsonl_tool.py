"""The external tools' JSONL loop (external_tools/README.md): find(text, lang) -> spans or text.
Each tool has its own environment: these imports must need no third-party package."""

import argparse
import json
import operator
from collections.abc import Callable

Found = list[tuple[int, int, str, float | None]]


def run(
    load: Callable[[argparse.Namespace], Callable[[str, str], Found | str]],
    info: Callable[[], dict],
) -> None:
    """An answer is ASCII-escaped, so that a lone surrogate in it cannot stop the program, and
    flushed per line, so that what was written survives a kill."""
    parser = _parser()
    args = parser.parse_args()
    if args.info:
        given = {} if args.classes is None else {"classes": sorted(args.classes)}
        given |= {} if args.settings is None else {"settings": args.settings}
        print(json.dumps({**info(), **given}))
        return
    if not (args.input and args.output):
        parser.error("input and output are required")
    find = load(args)
    with open(args.input, encoding="utf-8") as source:
        rows = [json.loads(line) for line in source]
    with open(args.output, "w", encoding="utf-8") as target:
        for row in rows:
            target.write(json.dumps(_answer(find, row)) + "\n")
            target.flush()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", nargs="?", help="JSONL with id, text and lang")
    parser.add_argument("output", nargs="?", help="JSONL with id and spans or text, or an error")
    parser.add_argument("--info", action="store_true", help="print versions as JSON and exit")
    parser.add_argument(
        "--classes",
        type=lambda given: frozenset(name for name in given.split(",") if name),
        help="the tool's classes its tier turns on, comma-separated",
    )
    parser.add_argument(
        "--settings", type=json.loads, help="the tool's settings in its tier, as JSON"
    )
    return parser


def _answer(find, row: dict) -> dict:
    """One record's answer, its spans or its text."""
    try:
        found = find(row["text"], row["lang"])
        answer = {"text": found} if isinstance(found, str) else {"spans": _plain(found)}
    except Exception as exc:
        return {"id": row["id"], "status": "error", "error": f"{type(exc).__name__}: {exc}"}
    return {"id": row["id"], **answer}


def _plain(found: Found) -> list[list]:
    """The spans as JSON takes them (a model may give numpy numbers; a float offset is refused)."""
    return [
        [
            operator.index(start),
            operator.index(end),
            str(label),
            None if score is None else float(score),
        ]
        for start, end, label, score in found
    ]
