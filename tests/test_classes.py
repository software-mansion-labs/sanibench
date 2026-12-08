"""The class table: its loader, its invariants, its choices and the document made from it."""

from collections import Counter
from operator import itemgetter

import pytest

from sanibench.dataset.classes import classes, load_classes
from sanibench.dataset.markup import parse_marked
from sanibench.docs_generators.classes_doc import render
from tests.helpers import cases, doc

WHY = itemgetter("why")
GOOD = cases("classes-entries", "good")


def _labelled(marked: str) -> list[tuple[str, str]]:
    text, spans = parse_marked(marked)
    return [(text[s.start : s.end], s.class_id) for s in spans]


@pytest.mark.parametrize("row", cases("classes-entries"), ids=WHY)
def test_the_loader_takes_a_sound_entry_and_refuses_a_wrong_one_naming_the_fault(tmp_path, row):
    text = row.get("raw", "{good}").replace("{good}", GOOD)
    for old, new in row.get("replace", []):
        assert old in text, old
        text = text.replace(old, new)
    (path := tmp_path / "classes.toml").write_text(text, encoding="utf-8")
    if "message" not in row:
        load_classes(path)
        return
    with pytest.raises(ValueError, match=row["message"]):
        load_classes(path)


def test_every_class_shows_itself_in_a_sound_hint():
    """A kept value is left and masking it is the mistake; any other hint (`ignore` too) masks."""
    for one in classes().values():
        text = parse_marked(one.hint["example"])[0]
        named = {name for _, name in _labelled(one.hint["example"])}
        assert one.id in named and named <= set(classes()), one.id
        good, bad = one.hint["good"], one.hint["bad"]
        assert "[[" not in good + bad and good != bad, one.id
        assert good == text != bad if one.default == "keep" else good != text, one.id


@pytest.mark.parametrize("row", cases("classes-decisions"), ids=WHY)
def test_the_class_table_holds_its_choices(row):
    facts = [{**vars(one), "label": one.label} for one in classes().values()]
    found = [fact[row["field"]] for fact in facts if row["where"].items() <= fact.items()]
    counted = Counter(found) if "counts" in row else sorted(set(found))
    assert counted == row.get("counts", row.get("values"))


def test_docs_classes_md_is_the_document_of_the_table():
    document = render()
    assert doc("CLASSES.md") == document, "run `python -m sanibench.docs_generators.classes_doc`"
    assert all(f". {rule}\n" in document for one in classes().values() for rule in one.rules)
