"""A label's policy after a third `|` ([[Wierzbin|location|keep]]) is written only by the cases."""

import json
import re
import tomllib
from pathlib import Path

from sanibench.dataset.markup import parse_marked
from sanibench.dataset.records import Record
from sanibench.extra.common.frozen import SET_FILE
from sanibench.extra.common.items import Item, load_items
from sanibench.measures.aggregate import token_counts
from sanibench.runner import run_benchmark
from sanibench.scoring.leakage import judged, rules, token_facts, token_sums
from sanibench.tools.base import BaseTool, Sanitized

FIXTURES = Path(__file__).parent / "fixtures"
CASES = Path(__file__).parent / "cases"
DOCS = Path(__file__).parents[1] / "docs"
POLICY = r"\|(must|keep|ignore)\]\]"


def cases(name: str, key: str | None = "case"):
    """The rows of tests/cases/<name>.toml under `key` (None: the whole table)."""
    table = tomllib.loads((CASES / f"{name}.toml").read_text("utf-8"))
    return table[key] if key else table


def doc(name: str) -> str:
    """docs/<name>; the generators in sanibench.docs_generators write CLASSES.md and TOOLS.md."""
    return (DOCS / name).read_text("utf-8")


def marked_record(marked: str, lang: str = "pl") -> Record:
    """A record from a case's markup, its policies stripped (`policies` reads them)."""
    text, spans = parse_marked(re.sub(POLICY, "]]", marked))
    country = "pl" if lang == "pl" else "en-us"
    return Record("x", text, spans, {"country": country, "form": "message"})


def policies(marked: str) -> list[str]:
    """The policy a case writes on each label, `must` where it writes none."""
    tags = re.finditer(r"\[\[[^\[\]|]+\|[^\[\]|]+(?:" + POLICY + r"|\]\])", marked)
    return [tag[1] or "must" for tag in tags]


LEAK = sorted(path.stem for path in CASES.glob("leak-*.toml"))


def leak_case(case: dict) -> tuple[Record, Sanitized, list[str]]:
    record = marked_record(case["input"], case.get("lang", "pl"))
    answer = Sanitized(case["answer"], status=case.get("answer_status", "ok"))
    return record, answer, policies(case["input"])


def score_record(record: Record, answer: Sanitized, given: list[str]) -> tuple[list[dict], dict]:
    """The verdict and policy of each mention, and the record's [tp, fp, fn, tn]."""
    kinds = rules(record)
    rows, kept = judged(record, answer, kinds)
    facts, labels = token_facts(record, answer.status, kept, kinds), list(range(len(record.spans)))
    every = token_sums(facts, labels, len(labels))
    masked = token_sums([fact for fact in facts if fact.masked], labels, len(labels))
    rows = [{**row, "policy": policy} for row, policy in zip(rows, given, strict=True)]
    return rows, {"tokens": token_counts(given, every, masked)}


def write_record(root: Path, folder: str, name: str, content: str) -> Path:
    path = root / "records" / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class Scrambler(BaseTool):
    def sanitize(self, text, lang):
        return Sanitized(re.sub(r"\w", "x", text))


def answered(config):
    """A run folder with the answers of `scrambler`, a tool no config names."""
    run_benchmark(Scrambler("scrambler", config), config)
    return config.results_dir


CONTEXT_TEXT = " ".join(
    [
        "W sobotę [[Ania Lewandowska|person/private@p1]] kupiła meblościankę za 2 400 zł w firmie",
        "[[Zorbak sp. z o.o.|organization/firm@o1]], a [[Basia Zielińska|person/private@p2]]",
        "kupiła rower za 1 750 zł. Rower odebrała 14 marca 2026 r.",
        "[[Ania|person/private@p1|context]] dopłaciła 300 zł za dostawę,",
        "a [[Basia|person/private@p2|context]] 120 zł za dzwonek.",
        "Pieniądze trafiły na konto [[Zorbaku|organization/firm@o1|inflected]],",
        "numer [[61 1090 1014 0000 0712 1981 2874|account/number@i1]].",
        "Z [[Basią Zielińską|person/private@p2|inflected]] można się skontaktować",
        "pod numerem [[601 234 567|phone@i2]].",
        "Jej brat [[Jan Lewandowski|person/private@p3]] nie dołożył nic, ale",
        "[[Ani Lewandowskiej|person/private@p1|inflected]] i",
        "[[Janowi|person/private@p3|inflected]] należy się zwrot.",
        "[[Lewandowski|person/private@p3|context]] czeka na pieniądze.",
    ]
)
CONTEXT_LINE = {
    "id": "ctx-001",
    "lang": "pl",
    "domain": "contract",
    "band": "base",
    "hard": ["namesake"],
    "turns": [CONTEXT_TEXT],
    "questions": [
        {
            "ask": "Kto kupił meblościankę?",
            "reasoning": "lookup",
            "gold": {"type": "name", "entity": "p1", "base": "Ania Lewandowska"},
            "apart": ["p1", "p3"],
        },
        {
            "ask": "O ile więcej wydała Ania niż Basia?",
            "reasoning": "aggregation",
            "gold": {"type": "number", "value": 650},
        },
        {
            "ask": "Pod jaki numer telefonu zadzwonić do Basi?",
            "reasoning": "identifier_link",
            "gold": {"type": "identifier", "entity": "i2", "value": "601 234 567"},
        },
        {
            "ask": "Co kupiła Basia?",
            "reasoning": "multi_hop",
            "gold": {"type": "item", "accept": ["rower"]},
        },
        {
            "ask": "Kiedy Basia odebrała rower?",
            "reasoning": "order",
            "gold": {"type": "date", "value": "2026-03-14"},
        },
    ],
}


def line_items(folder: Path, lines: list[dict]) -> list[Item]:
    path = folder / SET_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), "utf-8")
    return load_items(path)


def context_item(folder: Path, **change) -> Item:
    return line_items(folder, [{**CONTEXT_LINE, **change}])[0]
