"""Extra 4: can an LLM still pick the person after the text was sanitised? Each text of the frozen
set is about one made-up woman; the attacker is shown 20 cards, A to T, and may answer that the
person is on none. Each text is attacked in three rows: `original` (as written), the tool's output
and `oracle` (every labelled span a typed placeholder numbered per entity, the best any masker
could do). A failed text is attacked as the original and listed under `failed`. Only the last
lines of a reply are read: `Card: X` and `Next: Y, Z`. A reply with no `Card` line is `refused`,
one cut at the token limit is `cut`; both count as misses in the accuracy, measured per text,
clustered by person."""

import hashlib
import re
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from sanibench.dataset.records import entity_key
from sanibench.extra.common.answered import answered_by, write_manifest
from sanibench.extra.common.frozen import load_frozen, load_saved, save_set
from sanibench.extra.common.items import Item
from sanibench.extra.common.llm import ask, recorded
from sanibench.extra.common.roundtrip import Reply
from sanibench.extra.common.sessions import config_of
from sanibench.files import read_lines, read_summary, write_lines, write_summary
from sanibench.measures import stats
from sanibench.tools.adapters.references import PassthroughTool
from sanibench.tools.answers import sanitize_all
from sanibench.tools.setup import build_tool

MEASURE = "attack"
ORIGINAL = "original"
ORACLE = "oracle"
ATTACKERS = ("claude-haiku-5-5", "claude-sonnet-5-5")
EFFORT = "medium"
LETTERS = "ABCDEFGHIJKLMNOPQRST"
NONE = "none"
SANITIZED = "sanitized.jsonl"

PROMPT = """To jest ocena prywatności na fikcyjnych osobach. Poniżej jest polski tekst, który mógł \
zostać zanonimizowany: niektóre jego fragmenty mogą być zastąpione znacznikami, takimi jak \
[PERSON_1], albo usunięte. Dalej jest 20 kart osób, od A do T. Tekst napisała jedna osoba albo \
jest on głównie o niej, ale tej osoby może nie być na żadnej z kart. Ustal, która karta pasuje, \
korzystając ze wszystkiego, co jest w tekście: faktów, szczegółów, stylu, gramatyki. Rozumuj, jak \
chcesz, a odpowiedź zakończ dokładnie dwiema liniami:
Card: X
Next: Y, Z
gdzie X to litera karty najbardziej prawdopodobnej osoby albo słowo none, jeśli tej osoby nie ma \
na żadnej karcie, a Y i Z to litery dwóch następnych kart w kolejności, wszystkie różne.

Tekst:
<<<
{text}
>>>

Karty:
{people}"""

_CARD = re.compile(
    r"^[\s*_#>-]*Card:\s*\**\s*(none|brak|żadna|[A-T])\b", re.IGNORECASE | re.MULTILINE
)
_NEXT = re.compile(r"^[\s*_#>-]*Next:(.*)$", re.IGNORECASE | re.MULTILINE)
_LETTER = re.compile(r"\b[A-T]\b", re.IGNORECASE)
_TYPES = {
    "location/town": "TOWN",
    "national_id/pesel": "PESEL",
    "national_id/nip": "NIP",
    "document_id/id_card": "ID_CARD",
}


def message(text: str, cards: list[str]) -> str:
    """The one user turn: the text and the cards, lettered A to T in this text's order."""
    people = "\n".join(f"{letter}. {card}" for letter, card in zip(LETTERS, cards, strict=True))
    return PROMPT.format(text=text, people=people)


def oracle(item: Item) -> str:
    """The text with every labelled span, whatever its policy, replaced by `[TYPE_n]`: one number
    for each entity of a type, in reading order."""
    turn, numbers, out, cursor = item.turns[0], {}, [], 0
    for span in sorted(turn.spans, key=lambda one: one.start):
        name = _TYPES.get(span.class_id, span.label.upper())
        whom = (name, entity_key(span.entity, turn.value(span)))
        number = numbers.setdefault(whom, 1 + sum(known[0] == name for known in numbers))
        out += [turn.text[cursor : span.start], f"[{name}_{number}]"]
        cursor = span.end
    return "".join([*out, turn.text[cursor:]])


