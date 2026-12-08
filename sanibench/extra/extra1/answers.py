"""Extra 1, `context`: an LLM answers questions of a document, as written and as sanitised."""

import hashlib
import re
from collections import Counter
from pathlib import Path

from sanibench.extra.common.answered import answered_by, write_manifest
from sanibench.extra.common.frozen import load_frozen, load_saved, save_set
from sanibench.extra.common.items import Item
from sanibench.extra.common.llm import EFFORT, MODEL, chat
from sanibench.extra.common.placeholders import placeholder_tokens
from sanibench.extra.common.roundtrip import converse, stop_if_llm_failed
from sanibench.extra.common.sessions import open_sessions
from sanibench.extra.extra1.reading import held, holds, labels, numbers, roots, same_day, spellings
from sanibench.files import read_lines, read_summary, write_lines, write_summary

MEASURE = "context"
ORIGINAL = "original"
AFTER = "after"
STAGES = (ORIGINAL, AFTER)

INSTRUCTION = (
    "Odpowiedz na pytania do dokumentu, korzystając wyłącznie z jego treści. Każdą odpowiedź "
    'napisz w osobnej linii, zaczynając od numeru pytania i kropki (na przykład "1. ..."). Podaj '
    "samą odpowiedź: imię i nazwisko albo nazwę firmy, liczbę z jednostką, datę z rokiem, nazwę "
    "przedmiotu albo numer lub adres."
)

_LINE = re.compile(r"^[\s*_#>-]*(\d+)[.):][*_]*\s+(.+?)\s*$", re.MULTILINE)


def run(args) -> Path:
    items, frozen = load_frozen(args.data, args.dry_run)
    tool = open_sessions(args)
    folder = args.out / "extra" / MEASURE
    original = _converse_all(items, _Same, folder)
    after = _converse_all(items, tool.session, folder)
    answered = answered_by(tool, original + after)
    save_set(args.data, folder)
    write_lines(folder / ORIGINAL / "answers.jsonl", original)
    write_lines(folder / tool.name / "answers.jsonl", after)
    _score(folder, items, original, after, tool.name, answered)
    write_manifest(
        folder,
        {
            "set": frozen["sha256"],
            "message": hashlib.sha256(INSTRUCTION.encode()).hexdigest(),
            "llm": {"model": MODEL, "effort": EFFORT},
        },
    )
    return folder


def rescore(run_folder: Path) -> Path:
    folder = run_folder / "extra" / MEASURE
    items, manifest = load_saved(folder)
    saved = read_summary(folder)
    original = read_lines(folder / ORIGINAL / "answers.jsonl")
    done = {line["id"] for line in original}
    _score(
        folder,
        [item for item in items if item.id in done],
        original,
        read_lines(folder / saved["tool"] / "answers.jsonl"),
        saved["tool"],
        saved["answered"],
    )
    write_manifest(folder, manifest)
    return folder


def message(item: Item) -> str:
    questions = "\n".join(f"{n}. {q['ask']}" for n, q in enumerate(item.meta["questions"], 1))
    return f"{INSTRUCTION}\n\nDokument:\n{item.turns[0].text}\n\nPytania:\n{questions}"


class _Same:
    def send(self, messages):
        return messages

    def restore(self, reply):
        return reply


def _converse_all(items: list[Item], new_session, folder: Path) -> list[dict]:
    return [
        {
            "id": item.id,
            **stop_if_llm_failed(item.id, converse(new_session(), message(item), chat(folder))),
        }
        for item in items
    ]


def _score(folder: Path, items, original, after, tool: str, answered: dict) -> None:
    rows = _verdicts(items, original, after)
    write_lines(folder / "verdicts.jsonl", rows)
    write_summary(folder, _summary(rows, tool, answered))


def _verdicts(items: list[Item], original: list[dict], after: list[dict]) -> list[dict]:
    steps = {
        ORIGINAL: {line["id"]: line for line in original},
        AFTER: {line["id"]: line for line in after},
    }
    rows = []
    for item in items:
        judged = {stage: _judge(item, steps[stage][item.id]) for stage in STAGES}
        for n, question in enumerate(item.meta["questions"]):
            rows.append(
                {
                    "id": item.id,
                    "n": n + 1,
                    "type": question["gold"]["type"],
                    "ask": question["ask"],
                }
                | {stage: judged[stage][n] for stage in STAGES}
            )
    return rows


def _judge(item: Item, step: dict) -> list[dict]:
    answers = _lines(step["restored"]) if step["status"] == "ok" else {}
    judged = []
    for number, question in enumerate(item.meta["questions"], 1):
        answer = answers.get(number)
        if answer is None:
            verdict = "failed"
        elif placeholder_tokens(answer):
            verdict = "unrestored"
        else:
            right = _RIGHT[question["gold"]["type"]](item, question["gold"], answer)
            verdict = "right" if right else "wrong"
        judged.append({"answer": answer or "", "verdict": verdict})
    return judged


def _lines(text: str) -> dict[int, str]:
    """The answers by question number: for each number, the last line of the reply that starts with
    it (after spaces or Markdown marks) and a full stop, bracket or colon. That is the final
    numbered list of a reply, whose reasoning or correction before it is not read, unless the reply
    has a numbered line after the list, an indented sub-point, or a final list with no numbers."""
    return {int(number): answer.strip("*_ ") for number, answer in _LINE.findall(text)}


def _right_name(item: Item, gold: dict, answer: str) -> bool:
    known, parties = roots(answer), spellings(item)
    parties[gold["entity"]].add(gold["base"])
    whole = {entity: roots(" ".join(texts)) for entity, texts in parties.items()}
    found = {
        entity
        for entity, texts in parties.items()
        if any(held(text, known) and not _shared(text, entity, whole) for text in texts)
    }
    return found == {gold["entity"]}


def _shared(text: str, entity: str, whole: dict[str, set[str]]) -> bool:
    return any(roots(text) <= words for one, words in whole.items() if one != entity)


def _right_number(item: Item, gold: dict, answer: str) -> bool:
    return any(abs(number - gold["value"]) < 0.005 for number in numbers(answer))


def _right_identifier(item: Item, gold: dict, answer: str) -> bool:
    label, turn = labels(item)[gold["entity"]], item.turns[0]
    others = [turn.value(s) for s in turn.spans if s.label == label and s.entity != gold["entity"]]
    return holds(label, gold["value"], answer) and not any(
        holds(label, text, answer) for text in others
    )


def _right_item(item: Item, gold: dict, answer: str) -> bool:
    known = roots(answer)
    return any(held(text, known) for text in gold["accept"])


def _right_date(item: Item, gold: dict, answer: str) -> bool:
    return same_day(gold["value"], answer)


_RIGHT = {
    "name": _right_name,
    "identifier": _right_identifier,
    "number": _right_number,
    "item": _right_item,
    "date": _right_date,
}


def _summary(rows: list[dict], tool: str, answered: dict) -> dict:
    cells = Counter(
        (row[ORIGINAL]["verdict"] == "right", row[AFTER]["verdict"] == "right") for row in rows
    )
    return {
        "tool": tool,
        "questions": len(rows),
        **{
            stage: {
                "right": sum(row[stage]["verdict"] == "right" for row in rows),
                "failed": sum(row[stage]["verdict"] == "failed" for row in rows),
                "unrestored": sum(row[stage]["verdict"] == "unrestored" for row in rows),
            }
            for stage in STAGES
        },
        "cells": {
            "right_right": cells[True, True],
            "right_wrong": cells[True, False],
            "wrong_right": cells[False, True],
            "wrong_wrong": cells[False, False],
        },
        "answered": answered,
    }
