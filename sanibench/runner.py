"""A tool's run, rescore or derived section as answers, evidence and summary, and the report."""

from datetime import UTC, date, datetime
from pathlib import Path

from sanibench import __version__
from sanibench.config import Config
from sanibench.dataset.profiles import Profile, counted_records, default_profile
from sanibench.dataset.records import Record
from sanibench.files import read_lines, read_summary, write_summary
from sanibench.measures import aggregate
from sanibench.measures.report import write_report
from sanibench.provenance import PACKAGE, git_state, scoring_code, shown
from sanibench.scoring.evidence import manifest_entry, write_manifest, write_tool
from sanibench.tools.answers import OUTPUTS, sanitize_all, saved_answers, write_outputs
from sanibench.tools.base import BaseTool, Sanitized, failed
from sanibench.tools.setup import ToolUnavailable, belongs, resolve


def run_name(fingerprint: str) -> str:
    """The name of a run folder: the day and the dataset, so runs on other data never mix."""
    return f"{date.today().isoformat()}-{fingerprint[:8]}"


def rescore(name: str, config: Config, source: Path) -> dict:
    """Score `name`'s answers saved in `source` again into config.results_dir; no tool is asked."""
    earlier = _earlier(source / name)
    if "tool_config" not in earlier:
        raise ValueError(f"{name}: no summary.json says how the tool was set up: run it again")
    setup = resolve(name, earlier["tool_config"])
    classes = _listed(setup.classes)
    if earlier["classes_on"] != classes:
        raise ValueError(
            f"{name}: its set-up now turns on other classes than its answers were made "
            "with: run it again"
        )
    records, outputs = saved_answers(source / name, config.dataset.records, setup)
    given = {
        "tool_config": earlier["tool_config"],
        "tool_info": earlier["tool_info"],
        "classes_on": classes,
        **_stamp(),
    }
    return _scored(name, config, records, outputs, given)


def derive(name: str, config: Config) -> dict:
    """Score section `name` on the answers its `source` section saved in config.results_dir, written
    again under this section's own set-up: the source's program answers with the spans of every
    class it finds, so no tool is asked."""
    setup = resolve(name, config.tool(name))
    source = setup.options["source"]
    if source == name or config.tool(source).get("map", source) != (setup.map and setup.map.name):
        raise ToolUnavailable(f"tools.{name}.source names another section with the same map")
    folder = config.results_dir / source
    earlier = _earlier(folder)
    if earlier.get("tool_info") is None or not (folder / OUTPUTS).exists():
        raise ToolUnavailable(f"no answers of {source} in this run folder: run it first")
    if earlier["tool_config"] != config.tool(source):
        raise ToolUnavailable(
            f"{source} answered with another set-up than config.toml now: run it again"
        )
    records, outputs = saved_answers(folder, config.dataset.records, setup)
    for key, out in outputs.items():
        if out.status == "ok" and out.spans is None:
            outputs[key] = failed(f"{source} answered without spans")
    given = {
        "tool_config": setup.options,
        "tool_info": {"spans_from": source},
        "classes_on": _listed(setup.classes),
        **_stamp(),
    }
    return _scored(name, config, records, outputs, given)


def run_benchmark(tool: BaseTool, config: Config) -> dict:
    """Ask `tool` about the records its profile counts and score its answers; its info is read
    after them, as what it fetched (the weights) counts too."""
    stamp = _stamp()
    records = counted_records(config.dataset.records, tool.profile)
    labelled = {
        r.id: [r.value(s) for s in r.spans if r.policy(s, tool.profile) != "keep"] for r in records
    }
    outputs = sanitize_all(tool, [(r.id, r.text, r.lang) for r in records], labelled)
    given = {
        "tool_config": tool.options,
        "tool_info": tool.info(),
        "classes_on": _listed(tool.classes),
        **stamp,
    }
    return _scored(tool.name, config, records, outputs, given)


def drop_evidence(directory: Path) -> None:
    """A crashed tool is no result of the run: its scoring goes, its answers and summary stay."""
    for name in ("evidence.jsonl", "verdicts.jsonl"):
        (directory / name).unlink(missing_ok=True)


