"""A tool's answers from a program or from saved spans, and its failures."""

import builtins
import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from sanibench.dataset.profiles import presets
from sanibench.files import read_json
from sanibench.runner import derive, drop_evidence, publish, rescore, run_benchmark
from sanibench.scoring.evidence import write_records
from sanibench.tools.adapters.command import _parsed
from sanibench.tools.answers import sanitize_all
from sanibench.tools.base import BaseTool, masked
from sanibench.tools.setup import ToolUnavailable, build_tool, derived
from sanibench.tools.tool_maps import classes_on, tool_map
from tests.helpers import cases

PROGRAM = """import json, sys
if "--info" in sys.argv:
    sys.exit(2)
open(sys.argv[3], "w").write(json.dumps([sys.argv[1], *sys.argv[4:]]))
with open(sys.argv[2], "w") as out:
    for row in map(json.loads, open(sys.argv[1], encoding="utf-8")):
        if row["text"] == "stop":
            out.flush()
            sys.exit(3)
        out.write(json.dumps({"id": row["id"], "text": row["id"]}) + "\\n")
"""


@pytest.mark.parametrize("row", cases("run-answers"), ids=lambda row: json.dumps(row["answer"]))
def test_an_answer_outside_the_contract_fails_its_record(row):
    got = _parsed(
        row["answer"], row.get("text", "Ala ma kota"), row.get("classes"), "", row.get("known")
    )
    assert (got.status, got.error or got.text) == (row["status"], row["out"])


def test_a_program_sees_positions_and_fails_only_the_records_it_did_not_answer(config, tmp_path):
    (script := tmp_path / "p.py").write_text(PROGRAM, encoding="utf-8")
    note, folder = tmp_path / "note.json", config.results_dir / "p"
    config.tools = {"p": {"command": ["{python}", str(script), "{input}", "{output}", str(note)]}}
    config.tools["p"]["command"].append('{{"a": 1}}')
    out = sanitize_all(build_tool("p", config), [(k, k, "pl") for k in ("ok", "stop", "after")])
    exited = "the command exited with status 3"
    assert [answer.text or answer.error for answer in out.values()] == ["0", exited, exited]
    given, option = json.loads(note.read_text("utf-8"))
    assert Path(given).parent.parent == folder and option == '{"a": 1}'
    tool = build_tool("p", config)
    assert tool.info()["info_error"] == "the command exited with status 2"


@pytest.mark.parametrize("row", cases("run-errors"), ids=lambda row: row["why"])
def test_an_error_never_quotes_a_labelled_value_or_the_home_folder(config, row):
    class Raising(BaseTool):
        def sanitize(self, text, lang):
            message = row["raised"].format(text=text, home=Path.home(), long="x" * 500)
            raise getattr(builtins, row["kind"])(message)

    error = sanitize_all(Raising("r", config), [("a", row["text"], "pl")], {"a": row["values"]})[
        "a"
    ].error
    assert error.startswith(row["error"]) and len(error) == row.get("length", len(row["error"]))


def _rows(folder, key=None):
    lines = (folder / "outputs.jsonl").read_bytes().splitlines()
    rows = {row["id"]: row for row in map(json.loads, lines)}
    return {record: row.get(key, "") for record, row in rows.items()} if key else rows


class Model(BaseTool):
    """A fake bards.ai v3: capitalised words as names, numbers as dates; fails on pl-gov-002."""

    def sanitize(self, text, lang):
        if text.startswith("Od poniedziałku"):
            raise ValueError("cannot read this one")
        spans = [[m.start(), m.end(), "PERSON_NAME", 0.9] for m in re.finditer(r"[A-Z]\w+", text)]
        spans += [[m.start(), m.end(), "DATE_TIME", None] for m in re.finditer(r"\d+", text)]
        return masked(text, spans, self.classes, self.known)


FAKE = {"map": "bardsai-v3", "tier": "task", "every_class": True}


def test_one_run_of_a_model_that_finds_every_class_gives_its_default_tier_too(config):
    config.tools = {**derived({"fake": FAKE}), "fake-direct": {"map": "bardsai-v3"}}
    for tool in (Model("fake", config), Model("fake-direct", config)):
        run_benchmark(tool, config)
    derive("fake-default", config)
    task, direct, written = (
        _rows(config.results_dir / n) for n in ("fake", "fake-direct", "fake-default")
    )
    texts = [{record: row["text"] for record, row in rows.items()} for rows in (written, direct)]
    assert texts[0] == texts[1] != {record: row["text"] for record, row in task.items()}
    assert [row.get("spans") for row in written.values()] == [r.get("spans") for r in task.values()]
    assert written["pl-gov-002"]["status"] == "error"


