"""The two reference rows, which are no tools (docs/METRICS.md, "The report")."""

import re

from sanibench.dataset import identifiers
from sanibench.tools.adapters import recognizers
from sanibench.tools.base import BaseTool, Sanitized, masked


def _iban(found: str) -> str:
    """The match, or its longest start of whole groups that is an IBAN, else "": a short token
    after an IBAN ("... 1332 EUR") is no part of it."""
    while found and not identifiers.iban(found):
        found = found.rpartition(" ")[0]
    return found


def _card(found: str) -> str:
    return found if identifiers.card(found) else ""


_FORMS = (
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), str),
    ("url", re.compile(r"(?:https?://|www\.)[^\s<>\"]*[^\s<>\".,;:!?)\]]"), str),
    (
        "account/number",
        re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b"),
        _iban,
    ),
    (
        "card/number",
        re.compile(r"(?<![\d-])(?<!\d )\d(?:[ -]?\d){12,18}(?![ -]?\d)"),
        _card,
    ),
)


class PassthroughTool(BaseTool):
    def sanitize(self, text: str, lang: str) -> Sanitized:
        return Sanitized(text)


class PatternsTool(BaseTool):
    def sanitize(self, text: str, lang: str) -> Sanitized:
        spans = [[s.start, s.end, s.class_id, None] for s in recognizers.find(text)]
        spans += [
            [m.start(), m.start() + len(found), name, None]
            for name, form, accept in _FORMS
            for m in form.finditer(text)
            if (found := accept(m.group()))
        ]
        spans = [list(span) for span in sorted({tuple(span) for span in spans})]
        return masked(text, spans, None)
