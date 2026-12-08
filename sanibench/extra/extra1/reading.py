"""How Extra 1 reads an LLM's answer: the names, numbers and dates it holds, in any Polish form."""

import re

from sanibench.extra.common.items import Item
from sanibench.scoring.textmatch import same_date
from sanibench.text import contains, normalize, stem

_PARTY_LABELS = ("person", "organization")
_DASHES = str.maketrans("\u2010\u2011\u2012\u2013\u2014\u2212", "------")
_ORDINAL_DAY = re.compile(r"(?<!\d)(\d{1,2})-go\b")
_ROMAN_MONTHS = {
    month: number for number, month in enumerate("I II III IV V VI VII VIII IX X XI XII".split(), 1)
}
_ROMAN = "|".join(sorted(_ROMAN_MONTHS, key=len, reverse=True))
_ROMAN_DATE = re.compile(
    rf"(?<!\d)(\d{{1,2}})[\s.-]+({_ROMAN})(?!\w)[\s.-]+(\d{{4}}|\d{{2}})(?!\d)"
)
_DAY_FIRST_DATE = re.compile(
    r"(?<!\d)(\d{1,2})(?:\s*[./-]\s*|\s+)(\d{1,2})(?:\s*[./-]\s*|\s+)(\d{4}|\d{2})(?!\.?\d)"
)
_YEAR = re.compile(r"(?<!\d)\d{4}(?!\d)")
_LEGAL_FORM = re.compile(
    "|".join(re.escape(form) for form in ("sp. z o.o.", "S.A.", "sp. j.", "sp.k.")), re.IGNORECASE
)
_GROUP = r"[   .]"
_NUMBER = re.compile(
    rf"(?P<grouped>\d{{1,3}}(?:{_GROUP}\d{{3}})+(?:,\d+)?)|(?P<plain>\d+(?:[.,]\d+)?)"
)


def roots(text: str) -> set[str]:
    """The words of a text, each stemmed twice: "Lewandowskiej" comes to "lewandowski" in one pass,
    "Lewandowski" to "lewandowsk"."""
    return {stem(stem(word)) for word in re.findall(r"\w+", normalize(text))}


def held(spelling: str, known: set[str]) -> bool:
    wanted = roots(spelling)
    return bool(wanted) and wanted <= known


def read_date(text: str) -> str:
    """The text with each usual way of writing a date brought to the year-first form `same_date`
    reads in one way only: one dash, no "-go" after the day, a Roman month (upper case only) and a
    date of figures read day first, so that "3.12.2026" is not 12 March."""
    text = _ORDINAL_DAY.sub(r"\1", text.translate(_DASHES))
    text = _ROMAN_DATE.sub(lambda m: _iso(m[1], _ROMAN_MONTHS[m[2]], m[3]), text)
    return _DAY_FIRST_DATE.sub(lambda m: _iso(*m.groups()), text)


def same_day(value: str, text: str) -> bool:
    """Whether the text writes the date `value` (YYYY-MM-DD) with its year, whole, never in another
    century (`same_date` keeps the last two digits of a year)."""
    other = f"{(int(value[:4]) + 1) % 10000:04d}"
    other_years = _YEAR.sub(lambda m: m[0] if m[0] == value[:4] else other, read_date(text))
    return same_date(value, other_years)


def numbers(text: str) -> list[float]:
    found = []
    for match in _NUMBER.finditer(text):
        grouped = match["grouped"]
        token = re.sub(_GROUP, "", grouped) if grouped else match["plain"]
        found.append(float(token.replace(",", ".")))
    return found


def spellings(item: Item) -> dict[str, set[str]]:
    turn = item.turns[0]
    found: dict[str, set[str]] = {}
    for span in turn.spans:
        if span.label in _PARTY_LABELS and span.entity:
            found.setdefault(span.entity, set()).add(_without_form(turn.value(span)))
    return found


def labels(item: Item) -> dict[str, str]:
    return {span.entity: span.label for span in item.turns[0].spans if span.entity}


def holds(label: str, value: str, text: str) -> bool:
    """Whether the text writes the value of a personal value: an address by its street and house
    number, any case form; a number by its digits and an e-mail without case, as written."""
    if label == "address":
        return held(value, roots(text))
    return contains(text, value, endings=False, place=False)


def _iso(day: str, month: int | str, year: str) -> str:
    return f"{year if len(year) == 4 else '20' + year}-{int(month):02d}-{int(day):02d}"


def _without_form(text: str) -> str:
    return _LEGAL_FORM.sub("", text).strip()
