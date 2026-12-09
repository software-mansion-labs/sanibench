"""Deciding what of a labelled value an answer leaves: the alignment of the answer with the
original (`align`), its placeholders and masks (`placeholders`), the value's tokens that point at
someone (`points`), what is left of them (`values`), and the words and numbers they are split into
(`words`). The leak rule is in docs/METRICS.md."""

from sanibench.scoring.textmatch.align import align, stretch, window
from sanibench.scoring.textmatch.placeholders import (
    blank_placeholders,
    bracketed_labels,
    placeholders_only,
    type_blanked,
    unmatched,
)
from sanibench.scoring.textmatch.points import free_word, important, leads, rule
from sanibench.scoring.textmatch.values import (
    PARTS,
    Context,
    Place,
    kept_words,
    part_left,
    wholly_left,
)
from sanibench.scoring.textmatch.words import same_date, tokens

__all__ = [
    "PARTS",
    "Context",
    "Place",
    "align",
    "blank_placeholders",
    "bracketed_labels",
    "free_word",
    "important",
    "kept_words",
    "leads",
    "part_left",
    "placeholders_only",
    "rule",
    "same_date",
    "stretch",
    "tokens",
    "type_blanked",
    "unmatched",
    "wholly_left",
    "window",
]
