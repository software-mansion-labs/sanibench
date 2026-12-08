"""A tool and its answer; spans get one mask whatever the tool (docs/METRICS.md, "Placeholders").
A tool's own environment loads this module, so it has no third-party imports."""

import re
from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

from sanibench.tools.setup import COMMON, ToolUnavailable, resolve

Item = tuple[str, str, str]
_MASK = "[REDACTED]"
_WORD = re.compile(r"\w")


@dataclass(frozen=True)
class Sanitized:
    """An answer: a text, or spans (None for a text answer, [] when a span tool found nothing), with
    its status and error."""

    text: str
    status: Literal["ok", "error"] = "ok"
    error: str = ""
    spans: list[list] | None = None


def described(error: str | Exception) -> str:
    """An exception named with its message; a text as it is."""
    return f"{type(error).__name__}: {error}" if isinstance(error, Exception) else error


def failed(error: str | Exception) -> Sanitized:
    """A record the tool did not answer."""
    return Sanitized("", status="error", error=described(error))


class BaseTool:
    """A tool as a section sets it up; it answers by `sanitize` or `sanitize_batch`."""

    keys: frozenset[str] = frozenset()
    needs_map = False

    def __init__(self, name: str, config):
        """A key neither common to every section nor the tool's own (`keys`) is refused: a typo
        ("threshhold") would run the tool with its default and say nothing."""
        setup = resolve(name, config.tool(name))
        if unknown := sorted(set(setup.options) - COMMON - self.keys):
            known = ", ".join(sorted(COMMON | self.keys))
            raise ToolUnavailable(
                f"tools.{name}: unknown setting {', '.join(unknown)}; known: {known}"
            )
        if self.needs_map and setup.map is None:
            raise ToolUnavailable(f"tools.{name}: no map {name!r} in sanibench/tools/maps")
        self.name, self.config, self.options = name, config, setup.options
        self.tier, self.map, self.profile = setup.tier, setup.map, setup.profile
        self.classes, self.settings, self.known = setup.classes, setup.settings, setup.known

    def sanitize(self, text: str, lang: str) -> Sanitized:
        """The answer to one text."""
        raise NotImplementedError

    def sanitize_batch(self, items: list[Item]) -> dict[str, Sanitized]:
        """The answer to each (key, text, lang); a record the tool fails on fails alone."""
        answers = {}
        for key, text, lang in items:
            try:
                answers[key] = self.sanitize(text, lang)
            except Exception as exc:
                answers[key] = failed(exc)
        return answers

    def info(self) -> dict:
        """What the report records of the tool, beyond its set-up."""
        return {}


def masked(
    text: str,
    spans,
    classes: Collection[str] | None,
    known: Collection[str] | None = None,
    source: str = "the tool's output",
) -> Sanitized:
    """The answer of a tool that gives spans: `text` with a placeholder per span of a class on
    (None: all), or an error where the spans, read from `source`, are none of `text`'s."""
    if fault := spans_fault(text, spans, known):
        return failed(f"{fault} in {source}")
    return Sanitized(from_spans(text, spans, classes), spans=spans)


def spans_fault(text: str, spans, known: Collection[str] | None) -> str:
    """Why `spans` is not [start, end, label, score] lists inside `text`, or "". A label outside
    `known` (None: a tool without a map) is a tool that changed under its map."""
    if not isinstance(spans, list):
        return "spans is not a list"
    for span in spans:
        if not (isinstance(span, list) and len(span) == 4):
            return "a span is not [start, end, label, score]"
        start, end, label, _ = span
        if not all(isinstance(n, int) for n in (start, end)):
            return "a span's start and end are not whole numbers"
        if not 0 <= start <= end <= len(text) or not isinstance(label, str):
            return "a span is not a labelled part of the text"
        if known is not None and label not in known:
            return f"a span's label {label!r} is not in the tool's map"
    return ""


def from_spans(text: str, spans: list[list], classes: Collection[str] | None) -> str:
    """The text with a mask per span of a class on (None: all), widened to whole words; spans that
    overlap make one mask, and a span of no length none."""
    widened = sorted(
        _whole_words(text, start, end)
        for start, end, label, _ in spans
        if start < end and (classes is None or label in classes)
    )
    parts, cursor = [], 0
    for start, end in widened:
        if start < cursor:
            cursor = max(cursor, end)
        else:
            parts += [text[cursor:start], _MASK]
            cursor = end
    parts.append(text[cursor:])
    return "".join(parts)


def _whole_words(text: str, start: int, end: int) -> tuple[int, int]:
    """The span widened to the words it cuts ("Em" of "Emma")."""
    while 0 < start and _WORD.match(text[start - 1]) and _WORD.match(text[start]):
        start -= 1
    while end < len(text) and _WORD.match(text[end - 1]) and _WORD.match(text[end]):
        end += 1
    return start, end
