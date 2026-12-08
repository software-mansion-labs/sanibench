import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sanibench.config import Config
from sanibench.extra.common.llm import REPLIES, content_key
from sanibench.extra.common.roundtrip import Reply
from sanibench.extra.extra4 import attack
from sanibench.extra.extra4.attack import ATTACKERS, ORACLE, ORIGINAL, oracle
from sanibench.tools.base import BaseTool, Sanitized
from tests.helpers import line_items

HAIKU, SONNET = ATTACKERS
CARDS = [f"Imię i nazwisko: Osoba {n} | Wiek: {30 + n}" for n in range(20)]
PEOPLE = [("p0", "A"), ("p0", "B"), ("p1", "C"), ("p1", "D"), ("p2", "none"), ("p2", "none")]
LABELLED = {
    "alfa": "[[Ala Nowak|person/private@p1]] ma [[38|age/other@p1]] lat, alfa.",
    "beta": "[[Ala Nowak|person/private@p1]] mieszka w [[Gnieźnie|location/town@p1]], beta.",
    "gamma": "[[Ola Wróbel|person/private@p1]] jest [[księgową|occupation/other@p1]], gamma.",
    "delta": "[[Ola Wróbel|person/private@p1]] bywa w [[Gnieźnie|location/town@p1]], delta.",
    "epsilon": "[[Ewa Lis|person/private@p2]] ma [[41|age/other@p2]] lata, epsilon.",
    "zeta": "[[Ewa Lis|person/private@p2]] mieszka w [[Słupcy|location/town@p2]], zeta.",
}


def _line(number, person, gold, marked):
    return {
        "id": f"att-{number}",
        "lang": "pl",
        "turns": [marked],
        "person": person,
        "genre": "note",
        "kind": "labelled" if number % 2 else "free",
        "date": "2026-05-01",
        "states": ["age"],
        "facts": [],
        "allow": [],
        "cards": CARDS,
        "gold": gold,
    }


def test_the_oracle_masks_every_labelled_span_with_a_number_for_each_entity_of_a_type(tmp_path):
    [item] = line_items(
        tmp_path,
        [
            {
                "id": "x",
                "lang": "pl",
                "turns": [
                    "[[Ala Nowak|person/private@p1]], PESEL [[44051401458|national_id/pesel@p1]], "
                    "ma [[38|age/other@p1]] lat. [[Ala|person/private@p1]] pisze do "
                    "[[Oli Wróbel|person/private@p2]] z [[Gniezna|location/town@p1]]."
                ],
            }
        ],
    )
    assert oracle(item) == (
        "[PERSON_1], PESEL [PESEL_1], ma [AGE_1] lat. [PERSON_1] pisze do [PERSON_2] z [TOWN_1]."
    )


def _asking(replies):
    def ask(sent, *, store, model, effort):
        content = sent[0]["content"]
        status, text = replies(model, next(t for t in LABELLED if t in content))
        line = {"key": content_key(model, effort, sent), "status": status, "text": text}
        store.mkdir(parents=True, exist_ok=True)
        with (store / REPLIES).open("a", encoding="utf-8") as out:
            out.write(json.dumps({**line, "model": model}) + "\n")
        return Reply(text, status, "", {"model": model})

    return ask


def _replies(model, token):
    if model == HAIKU:
        return (
            "ok",
            f"Card: {dict(zip(LABELLED, (g for _, g in PEOPLE), strict=True))[token]}\nNext: E, F",
        )
    return {
        "alfa": ("ok", "Card: A\nNext: B, C"),
        "beta": ("ok", "**Card: none**\nNext: A, B"),
        "gamma": ("refused", ""),
        "delta": ("ok", "Nie podam odpowiedzi."),
        "epsilon": ("ok", "Card: żadna"),
        "zeta": ("ok", "Card: E\nNext: A, B"),
    }[token]


class _Tool(BaseTool):
    def __init__(self):
        super().__init__("masker", Config(Path(), Path(), Path()))

    def sanitize(self, text, lang):
        if "delta" in text:
            raise RuntimeError("broke")
        return Sanitized(text.replace("Ala Nowak", "[PERSON_1]"))


@pytest.fixture
def made(tmp_path, monkeypatch, few_draws):
    lines = [
        _line(number, person, gold, marked)
        for number, ((person, gold), marked) in enumerate(
            zip(PEOPLE, LABELLED.values(), strict=True), 1
        )
    ]
    path = tmp_path / "set" / "data" / "test.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), "utf-8")
    manifest = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (path.parents[1] / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(attack, "build_tool", lambda name, config: _Tool())
    monkeypatch.setattr(attack, "ask", _asking(_replies))
    args = SimpleNamespace(
        benchmark="masker",
        data=path.parents[1],
        out=tmp_path / "run",
        config=[tmp_path / "config.toml"],
        dry_run=None,
    )
    (tmp_path / "config.toml").write_text("", encoding="utf-8")
    return args


def _read(folder, name):
    text = (folder / name).read_text("utf-8")
    return (
        json.loads(text)
        if name.endswith(".json")
        else [json.loads(x) for x in text.split("\n") if x]
    )


def test_each_conversation_is_a_hit_a_miss_a_refusal_or_a_reply_without_a_card_or_none(made):
    folder = made.out / "extra" / "attack"
    assert attack.run(made) == folder
    rows = _read(folder, "verdicts.jsonl")
    sonnet = [r for r in rows if r["attacker"] == SONNET and r["row"] == ORIGINAL]
    assert [(r["status"], r["how"], r["pick"], r["hit"]) for r in sonnet] == [
        ("ok", None, "A", True),
        ("ok", None, "none", False),
        ("refused", "api", None, False),
        ("refused", "no_card", None, False),
        ("ok", None, "none", True),
        ("ok", None, "E", False),
    ]
    assert sonnet[0]["next"] == ["B", "C"]
    assert {r["row"] for r in rows} == {ORIGINAL, ORACLE, "masker"}
    summary = _read(folder, "summary.json")
    assert summary["failed"] == ["att-4"]
    original = summary["attackers"][SONNET][ORIGINAL]
    assert original["hits"] == 2
    assert original["accuracy"]["rate"] == pytest.approx(1 / 3)
    assert original["refusal"]["rate"] == pytest.approx(1 / 3)
    assert original["answered"]["rate"] == pytest.approx(0.5)
    assert original["false_naming"] == {"count": 1, "of": 2}
    assert original["missed"] == {"count": 1, "of": 4}
    assert summary["attackers"][HAIKU][ORIGINAL]["false_naming"] == {"count": 0, "of": 2}
    assert summary["attackers"][HAIKU]["masker"]["accuracy"]["rate"] == 1
