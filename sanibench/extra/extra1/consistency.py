"""Extra 1, `consistency`: within one document each entity keeps one placeholder. Only the sanitize
call of a session is made; no LLM is asked. An entity counts when it has two mentions or more, all
judged masked, and its places can be read (`placeholders.shares`)."""

from collections import defaultdict
from pathlib import Path

from sanibench.extra.common.answered import answered_by, write_manifest
from sanibench.extra.common.frozen import load_frozen, load_saved, save_set
from sanibench.extra.common.items import Item
from sanibench.extra.common.placeholders import NOT_MASKED, ONE_MENTION, UNREAD, places, shares
from sanibench.extra.common.sessions import open_sessions
from sanibench.files import read_lines, read_summary, write_lines, write_summary
from sanibench.measures import stats
from sanibench.tools.answers import readable_error

MEASURE = "consistency"
ROWS = {"person": "persons", "organization": "organizations"}


def run(args) -> Path:
    items, frozen = load_frozen(args.data, args.dry_run)
    tool = open_sessions(args)
    folder = args.out / "extra" / MEASURE
    save_set(args.data, folder)
    sanitized = {item.id: _sanitize(tool.session(), item) for item in items}
    _write_tool(folder / tool.name, items, sanitized, answered_by(tool, []))
    write_manifest(folder, {"set": frozen["sha256"]})
    return folder


def rescore(run_folder: Path) -> Path:
    folder = run_folder / "extra" / MEASURE
    items, manifest = load_saved(folder)
    for path in sorted(folder.glob("*/answers.jsonl")):
        sanitized = {row["id"]: row for row in read_lines(path)}
        answered = read_summary(path.parent)["answered"]
        _write_tool(path.parent, [i for i in items if i.id in sanitized], sanitized, answered)
    write_manifest(folder, manifest)
    return folder


def _sanitize(session, item: Item) -> dict:
    try:
        return {
            "id": item.id,
            "status": "ok",
            "error": "",
            "sent": session.send([item.turns[0].text]),
        }
    except RuntimeError as exc:
        return {"id": item.id, "status": "error", "error": readable_error(exc), "sent": []}


def _write_tool(directory: Path, items: list[Item], sanitized: dict, answered: dict) -> None:
    write_lines(directory / "answers.jsonl", [sanitized[item.id] for item in items])
    rows, failed = [], []
    for item in items:
        if sanitized[item.id]["status"] == "ok":
            rows += _verdicts(item, sanitized[item.id]["sent"][0])
        else:
            failed.append(item.id)
    write_lines(directory / "verdicts.jsonl", rows)
    write_summary(directory, _summary(rows, failed) | {"answered": answered})


def _verdicts(item: Item, sent: str) -> list[dict]:
    found = places(item.turns[0], sent)
    turn_spans = item.turns[0].spans
    placed = list(zip(turn_spans, found, strict=True))
    readings = shares([(span.entity, place) for span, place in placed])
    spans = {span.entity: span for span in turn_spans}
    rows = [
        {
            "kind": "mention",
            "item": item.id,
            "entity": span.entity,
            "placeholder": place.own if place.masked else None,
            "place": place.text,
        }
        for span, place in placed
    ]
    rows += [
        {
            "kind": "entity",
            "item": item.id,
            "entity": entity,
            "class": spans[entity].class_id,
            "row": _row(spans[entity].label),
            "left_out": reading.left_out,
            "split": reading.split,
            "merged": reading.merged,
            "broken": reading.broken,
            "wrong": reading.wrong,
        }
        for entity, reading in readings.items()
    ]
    return rows


def _row(label: str) -> str:
    return ROWS.get(label, "identifiers")


def _summary(rows: list[dict], failed: list[str]) -> dict:
    return {"failed": failed, **_rows([row for row in rows if row["kind"] == "entity"])}


def _rows(rows: list[dict]) -> dict[str, dict]:
    summary = {}
    for name in (*ROWS.values(), "identifiers"):
        entities = [r for r in rows if r["row"] == name]
        counted = [r for r in entities if r["left_out"] is None]
        summary[name] = {
            "wrong": stats.ratio(_units(counted)),
            "split": sum(r["split"] for r in counted),
            "merged": sum(r["merged"] for r in counted),
            "broken": sum(r["broken"] for r in counted),
            "left_out": {
                why: sum(r["left_out"] == why for r in entities)
                for why in (ONE_MENTION, NOT_MASKED, UNREAD)
            },
        }
    return summary


def _units(entities: list[dict]) -> dict[str, list[int]]:
    units: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for row in entities:
        units[row["item"]][0] += row["wrong"]
        units[row["item"]][1] += 1
    return dict(units)
