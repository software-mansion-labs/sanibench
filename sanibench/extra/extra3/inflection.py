"""Extra 3, names restored in the right case: a person named in one user turn, the frozen reply
of the LLM with the tool's placeholder in its slots, and the form the tool's restore writes in the
scored slot, compared exactly."""

import re
import unicodedata
from collections.abc import Callable
from pathlib import Path

from sanibench.extra.common.answered import answered_by, write_manifest
from sanibench.extra.common.frozen import load_frozen, load_saved, save_set
from sanibench.extra.common.items import Item
from sanibench.extra.common.placeholders import placeholders_in
from sanibench.extra.common.roundtrip import Reply, converse
from sanibench.extra.common.sessions import open_sessions
from sanibench.files import read_lines, read_summary, write_lines, write_summary
from sanibench.measures import stats
from sanibench.measures.aggregate import thin

MEASURE = "inflection"
MARK = "{p1}"
NOT_REPLACED = "not_replaced"
REPLY_CHANGED = "reply_changed"
FAILED = "failed"
VERDICTS = ("correct", "base", "wrong", REPLY_CHANGED, "unrestored", NOT_REPLACED, FAILED)
VIEWS = ("case", "input_form", "class", "band", "context", "gender", "parts")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def run(args) -> Path:
    items, frozen = load_frozen(args.data, args.dry_run)
    tool = open_sessions(args)
    llm = {name: frozen[name] for name in ("model", "api_version") if name in frozen}
    steps = {
        item.id: converse(tool.session(), item.turns[0].text, _answer(item, llm)) for item in items
    }
    folder = args.out / "extra" / MEASURE
    save_set(args.data, folder)
    write_lines(folder / tool.name / "answers.jsonl", [{"id": i, **s} for i, s in steps.items()])
    _score(folder, tool.name, items, answered_by(tool, list(steps.values())))
    _write_manifest(folder, frozen["sha256"])
    return folder


def rescore(run_folder: Path) -> Path:
    folder = run_folder / "extra" / MEASURE
    items, manifest = load_saved(folder)
    for path in sorted(folder.glob("*/answers.jsonl")):
        answered = read_summary(path.parent)["answered"]
        _score(folder, path.parent.name, items, answered)
    _write_manifest(folder, manifest["set"])
    return folder


def verdict(item: Item, step: dict) -> tuple[str, str | None]:
    """The verdict of a step and the form its restore wrote in the scored slot (None when the
    reply could not be read there)."""
    if step["status"] == "error":
        return FAILED, None
    if step["stage"] != "restore":
        return NOT_REPLACED, None
    placeholder = _placeholder(item, step["sent"])
    if placeholder is None:
        return NOT_REPLACED, None
    slot = _slot(item, step["restored"])
    if slot is None:
        return REPLY_CHANGED, None
    return _of_form(item, placeholder, slot), slot


def _of_form(item: Item, placeholder: str, slot: str) -> str:
    if placeholder in slot:
        return "unrestored"
    if slot in {nfc(form) for form in item.meta["accept"]}:
        return "correct"
    return "base" if slot == nfc(item.meta["base"]) else "wrong"


def summarize(items: list[Item], verdicts: dict[str, str]) -> dict:
    return {
        "rows": len(items),
        "verdicts": {
            one: _share(items, lambda item, one=one: verdicts[item.id] == one) for one in VERDICTS
        },
        "baseline": {
            "nominative": _share(items, lambda item: item.meta["base"] in item.meta["accept"]),
        },
        "views": {name: _view(items, verdicts, name) for name in VIEWS},
    }


def _answer(item: Item, llm: dict) -> Callable[[list[str]], Reply]:
    def answer(sent: list[str]) -> Reply:
        placeholder = _placeholder(item, sent)
        if placeholder is None:
            return Reply("", NOT_REPLACED)
        return Reply(item.meta["reply"].replace(MARK, placeholder), llm=llm)

    return answer


def _placeholder(item: Item, sent: list[str]) -> str | None:
    turn = item.turns[0]
    return placeholders_in(turn, sent[0])[0]


def _slot(item: Item, restored: str) -> str | None:
    pieces = [re.escape(nfc(piece)) for piece in item.meta["reply"].split(MARK)]
    found = re.fullmatch("(.+?)".join(pieces), nfc(restored), re.DOTALL)
    return found[item.meta["slot"]] if found else None


def _share(items: list[Item], hit: Callable[[Item], bool]) -> dict:
    return stats.ratio({item.id: [int(hit(item)), 1] for item in items}, clusters=False)


def _view(items: list[Item], verdicts: dict[str, str], name: str) -> dict:
    groups: dict[str, list[Item]] = {}
    for item in items:
        if value := _field(item, name):
            groups.setdefault(value, []).append(item)
    return {value: _cell(rows, verdicts) for value, rows in sorted(groups.items())}


def _cell(rows: list[Item], verdicts: dict[str, str]) -> dict:
    found = _share(rows, lambda item: verdicts[item.id] == "correct")
    shown = {} if thin(found) else found
    return {
        "rows": len(rows),
        "correct": sum(verdicts[item.id] == "correct" for item in rows),
        "rate": shown.get("rate"),
        "ci95": shown.get("ci95"),
    }


def _field(item: Item, name: str) -> str | None:
    if name != "input_form":
        return item.meta[name]
    return "nominative" if item.meta["shown_case"] == "nom" else "other_case"


def _score(folder: Path, tool: str, items: list[Item], answered: dict) -> None:
    steps = {row["id"]: row for row in read_lines(folder / tool / "answers.jsonl")}
    items = [item for item in items if item.id in steps]
    judged = {item.id: verdict(item, steps[item.id]) for item in items}
    verdicts = {i: found[0] for i, found in judged.items()}
    write_lines(
        folder / tool / "verdicts.jsonl",
        [{"id": i, "verdict": v, "slot": slot} for i, (v, slot) in judged.items()],
    )
    write_summary(folder / tool, {**summarize(items, verdicts), "answered": answered})


def _write_manifest(folder: Path, set_digest: str) -> None:
    write_manifest(folder, {"set": set_digest, "verdicts": list(VERDICTS)})
