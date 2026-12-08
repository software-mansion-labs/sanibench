"""Which tokens of a labelled value point at someone and must go. A value goes whole, one token
left leaves it in part, when it is a name of one word, an e-mail address, a link, a secret, an IP
address, a date or an organization's name but its legal form, status and function words; any other
value that is no number needs one kept token too. Labels are judged as numbers by their digits: a
part points with four digits, or all its digits that point; a land register number carries its
court's code, a card shows its first six digits."""

import re
from bisect import bisect_left

from sanibench.scoring.textmatch.words import (
    DATES,
    clipped,
    generic,
    identifying,
    tokens,
    value_tokens,
)
from sanibench.scoring.wordlists import (
    CURRENCY,
    DATE_FRAME,
    DATE_LEADS,
    DATE_TAILS,
    EXTENSIONS,
    LEAD_PREPOSITIONS,
    LEGAL,
    MAIL,
    MARKERS,
    NUMERALS,
    ORG_GENERIC,
    PARTICLES,
    STATUS,
    STREET_TYPES,
    SUFFIXES,
    TITLES,
)
from sanibench.text import ENDINGS, normalize

_IP = re.compile(r"\d{1,3}(?:\.\d{1,3}){3}|[0-9a-f]{0,4}(?::[0-9a-f]{0,4}){2,7}", re.IGNORECASE)


def rule(label: str, value: str) -> str:
    """The rule a labelled value is judged by: its label, but a login or an IP address for an
    online identifier."""
    if label == "online_id":
        return "ip" if _IP.fullmatch(value) else "username"
    return label


_DATE_FREE = DATE_TAILS | DATE_LEADS | LEAD_PREPOSITIONS | DATE_FRAME
NUMBERS = DATES | set(
    "national_id document_id account card phone other_id case_ref vehicle ip age amount".split()
)
EVERY_GROUP = frozenset({"case_ref", "other_id"})
BIN = 6
HIDDEN = re.compile(r"[•*xX#]")
_LAND_REGISTER = re.compile(r"(?<!\w)([A-Z]{2}\d[A-Z])(?: ?[/-] ?| )\d{8}(?: ?[/-] ?| )\d(?!\w)")


def free_word(word: str, label: str) -> bool:
    """Whether a word scores neither way: a date's "r." or "roku", an amount's currency or unit."""
    bare = normalize(word)
    return (label in DATES and bare in _DATE_FREE) or (label == "amount" and bare in CURRENCY)


def leads(text: str, spans: list, kinds: list[str]) -> set[tuple[int, int]]:
    """The tokens opening a Polish date before its label ("z dnia") and the "r." closing it after
    it, scored as a `free_word`."""
    every = tokens(text)
    starts = [start for start, _ in every]
    found = set()
    for span, kind in zip(spans, kinds, strict=True):
        if kind not in DATES:
            continue
        after = bisect_left(starts, span.end)
        if after < len(every):
            a, b = every[after]
            if not text[span.end : a].strip() and normalize(text[a:b]) in DATE_TAILS:
                found.add((a, b))
        at, end = bisect_left(starts, span.start), span.start
        for words in (DATE_LEADS, LEAD_PREPOSITIONS):
            at -= 1
            if at < 0:
                break
            a, b = every[at]
            if text[b:end].strip() or normalize(text[a:b]) not in words:
                break
            found.add((a, b))
            end = a
    return found


def telling_words(text: str, words: list[tuple[int, int]], label: str) -> list[tuple[int, int]]:
    """A value's words but a leading word that names nobody and a closing legal form or letter."""
    leading = TITLES if label == "person" else generic(label)
    bare = [normalize(text[a:b]) for a, b in words]
    first, last = 0, len(words)
    while first < last and (bare[first] in leading or free_word(bare[first], label)):
        first += 1
    if label == "organization":
        return words[first : last - len(_closing_run(text, words[first:last]))]
    while first < last and _closing(bare[last - 1], label):
        last -= 1
    return words[first:last]