def test_a_derived_section_is_a_result_only_while_its_source_is_a_result(config):
    config.tools = derived({"fake": FAKE})
    run_benchmark(Model("fake", config), config)
    derive("fake-default", config)
    write_records(config.results_dir, config.dataset.records)
    manifest = config.results_dir / "manifest.json"

    def published():
        publish(config, config.dataset.fingerprint(), None, {}, None)
        return set(read_json(manifest)["tools"]) if manifest.exists() else set()

    assert published() == {"fake", "fake-default"}
    drop_evidence(config.results_dir / "fake")
    assert published() == set()


def test_a_section_of_saved_spans_needs_a_run_of_its_source_in_the_folder(config):
    config.tools = derived({"fake": FAKE})
    with pytest.raises(ToolUnavailable, match="no answers of fake in this run folder"):
        derive("fake-default", config)


def test_a_section_of_saved_spans_needs_its_source_to_have_answered_as_it_is_set_up_now(config):
    config.tools = derived({"fake": FAKE})
    run_benchmark(Model("fake", config), config)
    config.tools["fake"] = {**FAKE, "tier": "default"}
    with pytest.raises(ToolUnavailable, match="answered with another set-up"):
        derive("fake-default", config)


def test_a_section_takes_its_spans_only_from_another_section_with_its_own_map(config):
    config.tools = {
        "same": {"source": "same", "map": "bardsai-v3"},
        "other": {"map": "presidio"},
        "via": {"source": "other", "map": "bardsai-v3"},
    }
    for name in ("same", "via"):
        with pytest.raises(ToolUnavailable, match="another section with the same map"):
            derive(name, config)


def test_a_saved_span_with_a_label_outside_the_tools_map_fails_its_record_again(config):
    config.tools = {"fake": FAKE}
    run_benchmark(Model("fake", config), config)
    answers = config.results_dir / "fake" / "outputs.jsonl"
    answers.write_text(answers.read_text("utf-8").replace("PERSON_NAME", "NO_SUCH_LABEL"), "utf-8")
    again = replace(config, results_dir=config.results_dir.parent / "again")
    rescore("fake", again, config.results_dir)
    errors = [row["error"] for row in _rows(again.results_dir / "fake").values() if "error" in row]
    assert sum("is not in the tool's map in the saved answer" in e for e in errors) == 2


def test_a_section_with_rules_runs_on_their_documents_with_the_classes_they_must_mask(config):
    config.tools = derived({"fake": FAKE})
    run_benchmark(official := Model("fake", config), config)
    summary = derive("fake-hipaa-safe-harbor", config)
    classes = classes_on(tool_map("bardsai-v3"), "task", presets()["hipaa-safe-harbor"])
    assert classes != official.classes
    assert list(_rows(config.results_dir / "fake-hipaa-safe-harbor")) == ["us-fin-001"]
    assert summary["classes_on"] == sorted(classes)
    assert summary["tool_config"]["rules"] == "hipaa-safe-harbor"
    again = replace(config, results_dir=config.results_dir.parent / "again")
    rescored = rescore("fake-hipaa-safe-harbor", again, config.results_dir)
    assert rescored["classes_on"] == summary["classes_on"]
    path = config.results_dir / "fake-hipaa-safe-harbor" / "summary.json"
    saved = json.loads(path.read_text("utf-8"))
    for recorded in (["x", *saved["classes_on"]], None):
        path.write_text(json.dumps({**saved, "classes_on": recorded}), "utf-8")
        with pytest.raises(ValueError, match="now turns on other classes"):
            rescore("fake-hipaa-safe-harbor", again, config.results_dir)


def test_a_rescore_writes_the_placeholders_again_from_the_saved_spans(config):
    config.tools = {"fake": {"map": "bardsai-v3", "tier": "task"}}
    run_benchmark(Model("fake", config), config)
    answers = config.results_dir / "fake" / "outputs.jsonl"
    answers.write_text(answers.read_text("utf-8").replace("[REDACTED]", "[PERSON_NAME]"), "utf-8")
    again = replace(config, results_dir=config.results_dir.parent / "again")
    rescore("fake", again, config.results_dir)
    texts = _rows(again.results_dir / "fake", "text")
    assert "[PERSON_NAME]" not in "".join(texts.values()) and "[REDACTED]" in "".join(
        texts.values()
    )
