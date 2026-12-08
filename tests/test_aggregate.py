"""Stage 2 against the values worked out on paper in tests/cases/aggregate-paper.toml."""

import json
import shutil
from dataclasses import replace
from fractions import Fraction

import pytest

from run import main
from sanibench.dataset.profiles import default_profile, presets
from sanibench.measures.aggregate import (
    MEASURES,
    MENTION_ONLY,
    Scored,
    aggregate,
    clusters_of,
    measures,
    policies_of,
    policy_counts,
    scoped,
    units_with,
)
from sanibench.measures.stats import f_units, linearised, mean, ratio
from sanibench.provenance import scoring_code
from tests.helpers import cases

PAPER = cases("aggregate-paper", None)
for _item in (item for r in PAPER["record"] for item in r["groups"]):
    _item.setdefault("holder", None)
RECORDS, EVIDENCE = {r["id"]: r for r in PAPER["record"]}, PAPER["evidence"]


def _in(profile, view=None):
    return Scored(RECORDS, EVIDENCE, profile).measures(view)


def _folder(tmp_path, scoring=None):
    """The evidence of a run folder, under this code's or `scoring`."""
    folder = tmp_path / "evidence"
    (folder / "tool").mkdir(parents=True)
    rows = list(RECORDS.values())
    files = {"records": rows, "tool/evidence": EVIDENCE, "tool/verdicts": PAPER["verdict"]}
    for name, lines in files.items():
        (folder / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in lines), "utf-8")
    manifest = {
        "dataset": {},
        "scoring": scoring_code() | (scoring or {}),
        "tools": {"tool": {"tool_config": {}}},
    }
    (folder / "manifest.json").write_text(json.dumps(manifest), "utf-8")
    return folder


def test_a_section_is_aggregated_only_under_the_rules_it_is_set_up_for(tmp_path):
    folder = _folder(tmp_path)
    for name in ("locked", "moving"):
        shutil.copytree(folder / "tool", folder / name)
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    manifest["tools"]["locked"] = {
        "tool_config": {"map": "gliner", "tier": "task", "rules": "locked-only"}
    }
    manifest["tools"]["moving"] = {"tool_config": {"map": "gliner", "tier": "task"}}
    (folder / "manifest.json").write_text(json.dumps(manifest), "utf-8")
    official = aggregate(folder, None)
    assert official["not_set_up"] == ["locked"]
    preset = aggregate(folder, presets()["locked-only"])
    assert (list(preset["tools"]), preset["not_set_up"]) == (["tool", "locked"], ["moving"])


def test_a_tool_asked_for_by_name_is_refused_when_the_manifest_leaves_it_out(tmp_path):
    with pytest.raises(ValueError, match="absent: not in the evidence manifest"):
        aggregate(_folder(tmp_path), None, ["absent"])


@pytest.mark.parametrize("case", cases("aggregate-paper"), ids=lambda case: case["id"])
def test_every_measure_equals_its_value_worked_out_on_paper(case):
    profile = replace(default_profile(), **case.get("profile", {}))
    view = tuple(case["view"].split("=")) if "view" in case else None
    found = _in(profile, view)
    for name, count in case["count"].items():
        rate = case.get("rate", {}).get(name)
        value = Fraction(rate) if rate else Fraction(*count) if count[1] else None
        expected = (count, pytest.approx(None if value is None else float(value), abs=1e-6))
        assert (found[name]["count"], found[name]["rate"]) == expected, name
    assert [found[name] for name in case.get("none", [])] == [None] * len(case.get("none", []))
    if "mentions" in case:
        assert policy_counts(RECORDS, profile) == case["mentions"]


def test_the_intervals_are_over_clusters_with_the_records_of_one_summed():
    """Records a and b are one cluster: leaked 4 of 10, c 2 of 2; tokens [12, 7, 4], [0, 0, 4],
    [0, 10, 0]; each record's own F2: a and b in c1, c, d."""
    found = Scored(RECORDS, EVIDENCE, default_profile()).measures()
    assert found["leak"]["ci95"] == ratio({"c1": [4, 10], "c": [2, 2]})["ci95"]
    low, high = linearised(f_units([[12, 7, 4], [0, 0, 4], [0, 10, 0]], 2))
    assert found["f2"]["ci95"] == [round(max(low, 0.0), 6), round(min(high, 1.0), 6)]
    own = [[45 / 68 + 1, 2], [0, 1], [0, 1]]
    assert found["f2_record"]["ci95"] == mean(own)["ci95"]


