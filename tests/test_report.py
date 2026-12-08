"""The report (`sanibench.measures.report`) from runs on tests/cases/report-records.toml."""

import json
import re
import shutil
from dataclasses import replace

import pytest

from sanibench import runner
from sanibench.config import Config
from sanibench.dataset.profiles import default_profile, presets
from sanibench.files import read_lines
from sanibench.measures import report, stats
from sanibench.measures.aggregate import Scored
from sanibench.runner import run_benchmark
from sanibench.scoring.evidence import write_records
from sanibench.tools.adapters.references import PassthroughTool
from sanibench.tools.base import BaseTool, Sanitized
from tests.helpers import Scrambler, cases, write_record

TASK = {"map": "presidio", "tier": "task"}
SECTIONS = {
    **dict.fromkeys(("names", "copier", "broken"), TASK),
    "quiet": {**TASK, "publish": False},
}
FILES = ("summary.md", "manifest.json")


class Names(BaseTool):
    def sanitize(self, text, lang):
        for name in ("Jan Kowalski", "John Parrow", "Anna Nowak", "Ewy Lis"):
            text = text.replace(name, "[X]")
        return Sanitized(text)


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    """(summaries, config, report): copier masks nothing, broken fails, quiet is internal."""
    root = tmp_path_factory.mktemp("report")
    for row in cases("report-records"):
        write_record(root / "data", row["folder"], row["name"], row["text"])
    config = Config(root, root / "data", root / "run", SECTIONS)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(stats, "PERMUTATIONS", 99)
        patch.setattr(runner, "git_state", lambda *a, **k: {"commit": "c0de", "dirty": False})
        write_records(config.results_dir, config.dataset.records)
        made = [Names("names", config), PassthroughTool("copier", config)]
        made += [BaseTool("broken", config), Scrambler("quiet", config)]
        made += [Scrambler("scrambler", config), PassthroughTool("passthrough", config)]
        yield {t.name: run_benchmark(t, config) for t in made}, config, _report(config)


def _report(config, directory=None, tools=None, dataset="", profile=None):
    """summary.md of a run folder (the config's unless `directory`), for the records' dataset
    unless `dataset`."""
    directory = directory or config.results_dir
    copier = json.loads((directory / "copier" / "summary.json").read_text("utf-8"))
    dataset = dataset or copier["dataset"]["fingerprint"]
    config = replace(config, results_dir=directory)
    return runner.publish(config, dataset, tools, {}, profile).read_text("utf-8")


def _measures(config, name):
    """A tool's measures on every record, from its evidence by stage 2."""
    records = {row["id"]: row for row in read_lines(config.results_dir / "records.jsonl")}
    evidence = read_lines(config.results_dir / name / "evidence.jsonl")
    return Scored(records, evidence, default_profile()).measures()


def _table(text, heading):
    """The rows of the table under a heading (its start), cell by cell, its header left out."""
    section = next(part for part in text.split("\n## ") if part.startswith(heading))
    lines = section.split("\n## ")[0].splitlines()
    rows = [line.strip("|").split(" | ") for line in lines if line.startswith("| ")]
    return [[cell.strip() for cell in row] for row in rows[1:]]


def _holm(text):
    """The `p, Holm` cell of each pair of the F2 table of `task`, by (A, B)."""
    table = text.split("\n`task`, F2:\n")[1].split("\n\n`")[0]
    rows = [line.strip("|").split(" | ") for line in table.splitlines() if line.startswith("| ")]
    return {(row[0].strip(), row[1]): row[4] for row in rows[1:]}


