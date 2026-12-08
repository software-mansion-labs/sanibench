"""Stage 1's output: counts and verdicts, never text (format: docs/METRICS.md, "Evidence")."""

import json
import shutil
from collections import Counter
from pathlib import Path

from sanibench.dataset.records import Record, entity_key
from sanibench.files import write_lines, write_whole
from sanibench.provenance import PACKAGE, git_state, scoring_code
from sanibench.scoring.leakage import MASKED, judged, rules, token_facts, token_sums
from sanibench.text import normalize
from sanibench.tools.base import Sanitized

PACK = ("manifest.json", "records.jsonl", "*/evidence.jsonl", "*/verdicts.jsonl", "*/summary.json")
STATUS = {"error": "failed"}
SET_UP = ("tier", "map", "rules", "detector")


def write_records(folder: Path, records: list[Record]) -> None:
    """`records.jsonl` of the records, written whole."""
    write_lines(folder / "records.jsonl", [record_row(record) for record in records])


def record_row(record: Record) -> dict:
    """A failure masks nothing: the row holds the record's own facts."""
    keys, group_of, entity_of = layout(record)
    facts = token_facts(record, "error", [], rules(record))
    point, every, outside = token_sums(facts, group_of, len(keys))
    mentions = Counter(group_of)
    return {
        "id": record.id,
        "cluster": record.cluster,
        "lang": record.lang,
        "country": record.meta.get("country"),
        "set": record.meta.get("set"),
        "origin": record.origin,
        "form": record.meta.get("form"),
        "domain": record.meta.get("domain"),
        "tok_unlabelled": outside,
        "entities": _by_entity(entity_of, group_of, [True] * len(group_of)),
        "groups": [
            {
                "class": name,
                "holder": holder,
                "mentions": mentions[g],
                "tok_point": point[g],
                "tok_all": every[g],
            }
            for g, (name, holder) in enumerate(keys)
        ],
    }


def write_tool(folder: Path, records: list[Record], answers: dict[str, Sanitized]) -> None:
    """Write one tool's `evidence.jsonl` and `verdicts.jsonl`."""
    evidence, verdicts = [], []
    for record in records:
        line, rows = tool_rows(record, answers[record.id])
        evidence.append(line)
        verdicts += rows
    write_lines(folder / "evidence.jsonl", evidence)
    write_lines(folder / "verdicts.jsonl", verdicts)


def tool_rows(record: Record, out: Sanitized) -> tuple[dict, list[dict]]:
    """A tool's line of `evidence.jsonl` for the record, and its lines of `verdicts.jsonl`."""
    keys, group_of, entity_of = layout(record)
    kinds = rules(record)
    rows, kept = judged(record, out, kinds)
    status = out.status
    point, every, outside = token_sums(
        [t for t in token_facts(record, status, kept, kinds) if t.masked], group_of, len(keys)
    )
    leaks = [row["reason"] != MASKED for row in rows]
    counts = [[0, 0] for _ in keys]
    for row, leak, group in zip(rows, leaks, group_of, strict=True):
        for i, flag in enumerate((leak, bool(row["masked"]))):
            counts[group][i] += flag
    evidence = {
        "id": record.id,
        "status": STATUS.get(status, status),
        "tok_unlabelled_masked": outside,
        "entities": _by_entity(entity_of, group_of, leaks),
        "groups": [
            {
                "leak_any": any_part,
                "masked": masked,
                "tok_point_masked": point[g],
                "tok_all_masked": every[g],
            }
            for g, (any_part, masked) in enumerate(counts)
        ],
    }
    verdicts = [
        {
            "record": record.id,
            "index": index,
            "class": keys[group][0],
            **row,
        }
        for index, (row, group) in enumerate(zip(rows, group_of, strict=True))
    ]
    return evidence, verdicts


def layout(record: Record) -> tuple[list[tuple], list[int], list[int]]:
    """(class, holder) groups in order of first use, and each label's group and entity; a
    person's street address belongs to its holder (`address_of`)."""
    groups: dict[tuple, int] = {}
    entities: dict[str, int] = {}
    owners = record.meta.get("address_of", {})
    group_of, entity_of = [], []
    for span in record.spans:
        group_of.append(groups.setdefault((span.class_id, record.holder(span)), len(groups)))
        name = entity_key(owners.get(span.entity, span.entity), normalize(record.value(span)))
        entity_of.append(entities.setdefault(name, len(entities)))
    return list(groups), group_of, entity_of


def _by_entity(entity_of: list[int], group_of: list[int], flags: list[bool]) -> list[list[int]]:
    """Per entity, the groups of its labels whose flag is set."""
    found: list[set[int]] = [set() for _ in range(max(entity_of, default=-1) + 1)]
    for entity, group, flag in zip(entity_of, group_of, flags, strict=True):
        if flag:
            found[entity].add(group)
    return [sorted(groups) for groups in found]


def manifest_entry(config: dict, records: int) -> dict:
    """A section's line of the manifest: how it was set up, and the records it answers."""
    return {
        "tool_config": {key: config[key] for key in SET_UP if key in config},
        "records": records,
    }


def write_manifest(folder: Path, data: str, fingerprint: str, tools: dict) -> None:
    """`manifest.json`: the dataset, the scoring code and the sections the results cover."""
    manifest = {
        "dataset": {"path": data, "fingerprint": fingerprint},
        "scoring": scoring_code(),
        "sanibench_repo": git_state(PACKAGE),
        "tools": tools,
    }
    write_whole(folder / "manifest.json", json.dumps(manifest, indent=2) + "\n")


def write_pack(run: Path, out: Path) -> int:
    """Copy the files of a run folder that hold no text into `out`, as the site and `--evidence`
    read them; `outputs.jsonl` never. Returns how many files."""
    found = [path for pattern in PACK for path in sorted(run.glob(pattern))]
    for path in found:
        target = out / path.relative_to(run)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return len(found)
