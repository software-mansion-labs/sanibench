"""The tier rule (sanibench/tools/tool_maps.py): maps, cards, refusals, Presidio, recognizers."""

import re
import tomllib
from dataclasses import replace

import pytest

from sanibench.config import load_config
from sanibench.dataset.classes import classes
from sanibench.dataset.profiles import default_profile, presets
from sanibench.docs_generators.tools_doc import DOCUMENT, ROOT, render, run_maps
from sanibench.tools.adapters.presidio import configured
from sanibench.tools.adapters.recognizers import find
from sanibench.tools.adapters.references import PatternsTool
from sanibench.tools.setup import COMMON, ToolUnavailable, build_tool
from sanibench.tools.tool_maps import ABOUT, _load_map, classes_on, tool_map, tool_maps
from tests.helpers import FIXTURES, cases, doc

PRESIDIO, MAP = cases("tools-presidio-setup", None), cases("tools-refusals", "map")
BASE = tomllib.loads((ROOT / "config.toml").read_text("utf-8"))["tools"]
TOOLS = load_config(ROOT / "config.toml").tools


def _only(profile, must):
    return replace(profile, policies={c: "must" if c in must else "keep" for c in profile.policies})


def test_every_map_runs_by_the_one_rule_symmetric_and_monotone_whatever_the_profile():
    base = default_profile()
    for tool in tool_maps().values():
        shipped = {n for n, one in tool.classes.items() if one.shipped}
        for c in classes():
            on = classes_on(tool, "task", _only(base, {c}))
            held = {n for n, one in tool.classes.items() if one.in_core}
            assert on == {n for n in held if c in tool.classes[n].covers}, (tool.name, c)
        for profile in presets().values():
            must = {c for c, policy in profile.policies.items() if policy == "must"}
            task = classes_on(tool, "task", profile)
            assert task == classes_on(tool, "task", replace(profile, documents=None)), profile.name
            assert classes_on(tool, "default", profile) == shipped, (tool.name, profile.name)
            for c in classes():
                assert task <= classes_on(tool, "task", _only(profile, must | {c})), (
                    tool.name,
                    profile.name,
                    c,
                )


def test_config_runs_every_map_in_default_and_task_and_a_map_names_its_models_classes():
    for tool in tool_maps().values():
        sections = {name: o for name, o in TOOLS.items() if o.get("map", name) == tool.name}
        assert {o.get("tier", "default") for o in sections.values()} == {"default", "task"}, (
            tool.name
        )
        assert tool.name in run_maps(), tool.name
        for name, options in sections.items():
            assert set(options) <= {*COMMON, "command", "venv"}, name
            flags = [part for part in options.get("command", []) if part[:2] == "--"]
            given = ([], ["--classes"], ["--classes", "--settings"])
            assert options.get("kind", tool.kind) == tool.kind and flags in given, name
            source = sections[options["source"]] if "source" in options else {"tier": "task"}
            assert source["tier"] == "task", name
        for labels in FIXTURES.glob(f"model-labels/{tool.name}.toml"):
            model = tomllib.loads(labels.read_text("utf-8"))
            pinned = [tool.about["version"], *(source["where"] for source in tool.sources.values())]
            assert any(model["revision"] in text for text in pinned), (
                tool.name,
                "a label list of another revision",
            )
            assert set(model["labels"]) == set(tool.classes), tool.name


def test_config_derives_a_default_section_and_one_for_each_preset_that_sets_a_tool_up_otherwise():
    official = default_profile()
    expected = {
        f"{tool.name}-{name}"
        for tool in tool_maps().values()
        for name, preset in presets().items()
        if classes_on(tool, "task", preset) != classes_on(tool, "task", official)
    }
    assert {name for name, options in TOOLS.items() if "rules" in options} == expected
    assert {name for name, options in TOOLS.items() if options.get("tier") == "default"} == {
        f"{tool}-default" for tool in tool_maps()
    }
    for name, options in TOOLS.items():
        base = BASE.get(options.get("map", name))
        if "rules" in options or options.get("tier") == "default":
            assert options["tier"] == ("task" if "rules" in options else "default")
            assert ("source" in options) is bool(base.get("every_class")), name


@pytest.mark.parametrize("case", cases("tools-refusals"), ids=lambda case: case["fault"])
def test_a_tool_or_a_map_against_the_rules_is_refused_saying_where(config, tmp_path, case):
    config.tools, config.results_dir = {"t": case.get("section", {})}, tmp_path
    text = "\n\n".join(case.get(part, MAP[part]) for part in MAP)
    about = "\n".join(f'{key} = "x"' for key in ABOUT)
    (path := tmp_path / "tool.toml").write_text(text.replace("ABOUT", about), "utf-8")
    with pytest.raises((ToolUnavailable, ValueError), match=case["fault"]):
        build_tool("t", config) if "section" in case else _load_map(path)


def test_docs_tools_md_is_the_document_of_the_maps_config_runs():
    assert doc(DOCUMENT.name) == render(), "run `python -m sanibench.docs_generators.tools_doc`"


@pytest.mark.parametrize("row", cases("tools-references"), ids=lambda row: row["text"][:20])
def test_a_reference_masks_by_its_rule_alone_the_same_every_time(config, row):
    tool = PatternsTool("patterns", config)
    assert {tool.sanitize(row["text"], row["lang"]).text for _ in range(2)} == {row["out"]}


@pytest.mark.parametrize("case", cases("recognizers-found"), ids=lambda case: case["text"])
def test_a_valid_number_is_found_however_it_is_written_and_the_nearest_label_decides(case):
    text, numbers = re.sub(r"[][]", "", case["text"]), re.findall(r"\[(.*?)\]", case["text"], re.S)
    found, expected = find(text), list(zip(case["found"], numbers, strict=True))
    assert [(s.recognizer, text[s.start : s.end]) for s in found] == expected
    assert [s.context for s in found] == case.get("context", [s.context for s in found])
    assert {s.class_id for s in found} <= set(classes())


@pytest.mark.parametrize("case", cases("recognizers-not-found"), ids=lambda case: case["text"])
def test_a_number_its_check_digits_label_or_form_rule_out_is_not_found(case):
    assert find(case["text"]) == [], case["why"]


@pytest.mark.parametrize("case", cases("tools-presidio-setup"), ids=lambda case: case["tier"])
def test_presidio_is_its_vendors_files_with_the_entities_its_tier_turns_on(case):
    presidio, tier, profile = tool_map("presidio"), case["tier"], default_profile()
    vendor, on = PRESIDIO["vendor"], classes_on(presidio, tier, profile)
    ner = (found := configured(presidio, tier, on, vendor)).nlp["ner_model_configuration"]
    enabled = {r["name"]: r.get("enabled", True) for r in found.recognizers["recognizers"]}
    assert enabled == case["enabled"] and ner["labels_to_ignore"] == case["labels_to_ignore"]
    assert found.phone_regions == case["phone_regions"]
    assert (found.languages, found.threshold) == (["en", "pl"], 0)
    assert ner["model_to_presidio_entity_mapping"]["persName"] == "PERSON"
