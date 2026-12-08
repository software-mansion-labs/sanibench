"""python -m sanibench.extra --measure M --benchmark TOOL --data DIR --out RUN [--dry-run N]
python -m sanibench.extra --measure M --rescore RUN"""

import argparse
import importlib
import sys
from pathlib import Path

from sanibench.provenance import unignored
from sanibench.tools.setup import ToolUnavailable

MEASURES = {
    "context": "extra1.answers",
    "consistency": "extra1.consistency",
    "inflection": "extra3.inflection",
    "attack": "extra4.attack",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--measure", choices=MEASURES, required=True)
    parser.add_argument(
        "--benchmark",
        metavar="TOOL",
        help="a tool of config.toml (Extra 1 and 3: one with a session)",
    )
    parser.add_argument("--data", type=Path, help="the folder of the frozen set")
    parser.add_argument("--out", type=Path, help="the run folder")
    parser.add_argument("--config", type=Path, action="append", help="config.toml (the default)")
    parser.add_argument(
        "--dry-run",
        type=int,
        metavar="N",
        help="only the first N items of a set that need not be frozen or whole",
    )
    parser.add_argument(
        "--rescore", type=Path, metavar="RUN", help="score the saved answers again: no tool, no LLM"
    )
    args = parser.parse_args(argv)
    given = {
        "benchmark": args.benchmark,
        "data": args.data,
        "out": args.out,
        "config": args.config,
        "dry-run": args.dry_run,
    }
    measure = importlib.import_module(f"sanibench.extra.{MEASURES[args.measure]}")
    if args.rescore:
        if used := [f"--{flag}" for flag, value in given.items() if value is not None]:
            parser.error(f"--rescore takes none of {', '.join(used)}")
        folder = measure.rescore(args.rescore)
    else:
        if missing := [f"--{flag}" for flag in ("benchmark", "data", "out") if not given[flag]]:
            parser.error(f"a run needs {', '.join(missing)}")
        if args.dry_run is not None and args.dry_run < 1:
            parser.error("--dry-run takes a number of items, 1 or more")
        if fault := unignored(args.out):
            sys.exit(fault)
        try:
            folder = measure.run(args)
        except ToolUnavailable as exc:
            sys.exit(f"{args.benchmark}: unavailable: {exc}")
    print(f"{args.measure} -> {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
