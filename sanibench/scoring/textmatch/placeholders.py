"""A tool's placeholders and masks: [PERSON_1], <PRIVATE_PERSON>, [redacted], [ADDRESS 1] or <1>,
whose type word may hold dots or digits ("[CONTACT.EMAIL]", "IPV4"), or a numbered label without
brackets ("Osoba 1"). A mask over part of a word is any character but a letter, digit, space or
plain punctuation, so that no list misses a new one; "_", "-" and "~" only as a run, repeated
punctuation and dots too ("Kowa!!!!"), one mark not."""

import re

from sanibench.scoring.textmatch.align import Anchor
from sanibench.scoring.textmatch.words import BLANK, alnum
from sanibench.scoring.wordlists import LABELS, PLACEHOLDER_TYPES
from sanibench.text import normalize

PLACEHOLDER_RE = re.compile(r"\[(?:[^\W\d_]|\0)[\w .\-\0]*\]|<[\w\0][\w .\-\0]*>")
_TYPE_WORD = re.compile(r"(?<![^\W_])\d{0,2}[^\W\d_]+(?:\d{1,2}[^\W\d_]+)*\d{0,2}(?![^\W_])")
_LABEL_RE = re.compile(
    r"(?<![^\W_])("
    + "|".join(map(re.escape, sorted(LABELS, key=len, reverse=True)))
    + r") \d{1,3}(?![^\W_])"
)


def bracketed_labels(output: str, original: str) -> str:
    """The output with each numbered label of `LABELS` written as the placeholder "[REDACTED]",
    "Osoba 1" with its counter, unless the record holds the label in its own text, as whole words:
    a word of the record is never taken for a label."""

    def read(label: re.Match) -> str:
        own = rf"(?<![^\W_]){re.escape(label[0])}(?![^\W_])"
        return label[0] if re.search(own, original) else "[REDACTED]"

    return _LABEL_RE.sub(read, output)


def placeholders_only(text: str) -> bool:
    """Whether an answer says nothing but the tool's placeholders: "[REDACTED]"."""
    return not alnum(PLACEHOLDER_RE.sub("", text))


def type_blanked(output: str, original: str) -> str:
    """The output with the type words (`PLACEHOLDER_TYPES`) of its typed placeholders blanked, at
    the same length: "[CITY]" holds no word of the text, "[PERSON GARRICK]" one; a word joined to
    the type by "_" is one token with it ("_GARRICK"), which no word of the text matches."""

    def blank(word: re.Match) -> str:
        return BLANK * len(word[0]) if normalize(word[0]) in PLACEHOLDER_TYPES else word[0]

    return PLACEHOLDER_RE.sub(
        lambda m: _TYPE_WORD.sub(blank, m[0]) if _typed(m[0], original) else m[0], output
    )


def blank_placeholders(output: str, original: str) -> str:
    """The output with each typed placeholder (`_typed`) blanked at the same length."""
    return PLACEHOLDER_RE.sub(
        lambda m: BLANK + " " * (len(m[0]) - 1) if _typed(m[0], original) else m[0], output
    )


def unmatched(output: str, original: str, anchors: list[Anchor]) -> str:
    """What the tool wrote that is neither a type nor a kept token, at the output's length. A place
    is judged in the whole answer, so one ending inside a placeholder shows none of its letters."""
    chars = list(emptied(output, original))
    for *_, a, b in anchors:
        chars[a:b] = " " * (b - a)
    return "".join(chars)


def emptied(text: str, original: str) -> str:
    """The text with typed placeholders' insides blanked, their brackets kept ("Kowa[NAME]")."""
    return PLACEHOLDER_RE.sub(
        lambda m: m[0][0] + BLANK * (len(m[0]) - 2) + m[0][-1] if _typed(m[0], original) else m[0],
        text,
    )


def _typed(placeholder: str, original: str) -> bool:
    """Whether a placeholder names a type: no lower-case letter, and not text of the original."""
    return placeholder not in original and placeholder == placeholder.upper()


_PUNCTUATION = ".,;:!?'\"`()[]{}<>/\\&+=@%$€£§^|«»„“”‘’‚‹›"
_JOINERS = "_~-‐‑‒–—―"
_MASK_CHAR = "[^\\w\\s" + re.escape(_PUNCTUATION + _JOINERS) + BLANK + "]"
_MASK_RUN = "[" + re.escape(_JOINERS) + "]{2,}(?![^\\W_])"
_REPEATED = ",;:!?([{</\\&+=@%$€£§^|«„“‘‚‹"
_MASK_REPEAT = "(?P<mark>[" + re.escape(_REPEATED) + "])(?P=mark)+"
_X_MASK = r"(?<![^\W\d_])x{2,}|x{2,}(?![^\W\d_])"
_BRACKETED = re.compile(r"\[[^\[\]]*\]|<[^<>]*>|\{[^{}]*\}")
HOLDS = re.compile(
    rf"{_MASK_CHAR}|{_MASK_RUN}|{_MASK_REPEAT}|\.{{2,}}|{_X_MASK}|[\[\]<>{{}}]|{BLANK}"
)


def mask_runs(word: str) -> list[str]:
    """The runs of letters and digits of a word with a mask in it ("[X]strid": "strid")."""
    if not HOLDS.search(word):
        return []
    spaced = HOLDS.sub(_spaces, _BRACKETED.sub(_spaces, word))
    return re.findall(r"[^\W_]+", spaced.strip(_PUNCTUATION))


def _spaces(match: re.Match) -> str:
    return " " * len(match[0])
