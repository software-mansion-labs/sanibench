"""What is left of a labelled value in the answer: all of it, a part of it, or none. The reasons a
mention is left in part are tried in the order of docs/METRICS.md, "Reason codes"; a word masked in
part comes last, so its code counts the mentions that rule alone leaves."""

import re
from typing import NamedTuple

from sanibench.scoring.textmatch.placeholders import BLANK, PLACEHOLDER_RE, mask_runs
from sanibench.scoring.textmatch.points import (
    BIN,
    EVERY_GROUP,
    HIDDEN,
    NUMBERS,
    free_word,
    important,
    telling_words,
)
from sanibench.scoring.textmatch.words import DATES, FRAGMENT, alnum, clipped, value_tokens
from sanibench.scoring.wordlists import LONG_CODES
from sanibench.text import normalize

TOKEN_KEPT, DIGITS, WORD_PART = PARTS = ("token_kept", "digits", "word_part")
_WHOLE = EVERY_GROUP | DATES | {"card", "ip"}
_CARD_END = re.compile(r"(?<![^\W\d_])[•*xX#\0]+[^\w\0]*(\d(?:[^\w\0]*\d)*)")


def wholly_left(text: str, start: int, end: int, label: str, kept: list[tuple[int, int]]) -> bool:
    """Whether every word of text[start:end] that tells is kept at its place, punctuation aside."""
    words = value_tokens(text, start, end)
    telling = telling_words(text, words, label) or words
    left = set(kept)
    return bool(telling) and all(token in left for token in telling)


def kept_words(
    text: str, start: int, end: int, label: str, kept: list[tuple[int, int]], here: str
) -> tuple[int, int]:
    """(Kept at their place, all) of the value's words, but those of no score (`free_word`)."""
    words = [w for w in value_tokens(text, start, end) if not free_word(text[slice(*w)], label)]
    left, shown = set(kept), normalize(here)
    return sum(w in left or _glued_kept(text, start, end, w, shown) for w in words), len(words)


def _glued_kept(text: str, start: int, end: int, token: tuple[int, int], shown: str) -> bool:
    a, b = token
    own = normalize(clipped(text, a, b, start, end))
    if (start <= a and b <= end) or not own:
        return False
    before = "" if a < start else "(?<![^\\W_])"
    after = "" if b > end else "(?![^\\W_])"
    return re.search(before + re.escape(own) + after, shown) is not None


class Context(NamedTuple):
    """What a record's answer shows, found once for all its mentions: the record's `text`, the
    tokens `kept` at their place, and whether Polish case `endings` count."""

    text: str
    kept: list[tuple[int, int]]
    endings: bool


class Place(NamedTuple):
    """What the answer has at one mention's place: `held` as written, `unkept` what the tool wrote
    that is neither a type nor a kept token."""

    held: str
    unkept: str


def part_left(context: Context, start: int, end: int, label: str, place: Place) -> str:
    """Why the value is left in part: the first rule of PARTS that finds it, or ""."""
    text = context.text
    parts = important(text, start, end, label, context.endings)
    if not parts:
        return ""
    if _tokens_left(text, start, end, label, parts, set(context.kept)):
        return TOKEN_KEPT
    if _digits_left(text, start, end, label, parts, place.held):
        return DIGITS
    if label not in NUMBERS and _piece_left(text, start, end, parts, place.unkept):
        return WORD_PART
    return ""


def _tokens_left(text: str, start: int, end: int, label: str, parts: list, left: set) -> bool:
    """Whether the tokens that point kept at their place (`left`) are enough to leave the value:
    one of them for a value that is no number or a letter of a phone number, four digits of a
    number or all its digits that point, all the words of an amount written out in words."""
    stayed = [(a, b) for a, b in parts if (a, b) in left]
    spelled = label == "phone" and any(not any(c.isdigit() for c in text[a:b]) for a, b in stayed)
    if spelled or label in _WHOLE or label not in NUMBERS:
        return bool(stayed)
    words = [(a, b) for a, b in parts if not any(c.isdigit() for c in text[a:b])]
    if label == "amount" and words and all(word in left for word in words):
        return True
    digits = sum(c.isdigit() for a, b in stayed for c in clipped(text, a, b, start, end))
    numbered = [part for part in parts if part not in words] if label == "amount" else parts
    return digits >= FRAGMENT or bool(numbered) and all(part in left for part in numbered)


