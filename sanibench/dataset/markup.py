"""The `[[value|label]]` marks and the header of a record file, read into text, labels and meta."""

import re

from sanibench.dataset.records import Span

_TAG = re.compile(r"\[\[(?P<value>[^\[\]|]+)\|(?P<label>[^\[\]|]+)\]\]")
_ENTITY = re.compile(r"[a-z][0-9]+")


def parse_marked(marked: str) -> tuple[str, list[Span]]:
    """The plain text and its labels (`value|label/subtype@entity`); a value with spaces around it
    is a slip of the selection."""
    parts: list[str] = []
    spans: list[Span] = []
    offset = cursor = 0
    for match in _TAG.finditer(marked):
        plain = marked[cursor : match.start()]
        parts.append(plain)
        offset += len(plain)
        value = match["value"]
        label, _, entity = match["label"].partition("@")
        label, _, subtype = label.partition("/")
        if (entity and not _ENTITY.fullmatch(entity)) or value != value.strip():
            raise ValueError(f"malformed label {match.group(0)!r}: value|label/subtype@entity")
        spans.append(
            Span(offset, offset + len(value), label, entity=entity or None, subtype=subtype or None)
        )
        parts.append(value)
        offset += len(value)
        cursor = match.end()
    parts.append(marked[cursor:])
    return "".join(parts), spans


def parse_document(source: str) -> tuple[dict, str]:
    """A header must open the file with a bare --- line, or it would reach the tool as text; a
    line without `:` and a key given twice are refused, as the second would overwrite the first
    unseen."""
    if not source.startswith("---\n"):
        if source.lstrip().split("\n", 1)[0].strip() == "---":
            raise ValueError("a header must open the file with a bare --- line")
        return {}, source.strip("\n")
    head, separator, body = source[4:].partition("\n---\n")
    if not separator:
        raise ValueError("a header opened with --- is never closed")
    meta: dict = {}
    for line in head.splitlines():
        if not line.strip():
            continue
        key, colon, value = line.partition(":")
        if not colon:
            raise ValueError(f"header line {line.strip()!r} has no ':'")
        *path, leaf = key.strip().split(".")
        target = meta
        for part in path:
            target = target.setdefault(part, {})
            if not isinstance(target, dict):
                raise ValueError(f"header key {key.strip()!r}: {part} has a value of its own")
        if leaf in target:
            raise ValueError(f"header key {key.strip()!r} is given twice")
        target[leaf] = value.strip()
    return meta, body.strip("\n")
