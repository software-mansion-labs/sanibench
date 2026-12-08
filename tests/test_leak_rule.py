"""The leak rule of docs/METRICS.md on tests/cases/leak-*.toml, the class hints and the docs."""

import hashlib
import json
import re

from sanibench.dataset.classes import classes
from sanibench.dataset.profiles import default_profile
from sanibench.measures.aggregate import Scored
from sanibench.measures.report import COLUMNS
from sanibench.scoring.evidence import record_row, tool_rows
from sanibench.scoring.leakage import MASKED, rules
from sanibench.scoring.textmatch import PARTS, rule
from sanibench.text import contains
from sanibench.tools.base import Sanitized
from tests.helpers import LEAK, cases, doc, leak_case, marked_record, policies, score_record

WHOLE = ("failed", "whole_kept")
GIVEN = {"lang": "pl", "input": None, "answer": None, "answer_status": "ok"}


def verdict(code: str) -> str:
    return "whole" if code in WHOLE else "masked" if code == MASKED else "part"


def case_id(section: str, case: dict) -> str:
    """The group and a hash of what the case gives the rule: no other case moves it."""
    given = json.dumps([case.get(key, default) for key, default in GIVEN.items()])
    return f"{section}#{hashlib.sha256(given.encode()).hexdigest()[:8]}"


def scored(case: dict) -> dict:
    rows, row = score_record(*leak_case(case))
    shown = [verdict(r["reason"]) for r in rows]
    found = {"tokens": row["tokens"], "verdicts": shown}
    return found | {"rules": [r["reason"] for r in rows], "masked": [r["masked"] for r in rows]}


def test_every_case_of_the_rule():
    wrong = {}
    for section in LEAK:
        for case in cases(section):
            want = {"rules": case["rules"]}
            want |= {"verdicts": [verdict(code) for code in case["rules"]]}
            want |= {key: case[key] for key in ("tokens", "masked") if key in case}
            found = scored(case)
            if {key: found[key] for key in want} != want:
                wrong[case_id(section, case)] = (case["why"], {key: found[key] for key in want})
    assert not wrong


def test_every_rule_has_its_cases():
    """Every reason code, status and rule a class is judged by has a case masked and one in part."""
    codes, statuses, seen = set(), set(), {}
    for section in LEAK:
        for case in cases(section):
            record, _, _ = leak_case(case)
            codes |= set(case["rules"])
            statuses.add(case.get("answer_status", "ok"))
            for kind, code in zip(rules(record), case["rules"], strict=True):
                seen.setdefault(kind, set()).add(verdict(code))
    kinds = {rule(one.label, "") for one in classes().values()}
    kinds |= {"ip", "username"}
    assert codes == {*WHOLE, *PARTS, MASKED} and statuses == {"ok", "error"}
    missing = {kind: {"masked", "part"} - seen.get(kind, set()) for kind in kinds}
    assert not {kind: lacks for kind, lacks in missing.items() if lacks}


def test_the_hint_of_every_class_scores_as_it_says():
    wrong = []
    for name, one in classes().items():
        record, given = marked_record(one.hint["example"]), policies(one.hint["example"])
        own = [i for i, s in enumerate(record.spans) if s.class_id == name]
        left = []
        for answer in (one.hint["good"], one.hint["bad"]):
            rows, _ = score_record(record, Sanitized(answer), given)
            left.append(
                any(
                    rows[i]["masked"]
                    if one.default == "keep"
                    else verdict(rows[i]["reason"]) != "masked"
                    for i in own
                )
            )
        if left != [False, True]:
            wrong.append(name)
    assert not wrong


def test_docs_metrics_md_verdict_table_is_its_cases():
    table = re.findall(r"^\| `[^`]*`[^|]* \| `([^`]*)` \| ([^|]+) \|$", doc("METRICS.md"), re.M)
    rows = cases("leak-metrics-table")
    assert [(c["answer"], c["why"]) for c in rows] == [
        (answer, f"docs/METRICS.md: {cell.strip()}") for answer, cell in table
    ]
    words = {"whole": "left whole", "part": "left in part", "masked": "masked"}
    for (_, cell), case in zip(table, rows, strict=True):
        if len(case["rules"]) == 1:
            assert cell.startswith(words[verdict(case["rules"][0])]), cell


def test_docs_metrics_md_worked_example_scores_as_it_says():
    text = doc("METRICS.md").split("## A worked example")[1].split("## Statistics")[0]
    quotes = re.findall(r"(?:^> .*\n)+", text, re.M)
    marked, answer = (" ".join(line[2:] for line in quote.splitlines()) for quote in quotes)
    record, profile = marked_record(marked.replace("`", "")), default_profile()
    answer, records = Sanitized(answer.replace("\\*", "*")), {"x": record_row(record)}
    found = Scored(records, [tool_rows(record, answer)[0]], profile).measures()
    columns = dict(COLUMNS)
    names = {k: columns[k] for k in ("f2", "leak", "over_masked", "precision", "recall")}
    shown = dict(re.findall(r"^\| ([^|]+?) \| ([\d.]+)% \|", text, re.M))
    assert {names[k]: round(100 * found[k]["rate"], 1) for k in names} == {
        key: float(value) for key, value in shown.items()
    }
    parts = re.findall(r"^\| [^|]+ \| ([^|]+) \| [^|]+ \| ([^|]+) \| ([^|]+) \|$", text, re.M)
    counted = [found for *_, cell in parts for found in re.findall(r"(\d+) ([TF][PN])", cell)]
    kinds = ("TP", "FP", "FN", "TN")
    rows, row = score_record(record, answer, [record.policy(s, profile) for s in record.spans])
    assert row["tokens"] == [sum(int(n) for n, k in counted if k == kind) for kind in kinds]
    words = {"masked": "masked", "left in part": "part", "left whole": "whole"}
    assert [verdict(r["reason"]) for r in rows if r["policy"] == "must"] == [
        words[mention.strip()] for group, mention, _ in parts if group == "`must`"
    ]


def test_a_value_is_found_where_it_stands_or_moved():
    wrong = [
        case["why"]
        for case in cases("textmatch-contains")
        if contains(case["text"], case["value"], place=case.get("place", True)) != case["found"]
    ]
    assert not wrong
