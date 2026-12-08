"""Stage 1's evidence: every profile's counts come from it alone, and it holds no value."""

import json

from sanibench.dataset.classes import POLICIES
from sanibench.dataset.markup import parse_marked
from sanibench.dataset.records import Record
from sanibench.measures.aggregate import record_units
from sanibench.scoring.evidence import record_row, tool_rows
from sanibench.scoring.leakage import MASKED
from sanibench.tools.base import Sanitized
from tests.helpers import LEAK, cases, leak_case, marked_record, score_record


def _scorer(record, answer, given) -> dict:
    """The record's counts with every label a group of its own, under the policies `given`."""
    rows, row = score_record(record, answer, given)
    must = [r for r in rows if r["policy"] == "must"]
    keep = [r for r in rows if r["policy"] == "keep" and r["masked"] is not None]
    failed = answer.status == "error"
    fp, tn = row["tokens"][1], row["tokens"][3]
    units = {"tokens": row["tokens"], "over_masked": [0, 0] if failed else [fp, fp + tn]}
    units["failed"] = [int(failed), 1]
    if must:
        units["leak"] = [sum(r["reason"] != MASKED for r in must), len(must)]
    if keep:
        units["keep_masked"] = [sum(r["masked"] for r in keep), len(keep)]
    return units


def test_the_evidence_gives_every_profile_the_scorers_counts():
    for section in LEAK:
        for case in cases(section):
            record, answer, _ = leak_case(case)
            classes = [s.class_id for s in record.spans]
            row, (evidence, _) = record_row(record), tool_rows(record, answer)
            for name in set(classes):
                for policy in POLICIES:
                    policies = dict.fromkeys(classes, "must") | {name: policy}
                    units = record_units(
                        row, evidence, [policies[g["class"]] for g in row["groups"]]
                    )
                    expected = _scorer(record, answer, [policies[c] for c in classes])
                    where = (section, case["why"], name, policy)
                    assert {key: units.get(key) for key in expected} == expected, where
                    assert set(units) & {"leak", "keep_masked"} <= set(expected), where


def test_the_evidence_and_the_verdicts_hold_no_labelled_value():
    for section in LEAK:
        for case in cases(section):
            record, answer, _ = leak_case(case)
            written = json.dumps(
                [record_row(record), tool_rows(record, answer)], ensure_ascii=False
            )
            for span in record.spans:
                value = record.value(span).casefold()
                assert len(value) < 4 or value not in written.casefold(), (
                    section,
                    case["why"],
                    value,
                )


def test_a_mention_with_no_entity_belongs_to_the_person_named_by_its_value():
    marked = (
        "[[Jan Nowak|person/private@p1]] ma telefon [[600100200|phone@p1]]. "
        "Pisze [[Kowalski|person/official]] i [[kowalski|person/official]]."
    )
    record = marked_record(marked)
    evidence, _ = tool_rows(record, Sanitized("[X] ma telefon 600100200. Pisze [X] i [X]."))
    assert record_row(record)["entities"] == [[0, 1], [2]]
    assert evidence["entities"] == [[1], []]


def test_a_street_address_belongs_to_its_holder():
    text, spans = parse_marked(
        "[[Jan Nowak|person/private@p1]], [[ul. Lipowa 3|address/street@a1]]."
    )
    record = Record(
        "x", text, spans, {"country": "pl", "form": "message", "address_of": {"a1": "p1"}}
    )
    assert record_row(record)["entities"] == [[0, 1]]
