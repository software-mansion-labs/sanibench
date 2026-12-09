"""Stage 1: the verdict of every label of an answer, and the facts of every token."""

from typing import NamedTuple

from sanibench.dataset.records import Record
from sanibench.scoring.textmatch import (
    Context,
    Place,
    align,
    blank_placeholders,
    bracketed_labels,
    free_word,
    important,
    kept_words,
    leads,
    part_left,
    rule,
    tokens,
    type_blanked,
    unmatched,
    wholly_left,
    window,
)
from sanibench.text import canonical
from sanibench.tools.base import Sanitized

MASKED = "masked"


def judged(
    record: Record, out: Sanitized, kinds: list[str]
) -> tuple[list[dict], list[tuple[int, int]]]:
    """Stage 1, free of policy: verdicts and tokens kept; `kinds` are the labels' `rules`. The
    words that name a placeholder's type (`type_blanked`) are no words of the text."""
    output = bracketed_labels(canonical(out.text), record.text)
    named = type_blanked(output, record.text)
    aligned = _align(record, named) if out.status == "ok" else NOTHING
    rows = _verdicts(record, out, output, named, aligned, kinds)
    return rows, aligned.kept


class Aligned(NamedTuple):
    """The output aligned to the record; `plain_*` align `blanked`, where "[X]" holds no word."""

    kept: list[tuple[int, int]]
    anchors: list
    blanked: str
    plain_kept: list[tuple[int, int]]
    plain_anchors: list


NOTHING = Aligned([], [], "", [], [])


def _align(record: Record, output: str) -> Aligned:
    labelled = [(s.start, s.end) for s in record.spans]
    kept, anchors = align(record.text, output, labelled)
    blanked = blank_placeholders(output, record.text)
    plain_kept, plain_anchors = kept, anchors
    if any(output[a[2] : a[3]] != blanked[a[2] : a[3]] for a in anchors):
        plain_kept, plain_anchors = align(record.text, blanked, labelled)
    return Aligned(kept, anchors, blanked, plain_kept, plain_anchors)


def _verdicts(
    record: Record, out: Sanitized, output: str, named: str, aligned: Aligned, kinds: list[str]
) -> list[dict]:
    """The verdict of every mention: whole when every word that tells is kept at its place, else
    in part by `part_left`, else masked. A mention to keep is masked unless every word of it is kept
    at its place; a failure is no answer to judge."""
    if out.status == "error":
        return [{"masked": None, "reason": "failed"} for _ in record.spans]
    context = Context(record.text, aligned.kept, record.lang == "pl")
    bare = unmatched(named, record.text, aligned.anchors)
    rows = []
    for span, kind in zip(record.spans, kinds, strict=True):
        start, end = span.start, span.end
        place = Place(
            window(output, aligned.anchors, start, end),
            window(bare, aligned.anchors, start, end),
        )
        reason = (
            "whole_kept"
            if wholly_left(record.text, start, end, kind, aligned.kept)
            else part_left(context, start, end, kind, place)
        )
        plain = window(aligned.blanked, aligned.plain_anchors, start, end)
        left, words = kept_words(record.text, start, end, kind, aligned.plain_kept, plain)
        rows.append({"masked": left < words, "reason": reason or MASKED})
    return rows


def rules(record: Record) -> list[str]:
    """Each label's rule (`textmatch.rule`)."""
    return [rule(s.label, record.value(s)) for s in record.spans]


class Token(NamedTuple):
    """A word or number of the record, whatever the policies. A token points at someone by the leak
    rule (`important`): not "ul.", "+48"."""

    owner: int | None
    points: bool
    masked: bool
    free: bool


def token_facts(
    record: Record, status: str, kept: list[tuple[int, int]], kinds: list[str]
) -> list[Token]:
    """The facts of every word and number of the record; `kinds` as in `judged`. A token across
    a label's edge ("2024FV", "2024r.") belongs to the label holding more of it, the first on a
    tie, and is kept when that label's part is ("2024" in "02.01.2024[X]"). A failure masks no
    token: it fails closed."""
    left, endings, spans = set(kept), record.lang == "pl", record.spans
    pointing = [
        set(important(record.text, s.start, s.end, kind, endings))
        for s, kind in zip(spans, kinds, strict=True)
    ]
    opening = leads(record.text, spans, kinds)
    facts = []
    for start, end in tokens(record.text):
        touching = [i for i, s in enumerate(spans) if s.start < end and start < s.end]
        owner = max(
            touching,
            key=lambda i: min(end, spans[i].end) - max(start, spans[i].start),
            default=None,
        )
        own = (
            (start, end)
            if owner is None
            else (max(start, spans[owner].start), min(end, spans[owner].end))
        )
        masked = status == "ok" and (start, end) not in left and own not in left
        points = owner is not None and (start, end) in pointing[owner]
        free = (
            (start, end) in opening
            if owner is None
            else free_word(record.text[start:end], kinds[owner])
        )
        facts.append(Token(owner, points, masked, free))
    return facts


def token_sums(facts: list[Token], group_of: list[int], size: int) -> tuple[list, list, int]:
    """Pointing and counted tokens per group (`group_of[label]`), and the count outside labels."""
    point, every, outside = [0] * size, [0] * size, 0
    for token in facts:
        if token.free:
            continue
        if token.owner is None:
            outside += 1
        else:
            point[group_of[token.owner]] += token.points
            every[group_of[token.owner]] += 1
    return point, every, outside