def _closing(word: str, label: str) -> bool:
    """Whether a word may go from a value's end: a person's suffix, a letter, or `free_word`."""
    letter = len(word) < 2 and not word.isdigit()
    return (label == "person" and word in SUFFIXES) or letter or free_word(word, label)


def one_word(text: str, start: int, end: int, label: str) -> bool:
    """Whether the value is one unstructured word, masked only whole ("przyklad@wp.pl", "vBank")."""
    if label in NUMBERS or label == "address" or re.search(r"\s", text[start:end]):
        return False
    if label not in ("person", "organization"):
        return True
    words = value_tokens(text, start, end)
    telling = telling_words(text, words, label)
    glued = [normalize(text[a:b]) for a, b in words if (a, b) not in telling]
    return not telling or all(len(word) < 2 or word in MAIL for word in glued)


def important(text: str, start: int, end: int, label: str, endings: bool) -> list[tuple[int, int]]:
    """The tokens of the value that point at someone and must go; `label` is its `rule`. A value
    of one word with no structure points by every token: a public domain after the "." of a firm's
    name ("VELMORA.PL") and a Polish ending after the apostrophe of a name ("Halvery’ego") name
    nobody."""
    if not one_word(text, start, end, label):
        return by_table(text, start, end, label, endings)
    words = value_tokens(text, start, end)
    return [
        (a, b)
        for a, b in words
        if not (label == "organization" and _domain(text, a, b))
        and not _unnamed(text, a, b, label, endings)
    ]


def by_table(text: str, start: int, end: int, label: str, endings: bool) -> list[tuple[int, int]]:
    """The tokens that point by docs/METRICS.md, "Left in part"; `label` is the value's `rule`."""
    words = value_tokens(text, start, end)
    if label == "ip":
        return words
    if label in NUMBERS:
        return _numbers(text, start, end, label, words) or words
    if label == "address":
        return _address(text, start, words)
    named = telling_words(text, words, label) if label == "person" else words
    closed = _closing_run(text, words) if label == "organization" else ()
    found = [
        (a, b)
        for a, b in named
        if (a, b) not in closed
        and _names(text, a, b, start, label)
        and not _unnamed(text, a, b, label, endings)
    ]
    return found if label in ("organization", "email") else found or words


def _closing_run(text: str, words: list) -> list[tuple[int, int]]:
    """The words that close an organization's name and may stay: its legal form, with a function
    word between its words ("mit" of a GmbH written out), and at the end a status that follows "w"
    or "in" ("sp. z o.o. w likwidacji"); a lone letter does, a figure does not
    ("Bright Orbit 2")."""
    bare = [normalize(text[a:b]) for a, b in words]
    end = len(words)
    first = end
    while first and bare[first - 1] in STATUS:
        first -= 1
    if 0 < first < end and bare[first - 1] in ("w", "in"):
        end = first - 1
    while end:
        word = bare[end - 1]
        legal = word in LEGAL or (len(word) < 2 and not word.isdigit())
        if not (legal or (word in ORG_GENERIC and end > 1 and bare[end - 2] in LEGAL)):
            break
        end -= 1
    return words[end:]


def _address(text: str, start: int, words: list) -> list[tuple[int, int]]:
    """All parts of an address but street-type words, unless only they name it ("ul. Rondo 7")."""
    found = [
        (a, b)
        for a, b in words
        if _names(text, a, b, start, "address") and normalize(text[a:b]) not in STREET_TYPES
    ]
    if any(not normalize(text[a:b]).isdigit() for a, b in found):
        return found
    return [
        (a, b)
        for a, b in words
        if (len(normalize(text[a:b])) > 1 or text[a:b].isdigit())
        and normalize(text[a:b]) not in MARKERS
    ]


def _domain(text: str, a: int, b: int) -> bool:
    """Whether the word is a mail domain or a domain ending after "@" or "."."""
    return text[a - 1 : a] in ("@", ".") and normalize(text[a:b]) in MAIL