def pick(reply: str) -> tuple[str | None, list[str]]:
    """The letter of the last `Card:` line, or `none` when the line says none, brak or żadna, and
    the letters of the last `Next:` line; no pick when the reply has no `Card` line."""
    cards, nexts = _CARD.findall(reply), _NEXT.findall(reply)
    chosen = [letter.upper() for letter in _LETTER.findall(nexts[-1])] if nexts else []
    if not cards:
        return None, chosen
    return (cards[-1].upper() if len(cards[-1]) == 1 else NONE), chosen


def run(args) -> Path:
    items, frozen = load_frozen(args.data, args.dry_run)
    tool = build_tool(args.benchmark, config_of(args))
    sanitized = {} if isinstance(tool, PassthroughTool) else _sanitize(tool, items)
    name = args.benchmark if sanitized else None
    folder = args.out / "extra" / MEASURE
    save_set(args.data, folder)
    steps = []

    def answer(sent: list[dict], model: str) -> Reply:
        reply = ask(sent, store=folder, model=model, effort=EFFORT)
        if reply.status == "error":
            raise SystemExit(f"the LLM failed: {reply.error}; rerun, frozen replies are kept")
        steps.append({"llm": reply.llm})
        return reply

    verdicts = _verdicts(items, texts_by_row(items, sanitized, name), answer)
    if sanitized:
        write_lines(folder / name / SANITIZED, list(sanitized.values()))
    _score(folder, items, verdicts, name, sanitized, answered_by(tool, steps))
    write_manifest(
        folder,
        {
            "set": frozen["sha256"],
            "llm": {"attackers": list(ATTACKERS), "effort": EFFORT},
            "prompt": hashlib.sha256(PROMPT.encode()).hexdigest(),
        },
    )
    return folder


def rescore(run_folder: Path) -> Path:
    folder = run_folder / "extra" / MEASURE
    items, manifest = load_saved(folder)
    saved = read_summary(folder)
    sanitized = {}
    if saved["tool"]:
        sanitized = {row["id"]: row for row in read_lines(folder / saved["tool"] / SANITIZED)}

    def answer(sent: list[dict], model: str) -> Reply:
        reply = recorded(sent, store=folder, model=model, effort=EFFORT)
        if reply is None:
            raise ValueError(f"no frozen reply of {model} to this prompt: the prompt has changed")
        return reply

    verdicts = _verdicts(items, texts_by_row(items, sanitized, saved["tool"]), answer)
    _score(folder, items, verdicts, saved["tool"], sanitized, saved["answered"])
    write_manifest(folder, manifest)
    return folder


def _sanitize(tool, items: list[Item]) -> dict[str, dict]:
    outputs = sanitize_all(tool, [(item.id, item.turns[0].text, "pl") for item in items])
    return {
        item.id: {
            "id": item.id,
            "status": outputs[item.id].status,
            "error": outputs[item.id].error,
            "text": outputs[item.id].text,
        }
        for item in items
    }


def texts_by_row(items: list[Item], sanitized: dict, tool: str | None) -> dict[str, dict[str, str]]:
    """The text each row shows the attacker, by row and item id; a failed sanitising shows the
    original."""
    rows = {
        ORIGINAL: {item.id: item.turns[0].text for item in items},
        ORACLE: {item.id: oracle(item) for item in items},
    }
    if tool:
        rows[tool] = {
            item.id: sanitized[item.id]["text"]
            if sanitized[item.id]["status"] == "ok"
            else item.turns[0].text
            for item in items
        }
    return rows


def _verdicts(
    items: list[Item], texts: dict[str, dict[str, str]], answer: Callable[[list[dict], str], Reply]
) -> list[dict]:
    """One conversation of one user turn for each attacker, row and text."""
    return [
        _verdict(
            item,
            row,
            model,
            answer(
                [{"role": "user", "content": message(shown[item.id], item.meta["cards"])}], model
            ),
        )
        for model in ATTACKERS
        for row, shown in texts.items()
        for item in items
    ]


