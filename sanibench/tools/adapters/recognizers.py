"""Recognizers of Polish identifiers, from public specifications (docs/METRICS.md, "The report")."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from sanibench.dataset import identifiers
from sanibench.text import normalize

_WINDOW = 6
_LEFT = r"(?<![\w/+])(?<!\d[.,-])"
_ENDS = r"(?![\w/])"
_RIGHT = _ENDS + r"(?![ .,/-]\d)"
_WORD = re.compile(r"\w+")
_SEPARATORS = re.compile(r"[\s-]")
_CITATION = re.compile(r"art|artykul\w*|articles?|ust|pkt|poz|lit|par|str|s|p|pp|sec|section")
_PLATE = "[0-9ACE-HJ-NPR-Y]"
_TOWN = (
    r"[ \t]+(?!(?i:pln|eur|usd|gbp|chf)\b|[^\W\d_]*(?i:ski|cki|dzki)\b)"
    r"[A-ZĄĆĘŁŃÓŚŹŻ][^\W\d_]{2}"
)
_NOT_NUMBERED = r"(?<!\b(?i:nr|no) )(?<!\b(?i:nr|no)\. )"


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    class_id: str
    recognizer: str
    context: bool


@dataclass(frozen=True)
class Recognizer:
    name: str
    class_id: str
    context: re.Pattern
    forms: tuple[re.Pattern, ...] = ()
    alone: tuple[re.Pattern, ...] = ()
    check: Callable[[str], bool] | None = None


def _forms(*bodies: str, right: str = _RIGHT) -> tuple[re.Pattern, ...]:
    return tuple(re.compile(f"{_LEFT}(?:{body}){right}") for body in bodies)


RECOGNIZERS = (
    Recognizer(
        "pesel",
        "national_id/pesel",
        context=re.compile("pesel"),
        alone=_forms(r"\d{11}", r"\d{6}[ -]\d{5}"),
        check=identifiers.pesel,
    ),
    Recognizer(
        "nip",
        "national_id/nip",
        context=re.compile(r"nip|vat|tax|taxpayer|podatkow\w*"),
        forms=_forms(r"\d{3}([ -]?)\d{3}\1\d{2}\1\d{2}", r"\d{3}([ -]?)\d{2}\1\d{2}\1\d{3}"),
        alone=_forms(r"PL ?\d{10}"),
        check=identifiers.nip,
    ),
    Recognizer(
        "regon",
        "national_id/regon",
        context=re.compile("regon"),
        forms=_forms(r"\d{3}([ -]?)\d{3}\1\d{3}(?:\1\d{5})?"),
        check=identifiers.regon,
    ),
    Recognizer(
        "id_card",
        "document_id/id_card",
        context=re.compile(r"dowod\w*|osobist\w*|seri[aei]|identity|card"),
        forms=_forms(r"[A-Z]{3}[ -]?\d{6}"),
        check=identifiers.id_card,
    ),
    Recognizer(
        "passport",
        "document_id/passport",
        context=re.compile(r"paszport\w*|passport\w*"),
        forms=_forms(r"[A-Z]{2}[ -]?\d{7}"),
    ),
    Recognizer(
        "account",
        "account/number",
        context=re.compile(r"rachun\w*|kont[aou]|kontem|koncie|iban|nrb|account\w*"),
        alone=_forms(r"(?:PL ?)?\d{26}", r"(?:PL ?)?\d{2}([ -])\d{4}(?:\1\d{4}){5}", right=_ENDS),
        check=identifiers.nrb,
    ),
    Recognizer(
        "land_register",
        "other_id/register",
        context=re.compile(r"kw|ksieg\w*|wieczyst\w*|land"),
        alone=_forms(r"[A-Z]{2}\d[A-Z]( ?[/-] ?)\d{8}\1\d"),
        check=identifiers.land_register,
    ),
    Recognizer(
        "krs",
        "other_id/register",
        context=re.compile(r"krs|sadowego"),
        forms=_forms(r"\d{10}|[1-9]\d{4,6}"),
    ),
    Recognizer(
        "postcode",
        "address/postcode",
        context=re.compile(r"kod(?:u|em|zie)?|pocztow\w*|postcode|postal|zip"),
        forms=_forms(r"\d{2}[ -]?\d{3}"),
        alone=_forms(rf"{_NOT_NUMBERED}\d{{2}}-\d{{3}}(?={_TOWN})"),
    ),
    Recognizer(
        "plate",
        "vehicle/plate",
        context=re.compile(r"rej|rejestracyjn\w*|tablic\w*|registration|plates?|reg"),
        forms=_forms(
            rf"[BCDEFGHKLNOPRSTUWZ](?:[A-Z][ -]?(?=[A-Z]{{0,4}}\d){_PLATE}{{5}}"
            rf"|[A-Z]{{2}}[ -]?(?=[A-Z]{{0,3}}\d){_PLATE}{{4,5}})"
        ),
    ),
    Recognizer(
        "phone",
        "phone",
        context=re.compile(r"tel\w*|kom|komork\w*|fax|faks\w*|phone\w*|mobile|cell\w*"),
        forms=_forms(r"[1-9]\d{2}([ -]?)\d{3}\1\d{3}", r"[1-9]\d([ -]?)\d{3}\1\d{2}\1\d{2}"),
        alone=_forms(
            r"(?:\+|00)48[ -]?[1-9]\d{2}([ -]?)\d{3}\1\d{3}",
            r"(?:\+|00)48[ -]?[1-9]\d([ -]?)\d{3}\1\d{2}\1\d{2}",
            r"(?:(?:\+|00)48[ -]?)?\([1-9]\d\) ?\d{3}([ -]?)\d{2}\1\d{2}",
        ),
    ),
)


def find(text: str) -> list[Span]:
    """The identifiers in a text, in order; of overlapping ones, one after its context word wins."""
    candidates = [span for recognizer in RECOGNIZERS for span in _matches(recognizer, text)]
    chosen: list[Span] = []
    for span in sorted(candidates, key=lambda span: (not span.context, span.start - span.end)):
        if all(span.end <= other.start or other.end <= span.start for other in chosen):
            chosen.append(span)
    return sorted(chosen, key=lambda span: span.start)


def _matches(recognizer: Recognizer, text: str) -> Iterator[Span]:
    """The spans of one recognizer whose check digits hold and that no citation ("art.") precedes:
    a form that stands alone, or one with its context word among the last words before it."""
    forms = [(form, True) for form in recognizer.alone]
    forms += [(form, False) for form in recognizer.forms]
    for form, alone in forms:
        for match in form.finditer(text):
            start, end = match.span()
            if recognizer.check and not recognizer.check(_SEPARATORS.sub("", match.group())):
                continue
            words = _WORD.findall(normalize(text[max(0, start - 120) : start]))
            if words and _CITATION.fullmatch(words[-1]):
                continue
            context = recognizer.name in _named(words[-_WINDOW:])
            if alone or context:
                yield Span(start, end, recognizer.class_id, recognizer.name, context)


def _named(words: list[str]) -> set[str]:
    """The kinds the nearest context word names, of the words before a number."""
    for word in reversed(words):
        if kinds := {r.name for r in RECOGNIZERS if r.context.fullmatch(word)}:
            return kinds
    return set()
