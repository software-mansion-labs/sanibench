"""The items of an Extra set: a line of test.jsonl each, its user turns in the record markup. A
label may carry a third field, how the mention is written (`[[a|b|c]]`), which is dropped. This
must track markup._TAG, which allows two fields and would leave the third in the text."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from sanibench.dataset.data import check_records
from sanibench.dataset.markup import parse_marked
from sanibench.dataset.records import Record

LANGUAGES = ("pl", "en")
_THIRD = re.compile(r"\[\[(?P<mark>[^\[\]|]+\|[^\[\]|]+)(?:\|[^\[\]|]+)?\]\]")


@dataclass
class Item:
    """`meta` is the rest of the line: scenario, domain, ..."""

    id: str
    turns: list[Record]
    meta: dict = field(default_factory=dict)


def load_items(path: Path) -> list[Item]:
    """The items of a test.jsonl, checked as records are; a line that fails says which."""
    items = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                items.append(parse_item(json.loads(line)))
            except ValueError as exc:
                raise ValueError(f"{path.name}, line {number}: {exc}") from exc
    if not items:
        raise ValueError(f"{path.name}: no items")
    check_records([turn for item in items for turn in item.turns])
    return items


def parse_item(line: dict) -> Item:
    meta = dict(line)
    item_id, lang, marked = meta.pop("id", None), meta.pop("lang", None), meta.pop("turns", None)
    if not isinstance(item_id, str) or not item_id:
        raise ValueError("an item has an id")
    if lang not in LANGUAGES:
        raise ValueError(f"{item_id}: lang is one of {', '.join(LANGUAGES)}")
    if not (isinstance(marked, list) and marked and all(isinstance(turn, str) for turn in marked)):
        raise ValueError(f"{item_id}: turns is a list of texts in the record markup")
    turns = [_turn(item_id, number, lang, text) for number, text in enumerate(marked, 1)]
    return Item(item_id, turns, meta)


def _turn(item_id: str, number: int, lang: str, marked: str) -> Record:
    """The turn as a record. Record.lang reads the country."""
    plain, spans = parse_marked(_THIRD.sub(r"[[\g<mark>]]", marked))
    turn = Record(f"{item_id}#{number}", plain, spans, {"country": lang})
    _apart(turn)
    return turn


def _apart(turn: Record) -> None:
    """Labels with nothing but space between them would show as one placeholder, or share one
    window, in the output."""
    ordered = sorted(turn.spans, key=lambda span: span.start)
    for one, two in zip(ordered, ordered[1:], strict=False):
        if not turn.text[one.end : two.start].strip():
            raise ValueError(f"{turn.id}: labels touch or have only space between them")
