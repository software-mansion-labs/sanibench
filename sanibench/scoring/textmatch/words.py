"""The words, numbers and dates of a text: split, normalized and told apart by whether they can
name someone (a word of one character, or a generic one, names nobody), and whether a text
writes a date (`same_date`, which EXTRA 1 reads an answer's dates by)."""

import re
from bisect import bisect_right
from functools import lru_cache

from sanibench.scoring.wordlists import GENERIC, MONTH_NUMBERS, ORG_GENERIC
from sanibench.text import normalize

TOKEN = re.compile(r"\w+|[^\w\s]")
BLANK = "\0"
FRAGMENT = 4


def tokens(text: str) -> list[tuple[int, int]]:
    """The places of the words and numbers of a text, split as `TOKEN` splits it; `align` also cuts
    a token at the edge of a label."""
    return [m.span() for m in TOKEN.finditer(text) if alnum(m.group(0))]


def touching(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """The tokens overlapping text[start:end], whole: a glued neighbour shares the value's token."""
    spans, ends = token_spans(text)
    found, i = [], bisect_right(ends, start)
    while i < len(spans) and spans[i][0] < end:
        found.append(spans[i])
        i += 1
    return found


@lru_cache(maxsize=16)
def token_spans(text: str) -> tuple[tuple[tuple[int, int], ...], tuple[int, ...]]:
    """The tokens of a text and where each ends, found once for all its labels."""
    spans = tuple(m.span() for m in TOKEN.finditer(text))
    return spans, tuple(end for _, end in spans)


def alnum(token: str) -> bool:
    return any(char.isalnum() for char in token)


def clipped(text: str, a: int, b: int, start: int, end: int) -> str:
    """The characters of the token text[a:b] inside the value text[start:end] ("FV" of "2024FV")."""
    return text[max(a, start) : min(b, end)]


def value_tokens(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """The words and numbers of the value text[start:end], without its punctuation."""
    return [(a, b) for a, b in touching(text, start, end) if alnum(text[a:b])]


def identifying(token: str, label: str = "") -> bool:
    if not alnum(token):
        return False
    word = normalize(token)
    return any(char.isdigit() for char in word) or (len(word) >= 2 and word not in generic(label))


def generic(label: str) -> frozenset[str]:
    """The words that name nobody in a value with this label; none in a person's ("Al", "Do")."""
    if label == "person":
        return frozenset()
    return ORG_GENERIC if label == "organization" else GENERIC


DATES = frozenset({"date", "date_of_birth"})
_MONTH_NAME = "|".join(sorted(MONTH_NUMBERS, key=len, reverse=True))
_FIGURES = re.compile(
    r"(?<!\d)(\d{4}|\d{1,2})([./]|-(?=\d{1,2}-(?:\d{4}|\d{2})(?!\d)))(\d{1,2})(?:\2(\d{4}|\d{2}))?(?!\d)"
)
_SPACED = re.compile(r"(?<!\d)(\d{1,2})( )(\d{1,2}) (\d{4}|\d{2})(?!\d)")
_DAY = r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?"
_YEAR_AFTER = r"(?:[\s.,-]+(\d{4}))?(?!\d)"
_NAMED = re.compile(rf"{_DAY}[\s.,-]+(?:of\s+)?({_MONTH_NAME})(?![^\W\d_]){_YEAR_AFTER}")
_NAMED_FIRST = re.compile(rf"(?<![^\W\d_])({_MONTH_NAME})(?![^\W\d_])[\s.,-]+{_DAY}{_YEAR_AFTER}")


def same_date(value: str, text: str) -> bool:
    """Whether `text` writes the date `value`: its day, month and year."""
    written = _dates(text)
    return any(date in written for date in _dates(value) if date[2] is not None)


@lru_cache(maxsize=64)
def _dates(text: str) -> frozenset[tuple[int, int, int | None]]:
    """Every (day, month, year % 100 or None) the text writes; "05/06" is read both ways."""
    text, found = normalize(text), []
    for first, _, second, third in _FIGURES.findall(text) + _SPACED.findall(text):
        if len(first) == 4:
            found.append((third, second, first))
        else:
            found += [(first, second, third), (second, first, third)]
    found += [(day, MONTH_NUMBERS[month], year) for day, month, year in _NAMED.findall(text)]
    found += [(day, MONTH_NUMBERS[month], year) for month, day, year in _NAMED_FIRST.findall(text)]
    return frozenset(
        (int(day), int(month), int(year) % 100 if year else None)
        for day, month, year in found
        if day and 1 <= int(day) <= 31 and 1 <= int(month) <= 12
    )