def test_a_record_with_nothing_to_mask_and_nothing_masked_scores_1_as_in_the_paired_test():
    tokens = {"none": [0, 0, 0, 5], "one": [1, 0, 1, 3], "vain": [0, 2, 0, 3]}
    found = measures({"tokens": tokens}, {key: key for key in tokens})["f2_record"]
    assert (found["count"], found["rate"]) == ([3], round((1 + 5 / 9 + 0) / 3, 6))


def test_over_every_mention_a_categorys_recall_is_the_profiles_recall():
    every, cluster = (
        units_with(RECORDS, EVIDENCE, policies_of(RECORDS, default_profile())),
        clusters_of(RECORDS),
    )
    profile, mentions = measures(every, cluster), measures(every, cluster, profile_level=False)
    assert [profile[name] for name in MENTION_ONLY] == [None] * len(MENTION_ONLY)
    assert mentions["recall_category"] == profile["recall"]
    assert mentions["keep_masked"] is None


def test_the_command_writes_a_profiles_results_the_same_each_time(tmp_path, capsys):
    argv = ["--benchmark", "all", "--evidence", str(_folder(tmp_path))]
    assert main(argv) == main([*argv, "--out", str(tmp_path / "out")]) == 0
    one, two = ((tmp_path / d / "aggregate-default.json").read_bytes() for d in ("evidence", "out"))
    written = json.loads(one)
    tool = written["tools"]["tool"]
    assert one == two
    assert written["profile"] == {"name": "default", "digest": default_profile().digest}
    assert list(tool["measures"]) == list(MEASURES)
    assert written["mentions"] == {"must": 12, "keep": 3, "ignore": 1}
    assert tool["measures"]["leak"]["count"] == [6, 12] and tool["measures"]["f2"]["ci95"]
    with pytest.raises(SystemExit, match="no record of the evidence"):
        main([*argv, "--documents", "poland"])
    assert tool["views"]["lang=pl"]["leak"]["count"] == [4, 10]
    assert tool["views"]["class=phone"]["leak"]["count"] == [2, 3]
    assert "F2 55.0%" in capsys.readouterr().out


def test_evidence_of_another_class_table_is_refused_and_older_code_is_named(tmp_path):
    with pytest.raises(ValueError, match="another dataset/classes.toml"):
        aggregate(_folder(tmp_path / "other", scoring={"dataset/classes.toml": "0" * 64}), None)
    older = aggregate(
        _folder(
            tmp_path,
            scoring={
                "scoring/textmatch/values.py": "0" * 64,
                "measures/stats.py": "0",
                "dataset/profiles/uk-gdpr.toml": "0",
            },
        ),
        None,
    )
    assert older["stale"] == ["dataset/profiles/uk-gdpr.toml", "scoring/textmatch/values.py"]
    unknown = {**RECORDS["d"], "groups": [{**RECORDS["d"]["groups"][0], "class": "date"}]}
    with pytest.raises(ValueError, match="no class of this classes.toml"):
        Scored({"d": unknown}, [EVIDENCE[3]], default_profile())


def test_a_rule_on_its_documents_counts_only_them_and_is_indicative_on_few_clusters():
    records = {
        key: {**record, "country": country, "set": sets}
        for (key, record), country, sets in zip(
            RECORDS.items(),
            ("pl", "pl", "en-us", "pl"),
            ("nsa", "multileg", "spy", "core"),
            strict=True,
        )
    }
    poland = default_profile().on("poland")
    assert list(scoped(records, poland)) == ["a", "d"]
    assert scoped(records, default_profile()) is records
    with pytest.raises(ValueError, match="no record"):
        scoped({"c": records["c"]}, poland)
    own = scoped(records, poland)
    on_poland = Scored(own, EVIDENCE, poland).measures()
    assert on_poland["f2"]["indicative"] and on_poland["failed"]["count"] == [0, 2]
    assert "indicative" not in Scored(RECORDS, EVIDENCE, default_profile()).measures()["f2"]
