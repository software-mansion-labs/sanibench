"""How the scoring folds a text to compare it (`normalize`: NFKD, then casefold), and finding a
value in a text (`contains`), which error scrubbing and EXTRA 1 use.

`_PLAIN` folds ł đ ø ı, other scripts' digits and Unicode hyphens to "-", so a value cannot hide."""

import re
import unicodedata

NON_DIGIT = re.compile(r"\D")
LETTER = re.compile(r"[^\W\d_]")
SHORT = 4
ENDINGS = sorted(
    "iego iemu ego emu owie owi iem ach ami ych ymi imi ich iej ej om em im ym ie ii ia iu ow mi "
    "a e i o u y m".split(),
    key=len,
    reverse=True,
)
ENDING = "(?:" + "|".join(ENDINGS) + ")?"
_PLAIN = str.maketrans(
    {
        "ł": "l",
        "đ": "d",
        "ø": "o",
        "ı": "i",
        **dict.fromkeys(map(chr, (*range(0x2010, 0x2016), 0x2212)), "-"),
        **{
            char: str(unicodedata.decimal(char))
            for char in map(chr, range(0x80, 0x1FC00))
            if char.isdecimal()
        },
    }
)
_INVISIBLE = frozenset({"Mn", "Me", "Cf"})
_NUMBER_RUN = re.compile(r"\d[\d\s\-_./()+,:]*\d|\d")
_SEPARATORS = re.compile(r"[\s\-_./]")
_DIAL = re.compile(r"\(?(?:\+|00)\d{1,3}\)?[\s.-]+(?=[\d(])")
_PLUS = re.compile(r"\(?(?:\+|00)")
_IBAN = re.compile(r"[^\W\d_]{2}\d{2}[^\W_]{11,30}")
_DIGITS = re.compile(r"\d+")
_CODE_SIZES = (1, 2, 3)


def normalize(text: str) -> str:
    """Lower case, single spaces, no diacritics or invisible marks."""
    decomposed = unicodedata.normalize("NFKD", text).casefold()
    plain = "".join(c for c in decomposed if unicodedata.category(c) not in _INVISIBLE)
    return " ".join(unicodedata.normalize("NFC", plain.translate(_PLAIN)).split())


def stem(word: str) -> str:
    """The word without its longest case ending, if three letters or more remain."""
    for ending in ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            return word[: -len(ending)]
    return word


def canonical(text: str) -> str:
    """The text as a reader sees it, without format characters."""
    composed = unicodedata.normalize("NFC", text)
    return "".join(c for c in composed if unicodedata.category(c) != "Cf")


def contains(haystack: str, value: str, endings: bool = True, place: bool = True) -> bool:
    """Whether the text holds the value (`endings`: Polish case endings; `place`: at its place)."""
    needle = normalize(value)
    if not needle:
        return False
    hay = normalize(haystack)
    return any(_contains(hay, form, endings, place) for form in _forms(needle))


def _forms(needle: str) -> list[str]:
    """The value, also without a dialling code (a "+" one, or one that leaves seven digits) or an
    IBAN's country letters."""
    forms = [needle]
    if dial := _DIAL.match(needle):
        rest = needle[dial.end() :]
        if "+" in dial.group() or len(NON_DIGIT.sub("", rest)) >= 7:
            forms.append(rest)
    elif _PLUS.match(needle):
        digits = NON_DIGIT.sub("", needle).removeprefix("00")
        forms += [digits[size:] for size in _CODE_SIZES if len(digits) - size >= 9]
    if _IBAN.fullmatch(needle.replace(" ", "")):
        forms.append(needle[2:].lstrip())
    return forms


def _contains(hay: str, needle: str, endings: bool, place: bool) -> bool:
    """Whether the normalized `hay` holds `needle`: numbers by their digits, words from their start
    or with a case ending."""
    digits = NON_DIGIT.sub("", needle)
    numeric = bool(digits) and len(digits) >= 0.6 * len(needle.replace(" ", ""))
    if numeric and not LETTER.search(needle):
        found = list(_NUMBER_RUN.finditer(hay))
        runs = [NON_DIGIT.sub("", run.group(0)) for run in found]
        if len(digits) >= 6:
            if place:
                return any(digits in run for run in runs)
            return any(
                _grouped(digits, run.group(0), hay[run.start() - 1 : run.start()] == "+")
                for run in found
            )
        if len(digits) >= 4 and digits in runs:
            return True
    compact = _SEPARATORS.sub("", needle)
    if digits and LETTER.search(needle) and len(compact) >= 6:
        joined = (_SEPARATORS.pattern + "*").join(map(re.escape, compact))
        return re.search(rf"(?<![^\W_]){joined}(?![^\W_])", hay) is not None
    if numeric or len(needle) < SHORT:
        return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", hay) is not None
    before = r"(?<!\w)" if needle[0].isdigit() else r"(?<![^\W\d_])"
    if needle[-1].isdigit():
        after = r"(?!\w)"
    else:
        after = (ENDING if endings else "") + r"(?![^\W\d_])"
    return re.search(f"{before}{re.escape(needle)}{after}", hay) is not None


def _grouped(digits: str, run: str, plus: bool) -> bool:
    """Whether the digits are whole groups of `run` in a row; a glued dialling code is a group."""
    groups = _DIGITS.findall(run)
    head = groups[0]
    codes = [head[:size] for size in _CODE_SIZES] if plus else []
    if head.startswith("00"):
        codes += [head[: 2 + size] for size in _CODE_SIZES]
    codes += ["1"] if len(head) == 11 and head[0] == "1" else []
    splits = [[code, head[len(code) :], *groups[1:]] for code in codes]
    return any(_in_groups(digits, split) for split in (groups, *splits))


def _in_groups(digits: str, groups: list[str]) -> bool:
    """Whether the digits are those of whole groups, one after another."""
    for first in range(len(groups)):
        joined = ""
        for last in range(first, len(groups)):
            joined += groups[last]
            if not digits.startswith(joined):
                break
            if joined == digits:
                return True
    return False