def publish(
    config: Config,
    fingerprint: str,
    configured: dict[str, dict] | None,
    stopped: dict[str, str],
    profile: Profile | None,
) -> Path:
    """Write `manifest.json` for the sections that are results of this run, and `summary.md` for
    those that fit `profile` (None: the official one); `configured` None: set up as they were;
    `stopped` names why a tool of this run has no result."""
    folder = config.results_dir
    profile = profile or default_profile()
    records = {row["id"]: row for row in read_lines(folder / "records.jsonl")}
    left, ready = {}, {}
    for path in sorted(folder.glob("*/evidence.jsonl")):
        summary = read_summary(path.parent)
        if why := _left_out(summary, fingerprint, configured):
            left[summary["tool"]] = why
            continue
        ready[summary["tool"]] = (summary, read_lines(path))
    for name, (summary, _) in list(ready.items()):
        if (source := summary["tool_info"].get("spans_from", name)) not in ready:
            left[name] = f"its source {source} is not a result of this run"
            del ready[name]
    left = {n: why for n, why in {**stopped, **left}.items() if n not in ready}
    if ready:
        covered = {
            name: manifest_entry(s["tool_config"], len(rows)) for name, (s, rows) in ready.items()
        }
        write_manifest(folder, shown(config.data_dir, config.root), fingerprint, covered)
    else:
        (folder / "manifest.json").unlink(missing_ok=True)
    fitting = []
    for name, (summary, evidence) in ready.items():
        if belongs(resolve(name, summary["tool_config"]), profile):
            fitting.append((summary, evidence))
        else:
            left[name] = "not set up for the rules of this profile"
    commit, dirty = _code(git_state(PACKAGE))
    return write_report(folder, records, fitting, left, fingerprint, commit, dirty, profile)


def _stamp() -> dict:
    """The version, the git state and the time at the start, as a summary has them."""
    return {
        "sanibench": __version__,
        "sanibench_repo": git_state(PACKAGE),
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def _earlier(folder: Path) -> dict:
    """The summary a run left in `folder`, empty when it was cut short before writing one."""
    return read_summary(folder) if (folder / "summary.json").exists() else {}


def _listed(classes: frozenset[str] | None) -> list[str] | None:
    """The classes a set-up has on, sorted as a summary lists them; None when it sets none."""
    return None if classes is None else sorted(classes)


def _scored(
    name: str,
    config: Config,
    records: list[Record],
    outputs: dict[str, Sanitized],
    given: dict,
) -> dict:
    """What a run, a rescore and a derivation write: the answers, the summary and the evidence, in
    this order, so that a crash of the scoring leaves the summary a rescore needs."""
    directory = config.results_dir / name
    write_outputs(directory, records, outputs)
    errors = (
        outputs[r.id].error or "an error without a message"
        for r in records
        if outputs[r.id].status == "error"
    )
    summary = {
        "tool": name,
        **given,
        "scoring": scoring_code(),
        "dataset": {"fingerprint": config.dataset.fingerprint()},
        "first_error": next(errors, ""),
    }
    write_summary(directory, summary)
    write_tool(directory, records, outputs)
    return summary


def _left_out(summary: dict, fingerprint: str, configured: dict[str, dict] | None) -> str | None:
    """Why a result is not of this run (set-up, dataset or scoring code), or None."""
    if configured is not None and configured.get(summary["tool"]) != summary["tool_config"]:
        return "not in config.toml, or set up otherwise"
    if summary["dataset"]["fingerprint"] != fingerprint:
        return "scored on another dataset or with other records"
    if aggregate.stale(summary["scoring"]):
        commit, _ = _code(summary["sanibench_repo"])
        return f"scored by other scoring code, {commit}: score it again with `--rescore`"
    return None


def _code(repo: dict | None) -> tuple[str, bool]:
    """A `sanibench_repo`'s short commit and whether it had uncommitted changes."""
    if not repo or not repo.get("commit"):
        return "unknown", False
    return repo["commit"][:8], repo["dirty"]