def _digits_left(text: str, start: int, end: int, label: str, parts: list, held: str) -> bool:
    """Whether four digits that point stand in a row in `held`, where a placeholder breaks a run."""
    blanked = PLACEHOLDER_RE.sub(BLANK, held)
    kept = _row(blanked)
    if label == "card":
        value = normalize(text[start:end])
        if opening := _opening(value):
            kept = kept.replace(opening, BLANK, 1)
        if _digits_after(value, opening, normalize(blanked)):
            return True
    return any(_in_row(run, kept) for run in _runs(text, start, end, label, parts))


def _digits_after(value: str, opening: str, row: str) -> bool:
    """Whether the card's own digits after its opening stand in `row`: a digit at a place of one
    of them (as many places as the card has, past spaces and dashes, up to a letter or a
    placeholder), or the end of its digits after a mask or a placeholder, however few. `value`
    and `row` are normalized."""
    digits = "".join(filter(str.isdigit, value))
    found = re.search(r"[^\w\0]*".join(opening), row) if opening else None
    left = sum(c.isdigit() or bool(HIDDEN.fullmatch(c)) for c in value) - len(opening)
    for c in row[found.end() :] if found else "":
        if left == 0 or c.isalpha() and not HIDDEN.fullmatch(c) or c == BLANK:
            break
        if c.isdigit():
            return True
        left -= bool(HIDDEN.fullmatch(c))
    return any(digits.endswith(re.sub(r"\D", "", m[1])) for m in _CARD_END.finditer(row))


def _opening(value: str) -> str:
    """The first six digits of a normalized card value, which may stay, up to a mask it had."""
    digits = ""
    for c in value:
        if HIDDEN.fullmatch(c) or len(digits) == BIN:
            break
        digits += c if c.isdigit() else ""
    return digits


def _runs(text: str, start: int, end: int, label: str, parts: list) -> list[str]:
    """The value's runs of letters and digits that point, joined across separators, not words."""
    runs, last = [], start
    for a, b in parts:
        chars = "".join(c for c in normalize(clipped(text, a, b, start, end)) if c.isalnum())
        if (
            label == "phone"
            and a >= start
            and (text[a - 1 : a] == "+" or (a == start and chars[:2] == "00"))
        ):
            digits = chars.removeprefix("00")
            chars = digits[_dialling(digits) :]
        if runs and not alnum(text[last:a]):
            runs[-1] += chars
        else:
            runs.append(chars)
        last = b
    return runs


def _row(text: str) -> str:
    """The letters and digits of a text, and the _BLANKs that break a run of them."""
    return "".join(c for c in normalize(text) if c.isalnum() or c == BLANK)


def _in_row(value: str, hay: str) -> bool:
    """Whether four digits of the value in a row are in the hay, as written."""
    places = [i for i, c in enumerate(value) if c.isdigit()]
    return any(
        value[places[i] : places[i + FRAGMENT - 1] + 1] in hay
        for i in range(len(places) - FRAGMENT + 1)
    )


def _dialling(digits: str) -> int:
    """The length of the ITU country code that opens the digits."""
    if digits[:1] in ("1", "7"):
        return 1
    return 3 if digits[:2] in LONG_CODES else 2


def _piece_left(text: str, start: int, end: int, parts: list, bare: str) -> bool:
    """Whether a word that points is masked in part: a piece of it beside a mask ("[X]strid")."""
    pieces = _pieces(text, start, end, parts)
    return any(
        _overlaps(run, piece)
        for word in normalize(bare).split()
        for run in mask_runs(word)
        for piece in pieces
    )


def _pieces(text: str, start: int, end: int, parts: list) -> list[tuple[str, int, int]]:
    """The folded runs of the tokens that point, each with the range of the value's own part."""
    found = []
    for a, b in parts:
        for match in re.finditer(r"[^\W_]+", text[a:b]):
            low, high = a + match.start(), a + match.end()
            if high > start and low < end:
                found.append((normalize(match[0]), max(start, low) - low, min(end, high) - low))
    return found


def _overlaps(run: str, piece: tuple[str, int, int]) -> bool:
    """Whether the run stands in the piece where it overlaps the value's own characters."""
    folded, low, high = piece
    places = [m.start() for m in re.finditer(f"(?={re.escape(run)})", folded)]
    return any(at < high and at + len(run) > low for at in places)
