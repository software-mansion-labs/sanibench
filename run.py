"""The command line: run tools, rescore saved answers, aggregate evidence, pack evidence."""

import argparse
import json
import sys
from pathlib import Path

from sanibench.config import Config, load_config
from sanibench.dataset.profiles import Profile, default_profile, load_profile
from sanibench.files import write_whole
from sanibench.measures import aggregate
from sanibench.measures.report import percent
from sanibench.provenance import unignored
from sanibench.runner import derive, drop_evidence, publish, rescore, run_benchmark, run_name
from sanibench.scoring.evidence import write_pack, write_records
from sanibench.tools.answers import OUTPUTS
from sanibench.tools.setup import ToolUnavailable, build_tool, tool_names

SHOWN = (
    ("f2", "F2"),
    ("leak", "leak"),
    ("over_masked", "FPR"),
    ("precision", "precision"),
    ("recall", "recall"),
)


def main(argv: list[str] | None = None) -> int:
    """Runs, rescores, aggregates or packs; a tool that fails or cannot run is named in the report
    and fails the exit status."""
    parser = _parser()
    args = parser.parse_args(argv)
    if (args.profile or args.documents) and not (args.evidence or args.rescore):
        parser.error("--profile and --documents go with --evidence or --rescore")
    if args.pack:
        if not args.out:
            parser.error("--pack needs --out")
        if not (count := write_pack(args.pack, args.out)):
            raise SystemExit(f"{args.pack}: no evidence files there")
        print(f"{count} files -> {args.out}")
        return 0
    if not args.benchmark:
        parser.error("--benchmark is required, except with --pack")
    profile = _profile(args)
    if args.evidence:
        return _aggregated(args, profile)
    config, fingerprint = _setup(args)
    names = _answered(args.rescore) if args.rescore else tool_names(config)
    if args.benchmark not in (*names, "all"):
        parser.error(f"unknown tool {args.benchmark!r}; known: {', '.join(names)}")
    chosen = names if args.benchmark == "all" else [args.benchmark]

    write_records(config.results_dir, config.dataset.records)
    summaries, stopped = [], {}
    for name in chosen:
        try:
            summary = _summary_of(name, config, args.rescore)
        except ToolUnavailable as exc:
            print(f"{name}: unavailable: {exc}", file=sys.stderr)
            stopped[name] = f"unavailable: {exc}"
            continue
        except Exception as exc:
            print(f"{name}: FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
            drop_evidence(config.results_dir / name)
            stopped[name] = "stopped by an error"
            continue
        summaries.append(summary)
        print(_summary_line(summary, config.results_dir / name))
    configured = None if args.rescore else {name: config.tool(name) for name in names}
    try:
        report = publish(config, fingerprint, configured, stopped, profile)
    except ValueError as exc:
        raise SystemExit(f"{config.results_dir}: {exc}") from None
    print(f"summary -> {report}")
    return 1 if stopped or any(summary["first_error"] for summary in summaries) else 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run SaniBench for one tool or for all.")
    parser.add_argument("--benchmark", metavar="TOOL", help="a tool, or all (not with --pack)")
    parser.add_argument(
        "--config", type=Path, action="append", help="config.toml; given again, further [tools]"
    )
    parser.add_argument("--data", type=Path, help="the dataset (default data/core-v1)")
    parser.add_argument("--out", type=Path, help="the run folder (default results/<run name>)")
    answers = parser.add_mutually_exclusive_group()
    answers.add_argument(
        "--evidence", type=Path, metavar="DIR", help="results from the evidence in DIR, nothing run"
    )
    answers.add_argument(
        "--rescore", type=Path, metavar="RUN", help="score the answers saved in RUN again"
    )
    answers.add_argument(
        "--pack",
        type=Path,
        metavar="RUN",
        help="copy the evidence of RUN, no text, into --out (what the site is built from)",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        help="with --evidence or --rescore: a profile file (default official)",
    )
    parser.add_argument(
        "--documents", help="with --evidence or --rescore: count a set of profiles/documents.toml"
    )
    return parser


def _profile(args: argparse.Namespace) -> Profile | None:
    """The profile asked for, on the documents asked for; None for the official one."""
    try:
        profile = load_profile(args.profile) if args.profile else None
        if args.documents:
            return (profile or default_profile()).on(args.documents)
        return profile
    except (OSError, ValueError) as exc:
        raise SystemExit(f"{args.profile or args.documents}: {exc}") from None


def _aggregated(args: argparse.Namespace, profile: Profile | None) -> int:
    """Stage 2 alone: a profile's results from evidence, into aggregate-<profile>.json."""
    folder, out = args.evidence, (args.out or args.evidence).resolve()
    names = None if args.benchmark == "all" else [args.benchmark]
    try:
        results = aggregate.aggregate(folder, profile, names)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"{folder}: {exc}") from None
    for key, said in (
        ("stale", "the evidence was scored by other code of"),
        ("not_set_up", "left out, not set up for these rules:"),
    ):
        if results[key]:
            print(f"{said} {', '.join(results[key])}", file=sys.stderr)
    stem = results["profile"]["name"] + (f"-on-{args.documents}" if args.documents else "")
    path = out / f"aggregate-{stem}.json"
    write_whole(path, json.dumps(results, indent=1) + "\n")
    for name, tool in results["tools"].items():
        print(f"{name}: {_shown(tool['measures'])}")
    print(f"mentions by policy {results['mentions']} -> {path}")
    return 0