def _unnamed(text: str, a: int, b: int, label: str, endings: bool) -> bool:
    """Whether a word of a person's or an organization's name names nobody by how it is written: a
    case ending after an apostrophe ("Halvery’ego", "Zentavo’s"; "O'Vexley" is no ending), in Polish
    after a hyphen in a firm's name ("ZUS-u"), or a person's lower-case particle ("van der")."""
    if label not in ("person", "organization"):
        return False
    word, before = normalize(text[a:b]), text[a - 1 : a]
    if before in ("'", "’"):
        return word == "s" or (endings and word in ENDINGS)
    if before == "-":
        return label == "organization" and endings and word in ENDINGS
    return label == "person" and text[a:b] in PARTICLES


def _names(text: str, start: int, end: int, value_start: int, label: str) -> bool:
    """Whether the token may name someone; "xxxx" is a mask the source had, "+48" a country code
    of a phone number, "gmail" a public mail domain."""
    word = normalize(text[start:end])
    if not identifying(text[start:end], label) or re.fullmatch(r"x{4,}", word):
        return False
    if label == "phone":
        dialling = text[start - 1 : start] == "+" and word.isdigit() and len(word) <= 3
        if dialling or (start == value_start and re.fullmatch(r"00\d{1,3}", word)):
            return False
    return not (label in ("email", "url", "organization") and _domain(text, start, end))


def _numbers(text: str, start: int, end: int, label: str, tokens: list) -> list[tuple[int, int]]:
    """What points of a number: its digits, a date's words, an amount's number written out in words
    ("pięćset", not its currency or scale), the letters of a phone number but its extension
    ("1-800-LAW-HELP"). May stay: the trunk prefix of a North American number
    ("1-555-010-0199"), the first six digits of a card before a mask, the cents ("[X],00 zł");
    the groups of an account stay digits. A land register's court code names the court, like
    "I Nc"."""
    trunk = label == "phone" and _keys(text, tokens, start, end) == 11
    court = _LAND_REGISTER.search(text, start, end)
    found, shown = [], 0
    for i, (a, b) in enumerate(tokens):
        word = clipped(text, a, b, start, end)
        shown += sum(c.isdigit() for c in word)
        spelled = label == "phone" and i > 0 and _spelled(word)
        worded = (label in DATES and word.isalpha() and not free_word(word, label)) or (
            label == "amount" and normalize(word) in NUMERALS
        )
        if not spelled and not (
            (worded or any(c.isdigit() for c in word)) and _names(text, a, b, start, label)
        ):
            continue
        if label == "amount" and _fraction(text, a, b, end):
            continue
        if trunk and i == 0 and word == "1":
            continue
        if label in EVERY_GROUP and court and (a, b) == court.span(1):
            continue
        if label == "card" and shown <= BIN and not HIDDEN.search(text, start, a):
            continue
        found.append((a, b))
    return found


def _spelled(word: str) -> bool:
    """Whether a word of a phone number is letters on its keys ("LAW", "HELP"), not an extension's
    mark or a mask the source had ("xxxx")."""
    return (
        word.isalpha()
        and normalize(word) not in EXTENSIONS
        and not re.fullmatch(r"x{4,}", normalize(word))
    )


def _keys(text: str, tokens: list, start: int, end: int) -> int:
    """The keys of a phone number: its digits and its letters, each on a key of its own."""
    words = [clipped(text, a, b, start, end) for a, b in tokens]
    return sum(len(word) if _spelled(word) else sum(c.isdigit() for c in word) for word in words)


def _fraction(text: str, a: int, b: int, end: int) -> bool:
    """Whether text[a:b] is the fraction closing an amount ending at `end` ("12 450,00 zł")."""
    return (
        b - a <= 2
        and text[a:b].isdigit()
        and text[a - 1 : a] in (",", ".")
        and text[a - 2 : a - 1].isdigit()
        and not any(c.isdigit() for c in text[b:end])
    )
