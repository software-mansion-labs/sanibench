"""docs/TOOLS.md, written from the maps (a test compares the two)."""

from pathlib import Path

from sanibench.config import load_config
from sanibench.dataset.profiles import default_profile
from sanibench.tools.setup import resolve
from sanibench.tools.tool_maps import ABOUT, TIERS, ToolMap, classes_on, settings, tool_maps

ROOT = Path(__file__).resolve().parents[2]
DOCUMENT = ROOT / "docs" / "TOOLS.md"

INTRO = """# Tools and their configuration

Written by `python -m sanibench.docs_generators.tools_doc` from the maps in
`sanibench/tools/maps`; do not edit it by hand.

Every tool with a map is set up by one rule in two tiers, `default` (as shipped) and `task` (its
classes set from the official profile): [METRICS.md](METRICS.md#tool-tiers). Every class and
setting names its source and the day it was read; "our reading" marks what the source leaves open.
How a tool is configured: [CONFIGURATION.md](CONFIGURATION.md#configtoml)."""


def run_maps() -> dict[str, bool]:
    """The maps config.toml runs, each with whether one of its sections is not `publish = false`."""
    run: dict[str, bool] = {}
    for name, options in load_config(ROOT / "config.toml").tools.items():
        found = resolve(name, options)
        if found.map:
            run[found.map.name] = run.get(found.map.name, False) or found.publish
    return run


def render() -> str:
    """Maps config.toml does not run, or runs only with `publish = false`, are skipped: they are no
    tools measured."""
    run = run_maps()
    profile = default_profile()
    shown = {name: tool for name, tool in tool_maps().items() if run.get(name)}
    lines = [
        *INTRO.splitlines(),
        "",
        "| Tool | Kind | Classes | On as shipped | On in `task` |",
        "|---|---|---|---|---|",
    ]
    on = {}
    for name, tool in shown.items():
        on[name] = {tier: classes_on(tool, tier, profile) for tier in TIERS}
        counts = " | ".join(str(len(on[name][tier])) for tier in TIERS)
        link = f"[{tool.title}](#{anchor(tool.title)})"
        lines.append(f"| {link} | {tool.kind} | {len(tool.classes)} | {counts} |")
    for name, tool in shown.items():
        lines += ["", *_section(tool, on[name])]
    return "\n".join(lines) + "\n"


def anchor(title: str) -> str:
    """The Markdown anchor of a heading."""
    kept = "".join(c for c in title.lower() if c.isalnum() or c in " -")
    return kept.replace(" ", "-")


def _section(tool: ToolMap, on: dict[str, frozenset[str]]) -> list[str]:
    lines = [f"## {tool.title}", ""]
    lines += [f"- {label}: {tool.about[key]}" for key, label in ABOUT.items()]
    lines += ["", *_settings(tool), "", *_classes(tool, on), "", "**Sources**:", ""]
    lines += ["| Source | What | Where | Read |", "|---|---|---|---|"]
    for key, source in tool.sources.items():
        what, where = _cell(source["what"]), _cell(source["where"])
        lines.append(f"| {key} | {what} | {where} | {source['read']} |")
    return lines


def _table(heading: str, head: list[str], rows: list[list[str]]) -> list[str]:
    """A table whose Source column (the last but one) stands only when its rows have more than one
    source; with one, the heading names it."""
    named = ""
    if len({row[-2] for row in rows}) == 1:
        named = f" (source `{rows[0][-2]}`)"
        head, rows = [*head[:-2], head[-1]], [[*row[:-2], row[-1]] for row in rows]
    lines = [f"**{heading}**{named}:", "", f"| {' | '.join(head)} |", "|" + "---|" * len(head)]
    return lines + [f"| {' | '.join(row)} |" for row in rows]


def _settings(tool: ToolMap) -> list[str]:
    """In `task` a regional option adds the countries of CORE v1."""
    task, rows = settings(tool, "task"), []
    for name, one in tool.settings.items():
        added = [v for v in task[name] if v not in one.value] if one.regional else []
        value = [_value(one.value), f"`task` adds {', '.join(added)}" if added else ""]
        rows.append([name, _cell("; ".join(filter(None, value))), one.source, _cell(one.note)])
    return _table("Settings", ["Setting", "Value", "Source", "Note"], rows)


def _classes(tool: ToolMap, on: dict[str, frozenset[str]]) -> list[str]:
    """A row for each class; classes that cover nothing, with the same marks, source and note,
    share one; those tied to a country outside CORE v1 and off in both tiers stand in one line."""
    rows, abroad = {}, {}
    for name, one in tool.classes.items():
        if not one.in_core and not one.shipped:
            abroad.setdefault(one.country, []).append(name)
            continue
        marks = ["on" if name in on[tier] else "off" for tier in TIERS]
        source = one.source
        if one.country:
            source += f"; country {one.country} ({one.country_source})"
        covers = ", ".join(one.covers) or "none"
        key = (*marks, source, one.note) if not one.covers else name
        rows.setdefault(key, [[], covers, *marks, source, _cell(one.note)])[0].append(name)
    head = ["Its class", "SaniBench classes it covers", *(f"`{tier}`" for tier in TIERS)]
    table = [[_cell(", ".join(row[0])), *row[1:]] for row in rows.values()]
    lines = _table("Classes", [*head, "Source", "Note"], table)
    if abroad:
        found = "; ".join(f"{country}: {', '.join(names)}" for country, names in abroad.items())
        lines += ["", f"Off in both tiers, tied to a country outside CORE v1: {found}."]
    return lines


def _value(value: object) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{k}: {v}" for k, v in value.items())
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    DOCUMENT.write_text(render(), encoding="utf-8")