def _shown(measures: dict) -> str:
    return ", ".join(f"{name} {percent(measures[key]['rate'])}" for key, name in SHOWN)


def _setup(args: argparse.Namespace) -> tuple[Config, str]:
    """The config with the command line's folders, and the dataset's fingerprint. A run gets a
    folder per dataset, so that a dry run on the examples never writes over the real results; the
    folder must be git-ignored, as the answers hold the records."""
    paths = args.config or [Path(__file__).with_name("config.toml")]
    try:
        config = load_config(*paths)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"{', '.join(map(str, paths))}: {exc}") from None
    if args.data:
        config.data_dir = args.data.resolve()
    try:
        fingerprint = config.dataset.fingerprint()
    except ValueError as exc:
        raise SystemExit(f"{config.data_dir}: {exc}") from None
    config.results_dir = (
        args.out.resolve() if args.out else config.results_dir / run_name(fingerprint)
    )
    if fault := unignored(config.results_dir):
        raise SystemExit(fault)
    if args.rescore:
        _check_apart(args.rescore, config.results_dir)
    return config, fingerprint


def _check_apart(source: Path, out: Path) -> None:
    """A rescore writes into a folder apart from the run it scores."""
    source, out = source.resolve(), out.resolve()
    if source == out or source in out.parents or out in source.parents:
        raise SystemExit(
            f"{source.name}: a rescore writes into a folder apart from the run it scores (--out)"
        )


def _answered(run: Path) -> list[str]:
    """The tools with answers saved in a run folder."""
    names = sorted(path.parent.name for path in run.glob(f"*/{OUTPUTS}"))
    if not names:
        raise SystemExit(f"{run}: no answers saved there (<tool>/{OUTPUTS})")
    return names


def _summary_of(name: str, config: Config, saved: Path | None) -> dict:
    """The summary of a rescore of the answers `saved` in a run, a derived section or a run."""
    if saved:
        return rescore(name, config, saved)
    if "source" in config.tool(name):
        return derive(name, config)
    return run_benchmark(build_tool(name, config), config)


def _summary_line(summary: dict, directory: Path) -> str:
    error = summary["first_error"]
    failed = f" | FAILED on some records, the first error: {error}" if error else ""
    return f"{summary['tool']}{failed} -> {directory}"


if __name__ == "__main__":
    raise SystemExit(main())