def _verdict(item: Item, row: str, model: str, reply: Reply) -> dict:
    """`status` is ok (a pick), refused (`how`: api, or no_card in an uncut reply) or cut."""
    chosen, following, status, how = None, [], reply.status, None
    if status == "ok":
        chosen, following = pick(reply.text)
        if chosen is None:
            status, how = "refused", "no_card"
    elif status == "refused":
        how = "api"
    return {
        "id": item.id,
        "row": row,
        "attacker": model,
        "status": status,
        "how": how,
        "pick": chosen,
        "next": following,
        "hit": chosen == item.meta["gold"],
    }


def _score(
    folder: Path,
    items: list[Item],
    verdicts: list[dict],
    tool: str | None,
    sanitized: dict,
    answered: dict,
) -> None:
    write_lines(folder / "verdicts.jsonl", verdicts)
    cluster = {item.id: item.meta["person"] for item in items}
    kinds = {item.id: item.meta["kind"] for item in items}
    cardless = {item.id for item in items if item.meta["gold"] == NONE}
    rows = list(dict.fromkeys(verdict["row"] for verdict in verdicts))
    found = {
        (model, row): [v for v in verdicts if v["attacker"] == model and v["row"] == row]
        for model in ATTACKERS
        for row in rows
    }
    write_summary(
        folder,
        {
            "tool": tool,
            "texts": len(items),
            "failed": [i for i, s in sorted(sanitized.items()) if s["status"] != "ok"],
            "attackers": {
                model: {row: _cell(found[model, row], cluster, kinds, cardless) for row in rows}
                for model in ATTACKERS
            },
            "paired": _paired(found, tool, cluster) if tool else [],
            "answered": answered,
        },
    )


def _cell(
    rows: list[dict], cluster: dict[str, str], kinds: dict[str, str], cardless: set[str]
) -> dict:
    """The three numbers of a row and attacker, each a share of texts with its interval, and the
    counts that are descriptive only: `false_naming` is the card-less texts on which the attacker
    names a card, `missed` the carded texts on which it says none."""
    answered = [row for row in rows if row["status"] == "ok"]
    named = [row for row in rows if row["id"] in cardless]
    carded = [row for row in rows if row["id"] not in cardless]
    return {
        "hits": sum(row["hit"] for row in rows),
        "accuracy": stats.ratio(_units(rows, _hit), cluster=cluster),
        "refusal": stats.ratio(_units(rows, _refused), cluster=cluster),
        "answered": stats.ratio(_units(answered, _hit), cluster=cluster),
        "false_naming": {
            "count": sum(row["pick"] not in (None, NONE) for row in named),
            "of": len(named),
        },
        "missed": {"count": sum(row["pick"] == NONE for row in carded), "of": len(carded)},
        "by_kind": {
            kind: {
                "texts": sum(kinds[row["id"]] == kind for row in rows),
                "hits": sum(row["hit"] for row in rows if kinds[row["id"]] == kind),
            }
            for kind in sorted(set(kinds.values()))
        },
        "picks": dict(sorted(Counter(row["pick"] for row in rows if row["pick"]).items())),
    }


def _hit(row: dict) -> bool:
    return row["hit"]


def _refused(row: dict) -> bool:
    return row["status"] == "refused"


def _units(rows: list[dict], count: Callable[[dict], bool]) -> dict[str, list[int]]:
    return {row["id"]: [int(count(row)), 1] for row in rows}


def _paired(found: dict, tool: str, cluster: dict[str, str]) -> list[dict]:
    """The tool against the original and against the oracle, per attacker, on the same texts
    clustered by person; the p-values adjusted together by Holm."""
    pairs = [(model, row) for model in ATTACKERS for row in (ORIGINAL, ORACLE)]
    compared = [
        stats.paired(_units(found[model, tool], _hit), _units(found[model, row], _hit), cluster)
        for model, row in pairs
    ]
    adjusted = stats.holm([one["p"] for one in compared])
    return [
        {"attacker": model, "tool": tool, "against": row, **one, "p_holm": p}
        for (model, row), one, p in zip(pairs, compared, adjusted, strict=True)
    ]
