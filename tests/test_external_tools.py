"""Adapters on made-up programs and mocks: no model runs."""

import json
import runpy

import pytest

from sanibench.tools.answers import sanitize_all
from sanibench.tools.setup import ToolUnavailable, build_tool
from sanibench.tools.tool_maps import tool_map
from tests.helpers import CASES, cases

EXTERNAL = CASES.parent.parent / "external_tools"
PROGRAMS = cases("tools-programs", "program")
COMMANDS = cases("tools-commands")


def _adapter(folder: str) -> dict:
    return runpy.run_path(str(EXTERNAL / folder / "sanitize.py"))


@pytest.mark.parametrize("case", COMMANDS)
def test_a_command_answers_each_record_on_its_own_and_tells_what_ran(config, tmp_path, case):
    for path, name in case["files"].items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(PROGRAMS[name].replace("EXTERNAL", repr(str(EXTERNAL))))
    given = json.dumps(case["tool"]).replace("{tmp}", tmp_path.as_posix())
    config.tools = {"t": json.loads(given)}
    records = [(str(i), text, "pl") for i, text in enumerate(case.get("records", []))]
    out = sanitize_all(tool := build_tool("t", config), records, case.get("labelled", {}))
    shown = [o.text if o.status == "ok" else o.status for o in out.values()]
    assert shown == case.get("answers", [])
    assert all(e in o.error for o, e in zip(out.values(), case.get("errors", []), strict=False))
    assert all(out[key].spans == spans for key, spans in case.get("spans", {}).items())
    info, classes = tool.info(), sorted(tool.classes or ())
    assert {key: info.get(key) for key in case.get("info", {})} == case.get("info", {})
    assert info.get("classes", classes) == classes


@pytest.mark.parametrize("case", cases("tools-adapters"), ids=lambda case: case["tool"])
def test_an_adapter_runs_at_the_settings_and_the_version_of_its_map(case):
    tool, module = tool_map(case["tool"]), _adapter(case["folder"])
    value = {name: one.value for name, one in tool.settings.items()}
    assert module.get("DEVICE") == value.get("device")
    assert module.get("REVISION", "") in tool.about["version"]
    for names, setting in case.get("settings", {}).items():
        found = [module[name] for name in names.split()]
        assert found == (value[setting] if len(found) > 1 else [value[setting]]), names
    if parse := case.get("parse"):
        assert [list(s[:3]) for s in module[parse["function"]](*parse["args"])] == parse["found"]


def test_lexedit_joins_tokens_into_spans_and_reads_a_person_below_its_label():
    labels = {0: "O", 1: "B-PER", 2: "I-PER", 3: "B-ORG"}
    probs = [
        [0.05, 0.9, 0.03, 0.02],
        [0.7, 0.1, 0.2, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.1, 0.0, 0.0, 0.9],
        [0.9, 0.05, 0.05, 0.0],
    ]
    offsets = [(0, 3), (4, 9), (0, 0), (10, 14), (15, 18)]
    found = _adapter("lexedit_legal_ner")["decode"](probs, offsets, labels)
    assert [span[:3] for span in found] == [(0, 9, "PER"), (10, 14, "ORG")]
    assert [span[3] for span in found] == pytest.approx([0.6, 0.9])


def test_gliner_reads_long_texts_in_overlapping_pieces_and_puts_spans_back_in_place():
    module = _adapter("gliner_pii")
    text = " ".join(f"w{n}" for n in range(400))
    start = text.index("w300")
    pieces = module["windows"](text)
    assert [(offset, len(piece.split())) for offset, piece in pieces] == [(0, 350), (start, 100)]
    assert module["windows"]("  Ala ma kota") == [(2, "Ala ma kota")]

    class Model:
        def predict_entities(self, piece, labels, threshold):
            return [{"start": 0, "end": 2, "label": labels[0], "score": 0.5}]

    found = module["find"](Model(), text, ["person"])
    assert found == [(0, 2, "person", 0.5), (start, start + 2, "person", 0.5)]


def test_a_product_run_by_hand_answers_with_the_file_its_app_wrote_for_each_record(
    config, tmp_path
):
    config.tools = {"t": {"adapter": "folder", "map": "beznazwisk", "tier": "task"}}
    with pytest.raises(ToolUnavailable, match="no folder"):
        build_tool("t", config)
    config.local = {"t": {"folder": "answers"}}
    (tmp_path / "answers").mkdir()
    (tmp_path / "answers/a-1_anon.txt").write_bytes(b"[OSOBA_1] mieszka w [MIASTO_1]\r\n")
    (tmp_path / "answers/a-2_anon.txt").write_text("  ")
    items = [
        ("a-1", "Ala mieszka w Lublinie", "pl"),
        ("a-2", "Jan", "pl"),
        ("a-3", "Ewa", "pl"),
    ]
    out = build_tool("t", config).sanitize_batch(items)
    assert out["a-1"].text == "[OSOBA_1] mieszka w [MIASTO_1]\r\n"
    assert "is empty" in out["a-2"].error and "cannot be read" in out["a-3"].error


def test_parawan_runs_the_version_of_its_map():
    pinned = tool_map("parawan").about["version"].split()[1].rstrip(",")
    assert f'const PINNED = "{pinned}";' in (EXTERNAL / "parawan/sanitize.mjs").read_text("utf-8")


def test_a_program_with_a_map_gets_its_tier_s_settings(config, tmp_path):
    (tmp_path / "tool.py").write_text(PROGRAMS["argv"])
    command = ["{python}", str(tmp_path / "tool.py"), "--classes", "{classes}"]
    command += ["--settings", "{settings}", "{input}", "{output}"]
    config.results_dir = tmp_path
    shipped = tool_map("presidio").settings["phone_regions"].value
    expected = {"default": shipped, "task": [*shipped, "PL"]}
    for tier, countries in expected.items():
        config.tools = {"t": {"map": "presidio", "tier": tier, "command": command}}
        argv = build_tool("t", config).info()["argv"]
        given = json.loads(argv[argv.index("--settings") + 1])
        assert given["phone_regions"] == countries and given["threshold"] == 0
