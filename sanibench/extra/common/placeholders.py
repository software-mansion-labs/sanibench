"""Reading what a tool wrote in place of a name: its placeholder, and who shares one."""

import re
from collections import defaultdict
from typing import NamedTuple

from sanibench.dataset.records import Record, Span
from sanibench.scoring.leakage import MASKED, judged, rules
from sanibench.scoring.textmatch import align, placeholders_only, stretch, window
from sanibench.text import canonical
from sanibench.tools.base import Sanitized

_TOKEN = re.compile(r"\[[^\[\]]*\]|<[^<>]*>")
ONE_MENTION = "one_mention"
NOT_MASKED = "not_masked"
UNREAD = "unread"


class Place(NamedTuple):
    """What the output has at a mention's place: whether the benchmark judges the mention masked,
    the placeholder at its ordinal place among those of the window (None when the window does not
    hold one for each labelled mention it shows), the window's text, and whether the place holds
    more than one placeholder (known only when no other labelled mention shares the window)."""

    masked: bool
    own: str | None
    text: str
    broken: bool


class EntityReading(NamedTuple):
    left_out: str | None
    split: bool
    merged: bool
    broken: bool

    @property
    def wrong(self) -> bool:
        return self.split or self.merged or self.broken


def placeholder_tokens(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text) if placeholders_only(t) and any(c.isalnum() for c in t)]


def places(turn: Record, output: str) -> list[Place]:
    """A `Place` for each labelled span of the turn."""
    shown = canonical(output)
    _, anchors = align(turn.text, shown, [(span.start, span.end) for span in turn.spans])
    verdicts, _ = judged(turn, Sanitized(output), rules(turn))
    found = []
    for span, verdict in zip(turn.spans, verdicts, strict=True):
        own, broken = _read(turn, shown, anchors, span)
        found.append(
            Place(
                verdict["reason"] == MASKED,
                own,
                window(shown, anchors, span.start, span.end),
                broken,
            )
        )
    return found


def placeholders_in(turn: Record, output: str) -> list[str | None]:
    """Per labelled span of the turn, the one placeholder `output` holds in its place when the
    benchmark judges the mention masked; None when it does not or the place cannot be read."""
    return [place.own if place.masked else None for place in places(turn, output)]


def _read(turn: Record, shown: str, anchors: list, span: Span) -> tuple[str | None, bool]:
    """The placeholder of a span among those of its window, and whether its own place holds several.
    The window holds one for each labelled span with a token in the stretch it shows, and the
    span's is at its place in reading order. Where other labelled spans share the stretch and the
    count does not fit, the place cannot be told."""
    low, high = stretch(anchors, span.start, span.end)
    high = len(turn.text) if high < 0 else high
    before = sum(low < other.end <= span.start for other in turn.spans)
    after = sum(span.end <= other.start < high for other in turn.spans)
    found = placeholder_tokens(window(shown, anchors, span.start, span.end))
    if len(found) == before + after + 1:
        return found[before], False
    return None, before == after == 0 and len(found) > 1


def shares(mentions: list[tuple[str, Place]]) -> dict[str, EntityReading]:
    """Each entity's reading. Left out: one mention, a mention not judged masked, or a place that
    cannot be read (a deletion, or a window shared with other mentions whose count does not fit)
    in an entity with no other fault. Else split when its read mentions hold several placeholders,
    merged when one of them is at the place of another entity too (whatever the verdict of that
    mention), and broken when a place of it holds several placeholders. An unread place hides
    neither."""
    placed: dict[str, list[Place]] = defaultdict(list)
    owners: dict[str, set[str]] = defaultdict(set)
    for entity, place in mentions:
        placed[entity].append(place)
        if place.own:
            owners[place.own].add(entity)
    return {entity: _reading(found, owners) for entity, found in placed.items()}


def _reading(found: list[Place], owners: dict[str, set[str]]) -> EntityReading:
    if len(found) < 2:
        return EntityReading(ONE_MENTION, False, False, False)
    if not all(place.masked for place in found):
        return EntityReading(NOT_MASKED, False, False, False)
    read = {place.own for place in found if place.own}
    split = len(read) > 1
    merged = any(len(owners[one]) > 1 for one in read)
    broken = any(place.broken for place in found)
    if not (split or merged or broken) and not all(place.own for place in found):
        return EntityReading(UNREAD, False, False, False)
    return EntityReading(None, split, merged, broken)