def test_every_tier_is_a_table_in_order_of_f2_with_no_rank_written_the_same_each_time(folder):
    summaries, config, text = folder
    task = [name for name in summaries if summaries[name]["tool_config"].get("tier")]
    rows = _table(text, "Main results: `task`")
    shown = [float(re.match(r"-?\d+\.\d", row[2]).group()) if row[2] != "—" else -1 for row in rows]
    assert shown == sorted(shown, reverse=True)
    assert sorted(row[0].split(" (")[0] for row in rows) == sorted(task)
    assert [row[0] for row in _table(text, "Tier")] == ["scrambler"]
    assert [row[0] for row in _table(text, "Reference rows")] == ["passthrough"]
    assert "under the profile `default` (`" in text and not re.search(r"\brank", text, re.I)
    manifest = json.loads((config.results_dir / "manifest.json").read_text("utf-8"))
    assert set(manifest["tools"]) == set(summaries)
    first = {name: (config.results_dir / name).read_bytes() for name in FILES}
    _report(config)
    assert {name: (config.results_dir / name).read_bytes() for name in FILES} == first


@pytest.mark.parametrize("row", cases("report-order"), ids=lambda row: row["why"])
def test_the_order_is_f2_then_the_lower_leak_then_the_name(row):
    found = {n: {"f2": {"rate": None if f2 == "none" else f2}, "leak": {"rate": leak}}
             for n, f2, leak in row["tools"]}  # fmt: skip
    assert sorted(found, key=lambda name: report._place(found[name], name)) == row["order"]


def test_the_pairs_are_tested_over_the_published_tools_alone_with_holm(folder, tmp_path):
    """Holm decides on the unrounded p (2 · 0.024998 = 0.049996) and shows it rounded; p = 0
    stays."""
    text = folder[2]
    shutil.rmtree((alone := shutil.copytree(folder[1].results_dir, tmp_path / "run")) / "quiet")
    holm = [_holm(found) for found in (text, _report(folder[1], alone))]
    assert holm[0] == holm[1]
    assert set(holm[0]) == {("names", "broken"), ("names", "copier"), ("broken", "copier")}
    assert "| quiet (internal, not for publication) | library |" in text
    report._correct(rows := [{"p": 0.024998}, {"p": 0.9}, {"p": 0.0}])
    assert [(r["p_holm"], r["clear"]) for r in rows] == [
        (pytest.approx(0.049996), True),
        (0.9, False),
        (0, True),
    ]


@pytest.mark.parametrize("row", cases("report-stale"), ids=lambda row: row["change"])
def test_a_result_that_is_not_of_this_run_is_left_out_and_named(folder, tmp_path, row):
    directory = shutil.copytree(folder[1].results_dir, tmp_path / "run")
    summary = folder[0]["copier"]
    if row["change"] == "code":
        (directory / "copier" / "summary.json").write_text(json.dumps({**summary, "scoring": {}}))
    tools = {**SECTIONS, "scrambler": {}, "passthrough": {}, "copier": {"threshold": 1}}
    tools, dataset = (tools if row["change"] == "configured" else None), row["change"] == "data"
    text = _report(folder[1], directory, tools, "another dataset" if dataset else "")
    assert row["note"] in text and "| copier |" not in text


def test_a_section_with_rules_is_reported_under_the_preset_of_that_name_alone(folder, tmp_path):
    directory = shutil.copytree(folder[1].results_dir, tmp_path / "run")
    path = directory / "names" / "summary.json"
    summary = json.loads(path.read_text("utf-8"))
    summary["tool_config"]["rules"] = "locked-only"
    path.write_text(json.dumps(summary), "utf-8")
    for profile, shown in ((None, False), (presets()["locked-only"], True)):
        text = _report(folder[1], directory, profile=profile)
        tools = json.loads((directory / "manifest.json").read_text("utf-8"))["tools"]
        assert ("| names |" in text) is shown
        assert ("names (not set up for the rules of this profile)" in text) is not shown
        assert tools["names"]["tool_config"] == {**TASK, "rules": "locked-only"}


def test_a_tool_that_leaves_every_text_and_one_that_masks_every_word_are_the_extremes(folder):
    for row in cases("report-rows"):
        found = _measures(folder[1], row.pop("tool"))
        assert {name: found[name]["rate"] for name in row} == row, found
