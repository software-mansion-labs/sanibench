"""run.py and the runner: stops, tools left out, rescore, and the code a run records."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import run
from sanibench import runner
from sanibench.dataset.profiles import DEFAULT
from sanibench.provenance import PACKAGE, SCORING, STAGE2
from sanibench.tools.adapters.references import PassthroughTool
from sanibench.tools.setup import ToolUnavailable, build_tool
from tests.helpers import FIXTURES, answered, cases, write_record

pytestmark = pytest.mark.usefixtures("few_draws")


def _main(tmp_path, *args, toml="", data=FIXTURES, out="r"):
    """run.py on a config.toml of `toml` in tmp_path and the dataset `data`, into tmp_path/out."""
    if toml is not None:
        (tmp_path / "config.toml").write_text(toml, encoding="utf-8")
    places = ["--config", str(tmp_path / "config.toml"), "--data", str(data)]
    return run.main([*places, *(["--out", str(tmp_path / out)] if out else []), *args])


def _summary(folder, tool="scrambler"):
    return json.loads((folder / tool / "summary.json").read_text("utf-8"))


@pytest.mark.parametrize("row", cases("run-stops"), ids=lambda row: row["message"])
def test_what_the_run_cannot_follow_stops_it_before_any_tool(config, tmp_path, capsys, row):
    data = tmp_path / "data" if "record" in row else FIXTURES
    if "record" in row:
        write_record(data, "human/pl", "a.txt", row["record"])
    if "local" in row:
        (tmp_path / "config.local.toml").write_text(row["local"], encoding="utf-8")
    if "{run}" in row.get("args", []):
        answered(config)
    args = [p.format(run=config.results_dir, empty=tmp_path / "e") for p in row.get("args", [])]
    with pytest.raises(SystemExit) as stop:
        _main(tmp_path, "--benchmark", "all", *args, toml=row.get("toml"), data=data, out="o")
    assert row["message"] in str(stop.value) + capsys.readouterr().err
    assert not (tmp_path / "o").exists()


@pytest.mark.parametrize("benchmark", ["all", "boom"])
def test_a_tool_that_crashes_or_cannot_run_leaves_the_others_running(
    tmp_path, monkeypatch, capsys, benchmark
):
    toml = '[tools.boom]\nadapter = "passthrough"\n'
    toml += '[tools.bad]\nadapter = "velonos"\nmap = "velonos"\nkind = "app"\n'
    _main(tmp_path, "--benchmark", "boom", toml=toml)
    monkeypatch.setattr(run, "build_tool", lambda n, c: build_tool(n, c) if n != "boom" else None)
    assert _main(tmp_path, "--benchmark", benchmark, toml=toml) == 1
    err, summary = capsys.readouterr().err, (tmp_path / "r" / "summary.md").read_text("utf-8")
    assert "boom: FAILED: AttributeError" in err
    assert "| boom" not in summary and "boom (stopped by an error)" in summary
    boom = tmp_path / "r" / "boom"
    assert (boom / "summary.json").exists()
    assert not (boom / "evidence.jsonl").exists() and not (boom / "verdicts.jsonl").exists()
    assert (tmp_path / "r" / "passthrough").exists() == (benchmark == "all")
    assert ("bad: unavailable: tools.bad.kind must be one of" in err) == (benchmark == "all")
    assert _main(tmp_path, "--benchmark", "bad", toml=toml) == 1
    assert _main(tmp_path, "--benchmark", "passthrough", toml=toml) == 0
    monkeypatch.setattr(PassthroughTool, "sanitize", lambda *args: 1 / 0)
    assert _main(tmp_path, "--benchmark", "passthrough", toml=toml) == 1


def test_a_tool_that_cannot_run_is_named_in_the_report_and_fails_the_run(tmp_path, monkeypatch):
    toml = '[tools.bad]\nadapter = "velonos"\nmap = "velonos"\nkind = "app"\n'
    assert _main(tmp_path, "--benchmark", "passthrough", toml=toml) == 0

    def gone(name, config):
        if name == "passthrough":
            raise ToolUnavailable("gone")
        return build_tool(name, config)

    monkeypatch.setattr(run, "build_tool", gone)
    assert _main(tmp_path, "--benchmark", "all", toml=toml) == 1
    summary = (tmp_path / "r" / "summary.md").read_text("utf-8")
    assert "bad (unavailable: tools.bad.kind must be one of" in summary
    assert "| passthrough" in summary and "passthrough (unavailable" not in summary
    assert "passthrough" in (tmp_path / "r" / "manifest.json").read_text("utf-8")


def test_a_crash_of_the_scoring_leaves_the_answers_and_a_summary_to_rescore(tmp_path, monkeypatch):
    with monkeypatch.context() as patched:
        patched.setattr(runner, "write_tool", lambda *args: 1 / 0)
        assert _main(tmp_path, "--benchmark", "passthrough") == 1
    folder = tmp_path / "r" / "passthrough"
    assert (folder / "outputs.jsonl").exists() and (folder / "summary.json").exists()
    assert not (folder / "evidence.jsonl").exists()
    assert (
        _main(tmp_path, "--benchmark", "passthrough", "--rescore", str(tmp_path / "r"), out="a")
        == 0
    )
    assert (tmp_path / "a" / "passthrough" / "evidence.jsonl").exists()
    assert _main(tmp_path, "--benchmark", "passthrough") == 0
    assert (folder / "evidence.jsonl").exists()


def test_a_run_folder_in_a_repository_must_be_ignored_by_it(tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / ".gitignore").write_text("results/\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="does not ignore it"):
        _main(tmp_path, "--benchmark", "passthrough", out="dry")


def test_a_rescore_scores_saved_answers_and_asks_no_tool(config, tmp_path, monkeypatch, capsys):
    """A rescore that built or ran a tool would fail."""
    source = answered(config)
    before = {path: path.read_bytes() for path in source.rglob("*") if path.is_file()}
    monkeypatch.setattr(run, "build_tool", None)
    monkeypatch.setattr(run, "run_benchmark", None)
    rescore = ["--benchmark", "all", "--rescore", str(source)]
    assert _main(tmp_path, *rescore, "--profile", str(DEFAULT), out="again") == 0
    for out in (".", "sub", "sub/deeper", ".."):
        with pytest.raises(SystemExit, match="a rescore writes into a folder apart from the run"):
            _main(tmp_path, "--benchmark", "all", "--rescore", str(source), out=f"results/{out}")
    first, again = _summary(source), _summary(tmp_path / "again")
    assert {path: path.read_bytes() for path in source.rglob("*") if path.is_file()} == before
    assert (
        again["tool_config"] == first["tool_config"] and again["classes_on"] == first["classes_on"]
    )
    for name in ("outputs.jsonl", "evidence.jsonl", "verdicts.jsonl"):
        assert (tmp_path / "again" / "scrambler" / name).read_bytes() == (
            source / "scrambler" / name
        ).read_bytes()
    assert "under the profile `default`" in (tmp_path / "again" / "summary.md").read_text("utf-8")
    data = shutil.copytree(FIXTURES, tmp_path / "data")
    new = "---\nid: pl-new\nlabels: classes\n---\nPan [[Jan Nowak|person/private]]."
    write_record(data, "generated/pl", "a.txt", new)
    argv = ["--benchmark", "scrambler", "--rescore", str(source)]
    assert _main(tmp_path, *argv, data=data, out="new") == 1
    assert "1 of 4 records have no saved answer: run it again" in capsys.readouterr().err
    with pytest.raises(SystemExit, match="no record of the evidence is one of"):
        _main(tmp_path, *argv, "--documents", "uk", out="none")
    (source / "scrambler" / "summary.json").unlink()
    assert _main(tmp_path, *argv, out="cut") == 1
    assert "no summary.json says how the tool was set up" in capsys.readouterr().err


def test_a_pack_copies_the_evidence_and_never_the_answers(config, tmp_path):
    source = answered(config)
    assert run.main(["--pack", str(source), "--out", str(tmp_path / "pack")]) == 0
    packed = {
        path.relative_to(tmp_path / "pack").as_posix()
        for path in (tmp_path / "pack").rglob("*.json*")
    }
    assert packed == {
        "scrambler/evidence.jsonl",
        "scrambler/verdicts.jsonl",
        "scrambler/summary.json",
    }


NOT_HASHED = {"__init__.py", "provenance.py"}


def _imported_by_the_scorer() -> dict[str, Path]:
    """The sanibench modules that the leak rule, evidence and aggregate load, by name."""
    code = "import json, sys, sanibench.scoring.leakage, sanibench.scoring.evidence\n"
    code += "import sanibench.measures.aggregate\n"
    code += "mine = {n: m.__file__ for n, m in sys.modules.items() if n.startswith('sanibench')}\n"
    code += "print(json.dumps(mine))"
    found = subprocess.run([sys.executable, "-c", code], capture_output=True, cwd=PACKAGE.parent)
    return {name: Path(file) for name, file in json.loads(found.stdout).items()}


def test_the_evidence_manifest_hashes_every_module_the_scorer_and_the_aggregator_import():
    """An empty __init__.py holds no code; the scorer never imports an extra measurement; the
    version and the provenance code are not scoring."""
    imported = _imported_by_the_scorer()
    named = {
        file.relative_to(PACKAGE).as_posix() for file in imported.values() if file.stat().st_size
    }
    assert sorted(named - {*SCORING, *STAGE2, *NOT_HASHED}) == []
    assert [name for name in imported if name.startswith("sanibench.extra")] == []
