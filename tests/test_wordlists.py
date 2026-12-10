"""The leak rule's word lists, pinned by hash, as a change is a new version (docs/METRICS.md)."""

import hashlib
import json
import re

from sanibench.dataset.classes import classes
from sanibench.scoring import wordlists
from sanibench.scoring.textmatch import type_blanked
from sanibench.tools.tool_maps import tool_maps


def _digest() -> str:
    """SHA-256 of every upper-case list of the module, a dict as its items."""
    lists = {
        name: sorted(value.items() if isinstance(value, dict) else value)
        for name, value in vars(wordlists).items()
        if name.isupper()
    }
    blob = json.dumps(lists, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def test_the_word_lists_are_the_frozen_ones():
    assert _digest() == "f2afd85b075f3cd27494a3ca8f5fdcb148a8836f05b87a425f78b7e073101063"


def test_every_word_of_a_class_name_and_of_the_placeholders_the_tools_write_names_a_type():
    """A tool run by hand through its window (`output_name`) is left out: its map names the
    window's switches, not the words it writes."""
    written_by = [tool for tool in tool_maps().values() if "output_name" not in tool.settings]
    named = [*classes(), *(name for tool in written_by for name in tool.classes)]
    spaced = (re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name) for name in named)
    written = [
        "[OSOBA_1]",
        "[FIRMA 2]",
        "[NR PASZPORTU]",
        "[NUMER PASZPORTU]",
        "[E-MAIL 1]",
        "<WWW 3>",
    ]
    written += ["[SYGN. AKT 1]", "[IMIĘ I NAZWISKO]", "[HEALTH PLAN ID 4]", "[REDACTED]", "[DOB_2]"]
    written += ["[DANE O ZDROWIU]", "[NR-AKTU-USC]"]
    placeholders = [
        *written,
        *("[" + "_".join(re.findall(r"[^\W_]+", n)).upper() + "]" for n in spaced),
    ]
    assert [p for p in placeholders if re.search(r"[^\W\d_]", type_blanked(p, ""))] == []
