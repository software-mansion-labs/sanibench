"""config.toml and config.local.toml, checked and loaded; the dataset loads on first use."""

import tomllib
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from sanibench.dataset.data import SETS, load_dataset
from sanibench.dataset.records import Dataset
from sanibench.tools.setup import derived

LOCAL = "config.local.toml"
SECTIONS = ("report", "tools")


@dataclass
class Config:
    """`local` is the `[tools]` of config.local.toml (this machine's, ignored by git)."""

    root: Path
    data_dir: Path
    results_dir: Path
    tools: dict = field(default_factory=dict)
    local: dict = field(default_factory=dict)

    def tool(self, name: str) -> dict:
        return self.tools.get(name, {})

    @cached_property
    def dataset(self) -> Dataset:
        """The dataset of `data_dir`, loaded once."""
        return load_dataset(self.data_dir)


def load_config(path: Path, *more: Path) -> Config:
    """config.toml with its tools' derived sections, and the [tools] of further files beside it as
    written; an unknown section or key fails."""
    root = path.resolve().parent
    raw = _read(path)
    tools, report = derived(raw.get("tools", {})), raw.get("report", {})
    for extra in more:
        added = _read(extra)
        if extra.resolve().parent != root or set(added) - {"tools"}:
            raise ValueError(
                f"{extra.name}: a further file lies beside {path.name} and holds [tools] alone"
            )
        if twice := sorted(set(tools) & set(added.get("tools", {}))):
            raise ValueError(f"{extra.name}: tools {', '.join(twice)} are configured already")
        tools |= added.get("tools", {})
    if "all" in tools:
        raise ValueError("a tool may not be called all, which runs every tool")
    _check_report(report)
    return Config(
        root=root,
        data_dir=root / "data" / "core-v1",
        results_dir=root / "results",
        tools=tools,
        local=_local(root / LOCAL),
    )


def _read(path: Path) -> dict:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    _check_sections(raw)
    return raw


def _check_sections(raw: dict) -> None:
    for section, value in raw.items():
        if section not in SECTIONS:
            raise ValueError(f"unknown section [{section}]; known: {', '.join(SECTIONS)}")
        if not isinstance(value, dict):
            raise ValueError(f"{section} must be a section, [{section}]")


def _check_report(report: dict) -> None:
    """The [report] section, which the site build reads; a typo would drop a set without a word."""
    if unknown := sorted(set(report) - {"legal_sets"}):
        raise ValueError(f"[report]: unknown key {', '.join(unknown)}; known: legal_sets")
    legal_sets = report.get("legal_sets", [])
    if not (isinstance(legal_sets, list) and all(isinstance(item, str) for item in legal_sets)):
        raise ValueError("report.legal_sets must be a list of sets")
    if unknown := sorted(set(legal_sets) - SETS):
        raise ValueError(
            f"report: unknown set {', '.join(unknown)}; known: {', '.join(sorted(SETS))}"
        )


def _local(path: Path) -> dict:
    """The [tools] of config.local.toml, none when the file is not there."""
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")).get("tools", {})
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path.name} cannot be read: {exc}") from None
