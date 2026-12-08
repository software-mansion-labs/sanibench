"""Loading a dataset: the markup, the checks of docs/DATA.md and holders."""

from operator import itemgetter

import pytest

from sanibench.dataset import identifiers
from sanibench.dataset.data import load_dataset
from sanibench.dataset.profiles import default_profile
from tests.helpers import cases, write_record


def _loaded(root, records: list):
    """The [folder, content] pairs of a row written as x.txt, y.txt, ... and loaded."""
    for name, (folder, content) in zip("xyzw", records, strict=False):
        write_record(root, folder, f"{name}.txt", content)
    return load_dataset(root)


@pytest.mark.parametrize("row", cases("load-refusals"), ids=itemgetter("why"))
def test_a_dataset_that_fails_a_check_on_loading_stops_the_load_naming_the_fault(tmp_path, row):
    with pytest.raises(ValueError, match=row["message"]):
        _loaded(tmp_path, row["records"])


@pytest.mark.parametrize("row", cases("load-loads"), ids=itemgetter("why"))
def test_a_sound_dataset_loads_with_the_holders_its_records_give(tmp_path, row):
    dataset = _loaded(tmp_path, row["records"])
    first, labels = dataset.records[0], [(r, s) for r in dataset.records for s in r.spans]
    profile = default_profile()
    facts = {
        "ids": [record.id for record in dataset.records],
        "text": first.text,
        "policies": [record.policy(span, profile) for record, span in labels],
        "subtypes": [span.subtype or "" for _, span in labels],
        "holders": [record.holder(span) or "none" for record, span in labels],
        "address_of": first.meta.get("address_of"),
    }
    assert {key: facts[key] for key in row["expect"]} == row["expect"]


@pytest.mark.parametrize("row", cases("load-identifiers"), ids=itemgetter("check"))
def test_a_number_check_takes_valid_numbers_and_refuses_altered_ones(row):
    valid = getattr(identifiers, row["check"])
    assert [value for value in row["valid"] if not valid(value)] == []
    assert [value for value in row["altered"] if valid(value)] == []
