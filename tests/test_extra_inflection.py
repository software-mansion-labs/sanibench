import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sanibench.extra.extra3 import inflection
from sanibench.extra.extra3.inflection import MARK, NOT_REPLACED, run

REPLY = f"Tak. {MARK} złożyła wniosek, więc urząd odpowie {MARK} jutro."


def _row(number, base, accept, slot=2, **meta):
    shown = meta.pop("shown", base)
    return {
        "id": f"inf-{number}",
        "lang": "pl",
        "turns": [f"Pytanie o [[{shown}|person/private@p1]]: czy zdąży?"],
        "reply": REPLY,
        "slot": slot,
        "accept": accept,
        "base": base,
        "shown": shown,
        "needs": "same" if shown in accept else "change",
        "case": "dat",
        "shown_case": "nom",
        "class": "regular",
        "band": "common",
        "context": "subject",
        "gender": "f",
        "parts": "given+surname",
        "stratum": "main",
        **meta,
    }


ROWS = [
    (
        _row(1, "Zofia Lipka", ["Zofii Lipce"], shown="Zofią Lipką", shown_case="ins"),
        True,
        "Zofii Lipce",
    ),
    (_row(2, "Irena Wrona", ["Irenie Wronie"]), True, "Irena Wrona"),
    (_row(3, "Anna Sowa", ["Anny Sowy"], case="gen"), True, "Annie Sowie"),
    (_row(4, "Maria Kos", ["Marii Kos"], parts="surname"), True, None),
    (_row(5, "Ewa Dąb", ["Ewie Dąb"]), False, "Ewie Dąb"),
    (_row(6, "Jan Kruk", ["Janowi Krukowi"]), True, RuntimeError("no vault")),
    (_row(7, "Piotr Gil", ["Piotr Gil"], slot=1), True, "piotrowi gilowi"),
    (_row(8, "Adam Nowak", ["Adamowi Nowakowi"]), None, "Adamowi Nowakowi"),
]


class FakeSession:
    def __init__(self, name, masks, restored):
        self.name, self.masks, self.restored = name, masks, restored

    def send(self, messages):
        if self.masks is None:
            return []
        return [m.replace(self.name, "[PERSON_1]") if self.masks else m for m in messages]

    def restore(self, reply):
        if isinstance(self.restored, Exception):
            raise self.restored
        if self.restored is None:
            return reply
        if self.restored.islower():
            return reply.lower().replace("[person_1]", self.restored)
        return reply.replace("[PERSON_1]", self.restored)


class FakeTool:
    name = "velonos"
    session_file = Path(__file__)

    def __init__(self):
        self._sessions = iter(ROWS)

    def session(self):
        line, masks, restored = next(self._sessions)
        return FakeSession(line["shown"], masks, restored)

    def info(self):
        return {"app_version": "0.2.4"}


def _set(folder):
    path = folder / "data" / "test.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text(
        "".join(json.dumps(row[0], ensure_ascii=False) + "\n" for row in ROWS), encoding="utf-8"
    )
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {"sha256": digest, "model": "claude-sonnet-5-5", "api_version": "2026-10-21"}
    (folder / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


@pytest.fixture
def made(tmp_path, monkeypatch):
    data = _set(tmp_path / "set")
    monkeypatch.setattr(inflection, "open_sessions", lambda args: FakeTool())
    return SimpleNamespace(data=data, out=tmp_path / "run", dry_run=None)


def _tool_folder(out):
    return out / "extra" / "inflection" / "velonos"


def _verdicts(out):
    lines = (_tool_folder(out) / "verdicts.jsonl").read_text("utf-8").splitlines()
    return [json.loads(line) for line in lines]


def _summary(out):
    return json.loads((_tool_folder(out) / "summary.json").read_text("utf-8"))


def test_each_row_gets_the_verdict_its_slot_earns_and_the_numbers_follow(made):
    folder = run(made)
    rows = _verdicts(made.out)
    assert [row["verdict"] for row in rows] == [
        "correct",
        "base",
        "wrong",
        "unrestored",
        NOT_REPLACED,
        "failed",
        "reply_changed",
        "failed",
    ]
    assert [row["slot"] for row in rows] == [
        "Zofii Lipce",
        "Irena Wrona",
        "Annie Sowie",
        "[PERSON_1]",
        None,
        None,
        None,
        None,
    ]
    summary = _summary(made.out)
    assert summary["rows"] == 8
    assert {name: found["rate"] * 8 for name, found in summary["verdicts"].items()} == {
        "correct": pytest.approx(1),
        "base": pytest.approx(1),
        "wrong": pytest.approx(1),
        "reply_changed": pytest.approx(1),
        "unrestored": pytest.approx(1),
        NOT_REPLACED: pytest.approx(1),
        "failed": pytest.approx(2),
    }
    assert summary["views"]["case"]["dat"] == {
        "rows": 7,
        "correct": 1,
        "rate": None,
        "ci95": None,
    }
    assert summary["baseline"]["nominative"]["rate"] == pytest.approx(1 / 8, abs=1e-6)
    assert (folder / "test.jsonl").exists() and (folder / "manifest.json").exists()
